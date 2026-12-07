"""
0069 - Downside-beta premium: hold the 4 sector/industry ETFs with the highest relative downside beta
(beta_down - beta vs SPY over the last 252 daily returns). Monthly signal, market-on-close fills, annual reset.
"""


def ols_beta(r, s):
    """Slope of r on s with means taken over the given lists; None if s has no variance."""
    n = len(s)
    mr, ms = sum(r) / n, sum(s) / n
    var = sum((x - ms) ** 2 for x in s)
    if var == 0:
        return None
    return sum((a - mr) * (b - ms) for a, b in zip(r, s)) / var


class Strategy:
    symbols = ["SPY", "XLK", "XLF", "XLE", "XLV", "XLI", "XLY", "XLP", "XLU", "XLB", "SMH", "XBI", "KRE", "XHB", "IYT"]
    timeframe = "1Day"
    warmup_bars = 0
    params = dict(lookback=252, n_hold=4, buffer=0.998)

    def init(self, ctx):
        self.prev_month = None      # (year, month) of the previous complete bar
        self.last_reset_year = None

    def rdb(self, ctx, sym):
        """Relative downside beta of sym vs SPY, or None if invalid."""
        n = self.params["lookback"]
        h, m = ctx.history(sym, n + 2), ctx.history("SPY", n + 2)
        if len(h) != n + 2 or len(m) != n + 2:
            return None
        if any(a.t != b.t for a, b in zip(h, m)):         # spec 3: dates identical element by element
            return None
        hc, mc = [b.c for b in h[:-1]], [b.c for b in m[:-1]]    # drop the current bar
        r = [hc[i] / hc[i - 1] - 1 for i in range(1, len(hc))]
        s = [mc[i] / mc[i - 1] - 1 for i in range(1, len(mc))]
        ms = sum(s) / len(s)
        idx = [i for i, x in enumerate(s) if x < ms]       # down days: below the window mean
        if len(idx) < 2:
            return None
        beta = ols_beta(r, s)
        beta_down = ols_beta([r[i] for i in idx], [s[i] for i in idx])
        if beta is None or beta_down is None:
            return None
        return beta_down - beta

    def on_bar(self, ctx, t, bars):
        p = self.params
        if any(sym not in bars for sym in self.symbols):   # spec 3: only complete bars
            return
        month = (t.year, t.month)
        first = self.prev_month is None
        signal = first or month != self.prev_month
        self.prev_month = month
        if not signal:
            return

        # spec 3: relative downside beta ranking
        scores = []
        for i, sym in enumerate(self.symbols[1:]):
            v = self.rdb(ctx, sym)
            if v is None:
                scores = None
                break
            scores.append((-v, i, sym))
        if scores is None:
            wanted = ["SPY"]
        else:
            wanted = [sym for _, _, sym in sorted(scores)[:p["n_hold"]]]    # highest rdb, ties to earlier symbol

        reset = self.last_reset_year is None or t.year != self.last_reset_year
        if reset:
            self.last_reset_year = t.year
        held = ctx.positions()
        for sym in list(held):
            if reset or sym not in wanted:
                ctx.close(sym, at="close", tag="rebalance sell")
        held = ctx.positions()
        to_buy = [s for s in wanted if s not in held]
        if not to_buy:
            return
        budget = p["buffer"] * ctx.cash / len(to_buy)      # measured once, after all sells
        for sym in to_buy:
            qty = int(budget // bars[sym].c)
            if qty > 0:
                ctx.buy(sym, qty, at="close", tag="rank buy")
