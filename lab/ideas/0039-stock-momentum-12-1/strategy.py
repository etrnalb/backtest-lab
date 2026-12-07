"""
0039 - 12-1 month momentum on S&P 100 stocks: hold the 10 strongest, rebalanced monthly. See spec.md.
SURVIVORSHIP BIAS: the universe is today's S&P 100, so results are optimistic.
"""


class Strategy:
    # spec 2: SPY first (calendar/benchmark, never traded), then lab/universes/sp100.txt order, BK -> BNY
    symbols = ["SPY"] + """
        AAPL ABBV ABT ACN ADBE AMAT AMD AMGN AMT AMZN AVGO AXP BA BAC BNY BKNG BLK BMY BRK.B C
        CAT CL CMCSA COF COP COST CRM CSCO CVS CVX DE DHR DIS DUK EMR FDX GD GE GEV GILD
        GM GOOG GOOGL GS HD HON IBM INTC INTU ISRG JNJ JPM KO LIN LLY LMT LOW LRCX MA MCD
        MDLZ MDT META MMM MO MRK MS MSFT MU NEE NFLX NKE NOW NVDA ORCL PEP PFE PG PLTR PM
        QCOM RTX SBUX SCHW SO SPG T TMO TMUS TSLA TXN UBER UNH UNP UPS USB V VZ WFC WMT
        XOM
    """.split()
    timeframe = "1Day"
    warmup_bars = 253
    params = dict(lookback=252, skip=21, holdings=10, buffer=0.12, min_eligible=50)

    def init(self, ctx):
        self.started = False

    def on_bar(self, ctx, t, bars):
        p = self.params
        if "SPY" not in bars:  # spec 3: no SPY bar, do nothing
            return

        # spec 3: signal on the first SPY bar of the test and on each change of calendar month
        spy = ctx.history("SPY", 2)
        signal = not self.started or (spy[-1].t.year, spy[-1].t.month) != (spy[-2].t.year, spy[-2].t.month)
        self.started = True
        if not signal:
            return

        held = ctx.positions()
        if ctx.pending() or any(sym not in bars for sym in held):  # spec 3: skip this month
            return

        # spec 3: eligible = bar at t and 253 own bars; mom = close[t-21] / close[t-252] - 1
        need = p["lookback"] + 1
        mom = {}
        for sym in self.symbols[1:]:
            if sym not in bars:
                continue
            c = ctx.closes(sym, need)
            if len(c) == need:
                mom[sym] = c[-1 - p["skip"]] / c[0] - 1
        if len(mom) < p["min_eligible"]:
            return
        target = sorted(mom, key=lambda s: (-mom[s], s))[:p["holdings"]]

        # spec 3: sell holdings that left the target (all sells before any buy); keep the rest untouched
        pv = ctx.portfolio_value
        proceeds = ctx.cash
        for sym, qty in held.items():
            if sym not in target:
                proceeds += qty * bars[sym].c
                ctx.close(sym, tag="left top 10")

        # spec 3: buys in rank order, capped by 88% of cash plus sale proceeds
        keep = 1 - p["buffer"]
        budget = keep * proceeds
        for sym in target:
            if sym in held:
                continue
            price = bars[sym].c
            qty = int(max(0, min(keep * pv / p["holdings"], budget)) // price)
            if qty > 0:
                ctx.buy(sym, qty, tag="momentum buy")
                budget -= qty * price
