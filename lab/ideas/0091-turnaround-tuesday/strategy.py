"""0091 Turnaround Tuesday: buy SPY/QQQ/IWM/DIA at Monday's close after r <= -0.75%, sell at next bar's close."""
from datetime import timedelta


class Strategy:
    symbols = ["SPY", "QQQ", "IWM", "DIA"]
    timeframe = "1Day"
    warmup_bars = 3
    params = dict(thr=-0.0075, max_pos=4, alloc=0.98)

    def on_bar(self, ctx, t, bars):
        p = self.params
        today = t.date()

        # spec 3.: exit every held ETF at this bar's close (hold is always 1 bar; checked every bar, #6)
        exiting = set()
        for sym in ctx.positions():
            if sym in bars and not ctx.pending(sym):
                ctx.close(sym, at="close", tag="tuesday exit")
                exiting.add(sym)

        # spec 3: entries only on a Monday whose previous SPY bar is the Friday exactly 3 days earlier
        if today.weekday() != 0 or "SPY" not in bars:
            return
        spy = ctx.history("SPY", 2)
        if len(spy) < 2 or spy[-2].t.date() != today - timedelta(days=3):
            return
        friday = today - timedelta(days=3)

        held = ctx.positions()
        for sym in self.symbols:
            if sym not in bars or (sym in held and sym not in exiting) or ctx.pending(sym):
                continue
            h = ctx.history(sym, 2)
            if len(h) < 2 or h[-2].t.date() != friday:   # ETF must have a bar on both days
                continue
            r = h[-1].c / h[-2].c - 1
            if r <= p["thr"]:                            # spec 3: r <= -0.75%
                qty = int(p["alloc"] * ctx.portfolio_value / p["max_pos"] // bars[sym].c)
                if qty > 0:
                    ctx.buy(sym, qty, at="close", tag="monday weak")
