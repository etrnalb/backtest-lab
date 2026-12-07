"""
0087 competitor stock pairs: market-neutral mean reversion of 10 rival pairs (see spec.md).
z-score of ln(A/B) over 60 bars; enter at |z| >= 2, exit at z = 0, 30 bars, or |z| >= 4. Fills at next open.
"""
import math

PAIRS = [("V", "MA"), ("KO", "PEP"), ("HD", "LOW"), ("XOM", "CVX"), ("JPM", "WFC"),
         ("GS", "MS"), ("UPS", "FDX"), ("MRK", "PFE"), ("AMAT", "LRCX"), ("T", "VZ")]


class Strategy:
    symbols = ["SPY", "V", "MA", "KO", "PEP", "HD", "LOW", "XOM", "CVX", "JPM", "WFC", "GS", "MS",
               "UPS", "FDX", "MRK", "PFE", "AMAT", "LRCX", "T", "VZ"]
    timeframe = "1Day"
    warmup_bars = 65
    params = dict(window=60, entry_z=2.0, max_hold=30, stop_z=4.0, gross=0.98, n_pairs=10, fill="next_open")

    def init(self, ctx):
        self.age = {p: 0 for p in PAIRS}          # processed bars since entry order
        self.blocked = {p: False for p in PAIRS}

    def on_bar(self, ctx, t, bars):
        p = self.params
        if "SPY" not in bars:                      # spec 3: act only on SPY bar days
            return
        w = p["window"]
        for pair in PAIRS:
            a, b = pair
            if a not in bars or b not in bars:
                continue
            if ctx.pending(a) or ctx.pending(b):   # spec 3: pending order -> counters do not advance
                continue
            ha, hb = ctx.history(a, w + 1), ctx.history(b, w + 1)
            if len(ha) < w + 1 or len(hb) < w + 1 or [x.t for x in ha] != [x.t for x in hb]:
                continue
            # spec 3: z of last 60 log ratios, bar t included
            xs = [math.log(x.c / y.c) for x, y in zip(ha[-w:], hb[-w:])]
            mean = sum(xs) / w
            sd = math.sqrt(sum((x - mean) ** 2 for x in xs) / w)
            if sd == 0:
                continue
            z = (xs[-1] - mean) / sd

            pos_a, pos_b = ctx.position(a), ctx.position(b)
            if pos_a or pos_b:
                # spec 3: exits (convergence first, then time, then divergence stop)
                self.age[pair] += 1
                long_a = (pos_a > 0) if pos_a else (pos_b < 0)
                if (long_a and z >= 0) or ((not long_a) and z <= 0):
                    reason, block = "convergence", False
                elif self.age[pair] >= p["max_hold"]:
                    reason, block = "time", True
                elif abs(z) >= p["stop_z"]:
                    reason, block = "divergence", True
                else:
                    continue
                ctx.close(a, at=p["fill"], tag=reason)
                ctx.close(b, at=p["fill"], tag=reason)
                self.blocked[pair] = block
                continue                            # no re-entry on an exit bar

            # flat pair
            if self.blocked[pair]:
                if abs(z) < p["entry_z"]:           # spec 3: clears on first processed bar |z| < 2
                    self.blocked[pair] = False
                continue
            if z <= -p["entry_z"]:
                side = 1                            # buy A, short B
            elif z >= p["entry_z"]:
                side = -1                           # short A, buy B
            else:
                continue
            # spec 3: sizing per leg from own close, 98% gross / 20 legs; skip if either is 0
            leg = p["gross"] * ctx.portfolio_value / (2 * p["n_pairs"])
            qa, qb = int(leg // bars[a].c), int(leg // bars[b].c)
            if qa <= 0 or qb <= 0:
                continue
            if side == 1:
                ctx.buy(a, qa, at=p["fill"], tag="long A")
                ctx.sell(b, qb, at=p["fill"], tag="short B")
            else:
                ctx.sell(a, qa, at=p["fill"], tag="short A")
                ctx.buy(b, qb, at=p["fill"], tag="long B")
            self.age[pair] = 0
