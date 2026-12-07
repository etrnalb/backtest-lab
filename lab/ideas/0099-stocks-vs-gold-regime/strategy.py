"""
0099 - Stocks-versus-gold regime: hold SPY while SPY/GLD > 150-day mean (with 2% hysteresis), else GLD.
Weekly check on the first processed bar of each ISO week; market orders fill at the next open.
"""
import math


class Strategy:
    symbols = ["SPY", "GLD"]
    timeframe = "1Day"
    warmup_bars = 155
    params = dict(window=150, band=0.02, size=0.97, fill="next_open")

    def __init__(self):
        self.state = None        # "SPY" or "GLD"; None until the first processed bar
        self.last_week = None

    def on_bar(self, ctx, t, bars):
        p = self.params
        # spec 3: processed bar = both ETFs have a bar and the last 155 bars share dates
        if "SPY" not in bars or "GLD" not in bars:
            if ctx.positions():
                raise RuntimeError(f"0099: SPY or GLD has no bar at {t} while a position is held")
            return
        hs, hg = ctx.history("SPY", 155), ctx.history("GLD", 155)
        if len(hs) < 155 or len(hg) < 155 or [b.t for b in hs] != [b.t for b in hg]:
            # alignment guard: never silently skip while holding a position
            if ctx.positions():
                raise RuntimeError(f"0099: date alignment check failed at {t} while a position is held")
            return

        week = t.isocalendar()[:2]
        first_of_week = week != self.last_week

        # spec 3: first processed bar of the test: state SPY, weekly check runs in the same bar,
        # exactly one buy (GLD if the check says switch, else SPY) with 0.97 x cash
        if self.state is None:
            self.state = "SPY"
            self.last_week = week
            new = self._signal(ctx)
            if new is not None:
                self.state = new
            qty = int(math.floor(p["size"] * ctx.cash / bars[self.state].c))
            if qty <= 0:
                raise RuntimeError("0099: initial share count is 0")
            ctx.buy(self.state, qty, at=p["fill"], tag=f"initial {self.state}")
            return

        # #6: held ETF must always match the state (checked every bar)
        held = ctx.positions()
        if not ctx.pending():
            for sym in held:
                if sym != self.state:
                    ctx.close(sym, at=p["fill"], tag="state mismatch exit")
            if any(sym != self.state for sym in held):
                return
        # a pending order must not consume the week: last_week is updated only after this guard
        if ctx.pending() or not first_of_week:
            return
        self.last_week = week

        new = self._signal(ctx)
        if new is None:
            return

        old = self.state
        old_qty = ctx.position(old)
        proceeds = p["size"] * old_qty * bars[old].c        # 0.97 haircut on exit value (#18, #21, #34)
        qty = int(math.floor(p["size"] * (ctx.cash + proceeds) / bars[new].c))
        if old_qty:
            ctx.close(old, at=p["fill"], tag=f"switch {old}->{new}")
        if qty <= 0:
            raise RuntimeError("0099: switch share count is 0")
        ctx.buy(new, qty, at=p["fill"], tag=f"switch {old}->{new}")
        self.state = new

    def _signal(self, ctx):
        """spec 3: ratio vs 150-bar mean of the ratio; returns the new state or None."""
        p = self.params
        n = p["window"]
        cs, cg = ctx.closes("SPY", n), ctx.closes("GLD", n)
        if len(cs) < n or len(cg) < n:
            return None
        ratios = [a / b for a, b in zip(cs, cg)]
        m = sum(ratios) / n
        r = ratios[-1]
        if self.state == "SPY" and r < (1 - p["band"]) * m:
            return "GLD"
        if self.state == "GLD" and r > (1 + p["band"]) * m:
            return "SPY"
        return None
