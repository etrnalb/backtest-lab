"""
0083 - Inflation-expectations tilt. Monthly regime from ln((TIP/IEF) 63-day ratio change); TIP and IEF are signals only.
All orders market-on-close (at="close"), signal uses only bars before the current bar (spec 3, 5).
"""
import math


class Strategy:
    symbols = ["SPY", "QQQ", "XLE", "XLB", "TIP", "IEF"]
    timeframe = "1Day"
    warmup_bars = 0
    params = dict(window=63, threshold=0.010, buffer=0.998, fill="close")

    TARGETS = {
        "FLAT": {"SPY": 1.0},
        "UP": {"SPY": 0.5, "XLE": 0.25, "XLB": 0.25},
        "DOWN": {"SPY": 0.5, "QQQ": 0.5},
    }

    def init(self, ctx):
        self.prev_month = None      # (year, month) of the previous complete bar
        self.regime = None          # regime of the previous executed signal bar
        self.reset_year = None      # calendar year of the last signal bar processed

    def _be(self, ctx):
        n = self.params["window"]
        vals = {}
        for sym in ("TIP", "IEF"):
            h = ctx.history(sym, n + 2)[:-1]          # spec 3.3: drop the current bar -> n+1 = 64 closes
            if len(h) != n + 1 or h[0].c <= 0 or h[-1].c <= 0:
                return None
            vals[sym] = h[-1].c / h[0].c
        return math.log(vals["TIP"] / vals["IEF"])

    def on_bar(self, ctx, t, bars):
        p = self.params
        # spec 3.1: act only on complete bars (all 6 symbols present)
        if any(s not in bars for s in self.symbols):
            return
        ym = (t.year, t.month)
        is_signal_bar = self.prev_month is None or ym != self.prev_month
        self.prev_month = ym
        if not is_signal_bar:
            return

        be = self._be(ctx)
        if be is None:                                # invalid = no signal change
            return
        # spec 3.4: regime
        if be >= p["threshold"]:
            regime = "UP"
        elif be <= -p["threshold"]:
            regime = "DOWN"
        else:
            regime = "FLAT"

        new_year = self.reset_year != t.year
        self.reset_year = t.year
        # spec 3.6: act on regime change, first signal bar, or first signal bar of a calendar year
        if regime == self.regime and not new_year:
            return
        self.regime = regime

        for sym in list(ctx.positions()):             # sell every holding
            ctx.close(sym, at=p["fill"], tag="rebalance exit")
        V = ctx.cash
        for sym, w in self.TARGETS[regime].items():
            qty = int(math.floor(w * p["buffer"] * V / bars[sym].c))
            if qty > 0:
                ctx.buy(sym, qty, at=p["fill"], tag=f"{regime} buy")
