"""
0045 - Tax-loss rebound switch: SPY most of the year; the year's 20 worst S&P 100 stocks from mid-December
to late January. SURVIVORSHIP BIAS: the stock list is today's S&P 100.
"""
import math

CORE = "SPY"

# spec 2: lab/universes/sp100.txt in file order, BK replaced by BNY (101 tickers)
STOCKS = """
AAPL ABBV ABT ACN ADBE AMAT AMD AMGN AMT AMZN AVGO AXP BA BAC BNY BKNG BLK BMY BRK.B C
CAT CL CMCSA COF COP COST CRM CSCO CVS CVX DE DHR DIS DUK EMR FDX GD GE GEV GILD
GM GOOG GOOGL GS HD HON IBM INTC INTU ISRG JNJ JPM KO LIN LLY LMT LOW LRCX MA MCD
MDLZ MDT META MMM MO MRK MS MSFT MU NEE NFLX NKE NOW NVDA ORCL PEP PFE PG PLTR PM
QCOM RTX SBUX SCHW SO SPG T TMO TMUS TSLA TXN UBER UNH UNP UPS USB V VZ WFC WMT
XOM
""".split()


class Strategy:
    symbols = [CORE] + STOCKS
    timeframe = "1Day"
    warmup_bars = 5
    params = dict(entry_day=15, exit_day=24, n_losers=20,
                  min_eligible=50, stock_alloc=0.88, core_alloc=0.92)

    processed_december = None   # year of the last December handled by rule A

    def on_bar(self, ctx, t, bars):
        p = self.params
        # spec 3: no SPY bar, a pending order, or a held symbol without a bar -> do nothing today
        if CORE not in bars or ctx.pending():
            return
        held = ctx.positions()
        if any(sym not in bars for sym in held):
            return

        stocks_held = [sym for sym in self.symbols if sym != CORE and sym in held]
        # spec 3: loser window
        in_window = (t.month == 12 and t.day >= p["entry_day"]) or (t.month == 1 and t.day < p["exit_day"])

        # spec 3A: first bar on/after December 15, marked processed whether or not it succeeds
        if t.month == 12 and t.day >= p["entry_day"] and self.processed_december != t.year:
            self.processed_december = t.year
            self.switch_to_losers(ctx, t, bars)
        # spec 3B: switch back once outside the loser window
        elif stocks_held and not in_window:
            self.switch_back(ctx, bars, stocks_held)
        # spec 3C: nothing held -> buy the core
        elif not held:
            qty = math.floor(p["core_alloc"] * ctx.portfolio_value / bars[CORE].c)
            if qty > 0:
                ctx.buy(CORE, qty, tag="core buy")

    def switch_to_losers(self, ctx, t, bars):
        p = self.params
        ranked = []
        for sym in STOCKS:
            if sym not in bars:
                continue
            prior = [b for b in ctx.history(sym, 300) if b.t.year == t.year - 1]
            if prior:
                # spec 3A: ytd against the last close of the previous calendar year
                ranked.append((bars[sym].c / prior[-1].c - 1, sym))
        if len(ranked) < p["min_eligible"]:
            return

        # spec 3A: 20 lowest ytd, ties alphabetical
        losers = [sym for _, sym in sorted(ranked)[:p["n_losers"]]]
        cash = ctx.cash + ctx.position(CORE) * bars[CORE].c
        if ctx.position(CORE):
            ctx.close(CORE, tag="sell core")        # placed first
        for sym in losers:
            qty = math.floor(p["stock_alloc"] * cash / p["n_losers"] / bars[sym].c)
            if qty > 0:
                ctx.buy(sym, qty, tag="loser buy")

    def switch_back(self, ctx, bars, stocks_held):
        cash = ctx.cash + sum(ctx.position(sym) * bars[sym].c for sym in stocks_held)
        for sym in stocks_held:
            ctx.close(sym, tag="loser exit")        # placed first
        qty = math.floor(self.params["core_alloc"] * cash / bars[CORE].c)
        if qty > 0:
            ctx.buy(CORE, qty, tag="core buy")
