"""
0094 - Gold held only when GLD trends up (close > 100d mean) AND the dollar (UUP) trends down (close < 100d mean).
Daily, long-only GLD, one position, next-open fills. SPY = calendar/benchmark only. UUP = signal only.
"""


class Strategy:
    symbols = ["SPY", "GLD", "UUP"]
    timeframe = "1Day"
    warmup_bars = 105
    params = dict(window=100, band=0.01, size=0.95, fill="next_open")

    def on_bar(self, ctx, t, bars):
        p = self.params
        n = p["window"]

        # bug #37: skipping while GLD is held (or an order is pending) would freeze exits -> fail loud
        exposed = ctx.position("GLD") != 0 or bool(ctx.pending("GLD"))

        def skip():
            if exposed:
                raise RuntimeError(f"0094: GLD/UUP/SPY dates misaligned at {t}")

        # spec 3: processed bar only if SPY, GLD, UUP all have a bar today
        if not all(s in bars for s in self.symbols):
            return skip()
        # spec 3: last 105 bars must have identical dates across the three symbols
        hist = [ctx.history(s, n + 5) for s in self.symbols]
        if any(len(h) < n + 5 for h in hist):
            return skip()
        dates = [[b.t for b in h] for h in hist]
        if not (dates[0] == dates[1] == dates[2]):
            return skip()

        # spec 3: 100-bar means ending at t (bug #4: require full window)
        g = [b.c for b in hist[1]][-n:]
        u = [b.c for b in hist[2]][-n:]
        sg, su = sum(g) / n, sum(u) / n
        cg, cu = bars["GLD"].c, bars["UUP"].c

        held = ctx.position("GLD") != 0
        # bug #36: any pending order on GLD (buy or sell) blocks a new order
        if ctx.pending("GLD"):
            return

        if held:
            # spec 3: exit when GLD < 0.99*sG OR UUP > 1.01*sU
            if cg < (1 - p["band"]) * sg or cu > (1 + p["band"]) * su:
                ctx.close("GLD", at=p["fill"], tag="gold/dollar exit")
            return

        # spec 3: enter when GLD > sG AND UUP < sU
        if cg > sg and cu < su:
            # spec 3 sizing: floor(min(0.95*equity, 0.97*cash) / close)
            qty = int(min(p["size"] * ctx.portfolio_value, 0.97 * ctx.cash) // cg)
            if qty > 0:
                ctx.buy("GLD", qty, at=p["fill"], tag="gold/dollar entry")
