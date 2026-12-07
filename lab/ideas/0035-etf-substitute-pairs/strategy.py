"""
0035 - Substitute-ETF pairs: market-neutral mean reversion of six related pairs (spec.md).
Daily bars, long one leg / short the other, all fills at the next open. SPY is never traded.
"""
import math
from statistics import fmean, pstdev

PAIRS = [("EWA", "EWC"), ("GLD", "SLV"), ("XLP", "XLU"), ("XLI", "IYT"), ("XLF", "KRE"), ("XLK", "SMH")]


class Strategy:
    symbols = ["SPY", "EWA", "EWC", "GLD", "SLV", "XLP", "XLU", "XLI", "IYT", "XLF", "KRE", "XLK", "SMH"]
    timeframe = "1Day"
    warmup_bars = 65
    params = dict(window=60, entry_z=2.0, exit_z=0.0, max_hold=20, gross=0.98)

    def init(self, ctx):
        self.age = {pair: 0 for pair in PAIRS}
        self.blocked = {pair: False for pair in PAIRS}

    def zscore(self, ctx, a, b):
        """z of ln(A/B) at this bar; None if the pair cannot be processed."""
        n = self.params["window"]
        ha, hb = ctx.history(a, n), ctx.history(b, n)
        # spec 3: both legs need n bars with identical dates
        if len(ha) != n or len(hb) != n or any(p.t != q.t for p, q in zip(ha, hb)):
            return None
        x = [math.log(p.c / q.c) for p, q in zip(ha, hb)]
        sd = pstdev(x)
        if sd == 0:                                       # spec 3: skip
            return None
        return (x[-1] - fmean(x)) / sd

    def on_bar(self, ctx, t, bars):
        p = self.params
        if "SPY" not in bars:                             # spec 3: no SPY bar, do nothing
            return
        for pair in PAIRS:
            a, b = pair
            # spec 3: otherwise the pair's counters do not advance
            if a not in bars or b not in bars or ctx.pending(a) or ctx.pending(b):
                continue
            z = self.zscore(ctx, a, b)
            if z is None:
                continue

            held = ctx.position(a)
            if held:
                # spec 3: exit both legs on z crossing the exit level, or on max hold
                self.age[pair] += 1                       # fill bar is age 1
                reverted = z >= p["exit_z"] if held > 0 else z <= p["exit_z"]
                if reverted or self.age[pair] >= p["max_hold"]:
                    ctx.close(a, tag="z exit" if reverted else "time exit")
                    ctx.close(b, tag="z exit" if reverted else "time exit")
                    self.blocked[pair] = not reverted     # spec 3: only an age-only exit blocks
                continue                                  # spec 3: no re-entry on the exit bar

            if self.blocked[pair]:
                if abs(z) < p["entry_z"]:                 # spec 3: cleared; may enter from the following bar
                    self.blocked[pair] = False
                continue

            if abs(z) < p["entry_z"]:
                continue
            # spec 3: each leg gets 1/12 of 98% of portfolio value, whole shares, both legs or neither
            leg = p["gross"] * ctx.portfolio_value / (2 * len(PAIRS))
            qty_a, qty_b = math.floor(leg / bars[a].c), math.floor(leg / bars[b].c)
            if qty_a <= 0 or qty_b <= 0:
                continue
            if z <= -p["entry_z"]:                        # spec 3: A cheap -> buy A, short B
                ctx.buy(a, qty_a, tag="long A")
                ctx.sell(b, qty_b, tag="short B")
            else:                                         # spec 3: A rich -> short A, buy B
                ctx.sell(a, qty_a, tag="short A")
                ctx.buy(b, qty_b, tag="long B")
            self.age[pair] = 0
