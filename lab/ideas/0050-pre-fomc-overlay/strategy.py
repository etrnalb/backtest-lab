"""
0050 - SPY core, switch to SSO (2x) for the day of scheduled FOMC announcements (see spec.md).

All orders are market-on-close: the signal is a calendar known months ahead (spec 5).
"""
from datetime import date, timedelta

# spec 3: last day of each SCHEDULED FOMC meeting (MM-DD by year)
FOMC = {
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
FOMC_DATES = {date.fromisoformat(f"{year}-{md}") for year, days in FOMC.items() for md in days.split()}


def announcement_next(day):
    """spec 3, E(t): is the next weekday (Mon-Fri) after `day` an announcement date?"""
    nxt = day + timedelta(days=1)
    while nxt.weekday() >= 5:
        nxt += timedelta(days=1)
    return nxt in FOMC_DATES


class Strategy:
    symbols = ["SPY", "SSO"]
    timeframe = "1Day"
    warmup_bars = 0
    params = dict(cash_fraction=0.998)

    def on_bar(self, ctx, t, bars):
        # spec 3: evaluate only when both symbols have a bar
        if "SPY" not in bars or "SSO" not in bars:
            return

        # spec 3: hold SSO into an announcement day, SPY otherwise (also covers the first call)
        target = "SSO" if announcement_next(t.date()) else "SPY"
        held = ctx.positions()
        if target in held:
            return

        # spec 3: sell all of the other holding first, market-on-close
        for sym in held:
            ctx.close(sym, at="close", tag=f"switch to {target}")

        # spec 3: size from cash after the sell has filled
        qty = int(self.params["cash_fraction"] * ctx.cash // bars[target].c)
        if qty > 0:
            ctx.buy(target, qty, at="close", tag=f"buy {target}")
