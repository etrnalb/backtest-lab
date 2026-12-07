"""
0060 - Linked-industry lead-lag: each month hold the 3 follower ETFs whose linked leader ETF had the highest
21-day return ending the previous bar. All orders market-on-close. Rules: spec.md in this folder.
"""

# spec 2: fixed (follower, leader) pairs, in this order
PAIRS = [("XLB", "XHB"), ("IYT", "XLY"), ("XLI", "XLE"), ("SMH", "XLK"), ("XLE", "IYT"), ("XLK", "XLF"),
         ("XBI", "XLV")]


class Strategy:
    symbols = ["SPY", "XLB", "IYT", "XLI", "SMH", "XLE", "XLK", "XBI", "XHB", "XLY", "XLF", "XLV"]
    timeframe = "1Day"
    warmup_bars = 0
    params = dict(lookback=21, holdings=3, cash_fraction=0.998, fill="close")

    last_month = None  # (year, month) of the previous complete bar; None until the first one

    def on_bar(self, ctx, t, bars):
        # spec 3: act only when all 12 symbols have a bar, otherwise change no state
        if any(s not in bars for s in self.symbols):
            return
        prev, self.last_month = self.last_month, (t.year, t.month)
        # spec 3: signal bar = first complete bar of the test, or first complete bar of a new month
        if prev == self.last_month:
            return

        wanted = self.wanted(ctx)
        # spec 3: full reset on the first signal bar of the test and of each calendar year
        full_reset = prev is None or prev[0] != t.year

        held = ctx.positions()
        for sym in held:
            if full_reset or sym not in wanted:
                ctx.close(sym, at=self.params["fill"], tag="reset" if full_reset else "rotate out")

        to_buy = [s for s in wanted if full_reset or s not in held]  # kept holdings are not resized
        if not to_buy:
            return
        # spec 3: budget measured once, after all sells on this bar
        budget = self.params["cash_fraction"] * ctx.cash / len(to_buy)
        for sym in to_buy:
            qty = int(budget // bars[sym].c)
            if qty > 0:
                ctx.buy(sym, qty, at=self.params["fill"], tag="entry")

    def wanted(self, ctx):
        """Symbols to hold, in pair order; ["SPY"] if any leader score is invalid."""
        n = self.params["lookback"] + 2
        scores = []
        for follower, leader in PAIRS:
            c = ctx.closes(leader, n)
            if len(c) != n:
                return ["SPY"]  # spec 3: fallback
            scores.append((c[-2] / c[0] - 1, follower))  # spec 3: 21-day return ending the previous bar
        # spec 3: highest signed scores, no sign filter; stable sort so ties go to the earlier pair
        ranked = sorted(scores, key=lambda x: -x[0])
        top = {follower for _, follower in ranked[:self.params["holdings"]]}
        return [follower for follower, _ in PAIRS if follower in top]  # spec 3: buy in pair order
