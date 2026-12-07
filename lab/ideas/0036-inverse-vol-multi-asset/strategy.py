"""
0036: inverse-volatility multi-asset basket (SPY, TLT, GLD, DBC), fully refreshed monthly. Rules: spec.md.
"""
from statistics import pstdev


class Strategy:
    symbols = ["SPY", "TLT", "GLD", "DBC"]
    timeframe = "1Day"
    warmup_bars = 65
    params = dict(window=60, buffer=0.98)
    started = False

    def on_bar(self, ctx, t, bars):
        # spec 3: signal bar = first call of the test, or a SPY bar in a new calendar month
        first_call = not self.started
        self.started = True
        if not first_call:
            if "SPY" not in bars:
                return
            prev, cur = ctx.history("SPY", 2)
            if (prev.t.year, prev.t.month) == (cur.t.year, cur.t.month):
                return

        # spec 3: skip until the next signal bar if data is missing or any order is pending
        n = self.params["window"] + 1
        if ctx.pending():
            return
        closes = {}
        for sym in self.symbols:
            if sym not in bars:
                return
            closes[sym] = ctx.closes(sym, n)
            if len(closes[sym]) < n:
                return

        # spec 3: weights from inverse population sd of the last 60 daily returns ending at t
        inv_vol = {s: 1 / pstdev([b / a - 1 for a, b in zip(c[:-1], c[1:])]) for s, c in closes.items()}
        total = sum(inv_vol.values())
        budget = self.params["buffer"] * ctx.portfolio_value
        qty = {s: int(inv_vol[s] / total * budget // bars[s].c) for s in self.symbols}

        # spec 3: sell everything first, then buy all four, all at the next open
        for sym in ctx.positions():
            ctx.close(sym, tag="refresh sell")
        for sym in self.symbols:
            if qty[sym] > 0:
                ctx.buy(sym, qty[sym], tag="refresh buy")
