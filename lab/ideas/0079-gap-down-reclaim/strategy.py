"""
0079 - Gap-down reclaim. Buy an index ETF that gaps down >= 0.5% at the open and whose first 30-minute bar closes
above its open; fill at the next open (09:00 bar); exit at the 14:30 bar's close (market-on-close).
Bar labels are START times in Central Time.
"""
import math
from datetime import date, timedelta


def is_early_close(d):
    # spec 3: weekday July 3, weekday Dec 24, or the day after the fourth Thursday of November
    if d.weekday() >= 5:
        return False
    if (d.month, d.day) in ((7, 3), (12, 24)):
        return True
    if d.month == 11:
        thursdays = [date(d.year, 11, k) for k in range(1, 31) if date(d.year, 11, k).weekday() == 3]
        return d == thursdays[3] + timedelta(days=1)
    return False


class Strategy:
    symbols = ["SPY", "QQQ", "IWM", "DIA"]
    timeframe = "30Min"
    warmup_bars = 400
    params = dict(gap=-0.005, frac=0.23, max_pos=4)

    def __init__(self):
        self.entry_date = {}

    def prev_close(self, ctx, sym, today):
        # spec 3: close of the latest earlier-dated regular-close bar (14:30, or 11:30 on early-close dates)
        for b in reversed(ctx.history(sym, 400)):
            d = b.t.date()
            if d >= today:
                continue
            label = (b.t.hour, b.t.minute)
            if (label == (14, 30) and not is_early_close(d)) or (label == (11, 30) and is_early_close(d)):
                return b.c
        return None

    def on_bar(self, ctx, t, bars):
        p = self.params
        today = t.date()
        label = (t.hour, t.minute)

        # spec 3 exit: 14:30 bar close; safety: any position on a bar dated after its entry date
        for sym in list(ctx.positions()):
            if sym not in bars or ctx.pending(sym):
                continue
            self.entry_date.setdefault(sym, today)
            if label == (14, 30) or today > self.entry_date[sym]:
                ctx.close(sym, at="close", tag="close exit")
                self.entry_date.pop(sym, None)

        # spec 3 entry: only the 08:30 bar on non-early-close dates
        if label != (8, 30) or is_early_close(today):
            return
        held = ctx.positions()
        n_open = len(held) + len([o for o in ctx.pending() if o.qty > 0])
        pv = ctx.portfolio_value                      # spec 3: read once per bar
        cash_left = ctx.cash                          # known bug 18: cap buys by cash
        for sym in self.symbols:
            if n_open >= p["max_pos"]:
                break
            if sym not in bars or sym in held or ctx.pending(sym):
                continue
            b = bars[sym]
            c0 = self.prev_close(ctx, sym, today)
            if c0 is None or c0 <= 0:
                continue
            gap = b.o / c0 - 1
            if gap <= p["gap"] and b.c > b.o:
                qty = math.floor(p["frac"] * pv / b.c)
                qty = min(qty, math.floor(cash_left / (b.c * 1.01)))
                if qty > 0:
                    ctx.buy(sym, qty, tag="gap reclaim buy")      # next open (09:00 bar)
                    cash_left -= qty * b.c * 1.01
                    n_open += 1
                    self.entry_date[sym] = today
