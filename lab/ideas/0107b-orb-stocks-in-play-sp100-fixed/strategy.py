"""
0107 - Opening-range breakout on "Stocks in Play", S&P 100 universe (spec.md).
5Min regular-session bars, labels are Central Time START times (08:30 = opening range, 14:55 = last bar; 11:55 on half days).
"""
from collections import deque
from datetime import time
from pathlib import Path

from local_engine import early_close_days

ROOT = Path(__file__).resolve().parents[3]


def _universe():
    syms = []
    for line in (ROOT / "lab/universes/sp100_2016.txt").read_text().splitlines():
        if line.strip().startswith("#"):
            continue
        syms += line.split()
    # symbols without a downloaded 5Min file are the "missing" ones (not traded)
    return [s for s in dict.fromkeys(syms) if (ROOT / "lab/data/5Min" / f"{s}.csv").exists()]


OPEN_LABEL = time(8, 30)


def expected_bars(d):
    return 42 if d in early_close_days(d.year) else 78          # spec 3: complete-session rule


def last_label(d):
    return time(11, 55) if d in early_close_days(d.year) else time(14, 55)


class Strategy:
    symbols = _universe()
    timeframe = "5Min"
    warmup_bars = 0
    params = dict(top_n=5, min_avg_vol=1_000_000, min_rv=1.0, n_sessions=14,
                  stop_atr=0.10, risk=0.01, order_cap=0.8, gap_days=10)
    engine = {"regular_hours_only": True, "lookback_days": 60, "commission_per_share": 0.0035, "max_leverage": 4.0,
              "borrow_fee_annual": 0.005, "margin_interest_annual": 0.06}

    def __init__(self):
        self._setup()

    # ---------- per-day aggregates (no full bar histories kept) ----------
    def _setup(self):
        self.ready = False
        self.day = None
        self.day_last_t = None
        self.sessions = {s: deque(maxlen=self.params["n_sessions"] + 1) for s in self.symbols}  # (h, l, c, v, first_vol)
        self.acc = {}            # sym -> [n, h, l, c, v, first_vol] for today
        self.stop_px = {}        # sym -> protective stop price (today's entries)
        self.incomplete_days = 0
        self.skipped_no_open_bar = 0
        self.clears_after_gap = 0
        self.last_seen = {}      # sym -> date of its latest session with bars
        self.halt_marks = set()  # erratum 2: held symbols to close on their next bar
        self.no_bar_days = {}    # erratum 2: sym -> dates on which a held symbol had no bar
        self.held_no_bar_bars = 0
        self.halt_carry_exits = 0

    def report(self):
        return {"IncompleteDays": self.incomplete_days, "SkippedNoOpenBar": self.skipped_no_open_bar,
                "ClearsAfterGap": self.clears_after_gap, "HeldNoBarBars": self.held_no_bar_bars,
                "HaltCarryExits": self.halt_carry_exits}

    def _touch(self, s, d):
        """spec 3 erratum 4: gap > 10 calendar days between consecutive sessions clears the symbol's history."""
        prev = self.last_seen.get(s)
        if prev is not None and (d - prev).days > self.params["gap_days"]:
            self.sessions[s].clear()
            self.clears_after_gap += 1
        self.last_seen[s] = d

    def _bootstrap(self, ctx, today):
        """First call only: rebuild sessions from the lookback bars that ctx already holds (all before today)."""
        for s in self.symbols:
            days = {}
            for b in ctx.history(s, 6000):
                d = b.t.date()
                if d < today:
                    days.setdefault(d, []).append(b)
            for d in sorted(days):
                bs = days[d]
                self._touch(s, d)
                if len(bs) > expected_bars(d):
                    raise RuntimeError(f"{s} {d}: {len(bs)} bars > expected (label mismatch)")
                if len(bs) == expected_bars(d):
                    if bs[0].t.time() != OPEN_LABEL or bs[-1].t.time() != last_label(d):
                        raise RuntimeError(f"{s} {d}: complete day with unexpected labels")
                    self.sessions[s].append((max(b.h for b in bs), min(b.l for b in bs), bs[-1].c,
                                             sum(b.v for b in bs), bs[0].v))
        self.ready = True

    def _roll_day(self, t):
        """New calendar day: check the previous day's calendar, then bank complete sessions."""
        if self.day is not None:
            if self.day_last_t != last_label(self.day):
                raise RuntimeError(f"{self.day}: last bar {self.day_last_t} != calendar {last_label(self.day)}")
            exp = expected_bars(self.day)
            for s, a in self.acc.items():
                if a[0] == exp:
                    self.sessions[s].append((a[1], a[2], a[3], a[4], a[5]))
                elif a[0] > exp:
                    raise RuntimeError(f"{s} {self.day}: {a[0]} bars > expected")
                else:
                    self.incomplete_days += 1                      # spec 3: excluded from daily stats
        self.acc = {}
        self.stop_px = {}
        self.day = t.date()
        self.day_last_t = None
        if t.time() != OPEN_LABEL:
            raise RuntimeError(f"{t}: first bar of the day is not the 08:30 bar")

    def _stats(self, s):
        """(avg_vol, atr, avg_first_vol) from the previous 14 complete sessions, or None."""
        n = self.params["n_sessions"]
        ss = list(self.sessions[s])
        if len(ss) < n:
            return None
        last = ss[-n:]
        prev_c = ss[-n - 1][2] if len(ss) > n else None
        trs = []
        for h, l, c, v, fv in last:
            tr = h - l
            if prev_c is not None:
                tr = max(tr, abs(h - prev_c), abs(l - prev_c))
            trs.append(tr)
            prev_c = c
        return sum(x[3] for x in last) / n, sum(trs) / n, sum(x[4] for x in last) / n

    # ---------- main ----------
    def on_bar(self, ctx, t, bars):
        p = self.params
        if not self.ready:
            self._bootstrap(ctx, t.date())
        if t.date() != self.day:
            self._roll_day(t)
        self.day_last_t = t.time()
        if t.time() > last_label(t.date()):
            raise RuntimeError(f"{t}: bar after the last regular bar")

        for s, b in bars.items():
            if s not in self.sessions:
                continue
            a = self.acc.get(s)
            if a is None:
                self._touch(s, t.date())                         # gap check before today's stats are used
                self.acc[s] = [1, b.h, b.l, b.c, b.v, b.v]
            else:
                a[0] += 1
                a[1], a[2], a[3], a[4] = max(a[1], b.h), min(a[2], b.l), b.c, a[4] + b.v

        # exits / stops for every held symbol, every bar (known_bugs #6/#37/#41)
        held = ctx.positions()
        is_last = t.time() == last_label(t.date())
        self.halt_marks &= set(held)                             # erratum 2: marks only for still-held symbols
        for s, q in held.items():
            if s not in bars:
                # erratum 2: halt / data hole -> skip, resting stop stays
                self.held_no_bar_bars += 1
                self.no_bar_days.setdefault(s, set()).add(t.date())
                if len(self.no_bar_days[s]) > 5:
                    raise RuntimeError(f"{t}: held {s} has no bars for more than 5 sessions")
                if is_last:
                    self.halt_marks.add(s)                       # close exit cannot be placed: exit on its next bar
                continue
            self.no_bar_days.pop(s, None)
            if s in self.halt_marks:
                # erratum 2: market order, next-open style; the mark stays until the position is flat (line above drops it)
                if not any(o.kind == "market" for o in ctx.pending(s)):
                    ctx.close(s, tag="halt carry exit")
                    self.halt_carry_exits += 1
                continue
            if is_last:
                ctx.close(s, at="close", tag="close exit")      # spec 3: exit at close of last regular bar
            elif not any(o.kind == "stop" and (o.qty > 0) != (q > 0) for o in ctx.pending(s)):
                ctx.stop(s, -q, self.stop_px[s], tag="protective stop")   # spec 3: placed after fill is seen
        if is_last:
            for s in {o.symbol for o in ctx.pending()} - self.halt_marks:
                ctx.cancel(s)                                    # spec 3: pending entries cancelled at day end (erratum 2: keep halted stops)
            return

        if t.time() != OPEN_LABEL:
            return
        carried = {s: q for s, q in held.items() if s not in self.halt_marks}
        if carried:                                              # erratum 2: only halt-carry positions may carry over
            raise RuntimeError(f"{t}: positions carried into a new day: {carried}")

        # spec 3 steps 1-5: filters and RV ranking
        cands = []
        for s in self.symbols:
            if s not in bars:
                self.skipped_no_open_bar += 1
                continue
            if s in held:
                continue                                         # erratum 2: no entry while a halt-carry exit is pending
            st = self._stats(s)
            if st is None:
                continue
            avg_vol, atr, avg_fv = st
            b = bars[s]
            if avg_vol < p["min_avg_vol"] or atr <= 0 or avg_fv <= 0:
                continue
            rv = b.v / avg_fv
            if rv >= p["min_rv"]:
                cands.append((-rv, s, atr))
        cands.sort()
        equity = ctx.portfolio_value
        for _, s, atr in cands[:p["top_n"]]:
            b = bars[s]
            if b.c == b.o:
                continue                                         # doji: no trade, not replaced
            long_ = b.c > b.o
            trig = b.h if long_ else b.l
            dist = p["stop_atr"] * atr
            # spec 3 sizing erratum: floor(min(1% risk / (0.10 ATR), 0.8 * E / trigger))
            shares = int(min(p["risk"] * equity / dist, p["order_cap"] * equity / trig))
            if shares <= 0:
                continue
            ctx.stop(s, shares if long_ else -shares, trig, tag="orb entry")
            self.stop_px[s] = trig - dist if long_ else trig + dist

