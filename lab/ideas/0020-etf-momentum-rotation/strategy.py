"""
0020 — Monthly cross-asset momentum rotation: top 4 of 20 ETFs by 126-bar return, only if return > 0.
Rebalance on the first bar of each calendar month; all orders fill at the next open. See spec.md.
"""


class Strategy:
    # spec 2: universe
    symbols = ["SPY", "QQQ", "IWM", "EFA", "EEM", "XLK", "XLF", "XLE", "XLV", "XLI", "XLY", "XLP", "XLU",
               "XLB", "VNQ", "TLT", "IEF", "HYG", "GLD", "SLV"]
    timeframe = "1Day"
    warmup_bars = 126          # SPY needs 127 bars before the first call; other symbols are checked individually
    params = dict(lookback=126, top_n=4, min_score=0.0, cash_buffer=0.005, fill="next_open")

    def on_bar(self, ctx, t, bars):
        p = self.params

        # spec 3: rebalance on the first bar of each calendar month (month differs from the previous bar's month).
        # Previous bar = SPY's prior bar (from ctx), so the first call is also judged correctly.
        spy = ctx.history("SPY", 2)
        if len(spy) < 2 or spy[-1].t != t:
            return
        if spy[0].t.month == t.month and spy[0].t.year == t.year:
            return

        # spec 3: score = close_t / close_(t-126) - 1, only symbols with a bar today and >= 127 bars of history
        n = p["lookback"] + 1
        scores = {}
        for sym in self.symbols:
            if sym not in bars:
                continue
            closes = ctx.closes(sym, n)
            if len(closes) == n and closes[0] > 0:
                scores[sym] = closes[-1] / closes[0] - 1

        # spec 3: top 4 by score (ties: higher score, then alphabetical), keep only score > 0
        ranked = sorted(scores, key=lambda s: (-scores[s], s))[:p["top_n"]]
        selected = [s for s in ranked if scores[s] > p["min_score"]]

        # spec 3 / known_bugs #6: every held symbol checked; sell if not selected (incl. missing score)
        held = ctx.positions()
        exit_proceeds = 0.0
        for sym, qty in held.items():
            if sym not in selected:
                px = bars[sym].c if sym in bars else ctx.closes(sym, 1)[-1]
                exit_proceeds += qty * px
                ctx.close(sym, at=p["fill"], tag="rotate out")

        # spec 3 sizing / known_bugs #18: cap buys by cash + exit proceeds - pending buys, with 0.5% buffer
        pending_buys = sum(o.qty * ctx.closes(o.symbol, 1)[-1] for o in ctx.pending() if o.qty > 0)
        available = (ctx.cash + exit_proceeds - pending_buys) * (1 - p["cash_buffer"])
        target = ctx.portfolio_value / p["top_n"]

        # spec 3: buy selected symbols not already held (held + selected are not traded)
        for sym in selected:
            if sym in held or ctx.pending(sym):
                continue
            price = bars[sym].c
            qty = int(min(target, available) // price)
            if qty > 0:
                ctx.buy(sym, qty, at=p["fill"], tag="rotate in")
                available -= qty * price
