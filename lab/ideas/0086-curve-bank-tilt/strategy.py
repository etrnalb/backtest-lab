"""
0086 curve-steepening bank tilt: hold SPY; while TLT lags SHY (slope proxy S low) hold XLF + KRE 50/50 instead.
TLT and SHY are signals only. All orders are market-on-close (at="close"); signals use bars before the current bar.
"""
import math


class Strategy:
    symbols = ["SPY", "XLF", "KRE", "TLT", "SHY"]
    timeframe = "1Day"
    warmup_bars = 0                      # spec 2
    params = dict(window=62, enter=-0.03, leave=0.0, buffer=0.998)

    def __init__(self):
        self.started = False
        self.prev_week = None
        self.steep = False

    def slope(self, ctx):
        # spec 3: h = history(sym, 64), drop current bar -> 63 closes (62 returns)
        w = self.params["window"]
        ratios = []
        for sym in ("TLT", "SHY"):
            h = ctx.history(sym, w + 2)
            if len(h) < w + 2:
                return None
            h = h[:-1]
            if h[0].c <= 0 or h[-1].c <= 0:
                return None
            ratios.append(h[-1].c / h[0].c)
        return math.log(ratios[0] / ratios[1])

    def on_bar(self, ctx, t, bars):
        p = self.params
        # spec 3: act only on complete bars (all 5 symbols traded)
        if any(s not in bars for s in self.symbols):
            return
        week = t.isocalendar()[:2]
        prev_week, self.prev_week = self.prev_week, week

        # spec 3: first complete bar: buy SPY with 0.998 of cash
        if not self.started:
            self.started = True
            qty = math.floor(p["buffer"] * ctx.cash / bars["SPY"].c)
            if qty > 0:
                ctx.buy("SPY", qty, at="close", tag="initial SPY")
            return

        # spec 3: signal bar = ISO week differs from previous complete bar's
        if week == prev_week:
            return
        S = self.slope(ctx)
        if S is None:
            return                                   # invalid = no change

        if not self.steep and S <= p["enter"]:
            # spec 3 entry: sell all SPY, split cash 50/50 into XLF and KRE
            self.steep = True
            spy = ctx.position("SPY")
            if spy > 0:
                ctx.sell("SPY", spy, at="close", tag="steep: sell SPY")
            v = ctx.cash
            for sym in ("XLF", "KRE"):
                qty = math.floor(0.5 * p["buffer"] * v / bars[sym].c)
                if qty > 0:
                    ctx.buy(sym, qty, at="close", tag="steep: buy bank")
        elif self.steep and S >= p["leave"]:
            # spec 3 exit: sell XLF and KRE, buy SPY with 0.998 of cash
            self.steep = False
            for sym in ("XLF", "KRE"):
                q = ctx.position(sym)
                if q > 0:
                    ctx.sell(sym, q, at="close", tag="steep over: sell bank")
            qty = math.floor(p["buffer"] * ctx.cash / bars["SPY"].c)
            if qty > 0:
                ctx.buy("SPY", qty, at="close", tag="steep over: buy SPY")
