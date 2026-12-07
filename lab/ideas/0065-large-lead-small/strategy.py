"""
0065 - Large caps lead small caps: hold UWM (2x small caps) for a week after the S&P 500 rose.
Rules: spec.md in this folder. SPY is signal and benchmark only (never traded).
"""
import math


class Strategy:
    symbols = ["SPY", "UWM"]            # spec 2: order matters
    timeframe = "1Day"
    warmup_bars = 0
    params = dict(lookback=5, threshold=0.0, cash_frac=0.998)

    def __init__(self):
        self.prev_week = None           # ISO (year, week) of the previous complete bar

    def on_bar(self, ctx, t, bars):
        p = self.params

        # spec 3: act only on complete bars; otherwise change no state
        if "SPY" not in bars or "UWM" not in bars:
            return

        # spec 3: signal bar = first complete bar of the test, or ISO week changed since the previous complete bar
        week = tuple(t.isocalendar())[:2]
        signal_bar = week != self.prev_week
        self.prev_week = week
        if not signal_bar:
            return

        # spec 3: 5-day SPY return ending the PREVIOUS bar; short history or m <= 0 means cash
        n = p["lookback"] + 2
        c = ctx.closes("SPY", n)
        want_uwm = len(c) == n and c[-2] / c[0] - 1 > p["threshold"]

        held = ctx.position("UWM")
        if want_uwm and not held:
            # spec 3 / 5: market-on-close buy sized from available cash; no resizing while held
            qty = math.floor(p["cash_frac"] * ctx.cash / bars["UWM"].c)
            if qty > 0:
                ctx.buy("UWM", qty, at="close", tag="lead-lag buy")
        elif not want_uwm and held:
            # spec 3 / 5: sell all, market-on-close
            ctx.close("UWM", at="close", tag="lead-lag exit")
