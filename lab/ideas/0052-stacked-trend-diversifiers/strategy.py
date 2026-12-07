"""
0052 - Stacked: half in SSO plus trend-filtered bonds, gold, commodities and dollar (see spec.md).

All orders are market-on-close (spec 5). The trend signal is lagged one bar. SPY is calendar/benchmark only.
"""
import math

DIVERSIFIERS = ["TLT", "IEF", "LQD", "GLD", "DBC", "UUP"]


class Strategy:
    symbols = ["SPY", "SSO"] + DIVERSIFIERS
    timeframe = "1Day"
    warmup_bars = 201
    params = dict(avg_days=200, sso_weight=0.50, div_weight=0.081, cash_use=0.998)

    started = False

    def on_bar(self, ctx, t, bars):
        # spec 3: act only on bars where SPY has a bar
        if "SPY" not in bars:
            return

        first = not self.started
        self.started = True
        spy = ctx.history("SPY", 2)
        prev_t = spy[0].t

        # spec 3: signal bar = first call, or calendar month differs from the previous SPY bar's
        if not first and (prev_t.year, prev_t.month) == (t.year, t.month):
            return
        # spec 3: reset bar = first call, or first signal bar of a new calendar year
        reset = first or prev_t.year != t.year

        up = [sym for sym in DIVERSIFIERS if self.is_up(ctx, sym, t)]
        held = ctx.positions()

        # spec 3: reset bar sells every holding; other signal bars sell only held diversifiers that are not UP
        for sym in held:
            if sym in bars and (reset or (sym in DIVERSIFIERS and sym not in up)):
                ctx.close(sym, at="close", tag="annual reset" if reset else "trend exit")

        # spec 3: targets measured after the sells
        value = ctx.portfolio_value
        p = self.params
        targets = [("SSO", p["sso_weight"] * value)]
        targets += [(sym, p["div_weight"] * value) for sym in up]

        # spec 3: buy SSO first, then UP diversifiers in listed order, only if not held
        for sym, target in targets:
            if sym not in bars or ctx.position(sym):
                continue
            qty = math.floor(max(0.0, min(target, p["cash_use"] * ctx.cash)) / bars[sym].c)
            if qty > 0:
                ctx.buy(sym, qty, at="close", tag="buy")

    def is_up(self, ctx, sym, t):
        # spec 3: close_s > mean of the 200 closes ending at s, where s is the symbol's bar before t
        n = self.params["avg_days"]
        closes = [b.c for b in ctx.history(sym, n + 1) if b.t < t][-n:]
        return len(closes) == n and closes[-1] > sum(closes) / n
