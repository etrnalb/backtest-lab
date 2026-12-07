"""
0080 - Breadth washout swap. Core SPY; after >= 8 of 9 SPDR sectors close <= -1.5% on the prior day,
swap SPY into 50/50 QQQ + IWM for 5 complete bars. All orders market-on-close (at="close").
"""


class Strategy:
    symbols = ["SPY", "QQQ", "IWM", "XLK", "XLF", "XLE", "XLV", "XLI", "XLY", "XLP", "XLU", "XLB"]
    SECTORS = symbols[3:]
    timeframe = "1Day"
    warmup_bars = 0                      # spec 2
    params = dict(drop=-0.015, min_count=8, hold=5, buffer=0.998)

    def __init__(self):
        self.n = 0                       # complete bars seen
        self.entry_n = None              # bar number of the overlay entry
        self.started = False

    def on_bar(self, ctx, t, bars):
        p = self.params
        # spec 3: act only on complete bars (all 12 symbols present)
        if any(s not in bars for s in self.symbols):
            return
        self.n += 1
        px = {s: bars[s].c for s in self.symbols}

        # spec 3: first complete bar, buy SPY
        if not self.started:
            self.started = True
            qty = int(p["buffer"] * ctx.cash // px["SPY"])
            if qty > 0:
                ctx.buy("SPY", qty, at="close", tag="core buy")

        # spec 3 exit: close of the 5th complete bar after the entry bar (checked every bar, bug #6)
        held = ctx.positions()
        if self.entry_n is not None:
            if self.n - self.entry_n >= p["hold"]:
                for s in ("QQQ", "IWM"):
                    if ctx.position(s):
                        ctx.close(s, at="close", tag="overlay exit")
                self.entry_n = None
                qty = int(p["buffer"] * ctx.cash // px["SPY"])
                if qty > 0:
                    ctx.buy("SPY", qty, at="close", tag="core rebuy")
            return                       # signals during an overlay (and on its exit bar) are ignored

        if not ctx.position("SPY") or self.n < 3:
            return

        # spec 3 signal: prior complete bar d vs the one before it (excludes the current bar)
        w = 0
        for s in self.SECTORS:
            h = ctx.closes(s, 3)         # [d-1, d, current]
            if len(h) < 3:
                return
            if h[1] / h[0] - 1 <= p["drop"]:
                w += 1
        if w < p["min_count"]:
            return

        # spec 3 entry: sell all SPY, then split cash 50/50 into QQQ and IWM at this close
        ctx.close("SPY", at="close", tag="swap out")
        v = ctx.cash
        for s in ("QQQ", "IWM"):
            qty = int(0.5 * p["buffer"] * v // px[s])
            if qty > 0:
                ctx.buy(s, qty, at="close", tag="overlay buy")
        self.entry_n = self.n
