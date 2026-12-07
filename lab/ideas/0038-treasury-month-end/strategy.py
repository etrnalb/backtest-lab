"""
0038 - Treasury month-end: long TLT and IEF for the last four weekdays of each month (see spec.md).
Fills are market-on-close: the signal is the calendar only, known in advance (spec 5).
"""
from calendar import monthrange
from datetime import date


def weekdays_left(d):
    """spec 3: R(t) = Monday-to-Friday dates strictly after d in d's month (holidays not removed)."""
    last_day = monthrange(d.year, d.month)[1]
    return sum(date(d.year, d.month, day).weekday() < 5 for day in range(d.day + 1, last_day + 1))


def month_of(d):
    return d.year, d.month


class Strategy:
    symbols = ["SPY", "TLT", "IEF"]          # spec 2: SPY = calendar/benchmark only
    timeframe = "1Day"
    warmup_bars = 5
    params = dict(entry_weekdays=4, weight=0.49)
    traded = ("TLT", "IEF")
    entry_month = None                       # (year, month) of the open position's entry

    def on_bar(self, ctx, t, bars):
        p = self.params
        # spec 3: if SPY, TLT or IEF has no bar at t, do nothing
        if any(sym not in bars for sym in self.symbols):
            return
        today = t.date()
        left = weekdays_left(today)
        held = ctx.positions()

        # spec 3 exit first: R(t) == 0, or t's month differs from the entry month
        sold = False
        if held and (left == 0 or month_of(today) != self.entry_month):
            for sym in held:
                ctx.close(sym, at="close", tag="month-end exit")
            sold = True

        # spec 3 entry: nothing held and nothing sold on this bar
        if held or sold:
            return
        history = ctx.history("SPY", 2)
        if len(history) < 2:
            return
        prev = history[0].t.date()
        # spec 3 entry bar: R(t) <= 4 and (prev is in another month or R(prev) > 4)
        n = p["entry_weekdays"]
        if left <= n and (month_of(prev) != month_of(today) or weekdays_left(prev) > n):
            value = ctx.portfolio_value      # spec 3: read once
            for sym in self.traded:
                qty = int(p["weight"] * value // bars[sym].c)
                if qty > 0:
                    ctx.buy(sym, qty, at="close", tag="month-end buy")
                    self.entry_month = month_of(today)
