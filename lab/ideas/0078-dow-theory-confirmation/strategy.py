"""
0078 Dow theory confirmation: BULL = 100% SPY, BEAR = 100% IEF.
DIA and IYT both make a new 63-close high within 21 bars -> BULL; both make a new 63-close low -> BEAR.
All orders are market-on-close (at="close"); signals use only bars before the current bar (spec 3).
"""


class Strategy:
    symbols = ["SPY", "IEF", "DIA", "IYT"]          # spec 2 order (SPY first: the engine's warmup uses symbols[0])
    timeframe = "1Day"
    warmup_bars = 0                                  # spec 2
    params = dict(window=63, confirm=21, sma=200, buffer=0.998)

    def init(self, ctx):
        self.k = 0
        self.last_high = {"DIA": None, "IYT": None}
        self.last_low = {"DIA": None, "IYT": None}
        self.state = None                            # "BULL" / "BEAR"

    def on_bar(self, ctx, t, bars):
        p = self.params
        # spec 3: act only on complete bars (all 4 symbols traded)
        if not all(s in bars for s in self.symbols):
            return
        self.k += 1                                  # spec 3: k +1 per complete bar processed
        k = self.k

        # spec 3: events on the previous close vs the 63 closes before it (current bar dropped)
        high_ev, low_ev, valid = {}, {}, True
        for s in ("DIA", "IYT"):
            h = ctx.history(s, p["window"] + 2)
            if len(h) != p["window"] + 2:
                valid = False
                break
            h = [b.c for b in h[:-1]]                # drop current bar -> 64 closes
            price, prior = h[-1], h[:-1]             # prior = 63 closes before P
            high_ev[s] = price > max(prior)
            low_ev[s] = price < min(prior)
        if not valid:
            return                                   # spec 3: valid only with 65 bars, else skip
        for s in ("DIA", "IYT"):                     # update state variables once per bar
            if high_ev[s]:
                self.last_high[s] = k
            if low_ev[s]:
                self.last_low[s] = k

        # spec 3: initial state from SPY's last 200 closes (current bar dropped)
        if self.state is None:
            spy = ctx.history("SPY", p["sma"] + 1)
            if len(spy) != p["sma"] + 1:
                return
            c = [b.c for b in spy[:-1]]
            self.state = "BULL" if c[-1] > sum(c) / p["sma"] else "BEAR"

        # spec 3: confirmation = at least one event on this bar AND both within the last 21 bars
        def confirmed(ev, last):
            if not any(ev.values()):
                return False
            return all(last[s] is not None and k - last[s] <= p["confirm"] - 1 for s in ("DIA", "IYT"))

        bull = confirmed(high_ev, self.last_high)
        bear = confirmed(low_ev, self.last_low)
        if bull and not bear:
            self.state = "BULL"
        elif bear and not bull:
            self.state = "BEAR"                      # both on one bar: ignore

        # spec 3: holding
        target = "SPY" if self.state == "BULL" else "IEF"
        held = ctx.positions()
        for sym in list(held):
            if sym != target:
                ctx.close(sym, at="close", tag="switch")
        if ctx.position(target) == 0:
            qty = int(p["buffer"] * ctx.cash / bars[target].c)
            if qty > 0:
                ctx.buy(target, qty, at="close", tag="hold " + target)
