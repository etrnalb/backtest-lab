"""
0028 - Utilities-signal beta rotation: hold the index group or the defensive group, switching weekly. See spec.md.
Run by tools/local_engine.py (market orders, next-open fills).
"""
import math

OFFENSIVE = ["SPY", "QQQ", "MDY"]
DEFENSIVE = ["XLU", "XLP", "XLV"]


class Strategy:
    symbols = ["SPY", "QQQ", "MDY", "XLU", "XLP", "XLV"]    # spec 2: order
    timeframe = "1Day"
    warmup_bars = 30
    params = dict(lookback=20, cash_use=0.99, fill="next_open")

    def __init__(self):
        self.first_call = True

    def is_signal_bar(self, ctx, t):
        # spec 3: first call of the test, or ISO (year, week) differs from the previous SPY bar's
        if self.first_call:
            self.first_call = False
            return True
        previous = [b for b in ctx.history("SPY", 2) if b.t < t]
        return bool(previous) and t.isocalendar()[:2] != previous[-1].t.isocalendar()[:2]

    def ret(self, ctx, sym):
        # spec 3: close_t / close_(t-20 bars) - 1, needs 21 closes
        n = self.params["lookback"] + 1
        closes = ctx.closes(sym, n)
        return closes[-1] / closes[0] - 1 if len(closes) == n else None

    def on_bar(self, ctx, t, bars):
        if not self.is_signal_bar(ctx, t):
            return
        # spec 3: a missing bar or any pending order means wait for the next signal bar
        if any(sym not in bars for sym in self.symbols) or ctx.pending():
            return
        xlu, spy = self.ret(ctx, "XLU"), self.ret(ctx, "SPY")
        if xlu is None or spy is None:
            return
        target = DEFENSIVE if xlu > spy else OFFENSIVE          # spec 3: a tie is OFFENSIVE

        held = ctx.positions()
        if held and all(sym in target for sym in held):         # spec 3: no trims or top-ups
            return

        p = self.params
        proceeds = 0.0
        for sym, qty in held.items():                           # spec 3: sell all held positions
            proceeds += qty * bars[sym].c
            ctx.close(sym, at=p["fill"], tag="rotate out")

        budget = p["cash_use"] * (ctx.cash + proceeds)          # spec 3 sizing: 1% cash buffer
        for sym in target:
            qty = math.floor(budget / len(target) / bars[sym].c)
            if qty > 0:
                ctx.buy(sym, qty, at=p["fill"], tag="rotate in")
