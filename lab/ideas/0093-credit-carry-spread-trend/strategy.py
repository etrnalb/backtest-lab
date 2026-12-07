"""
0093 - Credit carry with a spread-trend stop.
HYG / LQD held only while close(X)/close(IEF) is in an uptrend vs its 100-bar mean (1% band each side).
SPY = calendar only, IEF = ratio denominator only; neither is traded.
"""
import math


class Strategy:
    symbols = ["SPY", "HYG", "LQD", "IEF"]
    timeframe = "1Day"
    warmup_bars = 105
    params = dict(window=100, band=0.01, sleeve=0.47, buffer=0.97, check=105, fill="next_open")

    def on_bar(self, ctx, t, bars):
        p = self.params
        # spec 3: processed bar only if all four have a bar and last 105 dates match SPY's
        # #37: after warmup, a skip while a sleeve is held / order pending must fail loud
        active = (any(ctx.position(x) != 0 for x in ("HYG", "LQD"))
                  or len(ctx.pending()) > 0)
        bad = next((s for s in self.symbols if s not in bars), None)
        if bad is None:
            spy_dates = [b.t for b in ctx.history("SPY", p["check"])]
            if len(spy_dates) < p["check"]:
                return  # warmup skip
            for s in ("HYG", "LQD", "IEF"):
                if [b.t for b in ctx.history(s, p["check"])] != spy_dates:
                    bad = s
                    break
        if bad is not None:
            if active:
                raise RuntimeError(f"0093: {bad} dates misaligned with SPY at {t}")
            return

        ief = ctx.closes("IEF", p["window"])
        for x in ("HYG", "LQD"):
            xs = ctx.closes(x, p["window"])
            if len(xs) < p["window"] or len(ief) < p["window"]:
                continue
            ratios = [a / b for a, b in zip(xs, ief)]
            m = sum(ratios) / p["window"]
            r = ratios[-1]

            if ctx.position(x) > 0:
                # spec 3: exit when ratio <= 0.99 * M (held ETFs checked every bar, #6)
                if not ctx.pending(x) and r <= (1 - p["band"]) * m:
                    ctx.close(x, at=p["fill"], tag="ratio exit")
            elif ctx.position(x) == 0 and not ctx.pending(x):
                # spec 3: enter when ratio >= 1.01 * M
                if r >= (1 + p["band"]) * m:
                    # #36: only other pending BUY orders reduce available cash
                    pend = sum(o.qty * bars[o.symbol].c for o in ctx.pending()
                               if o.qty > 0 and o.symbol != x and o.symbol in bars)
                    a = p["sleeve"] * ctx.portfolio_value
                    b = p["buffer"] * (ctx.cash - pend)
                    qty = math.floor(min(a, b) / bars[x].c)
                    if qty > 0:
                        ctx.buy(x, qty, at=p["fill"], tag="credit entry")
