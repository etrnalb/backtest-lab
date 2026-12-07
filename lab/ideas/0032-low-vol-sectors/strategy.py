"""
0032 - Low-volatility sector selection: hold the 4 calmest sector/industry ETFs, refreshed monthly.
See spec.md. Daily bars, all orders fill at the next open.
"""
from statistics import pstdev


class Strategy:
    # spec 2: SPY is calendar/benchmark only, not a candidate
    symbols = ["SPY", "XLK", "XLF", "XLE", "XLV", "XLI", "XLY", "XLP", "XLU", "XLB", "SMH", "XBI", "KRE", "XHB",
               "IYT"]
    timeframe = "1Day"
    warmup_bars = 65
    params = dict(vol_window=60, hold=4)
    started = False  # becomes True after the first call of the test

    def on_bar(self, ctx, t, bars):
        p = self.params

        # spec 3: signal bar = first call of the test, or a SPY bar in a new calendar month
        first_call = not self.started
        self.started = True
        spy = ctx.history("SPY", 2)
        new_month = ("SPY" in bars and len(spy) == 2
                     and (spy[1].t.year, spy[1].t.month) != (spy[0].t.year, spy[0].t.month))
        if not (first_call or new_month):
            return

        # spec 3: missing bar or pending order -> do nothing until the next signal bar
        if any(sym not in bars for sym in self.symbols) or ctx.pending():
            return

        # spec 3: population stdev of the last 60 daily returns; 4 lowest, ties alphabetical
        n = p["vol_window"] + 1
        vols = []
        for sym in self.symbols:
            if sym == "SPY":
                continue
            c = ctx.closes(sym, n)
            if len(c) == n:
                vols.append((pstdev([b / a - 1 for a, b in zip(c[:-1], c[1:])]), sym))
        selected = [sym for _, sym in sorted(vols)[:p["hold"]]]

        # spec 3: full refresh - all sells are placed before any buy (the engine fills a symbol's orders in the
        # order placed, and ctx.close cancels that symbol's pending orders, so this order is required)
        for sym in ctx.positions():
            ctx.close(sym, tag="monthly sell")

        # spec 3: sizing with 2% buffer; qty 0 = no order
        budget = 0.98 * ctx.portfolio_value
        for sym in selected:
            qty = int((budget / p["hold"]) // bars[sym].c)
            if qty > 0:
                ctx.buy(sym, qty, tag="monthly buy")
