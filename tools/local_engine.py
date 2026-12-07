#!/usr/bin/env python3
"""
LOCAL BACKTEST ENGINE (US stocks & ETFs). Free, unlimited, runs on your machine.
Data comes from tools/data.py: daily from Yahoo (2010+), intraday from Alpaca (2016+), downloaded once and kept.

  python tools/local_engine.py run lab/ideas/<id> [--start 2019-01-01 --end 2022-12-31 --slippage_bps 5]
  python tools/local_engine.py gauntlet lab/ideas/<id>            # standard tests from lab/gauntlet.json
  python tools/local_engine.py gauntlet lab/ideas/<id> --only build
  python tools/local_engine.py gauntlet lab/ideas/<id> --final    # holdout exam (human approval only)

The idea folder holds strategy.py with a class Strategy (see templates/local_strategy.py).
Outputs results/<test>/trades.csv (same format as QuantConnect's export) and stats.json.

FILL RULES (written down so the reviewer can check them):
  - Bars are processed in time order. strategy.on_bar(ctx, t, bars) sees bars up to and including t.
    Daily bars are labelled with that day's 3:00 pm CT close; intraday bars with their START time in Chicago.
  - ctx.buy/sell(..., at="next_open") -> fills at the NEXT bar's open of that symbol (default, no look-ahead)
  - ctx.buy/sell(..., at="close")     -> fills at THIS bar's close (market-on-close; only honest if the
                                         signal could be computed a few minutes before the close)
  - stop orders trigger when a bar trades through the stop; a gap past it fills at the open (worse price)
  - limit orders fill when a bar trades through the limit (strict_fills: must exceed it by $0.01);
    a gap past it fills at the open (better price)
  - when a stop and a limit could both trigger in one bar, the stop is assumed first (pessimistic)
  - every fill pays slippage_bps against you, plus commission_per_share (Alpaca stocks: $0)
  - stop/limit orders stay open until filled or cancelled; orders sharing an `oco` id cancel each other
  - anything still open at the end is closed at the last price
"""
import csv
import importlib.util
import json
import sys
from collections import namedtuple
from datetime import datetime, date, time
from pathlib import Path
from zoneinfo import ZoneInfo

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
NY = ZoneInfo("America/New_York")
CT = ZoneInfo("America/Chicago")
Bar = namedtuple("Bar", "t o h l c v")
CSV_HEADER = ["Entry Time", "Symbols", "Exit Time", "Direction", "Entry Price", "Exit Price", "Quantity",
              "P&L", "Fees", "MAE", "MFE", "Drawdown", "IsWin", "Order Ids"]
DATA_LOADER = None          # tests can swap in a fake loader


# ---------------- data ----------------
def load_bars(symbol, timeframe):
    if DATA_LOADER:
        return DATA_LOADER(symbol, timeframe)
    import data
    path = data.download(symbol, timeframe)       # uses the saved file; downloads only the first time
    bars = []
    with open(path) as f:
        for r in csv.DictReader(f):
            t = datetime.fromisoformat(r["t"].replace("Z", "+00:00"))
            if timeframe.endswith("Day"):
                # daily bars are stamped midnight New York; label them with that day's 3:00 pm CT close
                t = datetime.combine(t.astimezone(NY).date(), time(15, 0), CT)
            else:
                t = t.astimezone(CT)
            bars.append(Bar(t, float(r["o"]), float(r["h"]), float(r["l"]), float(r["c"]), float(r["v"])))
    return bars


# ---------------- strategy API ----------------
class Order:
    _ids = 0

    def __init__(self, symbol, qty, kind, price, at, tag, oco, placed):
        Order._ids += 1
        self.id, self.symbol, self.qty, self.kind, self.price = Order._ids, symbol, int(qty), kind, price
        self.at, self.tag, self.oco, self.placed = at, tag, oco, placed


