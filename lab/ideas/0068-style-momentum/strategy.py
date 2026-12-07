"""
0068 - Style momentum: hold the 2 best of 6 Russell style ETFs by the past 21 days' return.
Rules: spec.md. Daily bars, monthly signal, market-on-close orders with the signal lagged one bar.
"""
import math

STYLES = ["IWF", "IWD", "IWP", "IWS", "IWO", "IWN"]  # spec 2: "the style list", order breaks ties


class Strategy:
    symbols = ["SPY"] + STYLES
    timeframe = "1Day"
    warmup_bars = 0
    params = dict(lookback=21, holdings=2)

    def __init__(self):
        self.prev_month = None   # (year, month) of the previous complete bar
        self.reset_year = None   # year of the last full reset

    def on_bar(self, ctx, t, bars):
        # spec 3: act only on complete bars; otherwise change no state
        if any(sym not in bars for sym in self.symbols):
            return

        # spec 3: signal on the first complete bar of the test and on each calendar month change
        month = (t.year, t.month)
        if month == self.prev_month:
            return
        self.prev_month = month

        wanted = self.wanted_symbols(ctx)

        # spec 3: full reset on the first signal bar of the test and of each calendar year
        full_reset = t.year != self.reset_year
        self.reset_year = t.year

        held = ctx.positions()
        for sym in self.symbols:
            if sym in held and (full_reset or sym not in wanted):
                ctx.close(sym, at="close", tag="reset" if full_reset else "rotate out")

        # spec 3: after all sells, split cash once across the symbols to buy, in rank order
        to_buy = [sym for sym in wanted if not ctx.position(sym)]
        if not to_buy:
            return
        budget = 0.998 * ctx.cash / len(to_buy)
        for sym in to_buy:
            qty = math.floor(budget / bars[sym].c)
            if qty > 0:
                ctx.buy(sym, qty, at="close", tag="style buy")

    def wanted_symbols(self, ctx):
        """The best styles in rank order, or SPY if any style lacks history."""
        n = self.params["lookback"] + 2
        scores = {}
        for sym in STYLES:
            c = ctx.closes(sym, n)
            if len(c) != n:
                return ["SPY"]
            scores[sym] = c[-2] / c[0] - 1  # spec 3: 21-day return ending at the previous bar
        # spec 3: highest scores, sign ignored; the stable sort gives ties to the earlier symbol
        ranked = sorted(STYLES, key=lambda s: -scores[s])
        return ranked[:self.params["holdings"]]
