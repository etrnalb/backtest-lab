"""
0077 - Credit dislocation swap. Core = SPY. When the 5-day log change of HYG/IEF or LQD/IEF is <= -2 sigma
(sigma = 252-day sd of that change), swap SPY into the credit ETF until z >= 0 or 10 complete bars.
All orders market-on-close (at="close"); the signal uses only bars BEFORE the current bar (spec 3).
"""
import math

CREDIT = ["HYG", "LQD"]


def z_score(ctx, sym, p):
    """z of the 5-day log change of sym/IEF, from bars strictly before the current bar. None if invalid."""
    n = p["hist"]
    a, b = ctx.history(sym, n), ctx.history("IEF", n)
    if len(a) < n or len(b) < n:
        return None
    a, b = a[:-1], b[:-1]                                   # spec: drop the current bar (261 left)
    if any(x.t != y.t for x, y in zip(a, b)):               # dates must line up
        return None
    ratio = [x.c / y.c for x, y in zip(a, b)]
    k = p["chg"]
    xs = [math.log(ratio[i] / ratio[i - k]) for i in range(len(ratio) - p["nx"], len(ratio))]  # last 256 x
    w = xs[-p["sd_win"]:]                                   # last 252 x
    m = sum(w) / len(w)
    sd = math.sqrt(sum((v - m) ** 2 for v in w) / (len(w) - 1))   # sample sd
    if sd <= 0:
        return None
    return xs[-1] / sd


class Strategy:
    symbols = ["SPY", "HYG", "LQD", "IEF"]
    timeframe = "1Day"
    warmup_bars = 0
    params = dict(hist=262, chg=5, nx=256, sd_win=252, z_entry=-2.0, max_hold=10, buffer=0.998)

    def __init__(self):
        self.held = None        # overlay symbol or None
        self.entry_n = 0        # complete-bar number of the entry bar
        self.n = 0              # complete bars seen

    def _buy_all(self, ctx, sym, bars, tag):
        qty = math.floor(self.params["buffer"] * ctx.cash / bars[sym].c)   # spec: 0.998 * cash
        if qty > 0:
            ctx.buy(sym, qty, at="close", tag=tag)

    def on_bar(self, ctx, t, bars):
        p = self.params
        if not all(s in bars for s in self.symbols):        # spec: act only on complete bars
            return
        self.n += 1
        pos = ctx.positions()

        # spec 3: first complete bar buys SPY (also re-buys SPY if somehow flat and no overlay)
        if not pos:
            self._buy_all(ctx, "SPY", bars, "core")
            return

        if self.held:
            sym = self.held
            if ctx.position(sym) <= 0:                       # safety: overlay vanished
                self.held = None
                return
            z = z_score(ctx, sym, p)
            # spec: exit when z >= 0 or 10 complete bars after the entry bar
            if (z is not None and z >= 0) or self.n - self.entry_n >= p["max_hold"]:
                ctx.close(sym, at="close", tag="overlay exit")
                self.held = None
                self._buy_all(ctx, "SPY", bars, "core")
            return                                           # no entry on an exit bar / while held

        # spec: entry while holding SPY
        zs = {s: z_score(ctx, s, p) for s in CREDIT}
        valid = [(z, s) for s, z in zs.items() if z is not None]
        if not valid:
            return
        z, sym = min(valid, key=lambda v: v[0])              # more negative z (ties: HYG first)
        if z <= p["z_entry"] and ctx.position("SPY") > 0:
            ctx.close("SPY", at="close", tag="swap out")
            self._buy_all(ctx, sym, bars, "overlay entry")
            if ctx.position(sym) > 0:
                self.held = sym
                self.entry_n = self.n
