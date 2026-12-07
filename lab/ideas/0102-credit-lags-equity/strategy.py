"""
0102 - Credit lags equity: buy HYG for 5 bars after a strong SPY week that HYG failed to follow.
SPY is signal/calendar only (never traded). Fills: next open, both ways.
"""
import math


class Strategy:
    symbols = ["SPY", "HYG"]
    timeframe = "1Day"
    warmup_bars = 10
    params = dict(window=5, spy_min=0.02, lag_ratio=0.25, hold_bars=5, fill="next_open")

    def __init__(self):
        self.age = None  # None = flat; 0 on the fill bar; +1 each later processed bar

    def on_bar(self, ctx, t, bars):
        p = self.params
        if "HYG" not in bars:
            return

        # spec 3.3: age bookkeeping. age = 0 on the fill bar, +1 each later bar
        pos = ctx.position("HYG")
        if pos > 0:
            self.age = 0 if self.age is None else self.age + 1
            # spec 3.3: at age = 4 send a market sell filling at the next open; no second exit while one is pending
            if self.age >= p["hold_bars"] - 1 and not ctx.pending("HYG"):
                ctx.close("HYG", at=p["fill"], tag="5-bar exit")
            return
        self.age = None

        # spec 3.1: processed bar needs SPY and HYG, last 6 bars sharing dates
        if "SPY" not in bars or ctx.pending("HYG"):
            return
        n = p["window"] + 1
        hs, hh = ctx.history("SPY", n), ctx.history("HYG", n)
        if len(hs) < n or len(hh) < n:
            return
        if [b.t for b in hs] != [b.t for b in hh]:
            return

        # spec 3.2: rs >= 2% and rh <= 0.25 * rs (rh may be negative)
        rs = hs[-1].c / hs[0].c - 1
        rh = hh[-1].c / hh[0].c - 1
        if rs >= p["spy_min"] and rh <= p["lag_ratio"] * rs:
            # spec 3.2: qty = floor(min(0.95*PV, 0.97*cash) / close_t(HYG)); flat and nothing pending, so no pending-buy deduction
            px = bars["HYG"].c
            qty = math.floor(min(0.95 * ctx.portfolio_value, 0.97 * ctx.cash) / px)
            if qty > 0:
                ctx.buy("HYG", qty, at=p["fill"], tag="credit lag buy")
