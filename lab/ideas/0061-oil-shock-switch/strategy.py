"""
0061 - Oil-shock switch: hold SSO after oil fell (or was flat) over the past month, IEF after it rose.
Daily bars, weekly check, market-on-close orders, signal lagged one bar. Rules: see spec.md.
"""
import math


class Strategy:
    # spec 2: SPY is the calendar and benchmark (traded only in the fallback), USO is signal only
    symbols = ["SPY", "SSO", "IEF", "USO"]
    timeframe = "1Day"
    warmup_bars = 0
    params = dict(lookback=21, threshold=0.0, cash_fraction=0.998, fill="close")

    last_week = None  # ISO (year, week) of the previous complete bar

    def on_bar(self, ctx, t, bars):
        p = self.params

        # spec 3: act and change state only on complete bars
        if any(sym not in bars for sym in self.symbols):
            return

        # spec 3: signal bar = first complete bar of the test, or first one in a new ISO week
        week = tuple(t.isocalendar()[:2])
        signal_bar = week != self.last_week
        self.last_week = week
        if not signal_bar:
            return

        # spec 3: oil return ending the PREVIOUS bar; SPY if there is not enough history
        n = p["lookback"] + 2
        c = ctx.closes("USO", n)
        if len(c) == n:
            m = c[-2] / c[0] - 1
            wanted = "IEF" if m > p["threshold"] else "SSO"
        else:
            wanted = "SPY"

        # spec 3: no resizing while the wanted symbol is already held
        held = ctx.positions()
        if wanted in held:
            return

        # spec 3: sell everything held, then size the buy from cash after the sell
        for sym in held:
            ctx.close(sym, at=p["fill"], tag="switch exit")
        qty = math.floor(p["cash_fraction"] * ctx.cash / bars[wanted].c)
        if qty > 0:
            ctx.buy(wanted, qty, at=p["fill"], tag="switch buy")
