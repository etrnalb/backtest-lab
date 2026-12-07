"""
0071 - Speculation gauge: half SPY always; other half SSO when 2x-ETF dollar volume (relative to 1x) is at or below its
one-year median, IEF when above. Weekly check, market-on-close fills (spec 3).
"""

ON, OFF, NEUTRAL = "ON", "OFF", "NEUTRAL"


class Strategy:
    symbols = ["SPY", "SSO", "IEF", "QQQ", "QLD"]
    timeframe = "1Day"
    warmup_bars = 0
    params = dict(window=21, hist=273, buffer=0.998)

    def __init__(self):
        self.prev_week = None      # ISO (year, week) of the previous complete bar
        self.prev_year = None      # calendar year of the previous signal bar
        self.state = None          # None until the first signal bar

    # spec 3: gauge on a signal bar
    def gauge_state(self, ctx):
        p = self.params
        h = {s: ctx.history(s, p["hist"]) for s in ("SSO", "QLD", "SPY", "QQQ")}
        if any(len(x) != p["hist"] for x in h.values()):
            return NEUTRAL
        h = {s: x[:-1] for s, x in h.items()}               # drop the current bar -> 272 bars
        dates = [b.t for b in h["SPY"]]
        if any([b.t for b in x] != dates for x in h.values()):
            return NEUTRAL
        num = [a.c * a.v + b.c * b.v for a, b in zip(h["SSO"], h["QLD"])]
        den = [a.c * a.v + b.c * b.v for a, b in zip(h["SPY"], h["QQQ"])]
        w = p["window"]
        gs = []
        for i in range(w - 1, len(num)):
            d = sum(den[i - w + 1:i + 1])
            if d <= 0:
                return NEUTRAL
            gs.append(sum(num[i - w + 1:i + 1]) / d)
        s = sorted(gs)
        n = len(s)
        median = s[n // 2] if n % 2 else (s[n // 2 - 1] + s[n // 2]) / 2
        return ON if gs[-1] <= median else OFF

    def on_bar(self, ctx, t, bars):
        # spec 3: act only on complete bars; otherwise change no state
        if any(s not in bars for s in self.symbols):
            return
        iso = t.isocalendar()
        week = (iso[0], iso[1])
        is_signal = self.state is None or week != self.prev_week
        self.prev_week = week
        if not is_signal:
            return

        new = self.gauge_state(ctx)
        old = self.state
        year_reset = self.prev_year is None or t.year != self.prev_year
        self.prev_year = t.year
        self.state = new
        buf = self.params["buffer"]

        neutral_change = old is None or ((old == NEUTRAL) != (new == NEUTRAL))
        if neutral_change or year_reset:
            # spec 3: full reset - sell everything, then buy the state's holdings
            for sym in list(ctx.positions()):
                ctx.close(sym, at="close", tag="reset sell")
            if new == NEUTRAL:
                qty = int(buf * ctx.cash // bars["SPY"].c)
                if qty > 0:
                    ctx.buy("SPY", qty, at="close", tag="spy all")
            else:
                B = buf * ctx.cash / 2                      # measured once after the sells
                second = "SSO" if new == ON else "IEF"
                for sym in ("SPY", second):
                    qty = int(B // bars[sym].c)
                    if qty > 0:
                        ctx.buy(sym, qty, at="close", tag="reset buy")
        elif new != old:
            # spec 3: ON <-> OFF flip: swap the second half only
            gone, come = ("IEF", "SSO") if new == ON else ("SSO", "IEF")
            ctx.close(gone, at="close", tag="flip sell")
            qty = int(buf * ctx.cash // bars[come].c)
            if qty > 0:
                ctx.buy(come, qty, at="close", tag="flip buy")