class Ctx:
    """What a strategy can see and do."""

    def __init__(self, engine):
        self._e = engine
        self.params = engine.S.params

    def buy(self, symbol, qty, at="next_open", tag="buy"):
        return self._e.place(symbol, abs(qty), "market", None, at, tag, None)

    def sell(self, symbol, qty, at="next_open", tag="sell"):
        return self._e.place(symbol, -abs(qty), "market", None, at, tag, None)

    def stop(self, symbol, qty, price, tag="stop", oco=None):
        """qty < 0 = sell stop (protects a long); qty > 0 = buy stop."""
        return self._e.place(symbol, qty, "stop", price, None, tag, oco)

    def limit(self, symbol, qty, price, tag="limit", oco=None):
        return self._e.place(symbol, qty, "limit", price, None, tag, oco)

    def close(self, symbol, at="next_open", tag="exit"):
        q = self.position(symbol)
        self.cancel(symbol)
        if q:
            return self._e.place(symbol, -q, "market", None, at, tag, None)

    def cancel(self, symbol=None):
        self._e.orders = [o for o in self._e.orders if symbol is not None and o.symbol != symbol]

    def position(self, symbol):
        p = self._e.pos.get(symbol)
        return p["qty"] if p else 0

    def positions(self):
        return {s: p["qty"] for s, p in self._e.pos.items() if p["qty"]}

    def pending(self, symbol=None):
        return [o for o in self._e.orders if symbol is None or o.symbol == symbol]

    @property
    def cash(self):
        return self._e.cash

    @property
    def portfolio_value(self):
        return self._e.equity()

    def history(self, symbol, n):
        """Last n bars of symbol up to and including now (oldest first)."""
        i = self._e.cursor.get(symbol, -1)
        return self._e.data[symbol][max(0, i - n + 1): i + 1]

    def closes(self, symbol, n):
        return [b.c for b in self.history(symbol, n)]


