"""
0030 - Volatility risk premium: hold SVXY only while VIXY is below its 10-day average.
SPY = calendar and benchmark only, VIXY = signal only, SVXY = the only traded symbol. See spec.md.
"""


class Strategy:
    symbols = ["SPY", "SVXY", "VIXY"]   # spec 2: order matters, the engine counts warm-up on the first (SPY)
    timeframe = "1Day"
    warmup_bars = 30
    params = dict(avg_len=10, alloc=0.50, cash_use=0.98)

    def on_bar(self, ctx, t, bars):
        p = self.params
        # spec 3: do nothing if any symbol has no bar at t, or an SVXY order is pending
        if any(s not in bars for s in self.symbols) or ctx.pending("SVXY"):
            return

        # spec 3: 10 VIXY closes up to and including t, arithmetic mean
        vixy = ctx.closes("VIXY", p["avg_len"])
        if len(vixy) < p["avg_len"]:
            return
        v, m = vixy[-1], sum(vixy) / len(vixy)

        # spec 3: level-based exit and entry; v == m keeps the current state; no top-ups or trims
        if ctx.position("SVXY"):
            if v > m:
                ctx.close("SVXY", at="next_open", tag="vixy above average")
        elif v < m:
            price = bars["SVXY"].c
            qty = int(min(p["alloc"] * ctx.portfolio_value // price,
                          p["cash_use"] * ctx.cash // price))   # spec 3: 50% of equity, 2% cash buffer
            if qty > 0:   # ctx.buy takes abs(qty), so a negative size must never reach it
                ctx.buy("SVXY", qty, at="next_open", tag="vixy below average")
