"""
0021 — Weekly sector laggard reversal (buy 2 worst of 9 sectors, uptrend only).
Spec: lab/ideas/0021-sector-weekly-reversal/spec.md. Fills at the next bar's open.
"""

SECTORS = ["XLB", "XLE", "XLF", "XLI", "XLK", "XLP", "XLU", "XLV", "XLY"]


class Strategy:
    # SPY first: the engine's warmup gate uses symbols[0]; SPY is read for the filter only, never traded (spec 2)
    symbols = ["SPY"] + SECTORS
    timeframe = "1Day"
    warmup_bars = 200
    params = dict(lookback=5, picks=2, spy_sma=200, max_age=7, buffer=0.005, fill="next_open")

    def init(self, ctx):
        self.bar_no = 0          # count of on_bar calls (trading bars)
        self.entry_bar = {}      # sym -> bar_no of the bar whose open filled the entry

    def on_bar(self, ctx, t, bars):
        p = self.params
        self.bar_no += 1
        held = ctx.positions()

        # track position age (age 0 on the fill bar)
        for sym in list(self.entry_bar):
            if sym not in held:
                del self.entry_bar[sym]
        for sym in held:
            self.entry_bar.setdefault(sym, self.bar_no)

        # spec 3: signal day = first bar of each ISO week (ISO week differs from the previous SPY bar's)
        signal = False
        if "SPY" in bars:
            spy_hist = ctx.history("SPY", 2)
            signal = len(spy_hist) == 2 and t.isocalendar()[:2] != spy_hist[0].t.isocalendar()[:2]

        picks = []
        if signal:
            # spec 3: filter SPY close > mean of last 200 SPY closes (not enough history -> treat as false)
            spy = ctx.closes("SPY", p["spy_sma"])
            filter_on = len(spy) == p["spy_sma"] and bars["SPY"].c > sum(spy) / p["spy_sma"]

            # spec 3: score = close_t / close_(t-5) - 1; picks = 2 lowest, ties alphabetical
            if filter_on:
                scores = []
                for sym in SECTORS:
                    if sym not in bars:              # #13: skip symbols with no bar today
                        continue
                    c = ctx.closes(sym, p["lookback"] + 1)
                    if len(c) == p["lookback"] + 1 and c[0] > 0:
                        scores.append((c[-1] / c[0] - 1, sym))
                picks = [sym for _, sym in sorted(scores)[:p["picks"]]]

            # spec line 20 + orchestrator ruling: a held sector re-picked is kept and its age restarts today
            for sym in held:
                if sym in picks:
                    self.entry_bar[sym] = self.bar_no

        # spec 3 safety: any position older than 7 trading bars is closed at next open (checked every bar, #6)
        exiting = {}
        for sym, q in held.items():
            if ctx.pending(sym):
                continue
            if self.bar_no - self.entry_bar[sym] > p["max_age"] and sym in bars:
                ctx.close(sym, at=p["fill"], tag="max age exit")
                exiting[sym] = q

        if not signal:
            return

        # spec 3: sell every held sector not in picks (all held if filter false)
        for sym, q in held.items():
            if sym in picks or sym in exiting or ctx.pending(sym):
                continue
            ctx.close(sym, at=p["fill"], tag="rotate exit")
            exiting[sym] = q

        # spec 3 sizing: portfolio_value/2 per pick at signal close, capped by available cash (#18)
        buf = p["buffer"]
        proceeds = sum(q * bars[s].c * (1 - buf) for s, q in exiting.items() if s in bars)
        pending_buys = sum(o.qty * bars[o.symbol].c for o in ctx.pending()
                           if o.qty > 0 and o.symbol in bars)
        available = ctx.cash + proceeds - pending_buys
        kept = [s for s in held if s not in exiting]
        slots = p["picks"] - len(kept) - len([o for o in ctx.pending() if o.qty > 0])
        size = ctx.portfolio_value / p["picks"]
        for sym in picks:
            if slots <= 0:
                break
            if sym in held or ctx.pending(sym):  # spec 3: a pick already held is kept
                continue
            px = bars[sym].c * (1 + buf)
            qty = int(min(size, available) // px)
            if qty > 0:
                ctx.buy(sym, qty, at=p["fill"], tag="laggard buy")
                available -= qty * px
                slots -= 1
