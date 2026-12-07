"""
0034 - Overnight reversal after a weak close: buy index ETFs at the close, sell at the next open.
Rules: spec.md in this folder. Fill rules: top of tools/local_engine.py.
"""


class Strategy:
    symbols = ["SPY", "QQQ", "IWM", "DIA", "MDY"]  # spec 2: order matters
    timeframe = "1Day"
    warmup_bars = 5
    params = dict(ibs_max=0.2, slots=5, buffer=0.98)

    def on_bar(self, ctx, t, bars):
        p = self.params
        if "SPY" not in bars:  # spec 3: no SPY bar, do nothing
            return

        # spec 3: portfolio value read once, before the first order of the bar
        size = p["buffer"] * ctx.portfolio_value / p["slots"]

        for sym in self.symbols:
            # spec 3: eligible = bar at t, at least 2 bars, no position, no pending order
            if sym not in bars or ctx.position(sym) or ctx.pending(sym):
                continue
            closes = ctx.closes(sym, 2)
            if len(closes) < 2:
                continue

            bar = bars[sym]
            if bar.h == bar.l:  # spec 3: no signal
                continue
            ibs = (bar.c - bar.l) / (bar.h - bar.l)
            if ibs > p["ibs_max"] or bar.c >= closes[0]:  # spec 3: IBS <= 0.2 and a down close
                continue

            qty = int(size // bar.c)
            if qty > 0:
                ctx.buy(sym, qty, at="close", tag="weak close buy")      # spec 3/5: market-on-close
                ctx.sell(sym, qty, at="next_open", tag="overnight exit")  # spec 3: only exit
