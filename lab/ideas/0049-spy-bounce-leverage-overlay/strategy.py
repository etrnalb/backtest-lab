"""
0049 - SPY core, switch to SSO (2x) during oversold bounces. Rules: spec.md.
Daily bars, market-on-close fills (spec 5). Signals come from SPY only.
"""


def wilder_rsi(closes, n=2):
    # spec 3: seed = simple mean of the first n gains/losses, then Wilder smoothing
    if len(closes) < n + 1:
        return None
    gains = [max(b - a, 0.0) for a, b in zip(closes[:-1], closes[1:])]
    losses = [max(a - b, 0.0) for a, b in zip(closes[:-1], closes[1:])]
    ag, al = sum(gains[:n]) / n, sum(losses[:n]) / n
    for g, l in zip(gains[n:], losses[n:]):
        ag, al = (ag * (n - 1) + g) / n, (al * (n - 1) + l) / n
    return 100.0 if al == 0 else 100 - 100 / (1 + ag / al)


class Strategy:
    symbols = ["SPY", "SSO"]  # spec 2: this order
    timeframe = "1Day"
    warmup_bars = 200
    params = dict(rsi_period=2, rsi_window=60, rsi_below=10, trend_sma=200, exit_sma=5, cash_use=0.998)

    def on_bar(self, ctx, t, bars):
        p = self.params
        if "SPY" not in bars or "SSO" not in bars:  # spec 3: both must have a bar
            return

        # spec 3: signals use SPY closes up to and including today
        closes = ctx.closes("SPY", p["trend_sma"])
        if len(closes) < p["trend_sma"]:
            return
        close = closes[-1]
        rsi = wilder_rsi(closes[-p["rsi_window"]:], p["rsi_period"])
        entry = rsi < p["rsi_below"] and close > sum(closes) / p["trend_sma"]
        exit_ = close > sum(closes[-p["exit_sma"]:]) / p["exit_sma"]

        # spec 3: state = what is held; at most one switch per bar
        held = ctx.positions()
        if not held:  # FLAT
            self.buy_all(ctx, bars, "SSO" if entry else "SPY", "start")
        elif "SPY" in held and entry:  # CORE -> OVERLAY
            ctx.close("SPY", at="close", tag="to overlay")
            self.buy_all(ctx, bars, "SSO", "overlay")
        elif "SSO" in held and exit_:  # OVERLAY -> CORE
            ctx.close("SSO", at="close", tag="overlay exit")
            self.buy_all(ctx, bars, "SPY", "core")

    def buy_all(self, ctx, bars, sym, tag):
        # spec 3: sized after the sell has filled, from cash; market-on-close
        qty = int(self.params["cash_use"] * ctx.cash // bars[sym].c)
        if qty > 0:
            ctx.buy(sym, qty, at="close", tag=tag)
