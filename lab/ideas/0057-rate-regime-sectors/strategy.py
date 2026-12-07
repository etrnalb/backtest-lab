"""
0057: rate-regime sector rotation (see spec.md).

IEF's 63-day return, lagged one bar, picks one of two baskets of four sector ETFs.
Checked on the first test call and on each new month; all orders are market-on-close (spec 5).
"""
import math

RISING_RATES = ["XLF", "XLE", "XLI", "XLB"]     # IEF fell (m < 0)
FALLING_RATES = ["XLK", "XLV", "XLP", "XLU"]    # IEF flat or rose (m >= 0)


class Strategy:
    symbols = ["SPY", "IEF"] + RISING_RATES + FALLING_RATES     # spec 2: IEF is signal only
    timeframe = "1Day"
    warmup_bars = 65
    params = dict(lookback=63, threshold=0.0, weight=0.25, cash_buffer=0.998, fill="close")

    def init(self, ctx):
        self.held_basket = None     # basket bought at the last trade
        self.signal_year = None     # year of the last signal bar; None until the first call

    def on_bar(self, ctx, t, bars):
        p = self.params

        # spec 3: act only on bars where all 10 symbols have a bar
        if any(sym not in bars for sym in self.symbols):
            return

        # spec 3: signal bar = first call, or SPY's calendar month changed
        first_call = self.signal_year is None
        spy = ctx.history("SPY", 2)
        if not first_call and (len(spy) < 2 or spy[0].t.month == spy[1].t.month):
            return

        # spec 3: s = t-1, m = IEF close_s / IEF close_(s-63) - 1
        n = p["lookback"] + 2                       # s-63 .. s, plus t
        ief = ctx.closes("IEF", n)
        if len(ief) < n:
            return
        m = ief[-2] / ief[0] - 1
        wanted = RISING_RATES if m < p["threshold"] else FALLING_RATES

        # spec 3: trade only on (a) first call, (b) basket change, (c) first signal bar of a new year
        new_year = not first_call and t.year != self.signal_year
        self.signal_year = t.year
        if not (first_call or wanted != self.held_basket or new_year):
            return

        # spec 3: sell every holding, then buy the basket in the listed order
        for sym in list(ctx.positions()):
            ctx.close(sym, at=p["fill"], tag="rotation exit")

        target = p["weight"] * ctx.portfolio_value      # measured after the sells
        for sym in wanted:
            price = bars[sym].c
            qty = math.floor(max(0.0, min(target, p["cash_buffer"] * ctx.cash)) / price)
            if qty > 0:
                ctx.buy(sym, qty, at=p["fill"], tag="rotation buy")
        self.held_basket = wanted
