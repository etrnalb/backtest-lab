"""
0055 - Buyback-window tilt (see spec.md).
Core half in SPY; swing half in SSO during OPEN windows and IEF during BLACKOUT. All fills market-on-close.
"""
import math


class Strategy:
    symbols = ["SPY", "SSO", "IEF"]
    timeframe = "1Day"
    warmup_bars = 0
    # spec 4: windows open on open_day of months 1/4/7/10 and end on blackout_day of months 3/6/9/12
    params = dict(open_day=25, blackout_day=10, half=0.50, cash_cap=0.998)

    last_reset_year = None  # calendar year of the first call, then of the latest reset

    def is_open(self, t):
        # spec 3: start included, end excluded
        p = self.params
        md = (t.month, t.day)
        return any((m, p["open_day"]) <= md < (m + 2, p["blackout_day"]) for m in (1, 4, 7, 10))

    def buy(self, ctx, symbol, target, close):
        # spec 3: qty = floor(max(0, min(target, 0.998 * cash)) / close_t); qty 0 = no order
        qty = math.floor(max(0.0, min(target, self.params["cash_cap"] * ctx.cash)) / close)
        if qty > 0:
            ctx.buy(symbol, qty, at="close", tag="buy " + symbol)

    def on_bar(self, ctx, t, bars):
        # spec 3: act only when SPY, SSO and IEF all have a bar
        if any(s not in bars for s in self.symbols):
            return
        half = self.params["half"]
        is_open = self.is_open(t)
        swing, other = ("SSO", "IEF") if is_open else ("IEF", "SSO")

        # spec 3: reset on the first call, then on the first OPEN bar of each later calendar year
        first_call = self.last_reset_year is None
        if first_call or (is_open and t.year > self.last_reset_year):
            self.last_reset_year = t.year
            for sym in ctx.positions():
                ctx.close(sym, at="close", tag="reset sell")
            self.buy(ctx, "SPY", half * ctx.portfolio_value, bars["SPY"].c)
            self.buy(ctx, swing, half * ctx.portfolio_value, bars[swing].c)
            return

        # spec 3: swing half does not match the state -> sell it all, buy the right one with all cash
        if not ctx.position(swing):
            if ctx.position(other):
                ctx.close(other, at="close", tag="swing sell")
            self.buy(ctx, swing, ctx.cash, bars[swing].c)