# ---------------- engine ----------------
class Engine:
    def __init__(self, strategy_cls, params):
        self.params = params
        self.S = strategy_cls()
        self.S.params = dict(getattr(self.S, "params", {}))
        self.timeframe = getattr(self.S, "timeframe", "1Day")
        self.bench = params.get("benchmark", "SPY")
        self.symbols = list(dict.fromkeys(list(self.S.symbols) + [self.bench]))
        self.cash = self.start_cash = float(params.get("cash", 100_000))
        self.slip = float(params.get("slippage_bps", 5)) / 10_000
        self.comm = float(params.get("commission_per_share", 0.0))
        self.strict = str(params.get("strict_fills", "false")).lower() == "true"
        self.orders, self.pos, self.trades, self.curve = [], {}, [], []
        self.last_px, self.cursor, self.cur_bars = {}, {}, {}
        self.bars_total = self.bars_invested = 0
        self.now = None
        self.data = {s: load_bars(s, self.timeframe) for s in self.symbols}

    # --- orders & fills ---
    def place(self, symbol, qty, kind, price, at, tag, oco):
        if int(qty) == 0:
            return None
        o = Order(symbol, qty, kind, price, at, tag, oco, self.now)
        if kind == "market" and at == "close":
            bar = self.cur_bars.get(symbol)
            if bar is None:
                raise RuntimeError(f"{symbol} has no bar at {self.now}; can't fill at close")
            self.fill(o, bar.c, bar.t)
        else:
            self.orders.append(o)
        return o

    def fill(self, o, px, t):
        side = 1 if o.qty > 0 else -1
        px = px * (1 + side * self.slip)
        fee = abs(o.qty) * self.comm
        self.cash -= o.qty * px + fee
        p = self.pos.get(o.symbol)
        if p is None or p["qty"] == 0:
            self.pos[o.symbol] = {"qty": o.qty, "avg": px, "t": t, "fees": fee, "ids": [o.id], "hi": px, "lo": px}
        elif (p["qty"] > 0) == (o.qty > 0):                       # adding to a position
            tot = p["qty"] + o.qty
            p["avg"] = (p["avg"] * p["qty"] + px * o.qty) / tot
            p["qty"], p["fees"] = tot, p["fees"] + fee
            p["ids"].append(o.id)
        else:                                                     # reducing, closing or flipping
            close_q = min(abs(o.qty), abs(p["qty"])) * (1 if p["qty"] > 0 else -1)
            share = abs(close_q) / abs(o.qty)
            self.record(o.symbol, p, t, px, close_q, (px - p["avg"]) * close_q, p["fees"] + fee * share, o.id)
            rest, left = p["qty"] - close_q, o.qty + close_q
            if rest != 0:
                p["qty"], p["fees"] = rest, 0.0
            elif left != 0:
                self.pos[o.symbol] = {"qty": left, "avg": px, "t": t, "fees": fee * (1 - share),
                                      "ids": [o.id], "hi": px, "lo": px}
            else:
                p["qty"] = 0
        if o.oco:
            self.orders = [x for x in self.orders if x.oco != o.oco]

    def record(self, symbol, p, t, px, qty, pnl, fees, oid):
        long_ = qty > 0
        mae = ((p["lo"] if long_ else p["hi"]) - p["avg"]) * qty
        mfe = ((p["hi"] if long_ else p["lo"]) - p["avg"]) * qty
        self.trades.append([p["t"].isoformat(), symbol, t.isoformat(), "Buy" if long_ else "Sell",
                            round(p["avg"], 4), round(px, 4), abs(qty), round(pnl, 2), round(fees, 2),
                            round(min(mae, 0), 2), round(max(mfe, 0), 2), 0, int(pnl - fees > 0),
                            ",".join(map(str, p["ids"] + [oid]))])

    def trigger(self, o, bar):
        if o.kind == "market":
            return bar.o
        if o.kind == "stop":
            if o.qty < 0 and bar.l <= o.price:
                return min(bar.o, o.price)
            if o.qty > 0 and bar.h >= o.price:
                return max(bar.o, o.price)
        if o.kind == "limit":
            edge = 0.01 if self.strict else 0.0
            if o.qty < 0 and bar.h >= o.price + edge:
                return max(bar.o, o.price)
            if o.qty > 0 and bar.l <= o.price - edge:
                return min(bar.o, o.price)
        return None

    def process_orders(self, symbol, bar):
        rank = {"market": 0, "stop": 1, "limit": 2}
        due = sorted([o for o in self.orders if o.symbol == symbol and o.placed < bar.t], key=lambda o: rank[o.kind])
        for o in due:
            if o not in self.orders:                  # cancelled by an OCO sibling that just filled
                continue
            px = self.trigger(o, bar)
            if px is not None:
                self.orders.remove(o)
                self.fill(o, px, bar.t)

    def equity(self):
        return self.cash + sum(p["qty"] * self.last_px.get(s, p["avg"]) for s, p in self.pos.items() if p["qty"])

    # --- main loop ---
    def run(self, start, end):
        times = sorted({b.t for s in self.symbols for b in self.data[s]})
        idx = {s: {b.t: i for i, b in enumerate(self.data[s])} for s in self.symbols}
        start_d, end_d = date.fromisoformat(start), date.fromisoformat(end)
        warm = int(getattr(self.S, "warmup_bars", 0))
        ctx = Ctx(self)
        if hasattr(self.S, "init"):
            self.S.init(ctx)
        for t in times:
            if t.date() > end_d:
                break
            self.now = t
            self.cur_bars = {}
            for s in self.symbols:
                i = idx[s].get(t)
                if i is not None:
                    self.cursor[s] = i
                    self.cur_bars[s] = self.data[s][i]
            in_window = t.date() >= start_d
            if in_window:
                for s, bar in self.cur_bars.items():
                    self.process_orders(s, bar)
            for s, bar in self.cur_bars.items():
                self.last_px[s] = bar.c
                p = self.pos.get(s)
                if p and p["qty"]:
                    p["hi"], p["lo"] = max(p["hi"], bar.h), min(p["lo"], bar.l)
            if not in_window:
                continue
            if self.cursor.get(self.symbols[0], -1) >= warm:
                self.S.on_bar(ctx, t, self.cur_bars)
            self.curve.append((t, self.equity(), self.last_px.get(self.bench)))
            self.bars_total += 1
            self.bars_invested += 1 if any(p["qty"] for p in self.pos.values()) else 0
        self.orders = []
        for s, p in list(self.pos.items()):
            if p["qty"]:
                self.fill(Order(s, -p["qty"], "market", None, None, "end", None, self.now), self.last_px[s], self.now)

    def stats(self, params_text):
        nets = [t[7] - t[8] for t in self.trades]
        wins = [x for x in nets if x > 0]
        loss = -sum(x for x in nets if x <= 0)
        peak, dd, ddpct, bpeak, bdd = -1e18, 0.0, 0.0, -1e18, 0.0
        for _, eq, b in self.curve:
            peak = max(peak, eq)
            dd = min(dd, eq - peak)                      # largest $ drop from a running peak
            if peak > 0:
                ddpct = min(ddpct, eq / peak - 1)        # largest % drop from a running peak (same basis as BenchMaxDD)
            if b:
                bpeak = max(bpeak, b)
                bdd = min(bdd, b / bpeak - 1)
        yrs = max((self.curve[-1][0] - self.curve[0][0]).days / 365.25, 0.1) if self.curve else 1.0
        b0 = next((b for _, _, b in self.curve if b), None)
        b1 = self.curve[-1][2] if self.curve else None
        bench = (b1 / b0 - 1) if b0 and b1 else 0.0
        cagr = (max(self.cash, 1.0) / self.start_cash) ** (1 / yrs) - 1
        return {
            "Params": params_text, "Trades": str(len(nets)), "NetPnL": f"{sum(nets):.0f}",
            "ProfitFactor": f"{(sum(wins) / loss) if loss > 0 else 99:.2f}",
            "WinRate": f"{len(wins) / len(nets):.3f}" if nets else "0",
            "MaxDD": f"{dd:.0f}", "MaxDDPct": f"{ddpct:.3f}",
            "WorstTrade": f"{min(nets):.0f}" if nets else "0",
            "CAGR": f"{cagr:.4f}",
            "BenchReturn": f"{bench:.3f}", "BenchCAGR": f"{(1 + bench) ** (1 / yrs) - 1:.4f}",
            "BenchMaxDD": f"{bdd:.3f}",
            "TimeInvested": f"{self.bars_invested / max(self.bars_total, 1):.2f}",
        }


