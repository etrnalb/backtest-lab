"""
0054 - SPY core, switch to SSO (2x) for 10 SPY bars after a volatility spike has peaked (see spec.md).

VIXY is a signal only and is never traded. All orders are market-on-close; the VIXY signal is lagged one bar.
All VIXY tests are ratios against its own averages, so adjusted price levels do not matter.
"""
import math


class Strategy:
    symbols = ["SPY", "SSO", "VIXY"]
    timeframe = "1Day"
    warmup_bars = 0                      # spec 2: hold SPY until VIXY has enough bars
    params = dict(spike_ratio=1.15, spike_avg=20, calm_avg=5, hold=10, spike_memory=10, min_history=30)

    entry_t = None                       # time of the SSO entry bar while the overlay is on
    last_exit_t = None                   # time of the last overlay exit bar

    def on_bar(self, ctx, t, bars):
        # spec 3: act only on bars where both SPY and SSO have a bar
        if "SPY" not in bars or "SSO" not in bars:
            return

        # spec 3: exit on the 10th SPY bar after the SSO entry bar, back into SPY; no re-entry on this bar
        if ctx.position("SSO"):
            hold = self.params["hold"]
            held_bars = sum(1 for b in ctx.history("SPY", hold + 1) if b.t > self.entry_t)
            if held_bars >= hold:
                self.switch(ctx, bars, "SSO", "SPY", "overlay exit")
                self.entry_t = None
                self.last_exit_t = t
            return                       # spec 3: ENTRY while in SSO is ignored

        entry = self.entry_signal(ctx, bars)
        if ctx.position("SPY"):
            if entry:                    # spec 3: holding SPY and ENTRY -> sell SPY, buy SSO
                self.switch(ctx, bars, "SPY", "SSO", "overlay entry")
                self.entry_t = t
        else:                            # spec 3: first call -> SSO if ENTRY, else SPY
            symbol = "SSO" if entry else "SPY"
            self.buy_all(ctx, bars, symbol, "first buy")
            if entry:
                self.entry_t = t

    def entry_signal(self, ctx, bars):
        p = self.params
        # spec 3: needs a VIXY bar at t and at least 30 VIXY bars before t
        if "VIXY" not in bars:
            return False
        history = ctx.history("VIXY", p["min_history"] + 1)
        if len(history) < p["min_history"] + 1:
            return False

        past = history[:-1]              # spec 3: ends at s, the previous VIXY bar
        closes = [b.c for b in past]

        # spec 3: close_s below the mean of the 5 closes ending at s
        calm = closes[-p["calm_avg"]:]
        if not closes[-1] < sum(calm) / len(calm):
            return False

        # spec 3: a spike on any of the 10 bars ending at s, dated after the last overlay exit bar
        for i in range(len(past) - p["spike_memory"], len(past)):
            if self.last_exit_t is not None and past[i].t <= self.last_exit_t:
                continue
            window = closes[i - p["spike_avg"] + 1: i + 1]
            if closes[i] > p["spike_ratio"] * sum(window) / len(window):
                return True
        return False

    def switch(self, ctx, bars, old, new, tag):
        ctx.sell(old, ctx.position(old), at="close", tag=tag)
        self.buy_all(ctx, bars, new, tag)

    def buy_all(self, ctx, bars, symbol, tag):
        # spec 3: size from cash after the sell has filled, at this bar's close
        qty = math.floor(0.998 * ctx.cash / bars[symbol].c)
        if qty > 0:
            ctx.buy(symbol, qty, at="close", tag=tag)
