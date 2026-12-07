"""
0063 - Anti-lottery sectors: hold the 4 sector/industry ETFs with the most negative return skew.
Rules are in spec.md. Daily bars, run by tools/local_engine.py. All orders are market-on-close.
"""
import math


def return_skew(closes):
    # spec 3: r_i = x[i] / x[i-1] - 1; skew = m3 / m2^1.5 (central moments, divided by the count)
    r = [b / a - 1 for a, b in zip(closes[:-1], closes[1:])]
    m = sum(r) / len(r)
    m2 = sum((v - m) ** 2 for v in r) / len(r)
    m3 = sum((v - m) ** 3 for v in r) / len(r)
    return m3 / m2 ** 1.5


class Strategy:
    # spec 2: order matters (ties go to the earlier symbol); SPY is the fallback and benchmark
    symbols = ["SPY", "XLK", "XLF", "XLE", "XLV", "XLI", "XLY", "XLP", "XLU", "XLB", "SMH", "XBI", "KRE", "XHB", "IYT"]
    timeframe = "1Day"
    warmup_bars = 0
    params = dict(lookback=252, holdings=4)

    prev_month = None  # (year, month) of the previous complete bar

    def wanted_symbols(self, ctx):
        """Symbols to hold, in rank order (lowest skew first)."""
        n = self.params["lookback"] + 2  # 254 closes
        sectors = self.symbols[1:]
        ranked = []
        for i, sym in enumerate(sectors):
            c = ctx.closes(sym, n)
            if len(c) != n:
                return ["SPY"]  # spec 3: unless all 14 are valid, hold SPY
            # spec 3: signal lagged one bar, the window ends at the previous close
            ranked.append((return_skew(c[:-1]), i, sym))
        return [sym for _, _, sym in sorted(ranked)[:self.params["holdings"]]]

    def on_bar(self, ctx, t, bars):
        # spec 3: act only on complete bars; otherwise change no state
        if any(sym not in bars for sym in self.symbols):
            return

        month = (t.year, t.month)
        prev, self.prev_month = self.prev_month, month
        # spec 3: signal on the first complete bar and on each month change
        if month == prev:
            return
        # spec 3: full reset on the first signal bar of the test and of each calendar year
        full_reset = prev is None or t.year != prev[0]
        wanted = self.wanted_symbols(ctx)

        # sells first, so their proceeds are in ctx.cash
        for sym in list(ctx.positions()):
            if full_reset or sym not in wanted:
                ctx.close(sym, at="close", tag="reset" if full_reset else "rotate out")

        held = ctx.positions()
        to_buy = [sym for sym in wanted if sym not in held]  # kept holdings are not resized
        if not to_buy:
            return
        budget = 0.998 * ctx.cash / len(to_buy)  # spec 3: B measured once, after all sells
        for sym in to_buy:
            qty = math.floor(budget / bars[sym].c)
            if qty > 0:
                ctx.buy(sym, qty, at="close", tag="low skew buy")
