"""
0085 - Bond-proxy residual reversal: core SPY, swap into XLU/XLP/VNQ after a 2-sigma 5-day residual drop.
All orders are market-on-close (at="close"); signals use only bars BEFORE the current bar (spec 3).
"""
import math


def ols3(y, x1, x2):
    """OLS y = a + b1*x1 + b2*x2 via normal equations. Returns (a, b1, b2) or None if singular."""
    n = len(y)
    s1, s2 = sum(x1), sum(x2)
    A = [[n, s1, s2],
         [s1, sum(v * v for v in x1), sum(u * v for u, v in zip(x1, x2))],
         [s2, sum(u * v for u, v in zip(x1, x2)), sum(v * v for v in x2)]]
    b = [sum(y), sum(u * v for u, v in zip(x1, y)), sum(u * v for u, v in zip(x2, y))]
    for i in range(3):
        piv = max(range(i, 3), key=lambda r: abs(A[r][i]))
        if abs(A[piv][i]) < 1e-15:
            return None
        A[i], A[piv] = A[piv], A[i]
        b[i], b[piv] = b[piv], b[i]
        for r in range(i + 1, 3):
            f = A[r][i] / A[i][i]
            for c in range(i, 3):
                A[r][c] -= f * A[i][c]
            b[r] -= f * b[i]
    sol = [0.0] * 3
    for i in (2, 1, 0):
        sol[i] = (b[i] - sum(A[i][c] * sol[c] for c in range(i + 1, 3))) / A[i][i]
    return sol


class Strategy:
    symbols = ["SPY", "IEF", "XLU", "XLP", "VNQ"]
    timeframe = "1Day"
    warmup_bars = 0
    params = dict(fit=126, last=5, z_entry=-2.0, hold_cap=10, buffer=0.998)
    followers = ["XLU", "XLP", "VNQ"]

    def __init__(self):
        self.bar_no = 0          # count of complete bars
        self.entry_bar = None
        self.holding = None      # follower symbol currently held, or None

    def zscore(self, ctx, sym):
        """spec 3: residual z of the last 5 returns, fit on the FIRST 126 of the 131 returns. None if invalid."""
        p = self.params
        need = p["fit"] + p["last"] + 2          # 133 bars
        hs, hm, hb = (ctx.history(s, need) for s in (sym, "SPY", "IEF"))
        if not (len(hs) == len(hm) == len(hb) == need):
            return None
        if any(not (a.t == b.t == c.t) for a, b, c in zip(hs, hm, hb)):
            return None
        hs, hm, hb = hs[:-1], hm[:-1], hb[:-1]   # drop the current bar -> 132 closes
        def rets(h):
            return [h[i].c / h[i - 1].c - 1 for i in range(1, len(h))]   # 131 returns
        rs, rm, rb = rets(hs), rets(hm), rets(hb)
        f = p["fit"]
        coef = ols3(rs[:f], rm[:f], rb[:f])      # fit on first 126 returns only
        if coef is None:
            return None
        _, b1, b2 = coef
        e = [rs[i] - (b1 * rm[i] + b2 * rb[i]) for i in range(len(rs))]   # alpha excluded
        fit_e = e[:f]
        mean = sum(fit_e) / f
        sd = math.sqrt(sum((v - mean) ** 2 for v in fit_e) / (f - 1))
        if sd <= 0:
            return None
        E = sum(e[f:f + p["last"]])
        return E / (sd * math.sqrt(p["last"]))

    def on_bar(self, ctx, t, bars):
        p = self.params
        if not all(s in bars for s in self.symbols):
            return                                # spec 3: act only on complete bars
        self.bar_no += 1
        buf = p["buffer"]

        def buy_all(sym):
            qty = math.floor(buf * ctx.cash / bars[sym].c)
            if qty > 0:
                ctx.buy(sym, qty, at="close", tag="buy " + sym)

        if self.bar_no == 1:                      # spec 3: first complete bar buy SPY
            buy_all("SPY")
            return

        if self.holding is None:
            # entry: lowest z among the three, if <= threshold
            zs = {}
            for s in self.followers:
                z = self.zscore(ctx, s)
                if z is not None:
                    zs[s] = z
            if zs:
                pick = min(zs, key=zs.get)
                if zs[pick] <= p["z_entry"] and ctx.position("SPY") > 0:
                    ctx.close("SPY", at="close", tag="swap out SPY")
                    buy_all(pick)
                    self.holding = pick
                    self.entry_bar = self.bar_no
        else:
            # exit: z >= 0 or hold cap; always checked every bar
            sym = self.holding
            z = self.zscore(ctx, sym)
            if (z is not None and z >= 0) or self.bar_no - self.entry_bar >= p["hold_cap"] \
                    or ctx.position(sym) <= 0:
                ctx.close(sym, at="close", tag="swap back SPY")
                buy_all("SPY")
                self.holding = None
                self.entry_bar = None
