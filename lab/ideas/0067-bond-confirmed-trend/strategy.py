"""
0067 - Cross-asset momentum: hold a sector ETF only if its own past year and IEF's past year were both positive.
Monthly check, 14 equal sleeves, market-on-close orders, signal lagged one bar. Rules: spec.md.
"""
import math

SECTORS = ["XLK", "XLF", "XLE", "XLV", "XLI", "XLY", "XLP", "XLU", "XLB", "SMH", "XBI", "KRE", "XHB", "IYT"]


class Strategy:
    # spec 2: SPY is calendar/benchmark only (never traded), IEF is signal only
    symbols = ["SPY"] + SECTORS + ["IEF"]
    timeframe = "1Day"
    warmup_bars = 0
    params = dict(lookback=252, sleeves=14)

    def init(self, ctx):
        self.prev_month = None  # (year, month) of the previous complete bar

    def momentum(self, ctx, sym):
        # spec 3: 252-day return ending the previous bar; None if fewer than 254 closes
        n = self.params["lookback"] + 2
        c = ctx.closes(sym, n)
        if len(c) != n:
            return None
        return c[-2] / c[0] - 1

    def on_bar(self, ctx, t, bars):
        # spec 3: act only on complete bars, otherwise change no state
        if not all(s in bars for s in self.symbols):
            return

        # spec 3: signal bar = first complete bar, or month differs from the previous complete bar's month
        month = (t.year, t.month)
        signal = month != self.prev_month
        self.prev_month = month
        if not signal:
            return

        # spec 3: eligible if own R and IEF's R are both valid and > 0
        bond = self.momentum(ctx, "IEF")
        eligible = []
        for sym in SECTORS:
            r = self.momentum(ctx, sym)
            if r is not None and bond is not None and r > 0 and bond > 0:
                eligible.append(sym)

        # spec 3: exits first - sell all of every held sector that is not eligible
        for sym in ctx.positions():
            if sym not in eligible:
                ctx.close(sym, at="close", tag="not eligible")

        # spec 3: entries in list order; held sectors are not resized, unused sleeves stay in cash
        for sym in eligible:
            if ctx.position(sym):
                continue
            target = ctx.portfolio_value / self.params["sleeves"]
            qty = math.floor(min(target, 0.998 * ctx.cash) / bars[sym].c)
            if qty > 0:  # must check here: ctx.buy takes abs(qty)
                ctx.buy(sym, qty, at="close", tag="entry")
