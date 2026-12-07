"""
0098 - Weekend volatility decay: hold SVXY from the Friday close to the next processed close (market-on-close both ways).
"""


class Strategy:
    # SPY first: the engine's warmup check uses symbols[0]. SPY is calendar only, never traded.
    symbols = ["SPY", "SVXY"]
    timeframe = "1Day"
    warmup_bars = 1
    params = dict(size=0.10, entry_weekday=4)

    def on_bar(self, ctx, t, bars):
        p = self.params
        # spec 3: processed bar = SPY and SVXY both have a bar (known_bugs #13: SVXY missing before 2011-10-04)
        if "SVXY" not in bars or "SPY" not in bars:
            return
        px = bars["SVXY"].c

        # spec 3 exit: MOC on the next processed bar after entry (age 1). The entry fills at its own close,
        # so any position seen at the start of on_bar was opened on an earlier bar. Checked every bar (#6).
        if ctx.position("SVXY") != 0:
            ctx.close("SVXY", at="close", tag="weekend exit")
            return  # max 1 position; no new entry on the exit bar

        # spec 3 entry: Friday bar (weekday known at t, no look-ahead); holiday Friday = no entry
        if t.weekday() != p["entry_weekday"] or px <= 0:
            return
        # spec 3: qty = floor(0.10 * portfolio_value / close); MOC, so no overnight gap (#21); no leverage (#18)
        qty = int(p["size"] * ctx.portfolio_value // px)
        if qty > 0:
            ctx.buy("SVXY", qty, at="close", tag="weekend entry")