def load_strategy(idea):
    f = Path(idea) / "strategy.py"
    if not f.exists():
        sys.exit(f"No strategy.py in {idea}")
    spec = importlib.util.spec_from_file_location("strategy", f)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod.Strategy


def run_one(idea, test, out_dir=None):
    Order._ids = 0
    params = {"slippage_bps": test.get("slippage_bps", 5), "strict_fills": test.get("strict_fills", False),
              "benchmark": test.get("benchmark", "SPY"), "cash": 100_000}
    start = test["start"]
    if int(test.get("start_delay_months", 0) or 0):
        d = date.fromisoformat(start)
        m = d.month - 1 + int(test["start_delay_months"])
        start = date(d.year + m // 12, m % 12 + 1, 1).isoformat()
    eng = Engine(load_strategy(idea), params)
    eng.run(start, test["end"])
    syms = list(eng.S.symbols)
    ptxt = (f"{start}..{test['end']}|slip {params['slippage_bps']}bps|strict {params['strict_fills']}"
            f"|{eng.timeframe}|{','.join(syms[:5])}{'...' if len(syms) > 5 else ''}")
    st = eng.stats(ptxt)
    if out_dir:
        out_dir.mkdir(parents=True, exist_ok=True)
        with open(out_dir / "trades.csv", "w", newline="") as f:
            w = csv.writer(f)
            w.writerow(CSV_HEADER)
            w.writerows(eng.trades)
        (out_dir / "stats.json").write_text(json.dumps({"test": test, "runtime": st}, indent=1))
    return st


def show(name, st, bench):
    return (f"  {name:<8} trades {st['Trades']:>5}  PF {st['ProfitFactor']:>5}  yearly {float(st['CAGR']):6.1%}"
            f"  worst drop {float(st['MaxDDPct']):6.1%}  invested {float(st['TimeInvested']):4.0%}"
            f"  | hold {bench}: yearly {float(st['BenchCAGR']):6.1%}  worst drop {float(st['BenchMaxDD']):6.1%}")


def main():
    a = sys.argv[1:]
    if len(a) < 2 or a[0] not in ("run", "gauntlet"):
        print(__doc__)
        return
    idea = Path(a[1]).resolve()
    if a[0] == "run":
        t = {"start": "2019-01-01", "end": "2022-12-31"}
        for k in ("--start", "--end", "--slippage_bps"):
            if k in a:
                t[k[2:]] = a[a.index(k) + 1]
        print(show("run", run_one(idea, t), t.get("benchmark", "SPY")))
        return
    review = idea / "review.md"
    if not review.exists() or "VERDICT: PASS" not in review.read_text():
        sys.exit("review.md does not end in 'VERDICT: PASS' - the code reviewer must approve first.")
    tf = getattr(load_strategy(idea), "timeframe", "1Day")
    tests = json.loads((ROOT / "lab" / "gauntlet.json").read_text())["daily" if tf == "1Day" else "intraday"]
    final = "--final" in a
    tests = [t for t in tests if bool(t.get("final_only")) == final]
    if "--only" in a:
        only = a[a.index("--only") + 1].split(",")
        tests = [t for t in tests if t["name"] in only]
    if final and (idea / "results" / "holdout" / "stats.json").exists():
        sys.exit("The holdout exam already ran for this idea. It only runs once.")
    for t in tests:
        print(show(t["name"], run_one(idea, t, idea / "results" / t["name"]), t.get("benchmark", "SPY")))


if __name__ == "__main__":
    main()
