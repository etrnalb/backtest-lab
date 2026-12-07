"""
0033 - Country-ETF overreaction to US moves, hedged with SPY (1-day hold). Rules: spec.md.

All fills are market-on-close (at="close", spec 5); they fill at once, so no order is ever left pending.
Short positions: ctx.sell from flat opens one, ctx.close buys it back.
"""
import math


class Strategy:
    symbols = ["SPY", "EWJ", "EWG", "EWU", "EWA", "EWH", "EWY", "EWT"]  # spec 2
    timeframe = "1Day"
    warmup_bars = 5
    params = dict(spy_move=0.01, country_weight=0.07)  # spec 4

    def on_bar(self, ctx, t, bars):
        p = self.params
        # spec 3: no SPY bar, do nothing
        if "SPY" not in bars:
            return

        # spec 3 exit: close everything held at this close; a symbol without a bar waits for a later one
        for sym in ctx.positions():
            if sym in bars:
                ctx.close(sym, at="close", tag="1-day exit")

        # spec 3 entry: only when completely flat
        if ctx.positions():
            return
        spy = ctx.closes("SPY", 2)
        if len(spy) < 2:
            return
        move = spy[-1] / spy[-2] - 1
        if abs(move) < p["spy_move"]:
            return

        # spec 3: eligible countries have a bar at t and at least 2 bars
        countries = [s for s in self.symbols if s != "SPY" and s in bars and len(ctx.closes(s, 2)) == 2]
        if not countries:
            return

        # spec 3: size once, before any entry order; SPY hedge matches the countries' dollar total
        value = ctx.portfolio_value
        qty = {s: math.floor(p["country_weight"] * value / bars[s].c) for s in countries}
        hedge = math.floor(sum(qty[s] * bars[s].c for s in countries) / bars["SPY"].c)

        if move < 0:  # spec 3: SPY down, buy countries and short SPY
            for s in countries:
                ctx.buy(s, qty[s], at="close", tag="fade long")
            ctx.sell("SPY", hedge, at="close", tag="hedge short")
        else:         # spec 3: SPY up, short countries and buy SPY
            for s in countries:
                ctx.sell(s, qty[s], at="close", tag="fade short")
            ctx.buy("SPY", hedge, at="close", tag="hedge long")
