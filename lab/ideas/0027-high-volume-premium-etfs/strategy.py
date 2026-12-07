"""
0027: high-volume return premium on 19 US equity ETFs (buy volume spikes, hold 20 days). See spec.md.
"""


class Strategy:
    # spec 2
    symbols = ["SPY", "QQQ", "IWM", "DIA", "MDY", "XLK", "XLF", "XLE", "XLV", "XLI", "XLY", "XLP", "XLU",
               "XLB", "SMH", "XBI", "KRE", "XHB", "IYT"]
    timeframe = "1Day"
    warmup_bars = 60
    params = dict(vol_window=50, top_n=5, hold_bars=20, slots=5)  # spec 4

    def init(self, ctx):
        self.fill_t = {}  # symbol -> time of the position's fill bar

    def on_bar(self, ctx, t, bars):
        p = self.params
        held = ctx.positions()

        # spec 3: age state is deleted when the position closes, created at each new fill
        self.fill_t = {s: ft for s, ft in self.fill_t.items() if s in held}
        for sym in held:
            if sym not in self.fill_t:
                self.fill_t[sym] = ctx.history(sym, 1)[-1].t

        # spec 3: exits first; age = own bars after the fill bar; sell at next open when age >= 19
        selling = []
        for sym in held:
            if sym not in bars or ctx.pending(sym):
                continue
            age = sum(b.t > self.fill_t[sym] for b in ctx.history(sym, p["hold_bars"]))
            if age >= p["hold_bars"] - 1:
                ctx.close(sym, at="next_open", tag="time exit")
                selling.append(sym)

        # spec 3: free slots
        pending_buys = [o for o in ctx.pending() if o.qty > 0]
        free = p["slots"] - len(held) + len(selling) - len(pending_buys)
        if free <= 0:
            return

        # spec 3: signal = fewer than 5 of the previous 49 volumes are >= today's
        cands = []
        for sym in self.symbols:
            if sym not in bars or sym in held or ctx.pending(sym):
                continue
            vols = [b.v for b in ctx.history(sym, p["vol_window"])]
            if len(vols) < p["vol_window"]:
                continue
            prev, v = vols[:-1], vols[-1]
            if v > 0 and sum(x >= v for x in prev) < p["top_n"]:
                cands.append((v / (sum(prev) / len(prev)), sym))
        cands.sort(key=lambda c: (-c[0], c[1]))  # spec 3: highest relative volume first, ties alphabetical

        # spec 3: sizing with a 1% cash buffer
        sold_value = sum(held[s] * bars[s].c for s in selling)
        pending_value = sum(o.qty * ctx.closes(o.symbol, 1)[-1] for o in pending_buys)
        budget = max(0.0, 0.99 * (ctx.cash + sold_value) - pending_value)
        slot_size = ctx.portfolio_value / p["slots"]
        for _, sym in cands[:free]:
            price = bars[sym].c
            qty = int(min(slot_size, budget) // price)
            if qty > 0:
                ctx.buy(sym, qty, at="next_open", tag="volume spike")  # spec 5
                budget -= qty * price
