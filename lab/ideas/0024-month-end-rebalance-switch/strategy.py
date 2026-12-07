"""
0024 - Month-end rebalancing-flow switch. Rules: spec.md in this folder.
Hold four equity ETFs; swap into IEF for the last days of a month in which SPY has beaten IEF month-to-date.
All orders are market orders at the next open.
"""
from datetime import timedelta
from math import floor

EQUITY = ["SPY", "QQQ", "IWM", "MDY"]
BOND = "IEF"


def month_of(d):
    return d.year, d.month


def weekdays_left(t):
    """spec 3: R(t) = Mon-Fri dates strictly after t's date in the same month (holidays not removed)."""
    day = t.date() + timedelta(days=1)
    count = 0
    while day.month == t.month:
        count += day.weekday() < 5
        day += timedelta(days=1)
    return count


class Strategy:
    symbols = EQUITY + [BOND]
    timeframe = "1Day"
    warmup_bars = 30
    params = dict(entry_r=5, exit_r=1, spread_min=0.0, invest_frac=0.99)

    def on_bar(self, ctx, t, bars):
        p = self.params

        # spec 3.1: wait while any order is pending or any symbol has no bar
        if ctx.pending() or any(s not in bars for s in self.symbols):
            return

        held = ctx.positions()
        prev = ctx.history("SPY", 2)[0].t
        new_month = month_of(prev) != month_of(t)

        if not held:
            # spec 3.2: flat -> buy the equity core
            self.buy_equity(ctx, bars, held)
        elif BOND in held:
            # spec 3.3: back to equities when R(t) <= 1 or the month has changed
            if weekdays_left(t) <= p["exit_r"] or new_month:
                ctx.close(BOND, tag="bond exit")
                self.buy_equity(ctx, bars, {BOND: held[BOND]})
        else:
            # spec 3.4: only on the month's first bar with R(t) <= 5, and only if spread > 0
            first_in_window = weekdays_left(t) <= p["entry_r"] and (
                new_month or weekdays_left(prev) > p["entry_r"])
            if first_in_window and self.mtd(ctx, t, "SPY") - self.mtd(ctx, t, BOND) > p["spread_min"]:
                selling = {s: held[s] for s in EQUITY if s in held}
                for sym in selling:
                    ctx.close(sym, tag="equity exit")
                self.buy_bond(ctx, bars, selling)

    def mtd(self, ctx, t, sym):
        """spec 3: close_t / last close of the previous calendar month - 1."""
        history = ctx.history(sym, 30)  # more bars than any month holds
        base = next(b.c for b in reversed(history) if month_of(b.t) != month_of(t))
        return history[-1].c / base - 1

    def budget(self, ctx, bars, selling):
        """spec 3 sizing: 99% of cash plus the value (at close_t) of positions sold on this bar."""
        proceeds = sum(qty * bars[s].c for s, qty in selling.items())
        return self.params["invest_frac"] * (ctx.cash + proceeds)

    def buy_equity(self, ctx, bars, selling):
        # spec 3 sizing: a quarter of the budget per equity ETF, whole shares
        slice_ = self.budget(ctx, bars, selling) / len(EQUITY)
        for sym in EQUITY:
            qty = floor(slice_ / bars[sym].c)
            if qty > 0:
                ctx.buy(sym, qty, tag="equity buy")

    def buy_bond(self, ctx, bars, selling):
        # spec 3 sizing: whole budget into IEF
        qty = floor(self.budget(ctx, bars, selling) / bars[BOND].c)
        if qty > 0:
            ctx.buy(BOND, qty, tag="bond buy")
