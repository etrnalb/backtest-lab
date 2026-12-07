"""
0043 - Late-day momentum on big days: trade the last 30 minutes in the day's direction (see spec.md).
Bar labels are START times in Central Time.
"""
from datetime import time

ENTRY_LABEL = time(14, 0)          # closes 14:30
LAST_FULL_DAY = time(14, 30)       # last regular bar of a normal day
LAST_HALF_DAY = time(11, 30)       # last regular bar of an early-close day


def is_early_close(d):
    # spec 3: weekday July 3, weekday December 24, or the day after the 4th Thursday of November
    if d.weekday() >= 5:
        return False
    if (d.month, d.day) in ((7, 3), (12, 24)):
        return True
    return d.month == 11 and d.weekday() == 4 and 23 <= d.day <= 29


def previous_close(history, today):
    # spec 3: C0 = close of the latest regular last bar dated before today; None if not found
    for b in reversed(history):
        d = b.t.date()
        if d < today and b.t.time() == (LAST_HALF_DAY if is_early_close(d) else LAST_FULL_DAY):
            return b.c
    return None


class Strategy:
    symbols = ["SPY", "QQQ", "IWM", "DIA"]
    timeframe = "30Min"
    warmup_bars = 400
    params = dict(threshold=0.01, size_frac=0.23, lookback=400)

    def on_bar(self, ctx, t, bars):
        p = self.params

        if t.time() != ENTRY_LABEL:
            # spec 3 exit: any non-14:00 bar, close held symbols at this bar's close (market-on-close)
            for sym in ctx.positions():
                if sym in bars:
                    ctx.close(sym, at="close", tag="time exit")
            return

        # spec 3 entry: 14:00 bar only, never on early-close dates
        today = t.date()
        if is_early_close(today):
            return
        value = ctx.portfolio_value                      # spec 3: read once per bar
        for sym in self.symbols:
            if sym not in bars or ctx.position(sym) or ctx.pending(sym):
                continue
            c0 = previous_close(ctx.history(sym, p["lookback"]), today)
            if c0 is None:
                continue
            close = bars[sym].c
            r = round(close / c0 - 1, 10)                # rounding keeps an exact +/-1% from passing
            qty = int(p["size_frac"] * value // close)   # spec 3 sizing: 23% per symbol
            if qty <= 0:
                continue
            if r > p["threshold"]:
                ctx.buy(sym, qty, tag="momentum long")   # fills next bar's open
            elif r < -p["threshold"]:
                ctx.sell(sym, qty, tag="momentum short")
