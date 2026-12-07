"""
0103 overextension trim: four independent 24% sleeves (SPY, QQQ, IWM, DIA).
Weekly: if close is >= 10% above its 200-day mean, sell half; restore when it falls back to <= 6%.
All fills at the next open.
"""
from math import floor


class Strategy:
    symbols = ["SPY", "QQQ", "IWM", "DIA"]
    timeframe = "1Day"
    warmup_bars = 205
    params = dict(sma=200, trim_at=0.10, restore_at=0.06, sleeve=0.24, cash_use=0.97, fill="next_open")

    def __init__(self):
        self.state = {}       # sym -> {"mode": "FULL"/"HALF", "trimmed": int}
        self.last_week = {}   # sym -> (iso year, iso week) of the last processed evaluation

    def _pending_buy_notional(self, ctx):
        # known_bugs #36: only BUY orders (qty > 0) count; priced at the signal-bar close
        total = 0.0
        for o in ctx.pending():
            if o.qty > 0:
                c = ctx.closes(o.symbol, 1)
                if c:
                    total += o.qty * c[-1]
        return total

    def on_bar(self, ctx, t, bars):
        p = self.params
        spy_hist = ctx.history("SPY", 205)
        if len(spy_hist) < 205:
            return          # warmup: silent skip
        # known_bugs #37: after warmup a missing/misaligned bar must fail loudly, never freeze a sleeve
        if "SPY" not in bars:
            missing = [s for s in self.symbols if s in bars]
            if missing:
                raise RuntimeError(f"{t}: SPY bar missing while {missing[0]} has one")
            return          # no bars at all (market closed in the data)
        spy_dates = [b.t for b in spy_hist]

        for sym in self.symbols:
            if sym not in bars:
                if self.state.get(sym) is not None:
                    raise RuntimeError(f"{t}: {sym} bar missing while SPY has one")
                continue
            hist = ctx.history(sym, 205)
            # spec 3: processed bar = SPY and sleeve both have a bar, last 205 bars on the same dates
            if len(hist) < 205 and self.state.get(sym) is None:
                continue    # sleeve's own warmup: silent skip
            if [b.t for b in hist] != spy_dates:
                raise RuntimeError(f"{t}: {sym} dates differ from SPY in the last 205 bars")
            # spec 3: first processed bar of each ISO week (held sleeves checked every weekly bar, #6)
            iso = t.isocalendar()
            week = (iso[0], iso[1])
            if self.last_week.get(sym) == week:
                continue
            self.last_week[sym] = week

            close = bars[sym].c
            closes = [b.c for b in hist]
            e = close / (sum(closes[-p["sma"]:]) / p["sma"]) - 1.0
            pv = ctx.portfolio_value
            shares = ctx.position(sym)
            st = self.state.get(sym)
            waiting = bool(ctx.pending(sym))     # any pending order on this symbol blocks a new one

            # spec 3: start of test, initial buy of the sleeve (half if already stretched)
            if st is None:
                if waiting:
                    continue
                # spec 16: cap = 0.97 * cash - P (P = pending BUY notional)
                avail = p["cash_use"] * ctx.cash - self._pending_buy_notional(ctx)
                if avail <= 0:
                    continue
                full = int(floor(max(0.0, min(p["sleeve"] * pv, avail)) / close))
                if e >= p["trim_at"]:
                    qty = full // 2
                    self.state[sym] = {"mode": "HALF", "trimmed": full - qty}
                else:
                    qty = full
                    self.state[sym] = {"mode": "FULL", "trimmed": 0}
                if qty > 0:
                    ctx.buy(sym, qty, at=p["fill"], tag="initial buy")
                continue

            if waiting:
                continue

            # spec 3: FULL and stretched -> sell half
            if st["mode"] == "FULL":
                if e >= p["trim_at"] and shares > 1:
                    qty = shares // 2
                    ctx.sell(sym, qty, at=p["fill"], tag="trim")
                    st["mode"], st["trimmed"] = "HALF", qty
            # spec 3: HALF and E <= 6% (includes E < 0) -> restore the trimmed shares
            elif e <= p["restore_at"]:
                # spec 19: cap = 0.97 * cash - P (P = pending BUY notional)
                avail = p["cash_use"] * ctx.cash - self._pending_buy_notional(ctx)
                if avail <= 0:
                    continue
                room = p["sleeve"] * pv - shares * close
                qty = min(st["trimmed"], int(floor(avail / close)), int(floor(max(0.0, room) / close)))
                if qty > 0:
                    ctx.buy(sym, qty, at=p["fill"], tag="restore")
                    st["mode"], st["trimmed"] = "FULL", 0
