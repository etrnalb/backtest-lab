"""
0042: seasonal sector rotation (cyclicals November-April, defensives May-October). See spec.md.
"""

WINTER = ["XLI", "XLB", "XLY", "XLK"]   # spec 3: months 11, 12, 1-4
SUMMER = ["XLP", "XLU", "XLV"]          # spec 3: months 5-10


class Strategy:
    symbols = ["SPY"] + WINTER + SUMMER   # spec 2: SPY is calendar/benchmark only
    timeframe = "1Day"
    warmup_bars = 5
    params = dict()                       # spec 4: no tunable numbers
    started = False                       # becomes True after the first call with a SPY bar

    def on_bar(self, ctx, t, bars):
        # spec 3: no SPY bar, do nothing
        if "SPY" not in bars:
            return

        # spec 3: signal bar = first call of the test, or SPY's month changed since its previous bar
        spy = ctx.history("SPY", 2)
        first_call = not self.started
        self.started = True
        if not first_call and not (len(spy) == 2 and spy[0].t.month != spy[1].t.month):
            return

        targets = WINTER if t.month in (11, 12, 1, 2, 3, 4) else SUMMER
        held = ctx.positions()

        # spec 3: skip this month if a target or held symbol has no bar, or any order is pending
        if any(sym not in bars for sym in list(targets) + list(held)) or ctx.pending():
            return

        # spec 3: 8% cash buffer, portfolio value read once
        size = 0.92 * ctx.portfolio_value / len(targets)

        # spec 3: full refresh, all sells placed before any buy, everything at next open
        for sym in held:
            ctx.close(sym, tag="monthly sell")
        for sym in targets:
            qty = int(size // bars[sym].c)
            if qty > 0:
                ctx.buy(sym, qty, tag="monthly buy")
