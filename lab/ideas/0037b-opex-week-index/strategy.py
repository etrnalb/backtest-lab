"""
0037 - Option-expiration week long: buy index ETFs ahead of expiration week, sell at the third Friday's open.
Rules are in spec.md. All fills are at the next open.
"""
from datetime import date, timedelta


def third_friday(d):
    """Third Friday (calendar date, holidays not removed) of d's month."""
    first = date(d.year, d.month, 1)
    return date(d.year, d.month, 1 + (4 - first.weekday()) % 7 + 14)


class Strategy:
    symbols = ["SPY", "QQQ", "DIA", "IWM"]
    timeframe = "1Day"
    warmup_bars = 5
    params = dict()  # spec 4: no tunable parameters

    def init(self, ctx):
        self.f_entry = {}  # symbol -> F of the last buy order placed for it

    def on_bar(self, ctx, t, bars):
        if "SPY" not in bars:  # spec 3: no SPY bar, do nothing
            return
        d = t.date()
        f = third_friday(d)
        equity = ctx.portfolio_value  # spec 3: read once per bar

        for sym in self.symbols:
            if ctx.pending(sym):
                continue
            if ctx.position(sym):
                # spec 3 exit: d >= F_entry - 1 day
                if d >= self.f_entry[sym] - timedelta(days=1):
                    ctx.close(sym, tag="opex exit")
            # spec 3 entry: F-8 <= d <= F-7, one buy order per symbol per F
            elif (sym in bars and f - timedelta(days=8) <= d <= f - timedelta(days=7)
                  and self.f_entry.get(sym) != f):
                qty = int(0.94 * equity / 4 // bars[sym].c)  # spec 3 sizing
                if qty > 0:
                    ctx.buy(sym, qty, tag="opex entry")
                    self.f_entry[sym] = f
