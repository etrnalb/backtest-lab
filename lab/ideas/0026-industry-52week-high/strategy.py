"""
0026: 52-week-high nearness across 14 sector/industry ETFs (hold 4, weekly, always invested). See spec.md.
"""


class Strategy:
    # spec 2: SPY is not traded; the engine loads it as the benchmark and it only detects week changes
    symbols = ["XLK", "XLF", "XLE", "XLV", "XLI", "XLY", "XLP", "XLU", "XLB", "SMH", "XBI", "KRE", "XHB", "IYT"]
    timeframe = "1Day"
    warmup_bars = 252
    params = dict(high_window=252, slots=4, exit_rank=7, cash_buffer=0.01, fill="next_open")

    started = False

    def is_signal_bar(self, ctx, bars):
        # spec 3: first call of the test, and every bar whose ISO (year, week) differs from the previous SPY bar's
        if not self.started:
            self.started = True
            return True
        spy = ctx.history("SPY", 2)
        return "SPY" in bars and len(spy) == 2 and spy[-1].t.isocalendar()[:2] != spy[-2].t.isocalendar()[:2]

    def ranking(self, ctx, bars):
        n = self.params["high_window"]
        rows = []
        for sym in self.symbols:
            if sym not in bars:
                continue
            closes = ctx.closes(sym, n)
            if len(closes) < n:                                  # spec 3: eligibility
                continue
            score = closes[-1] / max(closes)                     # spec 3: nearness to the 252-close high
            ret = closes[-1] / closes[0] - 1                     # spec 3: first tie-break
            rows.append((-score, -ret, sym))                     # then alphabetical; unrounded
        return [row[2] for row in sorted(rows)]

    def on_bar(self, ctx, t, bars):
        if not self.is_signal_bar(ctx, bars):
            return
        p = self.params
        held = ctx.positions()
        ranked = self.ranking(ctx, bars)
        rank = {sym: i for i, sym in enumerate(ranked, start=1)}

        # spec 3: sell all if rank worse than 7, or has a bar but is not eligible; no bar = keep, no order
        selling = []
        for sym in held:
            if sym in bars and not ctx.pending(sym) and (sym not in rank or rank[sym] > p["exit_rank"]):
                selling.append(sym)

        # spec 3: free slots, counted before the new exit orders are placed
        waiting_buys = [o for o in ctx.pending() if o.qty > 0]
        free = p["slots"] - (len(held) - len(selling)) - len(waiting_buys)

        # spec 3: sizing budget with 1% cash buffer
        proceeds = sum(held[sym] * bars[sym].c for sym in selling)
        committed = sum(o.qty * ctx.closes(o.symbol, 1)[-1] for o in waiting_buys)
        budget = max(0.0, (1 - p["cash_buffer"]) * (ctx.cash + proceeds) - committed)

        for sym in selling:
            ctx.close(sym, at=p["fill"], tag="rank exit")

        if free <= 0:
            return
        # spec 3: best-ranked symbols not held (so nothing sold now is rebought) and with no pending order
        entries = [sym for sym in ranked if sym not in held and not ctx.pending(sym)][:free]
        for sym in entries:
            dollars = min(ctx.portfolio_value / p["slots"], budget)
            qty = int(dollars // bars[sym].c)
            if qty > 0:
                ctx.buy(sym, qty, at=p["fill"], tag="high entry")
                budget -= qty * bars[sym].c
