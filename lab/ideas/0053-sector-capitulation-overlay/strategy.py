"""
0053 - SPY core, swap into sector/industry ETFs after a high-volume capitulation day.
Rules: spec.md in this folder. All orders are market-on-close (spec 5); the signal is lagged one bar.
"""
from math import floor
from statistics import pstdev

CORE = "SPY"


class Strategy:
    # spec 2: order matters (SPY first); SPY is core/benchmark and never a candidate
    symbols = ["SPY", "XLK", "XLF", "XLE", "XLV", "XLI", "XLY", "XLP", "XLU", "XLB", "SMH", "XBI", "KRE",
               "XHB", "IYT"]
    timeframe = "1Day"
    warmup_bars = 65
    params = dict(move_sd=2.0, volume_mult=2.0, hold_bars=10, max_names=4,
                  sd_lookback=60, volume_lookback=50, cash_use=0.998)

    def init(self, ctx):
        self.started = False
        self.in_episode = False
        self.bars_since_entry = 0
        self.late_exits = set()   # picks that had no bar on their exit bar

    def on_bar(self, ctx, t, bars):
        # spec 3: a pick with no bar on the exit bar is sold on its next bar
        for sym in sorted(self.late_exits):
            if sym in bars:
                ctx.close(sym, at="close", tag="late exit")
                self.late_exits.discard(sym)

        if CORE not in bars:   # spec 3: act only on bars where SPY has a bar
            return

        first_call = not self.started
        self.started = True

        if self.in_episode:
            # spec 3: signals during an episode are ignored; exit on the 10th SPY bar after entry,
            # and no new entry on the exit bar
            self.bars_since_entry += 1
            if self.bars_since_entry == self.params["hold_bars"]:
                self.exit_episode(ctx, bars)
            return

        picks = self.signals(ctx, bars)[:self.params["max_names"]]
        if picks:
            self.enter_episode(ctx, bars, picks)
        elif first_call:   # spec 3: first call without a signal buys SPY
            self.buy_core(ctx, bars)

    def signals(self, ctx, bars):
        """Candidates signalling on their previous bar, most negative r_s / sd first (tie: alphabetical)."""
        p = self.params
        # spec 3: 62 bars before t (signal day s, the 60 returns before s, one more close) plus t itself
        need = p["sd_lookback"] + 3
        found = []
        for sym in self.symbols:
            if sym == CORE or sym not in bars:
                continue
            hist = ctx.history(sym, need)
            if len(hist) < need:
                continue
            past, signal_day = hist[:-2], hist[-2]   # past ends at bar s-1
            returns = [b.c / a.c - 1 for a, b in zip(past[:-1], past[1:])]   # returns of bars s-60 ... s-1
            sd = pstdev(returns)
            volumes = [b.v for b in past[-p["volume_lookback"]:]]            # bars s-50 ... s-1
            avgvol = sum(volumes) / len(volumes)
            r_s = signal_day.c / past[-1].c - 1
            # spec 3: large down move AND heavy volume
            if sd > 0 and r_s <= -p["move_sd"] * sd and signal_day.v >= p["volume_mult"] * avgvol:
                found.append((r_s / sd, sym))
        return [sym for _, sym in sorted(found)]

    def enter_episode(self, ctx, bars, picks):
        if ctx.position(CORE):
            ctx.close(CORE, at="close", tag="sell core")   # spec 3: sell all SPY
        budget = self.params["cash_use"] * ctx.cash
        n = len(picks)
        weight = 1 / max(n, 2)
        for sym in picks:
            ctx.buy(sym, floor(budget * weight / bars[sym].c), at="close", tag="capitulation buy")
        if n == 1:   # spec 3: a single pick leaves half in SPY
            ctx.buy(CORE, floor(budget * 0.5 / bars[CORE].c), at="close", tag="half core")
        self.in_episode = True
        self.bars_since_entry = 0

    def exit_episode(self, ctx, bars):
        # spec 3: sell everything (picks and any SPY), then buy SPY with the cash available now
        for sym in ctx.positions():
            if sym in bars:
                ctx.close(sym, at="close", tag="episode exit")
            else:
                self.late_exits.add(sym)
        self.buy_core(ctx, bars)
        self.in_episode = False

    def buy_core(self, ctx, bars):
        qty = floor(self.params["cash_use"] * ctx.cash / bars[CORE].c)
        if qty > 0:
            ctx.buy(CORE, qty, at="close", tag="buy core")
