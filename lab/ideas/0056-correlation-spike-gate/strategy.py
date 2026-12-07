"""
0056 - Correlation-spike gate: hold SPY, move to IEF when sector correlations jump (see spec.md).

D = (mean pairwise correlation of nine sector ETFs, last 20 returns) - (same, last 200 returns), data through t-1.
Checked on the first bar of each week; all orders are market-on-close.
"""
from itertools import combinations
from statistics import correlation, fmean

SECTORS = ["XLK", "XLF", "XLE", "XLV", "XLI", "XLY", "XLP", "XLU", "XLB"]


def mean_pairwise_corr(returns, n):
    """Mean of the 36 pairwise Pearson correlations over the last n returns of each sector."""
    return fmean(correlation(a[-n:], b[-n:]) for a, b in combinations(returns, 2))


class Strategy:
    symbols = ["SPY", "IEF"] + SECTORS          # spec 2: sectors are signals only
    timeframe = "1Day"
    warmup_bars = 202
    params = dict(short=20, long=200, exit_above=0.10, reenter_below=0.0)

    started = False                             # becomes True on the first call that can act

    def on_bar(self, ctx, t, bars):
        p = self.params
        # spec 3: act only on bars where all 11 symbols have a bar
        if any(sym not in bars for sym in self.symbols):
            return

        # spec 3: signal bar = first call of the test, or a new ISO (year, week) versus the previous SPY bar
        first = not self.started
        prev_spy, this_spy = ctx.history("SPY", 2)
        if not first and this_spy.t.isocalendar()[:2] == prev_spy.t.isocalendar()[:2]:
            return

        # spec 3: daily close-to-close returns, data through s = t-1 (today's close is dropped)
        need = p["long"] + 1                    # closes needed for `long` returns
        returns = []
        for sym in SECTORS:
            closes = ctx.closes(sym, need + 1)[:-1]
            if len(closes) < need:
                return
            returns.append([b / a - 1 for a, b in zip(closes[:-1], closes[1:])])
        d = mean_pairwise_corr(returns, p["short"]) - mean_pairwise_corr(returns, p["long"])
        self.started = True

        if first:                               # spec 3: initial holding
            self.buy_all(ctx, bars, "IEF" if d > p["exit_above"] else "SPY", "initial")
        elif ctx.position("SPY") and d > p["exit_above"]:
            ctx.close("SPY", at="close", tag="corr spike exit")
            self.buy_all(ctx, bars, "IEF", "to IEF")
        elif ctx.position("IEF") and d < p["reenter_below"]:
            ctx.close("IEF", at="close", tag="corr normal exit")
            self.buy_all(ctx, bars, "SPY", "to SPY")

    def buy_all(self, ctx, bars, sym, tag):
        # spec 3 sizing: the sell has already filled at this close, so ctx.cash includes its proceeds
        qty = int(0.998 * ctx.cash // bars[sym].c)
        if qty > 0:
            ctx.buy(sym, qty, at="close", tag=tag)
