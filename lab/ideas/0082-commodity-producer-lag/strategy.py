"""
0082 - Commodity-to-producer lead-lag. Hold SPY; on weekly signal bars swap into XLE and/or XLB when USO / DBC
have outrun them over 21 returns by >= 6 points. All orders market-on-close (at="close"), signals use only
bars before the current bar. USO and DBC are signals only, never bought.
"""

PAIRS = {"XLE": "USO", "XLB": "DBC"}     # follower -> commodity (spec 2)


class Strategy:
    symbols = ["SPY", "USO", "XLE", "DBC", "XLB"]
    timeframe = "1Day"
    warmup_bars = 0
    params = dict(window=21, gap=0.06, max_hold=21, buffer=0.998)

    def __init__(self):
        self.bar_no = 0            # count of complete bars
        self.prev_week = None      # ISO (year, week) of previous complete bar
        self.entry_bar = {}        # follower -> bar number of entry

    def lead_gap(self, ctx, commodity, follower):
        """spec 3: L = commodity 21-bar return - follower 21-bar return, from bars before the current bar."""
        w = self.params["window"]
        hc, hf = ctx.history(commodity, w + 2), ctx.history(follower, w + 2)
        if len(hc) < w + 2 or len(hf) < w + 2:
            return None
        c = [b.c for b in hc[:-1]]      # drop current bar -> 22 closes
        f = [b.c for b in hf[:-1]]
        if min(c) <= 0 or min(f) <= 0:
            return None
        return (c[-1] / c[0] - 1) - (f[-1] / f[0] - 1)

    def buy_spy(self, ctx, bars):
        qty = int(self.params["buffer"] * ctx.cash // bars["SPY"].c)
        if qty > 0:
            ctx.buy("SPY", qty, at="close", tag="spy")

    def on_bar(self, ctx, t, bars):
        p = self.params
        if not all(s in bars for s in self.symbols):      # spec 3: act only on complete bars
            return
        self.bar_no += 1
        iso = t.isocalendar()
        week = (iso[0], iso[1])
        prev_week, self.prev_week = self.prev_week, week

        if self.bar_no == 1:                              # spec 3: first complete bar buys SPY
            self.buy_spy(ctx, bars)
            return
        if week == prev_week:                             # not a signal bar
            return

        L = {fol: self.lead_gap(ctx, com, fol) for fol, com in PAIRS.items()}
        held = [f for f in PAIRS if ctx.position(f) > 0]

        if held:
            # spec 3 exit: sell a held follower if L <= 0 or 21 complete bars since entry
            for f in held:
                l = L[f]
                if (l is not None and l <= 0) or self.bar_no - self.entry_bar[f] >= p["max_hold"]:
                    ctx.close(f, at="close", tag="overlay exit")
                    del self.entry_bar[f]
            # spec 3: only when ALL followers are sold, buy SPY
            if not any(ctx.position(f) > 0 for f in PAIRS):
                self.buy_spy(ctx, bars)
            return                                        # no new entry while an overlay was held at bar start

        # spec 3 entry: pairs with L >= gap
        picks = [f for f in PAIRS if L[f] is not None and L[f] >= p["gap"]]
        if not picks:
            return
        if ctx.position("SPY") > 0:
            ctx.close("SPY", at="close", tag="swap out")
        budget = p["buffer"] * ctx.cash / len(picks)
        for f in picks:
            qty = int(budget // bars[f].c)
            if qty > 0:
                ctx.buy(f, qty, at="close", tag="overlay entry")
                self.entry_bar[f] = self.bar_no
