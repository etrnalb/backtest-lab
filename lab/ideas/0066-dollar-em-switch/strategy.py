"""
0066 - Dollar cycle: hold EEM while the dollar (UUP) is falling, SPY while it is rising. See spec.md.
Weekly signal, market-on-close fills, at most one position. UUP is a signal only and is never traded.
"""


class Strategy:
    symbols = ["SPY", "EEM", "UUP"]  # spec 2: this order; UUP is signal only
    timeframe = "1Day"
    warmup_bars = 0
    params = dict(lookback=21)

    def init(self, ctx):
        self.prev_week = None  # ISO (year, week) of the previous complete bar

    def on_bar(self, ctx, t, bars):
        # spec 3: act only on complete bars, otherwise change no state
        if any(sym not in bars for sym in self.symbols):
            return

        # spec 3: signal bar = first complete bar of the test, or ISO week changed since the previous complete bar
        week = tuple(t.date().isocalendar()[:2])
        signal = week != self.prev_week
        self.prev_week = week
        if not signal:
            return

        # spec 3: 21-day UUP return ending the previous bar; SPY if m >= 0 or history is short
        n = self.params["lookback"] + 2
        c = ctx.closes("UUP", n)
        wanted = "SPY"
        if len(c) == n and c[-2] / c[0] - 1 < 0:
            wanted = "EEM"

        # spec 3: already holding the wanted symbol means no resizing
        held = ctx.positions()
        if wanted in held:
            return

        # spec 3/5: sell all of the held symbol, then buy, both market-on-close
        for sym in held:
            ctx.close(sym, at="close", tag="switch exit")
        qty = int(0.998 * ctx.cash // bars[wanted].c)  # cash measured after the sell
        if qty > 0:
            ctx.buy(wanted, qty, at="close", tag="switch buy")
