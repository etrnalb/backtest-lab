"""
0081 - Betting against beta: hold the 20 lowest-beta stocks of a 95-stock list, monthly, market-on-close fills.
Spec: lab/ideas/0081-low-beta-stocks/spec.md
"""

STOCKS = ("AAPL ABBV ABT ACN ADBE AMAT AMD AMGN AMT AMZN AVGO AXP BA BAC BKNG BLK BMY BRK.B C CAT CL CMCSA COF COP COST "
          "CRM CSCO CVS CVX DE DIS DUK EMR FDX GD GE GILD GM GOOGL GS HD HON IBM INTC INTU ISRG JNJ JPM KO LIN LLY LMT "
          "LOW LRCX MA MCD MDLZ MDT META MMM MO MRK MS MSFT MU NEE NFLX NKE NOW NVDA ORCL PEP PFE PG PM QCOM RTX SBUX "
          "SCHW SO SPG T TMO TMUS TSLA TXN UNH UNP UPS USB V VZ WFC WMT XOM").split()


class Strategy:
    symbols = ["SPY"] + STOCKS            # spec 2: SPY first, then the list alphabetical
    timeframe = "1Day"
    warmup_bars = 0
    params = dict(window=252, holdings=20, jump=0.25, buffer=0.998)

    def __init__(self):
        self.last_month = None
        self.last_reset_year = None

    def betas(self, ctx, bars):
        """spec 3: beta of each eligible stock vs SPY over 252 daily returns (current bar dropped)."""
        p = self.params
        n = p["window"] + 2                                   # 254 bars -> drop current -> 253 closes -> 252 returns
        spy_h = ctx.history("SPY", n)
        if len(spy_h) < n:
            return {}
        spy_dates = [b.t for b in spy_h[:-1]]
        spy_c = [b.c for b in spy_h[:-1]]
        spy_r = [b / a - 1 for a, b in zip(spy_c[:-1], spy_c[1:])]
        m = len(spy_r)
        mean_m = sum(spy_r) / m
        var_m = sum((x - mean_m) ** 2 for x in spy_r) / (m - 1)
        out = {}
        for sym in STOCKS:
            if sym not in bars:
                continue
            h = ctx.history(sym, n)
            if len(h) < n:
                continue
            h = h[:-1]
            if [b.t for b in h] != spy_dates:                 # same dates as SPY, none missing
                continue
            c = [b.c for b in h]
            r = [b / a - 1 for a, b in zip(c[:-1], c[1:])]
            if any(abs(x) > p["jump"] for x in r):            # spec 3 scan (known_bugs #24)
                continue
            mean_s = sum(r) / m
            cov = sum((x - mean_s) * (y - mean_m) for x, y in zip(r, spy_r)) / (m - 1)
            out[sym] = cov / var_m
        return out

    def on_bar(self, ctx, t, bars):
        p = self.params
        if "SPY" not in bars:                                 # spec 3: act only on bars where SPY has a bar
            return
        month = (t.year, t.month)
        if month == self.last_month:
            return
        self.last_month = month
        reset = self.last_reset_year != t.year                # first signal bar of test / of each calendar year
        if reset:
            self.last_reset_year = t.year

        # spec 3: wanted = 20 lowest-beta eligible stocks (ties -> earlier symbol), else SPY
        betas = self.betas(ctx, bars)
        if len(betas) < p["holdings"]:
            wanted = {"SPY"}
        else:
            order = {s: i for i, s in enumerate(STOCKS)}
            ranked = sorted(betas, key=lambda s: (betas[s], order[s]))
            wanted = set(ranked[:p["holdings"]])

        held = ctx.positions()
        # sells first (market-on-close fills immediately)
        for sym in held:
            if sym not in bars:                               # no bar today: cannot fill at close; retried next signal
                continue
            if reset or sym not in wanted:
                ctx.close(sym, at="close", tag="rebalance sell")
        held = ctx.positions()
        to_buy = sorted(s for s in wanted if s not in held and s in bars)
        if not to_buy:
            return
        # spec 3: B measured once before the first buy
        budget = p["buffer"] * ctx.cash / len(to_buy)
        for sym in to_buy:
            if len(ctx.positions()) >= p["holdings"] and sym != "SPY":   # max positions 20
                break
            qty = int(budget // bars[sym].c)
            if qty > 0:
                ctx.buy(sym, qty, at="close", tag="low beta buy")
