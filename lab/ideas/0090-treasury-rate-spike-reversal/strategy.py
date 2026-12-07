"""
0090 - Treasury rate-spike reversal: buy TLT/IEF after a 5-day fall of 1.75+ sd (z5 <= -1.75), hold 5 bars.
SPY is calendar/benchmark only and is never traded.
"""
import math


class Strategy:
    symbols = ["SPY", "TLT", "IEF"]
    traded = ["TLT", "IEF"]
    timeframe = "1Day"
    warmup_bars = 65
    params = dict(ret_days=5, sd_days=60, z_enter=-1.75, hold_age=4, gross=0.95, slots=2, fill="next_open")

    def __init__(self):
        self.age = {}   # symbol -> bars since the fill bar (0 on the fill bar)
        self.sized = {}  # symbol -> (qty, signal-bar close) of the last buy order sent

    def on_bar(self, ctx, t, bars):
        p = self.params
        held = ctx.positions()

        # drop sizing records whose buy is no longer pending (filled or cancelled), so none can go stale
        for sym in self.traded:
            if not any(o.qty > 0 for o in ctx.pending(sym)):
                self.sized.pop(sym, None)

        # spec 3: age = 0 on the fill bar, +1 on every later processed bar; exit order on age == 4
        for sym in self.traded:
            if sym not in held:
                self.age.pop(sym, None)         # flat (or exit just filled): reset
                continue
            if sym not in bars:                 # no bar for this ETF today: not a processed bar
                continue
            if sym not in self.age:
                self.age[sym] = 0               # first bar we see the position = fill bar
            else:
                self.age[sym] += 1
            if self.age[sym] >= p["hold_age"] and not ctx.pending(sym):   # spec 3: no early exit, no stop
                ctx.close(sym, at=p["fill"], tag="5-bar exit")

        # spec 3: act only on bars where SPY has a bar
        if "SPY" not in bars:
            return
        spy_hist = ctx.history("SPY", p["sd_days"] + 6)       # 66 bars
        if len(spy_hist) < p["sd_days"] + 6:
            return
        spy_dates = [b.t for b in spy_hist]

        for sym in self.traded:
            if sym not in bars or sym in held or ctx.pending(sym):
                continue
            hist = ctx.history(sym, p["sd_days"] + 6)
            if len(hist) < p["sd_days"] + 6 or [b.t for b in hist] != spy_dates:   # spec 3: same dates as SPY
                continue
            closes = [b.c for b in hist]
            rets = [closes[i] / closes[i - 1] - 1 for i in range(len(closes) - p["sd_days"], len(closes))]
            mean = sum(rets) / len(rets)
            sd = math.sqrt(sum((r - mean) ** 2 for r in rets) / len(rets))   # population sd of last 60 returns
            if sd <= 0:
                continue
            r5 = closes[-1] / closes[-1 - p["ret_days"]] - 1
            z5 = r5 / (sd * math.sqrt(p["ret_days"]))
            if z5 <= p["z_enter"]:
                # spec 3: qty = min(A, B); A = equity share, B = cash left after the other ETF's pending buy
                pend = 0.0   # P: other ETF's pending buy qty * its signal-bar close
                for other in self.traded:
                    if other != sym and other in self.sized and any(o.qty > 0 for o in ctx.pending(other)):   # buys only (sells have qty < 0)
                        pend += self.sized[other][0] * self.sized[other][1]
                a = int(math.floor(p["gross"] * ctx.portfolio_value / p["slots"] / closes[-1]))
                b = int(math.floor(p["gross"] * (ctx.cash - pend) / closes[-1]))
                qty = min(a, b)
                if b > 0 and qty >= 1:
                    ctx.buy(sym, qty, at=p["fill"], tag="rate-spike buy")
                    self.sized[sym] = (qty, closes[-1])
