"""
0075 - Sector breadth gate: hold SPY while most of 9 sectors are above their own 100-day mean (lagged one bar),
else hold IEF. Weekly check, hysteresis (ON >= 6, OFF <= 3). Market-on-close fills (spec 3, 5).
"""
import math


class Strategy:
    symbols = ["SPY", "IEF", "XLK", "XLF", "XLE", "XLV", "XLI", "XLY", "XLP", "XLU", "XLB"]   # spec 2
    sectors = symbols[2:]
    timeframe = "1Day"
    warmup_bars = 0                                  # spec 2
    params = dict(lookback=100, on_at=6, off_at=3, first_on_at=5, buffer=0.998)

    def __init__(self):
        self.last_week = None        # ISO (year, week) of the previous complete bar
        self.state = None            # "ON" / "OFF" / None until first valid signal

    def on_bar(self, ctx, t, bars):
        p = self.params
        # spec 3: act only on complete bars (all 11 symbols have a bar); otherwise change no state
        if any(s not in bars for s in self.symbols):
            return

        iso = t.isocalendar()
        week = (iso[0], iso[1])
        is_signal_bar = self.last_week is None or week != self.last_week
        self.last_week = week
        if not is_signal_bar:
            return

        # spec 3: per sector, 101 bars, drop current bar -> 100 closes; Above = last > mean
        n_above = 0
        for sym in self.sectors:
            h = ctx.history(sym, p["lookback"] + 1)
            if len(h) < p["lookback"] + 1:
                return                               # any invalid sector: do nothing on this bar
            closes = [b.c for b in h[:-1]]
            if closes[-1] > sum(closes) / len(closes):
                n_above += 1

        # spec 3: state with hysteresis
        if self.state is None:
            self.state = "ON" if n_above >= p["first_on_at"] else "OFF"
        elif n_above >= p["on_at"]:
            self.state = "ON"
        elif n_above <= p["off_at"]:
            self.state = "OFF"

        target = "SPY" if self.state == "ON" else "IEF"
        held = ctx.positions()
        if target in held:
            return                                   # already held: nothing
        for sym in list(held):                       # sell the held symbol at this close
            ctx.close(sym, at="close", tag="breadth switch")
        qty = math.floor(p["buffer"] * ctx.cash / bars[target].c)   # cash after the sell
        if qty > 0:
            ctx.buy(target, qty, at="close", tag="breadth " + self.state)
