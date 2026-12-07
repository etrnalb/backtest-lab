"""
0044 - Pre-holiday drift: own four index ETFs only for the session before a market holiday.
Buy at the close of B (two sessions before the holiday), sell at the close of E (the session before it).
Dates come from calendar rules only (spec 3), never from the price data.
"""
import math
from datetime import date, timedelta

# spec 3: Good Friday dates
GOOD_FRIDAYS = """
2009-04-10 2010-04-02 2011-04-22 2012-04-06 2013-03-29 2014-04-18 2015-04-03 2016-03-25 2017-04-14 2018-03-30
2019-04-19 2020-04-10 2021-04-02 2022-04-15 2023-04-07 2024-03-29 2025-04-18 2026-04-03 2027-03-26
""".split()


def nth_weekday(year, month, weekday, n):
    first = date(year, month, 1)
    return first + timedelta(days=(weekday - first.weekday()) % 7 + 7 * (n - 1))


def last_monday_of_may(year):
    last = date(year, 5, 31)
    return last - timedelta(days=last.weekday())


def nearest_weekday(day):
    # spec 3: Saturday -> the Friday before; Sunday -> the Monday after
    shift = {5: -1, 6: 1}.get(day.weekday(), 0)
    return day + timedelta(days=shift)


def build_holidays():
    holidays = {date.fromisoformat(d) for d in GOOD_FRIDAYS}
    for year in range(2009, 2028):
        new_year = date(year, 1, 1)
        if new_year.weekday() == 6:                      # spec 3: Sunday -> January 2
            holidays.add(date(year, 1, 2))
        elif new_year.weekday() != 5:                    # spec 3: Saturday -> no holiday
            holidays.add(new_year)
        holidays.add(nth_weekday(year, 1, 0, 3))         # third Monday of January
        holidays.add(nth_weekday(year, 2, 0, 3))         # third Monday of February
        holidays.add(last_monday_of_may(year))
        holidays.add(nth_weekday(year, 9, 0, 1))         # first Monday of September
        holidays.add(nth_weekday(year, 11, 3, 4))        # fourth Thursday of November
        if year >= 2022:                                 # Juneteenth
            holidays.add(nearest_weekday(date(year, 6, 19)))
        holidays.add(nearest_weekday(date(year, 7, 4)))
        holidays.add(nearest_weekday(date(year, 12, 25)))
    return holidays


def previous_session(day, holidays):
    """Latest weekday before `day` that is not a holiday."""
    day -= timedelta(days=1)
    while day.weekday() >= 5 or day in holidays:
        day -= timedelta(days=1)
    return day


def build_schedule():
    """{B: E} for every holiday h (spec 3)."""
    holidays = build_holidays()
    schedule = {}
    for h in sorted(holidays):
        e = previous_session(h, holidays)
        schedule[previous_session(e, holidays)] = e
    return schedule


class Strategy:
    symbols = ["SPY", "QQQ", "IWM", "MDY"]
    timeframe = "1Day"
    warmup_bars = 5
    params = dict(weight=0.23)                           # spec 3: 23% per ETF (8% cash buffer)
    schedule = build_schedule()
    exit_date = None                                     # E of the current trade

    def on_bar(self, ctx, t, bars):
        today = t.date()
        held = ctx.positions()

        # spec 3: exit first, at this close, once date >= E; a symbol with no bar is sold at its next bar's close
        sold = False
        if held and today >= self.exit_date:
            for sym in held:
                if sym in bars:
                    ctx.close(sym, at="close", tag="holiday exit")
                    sold = True

        # spec 3: enter only on an exact B, with a SPY bar, nothing held and nothing sold on this bar
        if sold or ctx.positions() or today not in self.schedule or "SPY" not in bars:
            return
        self.exit_date = self.schedule[today]
        value = ctx.portfolio_value                      # spec 3: value read once
        for sym in self.symbols:
            if sym not in bars:
                continue
            qty = math.floor(self.params["weight"] * value / bars[sym].c)
            if qty > 0:
                ctx.buy(sym, qty, at="close", tag="pre-holiday buy")
