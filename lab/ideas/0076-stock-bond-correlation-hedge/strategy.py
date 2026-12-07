"""
0076 - Stock-bond correlation regime: 70% SPY + 30% sleeve (TLT if 126d corr(SPY,TLT) < 0, else cash).
All orders market-on-close (at="close"); signals use only bars before the current bar (spec 3).
"""
import math


def pearson(x, y):
    n = len(x)
    mx, my = sum(x) / n, sum(y) / n
    sxx = sum((a - mx) ** 2 for a in x)
    syy = sum((b - my) ** 2 for b in y)
    if sxx <= 0 or syy <= 0:
        return None
    return sum((a - mx) * (b - my) for a, b in zip(x, y)) / math.sqrt(sxx * syy)


class Strategy:
    symbols = ["SPY", "TLT"]
    timeframe = "1Day"
    warmup_bars = 0          # spec 2
    params = dict(window=126, spy_w=0.70, sleeve_w=0.30, buf=0.998, fill="close")

    def __init__(self):
        self.prev_month = None       # month of previous complete bar
        self.prev_regime = None      # regime at previous (valid) signal bar
        self.did_first_reset = False

    def on_bar(self, ctx, t, bars):
        p = self.params
        # spec 3: act only on complete bars
        if "SPY" not in bars or "TLT" not in bars:
            return
        month = (t.year, t.month)
        # spec 3: signal bar = first complete bar of test, or month differs from previous complete bar
        is_signal = self.prev_month is None or month != self.prev_month
        self.prev_month = month
        if not is_signal:
            return

        # spec 3: 128 bars, drop current -> 127 closes -> 126 returns
        n = p["window"] + 2
        hs, ht = ctx.history("SPY", n), ctx.history("TLT", n)
        if len(hs) < n or len(ht) < n:
            return
        if [b.t for b in hs] != [b.t for b in ht]:      # dates must align, else invalid
            return
        cs = [b.c for b in hs][:-1]
        ct = [b.c for b in ht][:-1]
        rs = [b / a - 1 for a, b in zip(cs[:-1], cs[1:])]
        rt = [b / a - 1 for a, b in zip(ct[:-1], ct[1:])]
        corr = pearson(rs, rt)
        if corr is None:
            return
        regime = "NEG" if corr < 0 else "POS"
        prev, self.prev_regime = self.prev_regime, regime

        # spec 3: full reset on first signal bar of test and on Jan/Apr/Jul/Oct signal bars
        if not self.did_first_reset or t.month in (1, 4, 7, 10):
            self.did_first_reset = True
            for sym in list(ctx.positions()):
                ctx.close(sym, at=p["fill"], tag="reset sell")
            v = ctx.cash
            spy_q = math.floor(p["spy_w"] * p["buf"] * v / bars["SPY"].c)
            if spy_q > 0:
                ctx.buy("SPY", spy_q, at=p["fill"], tag="reset SPY")
            if regime == "NEG":
                tlt_q = math.floor(p["sleeve_w"] * p["buf"] * v / bars["TLT"].c)
                if tlt_q > 0:
                    ctx.buy("TLT", tlt_q, at=p["fill"], tag="reset TLT")
            return

        # spec 3: other signal bars act only on a regime change
        if regime == prev:
            return
        if regime == "POS":                               # NEG -> POS: sell all TLT
            if ctx.position("TLT"):
                ctx.close("TLT", at=p["fill"], tag="regime to POS")
        else:                                             # POS -> NEG: buy TLT
            if ctx.position("TLT") == 0:
                budget = min(p["sleeve_w"] * ctx.portfolio_value, p["buf"] * ctx.cash)
                qty = math.floor(budget / bars["TLT"].c)
                if qty > 0:
                    ctx.buy("TLT", qty, at=p["fill"], tag="regime to NEG")
