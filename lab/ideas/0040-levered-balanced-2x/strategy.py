"""0040 - Levered balanced portfolio: SSO 60% / UBT 40%, full monthly refresh. Rules: spec.md."""
import math


class Strategy:
    symbols = ["SPY", "SSO", "UBT"]          # spec 2: SPY = calendar/benchmark only
    timeframe = "1Day"
    warmup_bars = 5
    params = dict(invest=0.82, weights={"SSO": 0.60, "UBT": 0.40})   # spec 3/4: 18% buffer, 60/40

    def on_bar(self, ctx, t, bars):
        # spec 3: no SPY bar, do nothing
        if "SPY" not in bars:
            return

        # spec 3: signal = first SPY bar of the test, or calendar month differs from the previous SPY bar's
        first = not getattr(self, "started", False)
        self.started = True
        spy = ctx.history("SPY", 2)
        new_month = len(spy) == 2 and (spy[0].t.year, spy[0].t.month) != (spy[1].t.year, spy[1].t.month)
        if not (first or new_month):
            return

        # spec 3: missing bar or any pending order, skip this month
        weights = self.params["weights"]
        if any(sym not in bars for sym in weights) or ctx.pending():
            return

        # spec 3: size from today's equity and closes, before placing orders
        pv = ctx.portfolio_value
        qty = {sym: math.floor(self.params["invest"] * pv * w / bars[sym].c) for sym, w in weights.items()}

        # spec 3: sell all held at next open, then buy both at next open
        for sym in ctx.positions():
            ctx.close(sym, tag="monthly sell")
        for sym, q in qty.items():
            if q > 0:
                ctx.buy(sym, q, tag="monthly buy")
