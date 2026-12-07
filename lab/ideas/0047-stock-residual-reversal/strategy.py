"""
0047 - Residual short-term reversal on S&P 100 stocks (monthly). See spec.md.
SURVIVORSHIP BIAS: the stock list is today's S&P 100 (spec 1).
"""
from math import floor
from statistics import fmean, pstdev


def residual_score(stock_closes, market_closes, formation):
    """spec 3: OLS stock = a + b * SPY on daily returns; last `formation` residuals summed / residual sd."""
    y = [now / prev - 1 for prev, now in zip(stock_closes[:-1], stock_closes[1:])]
    x = [now / prev - 1 for prev, now in zip(market_closes[:-1], market_closes[1:])]
    mx, my = fmean(x), fmean(y)
    b = sum((xi - mx) * (yi - my) for xi, yi in zip(x, y)) / sum((xi - mx) ** 2 for xi in x)
    a = my - b * mx
    e = [yi - a - b * xi for xi, yi in zip(x, y)]
    sd = pstdev(e)
    return None if sd == 0 else sum(e[-formation:]) / sd


class Strategy:
    # spec 2: SPY first (market factor, never traded), then sp100.txt in file order with BK -> BNY
    symbols = """SPY
        AAPL ABBV ABT ACN ADBE AMAT AMD AMGN AMT AMZN AVGO AXP BA BAC BNY BKNG BLK BMY BRK.B C
        CAT CL CMCSA COF COP COST CRM CSCO CVS CVX DE DHR DIS DUK EMR FDX GD GE GEV GILD
        GM GOOG GOOGL GS HD HON IBM INTC INTU ISRG JNJ JPM KO LIN LLY LMT LOW LRCX MA MCD
        MDLZ MDT META MMM MO MRK MS MSFT MU NEE NFLX NKE NOW NVDA ORCL PEP PFE PG PLTR PM
        QCOM RTX SBUX SCHW SO SPG T TMO TMUS TSLA TXN UBER UNH UNP UPS USB V VZ WFC WMT
        XOM""".split()
    timeframe = "1Day"
    warmup_bars = 253
    params = dict(market="SPY", formation=21, window=252, holdings=10, min_eligible=50, invest=0.88)

    def __init__(self):
        self.started = False

    def on_bar(self, ctx, t, bars):
        p = self.params
        market = p["market"]
        if market not in bars:
            return

        # spec 3: signal on the first call with a SPY bar, then on the first SPY bar of each new month
        recent = ctx.history(market, 2)
        signal = not self.started or recent[-1].t.month != recent[-2].t.month
        self.started = True
        if not signal:
            return

        # spec 3: skip the month if any order is pending or a held stock has no bar
        held = ctx.positions()
        if ctx.pending() or any(sym not in bars for sym in held):
            return

        # spec 3: eligible = bar at t and the same last 253 bar dates as SPY
        n = p["window"] + 1
        spy = ctx.history(market, n)
        if len(spy) < n:
            return
        spy_dates = [bar.t.date() for bar in spy]
        spy_closes = [bar.c for bar in spy]
        scores = []
        for sym in self.symbols:
            if sym == market or sym not in bars:
                continue
            hist = ctx.history(sym, n)
            if [bar.t.date() for bar in hist] != spy_dates:
                continue
            score = residual_score([bar.c for bar in hist], spy_closes, p["formation"])
            if score is not None:
                scores.append((score, sym))
        if len(scores) < p["min_eligible"]:
            return

        # spec 3: lowest score first, ties alphabetical
        target = [sym for _, sym in sorted(scores)[:p["holdings"]]]

        # spec 3: sell held names that left the target (before buys); keep the others untouched
        pv = ctx.portfolio_value
        proceeds = ctx.cash
        for sym, qty in held.items():
            if sym not in target:
                proceeds += qty * bars[sym].c
                ctx.close(sym, tag="left target")

        # spec 3: cash-safe sizing with a 12% buffer, in rank order
        budget = p["invest"] * proceeds
        slot = p["invest"] * pv / p["holdings"]
        for sym in target:
            if sym in held:
                continue
            price = bars[sym].c
            qty = floor(max(0, min(slot, budget)) / price)
            budget -= qty * price
            if qty > 0:
                ctx.buy(sym, qty, tag="residual loser")
