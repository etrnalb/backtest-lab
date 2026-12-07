"""
0059 - FOMC cycle: hold SSO (2x) only in even weeks of the Fed meeting cycle, cash otherwise.
See spec.md. Daily bars, all orders market-on-close (spec 5). SPY is calendar and benchmark, never traded.
"""
from bisect import bisect_left, bisect_right
from datetime import date, timedelta

# spec 3: last day of each scheduled FOMC meeting (unscheduled and cancelled March 2020 excluded)
FOMC_BY_YEAR = {
    2010: "01-27 03-16 04-28 06-23 08-10 09-21 11-03 12-14",
    2011: "01-26 03-15 04-27 06-22 08-09 09-21 11-02 12-13",
    2012: "01-25 03-13 04-25 06-20 08-01 09-13 10-24 12-12",
    2013: "01-30 03-20 05-01 06-19 07-31 09-18 10-30 12-18",
    2014: "01-29 03-19 04-30 06-18 07-30 09-17 10-29 12-17",
    2015: "01-28 03-18 04-29 06-17 07-29 09-17 10-28 12-16",
    2016: "01-27 03-16 04-27 06-15 07-27 09-21 11-02 12-14",
    2017: "02-01 03-15 05-03 06-14 07-26 09-20 11-01 12-13",
    2018: "01-31 03-21 05-02 06-13 08-01 09-26 11-08 12-19",
    2019: "01-30 03-20 05-01 06-19 07-31 09-18 10-30 12-11",
    2020: "01-29 04-29 06-10 07-29 09-16 11-05 12-16",
    2021: "01-27 03-17 04-28 06-16 07-28 09-22 11-03 12-15",
    2022: "01-26 03-16 05-04 06-15 07-27 09-21 11-02 12-14",
}
FOMC = sorted(date.fromisoformat(f"{year}-{md}") for year, days in FOMC_BY_YEAR.items() for md in days.split())

# spec 3: weekday counts since the last announcement that belong to weeks 0, 2, 4, 6
EVEN_K = {0, 1, 2, 3, 9, 10, 11, 12, 13, 19, 20, 21, 22, 23, 29, 30, 31, 32, 33}


def weekdays_after(a, b):
    """Number of Monday-Friday dates x with a < x <= b (exchange holidays count)."""
    return sum((a + timedelta(i)).weekday() < 5 for i in range(1, (b - a).days + 1))


def next_weekday(d):
    d += timedelta(1)
    while d.weekday() >= 5:
        d += timedelta(1)
    return d


def is_even(d):
    # spec 3: d is the day before an announcement (n = first listed date >= d)
    i = bisect_left(FOMC, d)
    if i < len(FOMC) and weekdays_after(d, FOMC[i]) == 1:
        return True
    # spec 3: otherwise count weekdays since p = last listed date <= d
    j = bisect_right(FOMC, d)
    if j == 0:
        return False
    return weekdays_after(FOMC[j - 1], d) in EVEN_K


class Strategy:
    symbols = ["SPY", "SSO"]          # spec 2
    timeframe = "1Day"
    warmup_bars = 0
    params = dict(trade="SSO", cash_frac=0.998, fill="close")

    def on_bar(self, ctx, t, bars):
        p = self.params
        sym = p["trade"]
        if "SPY" not in bars or sym not in bars:       # spec 3: both need a bar
            return
        even = is_even(next_weekday(t.date()))         # spec 3: d = first weekday after date t
        held = ctx.position(sym)
        if even and not held:
            qty = int(p["cash_frac"] * ctx.cash // bars[sym].c)    # spec 3: floor(0.998 * cash / close)
            if qty > 0:
                ctx.buy(sym, qty, at=p["fill"], tag="even week buy")
        elif not even and held:
            ctx.close(sym, at=p["fill"], tag="odd week exit")      # spec 3: sell all, hold cash
