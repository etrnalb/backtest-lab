"""
0022 - Credit risk-on gate: hold SPY/QQQ/IWM (1/3 each) only while HYG/IEF is above its 50-day average
(2-bar confirmation). HYG and IEF are signal-only. Fills at the next open.
"""

TRADED = ["SPY", "QQQ", "IWM"]


class Strategy:
    symbols = ["SPY", "QQQ", "IWM", "HYG", "IEF"]     # SPY first: engine warmup counts its bars
    timeframe = "1Day"
    warmup_bars = 60
    params = dict(ma_len=50, confirm=2, slots=3, cash_buffer=0.01, fill="next_open")

    def __init__(self):
        self.state = None                               # None until the first test applies (spec 3)

    def ratio_series(self, ctx, n):
        """R = HYG close / IEF close on common dates, last n values (oldest first)."""
        hyg = {b.t: b.c for b in ctx.history("HYG", n + 10)}
        ief = {b.t: b.c for b in ctx.history("IEF", n + 10)}
        common = sorted(set(hyg) & set(ief))[-n:]
        return [hyg[d] / ief[d] for d in common]

    def on_bar(self, ctx, t, bars):
        p = self.params
        n, k = p["ma_len"], p["confirm"]

        # spec 3: evaluate the ratio vs its 50-bar mean (including t) on bars t and t-1
        if "HYG" in bars and "IEF" in bars:
            r = self.ratio_series(ctx, n + k - 1)
            if len(r) == n + k - 1:
                diffs = []
                for j in range(k):                     # j=0 -> bar t, j=1 -> bar t-1
                    end = len(r) - j
                    window = r[end - n:end]
                    diffs.append(r[end - 1] - sum(window) / n)
                prev = self.state
                if all(d > 0 for d in diffs):
                    self.state = "on"
                elif all(d < 0 for d in diffs):
                    self.state = "off"
                # spec 3: transition to risk-on -> buy each at portfolio_value/3, capped by cash (known_bugs #18)
                if self.state == "on" and prev != "on":
                    self.buy_all(ctx, bars)

        # spec 3: reconcile every bar - anything held (or waiting to be bought) while not risk-on is closed
        if self.state != "on":
            for sym in TRADED:
                orders = ctx.pending(sym)
                if ctx.position(sym) > 0:
                    if not any(o.qty < 0 for o in orders):
                        ctx.close(sym, at=p["fill"], tag="risk-off exit")
                elif orders:
                    ctx.cancel(sym)

    def buy_all(self, ctx, bars):
        p = self.params
        slot = ctx.portfolio_value / p["slots"]
        # available cash = cash + pending sell proceeds - pending buys, minus a buffer for gap/slippage
        avail = ctx.cash
        for o in ctx.pending():
            bar = bars.get(o.symbol)
            if o.kind == "market" and bar is not None:
                avail -= o.qty * bar.c
        avail *= 1 - p["cash_buffer"]
        for sym in TRADED:
            if sym not in bars or ctx.position(sym) or ctx.pending(sym):
                continue
            px = bars[sym].c
            qty = min(int(slot // px), int(max(avail, 0.0) // px))
            if qty > 0:
                ctx.buy(sym, qty, at=p["fill"], tag="risk-on buy")
                avail -= qty * px
