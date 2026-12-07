"""
0084 - Intraday momentum: first half-hour (incl. overnight gap) + 13:30-14:00 bar predict the last half-hour.
Bar labels are START times, Central Time. Signal on the 14:00 bar (closes 14:30), entry at the next open
(14:30 bar open), exit at the 14:30 bar's close (market-on-close, fixed by the clock).
"""
from datetime import date, timedelta, time


def is_early_close(d):
    # spec 3: weekday July 3, weekday Dec 24, day after the fourth Thursday of November
    if d.weekday() < 5 and ((d.month == 7 and d.day == 3) or (d.month == 12 and d.day == 24)):
        return True
    if d.month == 11:
        first = date(d.year, 11, 1)
        thursday4 = first + timedelta(days=(3 - first.weekday()) % 7 + 21)
        return d == thursday4 + timedelta(days=1)
    return False


class Strategy:
    symbols = ["SPY", "QQQ", "IWM", "DIA"]
    timeframe = "30Min"
    warmup_bars = 400
    params = dict(threshold=0.004, weight=0.23, max_positions=4)

    def __init__(self):
        self.entry_date = {}

    def prev_close(self, ctx, sym, today):
        # spec 3: close of the latest bar dated before today, labelled 14:30 (11:30 on an early-close date)
        for b in reversed(ctx.history(sym, 400)):
            d = b.t.date()
            if d >= today:
                continue
            want = time(11, 30) if is_early_close(d) else time(14, 30)
            if b.t.time() == want:
                return b.c
        return None

    def on_bar(self, ctx, t, bars):
        p = self.params
        today, hm = t.date(), (t.hour, t.minute)

        # spec 3 exit: 14:30 bar close; safety: any position from an earlier date (checked every bar, bug #6)
        for sym, qty in ctx.positions().items():
            if sym not in bars:
                continue
            self.entry_date.setdefault(sym, today)
            if (hm == (14, 30) or today > self.entry_date[sym]) and not ctx.pending(sym):
                ctx.close(sym, at="close", tag="moc exit")
                self.entry_date.pop(sym, None)
        for sym in list(self.entry_date):
            if not ctx.position(sym):
                self.entry_date.pop(sym, None)

        # spec 3 entry: only on the bar labelled 14:00, not on early-close dates
        if hm != (14, 0) or is_early_close(today):
            return
        used = len(ctx.positions()) + len(ctx.pending())
        for sym in self.symbols:
            if used >= p["max_positions"]:
                break
            if sym not in bars or ctx.position(sym) or ctx.pending(sym):
                continue
            c0 = self.prev_close(ctx, sym, today)
            if c0 is None:
                continue
            open830 = None
            for b in reversed(ctx.history(sym, 40)):
                if b.t.date() == today and b.t.time() == time(8, 30):
                    open830 = b
                    break
            if open830 is None:
                continue
            bar = bars[sym]
            s = (open830.c / c0 - 1) + (bar.c / bar.o - 1)
            qty = int(p["weight"] * ctx.portfolio_value // bar.c)
            if qty <= 0:
                continue
            if s > p["threshold"]:
                ctx.buy(sym, qty, tag="momentum long")
                used += 1
            elif s < -p["threshold"]:
                ctx.sell(sym, qty, tag="momentum short")
                used += 1
