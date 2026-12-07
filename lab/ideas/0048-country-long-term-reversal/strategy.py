"""
0048: long-term reversal across country ETFs. Each month, own the 5 worst 756-day performers (see spec.md).
Daily bars, signal at the close, fills at the next open.
"""


class Strategy:
    # spec 2: symbol order; SPY is calendar/benchmark only
    symbols = ["SPY", "EWA", "EWC", "EWD", "EWG", "EWH", "EWI", "EWJ", "EWL", "EWN", "EWP", "EWQ", "EWS", "EWT",
               "EWU", "EWW", "EWY", "EWZ", "FXI"]
    timeframe = "1Day"
    warmup_bars = 757
    params = dict(lookback=756, slots=5, min_eligible=12, invest=0.90)

    def __init__(self):
        self.first_signal_done = False

    def on_bar(self, ctx, t, bars):
        p = self.params
        # spec 3: no SPY bar, do nothing
        if "SPY" not in bars:
            return

        # spec 3: signal on the first call, then on each SPY bar that starts a new calendar month
        if self.first_signal_done:
            prev, cur = ctx.history("SPY", 2)
            if (prev.t.year, prev.t.month) == (cur.t.year, cur.t.month):
                return
        self.first_signal_done = True

        # spec 3: skip the month if any order is pending or any held ETF has no bar
        held = ctx.positions()
        if ctx.pending() or any(sym not in bars for sym in held):
            return

        # spec 3: eligible = bar at t and 757 own bars; ret over 756 bars
        need = p["lookback"] + 1
        ranked = []
        for sym in self.symbols:
            if sym == "SPY" or sym not in bars:
                continue
            closes = ctx.closes(sym, need)
            if len(closes) == need:
                ranked.append((closes[-1] / closes[0] - 1, sym))
        if len(ranked) < p["min_eligible"]:
            return

        # spec 3: lowest return first, ties alphabetical
        targets = [sym for _, sym in sorted(ranked)[:p["slots"]]]

        # spec 3: size from cash plus the value of everything sold on this bar, with a 10% buffer
        proceeds = ctx.cash + sum(qty * bars[sym].c for sym, qty in held.items())

        # spec 3: full refresh, all sells placed before the buys (both fill at the next open)
        for sym in held:
            ctx.close(sym, tag="monthly sell")
        for sym in targets:
            qty = int(p["invest"] * proceeds / p["slots"] // bars[sym].c)
            if qty > 0:
                ctx.buy(sym, qty, tag="reversal buy")
