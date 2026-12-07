"""
0064 - Earnings-season industry drift. After the main reporting weeks (Jan/Apr/Jul/Oct, day >= 25),
swap SPY into the 3 sector ETFs with the best month-to-date return; swap back about a month later.
All orders are market-on-close (spec 3, 5). Rules: spec.md.
"""


class Strategy:
    # spec 2: SPY first, the other 14 are "the sector list" (order breaks ranking ties)
    symbols = ["SPY", "XLK", "XLF", "XLE", "XLV", "XLI", "XLY", "XLP", "XLU", "XLB", "SMH", "XBI", "KRE",
               "XHB", "IYT"]
    timeframe = "1Day"
    warmup_bars = 0
    params = dict(day=25, top_n=3, entry_months=(1, 4, 7, 10), history_bars=30, cash_frac=0.998)

    def init(self, ctx):
        self.started = False
        self.used_event = None     # (year, month) of the last entry made or skipped
        self.sector_entry = None   # (year, month) of the entry while holding sectors

    def on_bar(self, ctx, t, bars):
        # spec 3: act only on complete bars; otherwise change no state
        if any(sym not in bars for sym in self.symbols):
            return
        p = self.params
        first_call = not self.started
        self.started = True

        if self.sector_entry:
            # spec 3: exit in month E (entry month + 1) on day >= 25, or in any later month/year
            year, month = self.sector_entry
            exit_month = (year, month + 1)
            now = (t.year, t.month)
            if now > exit_month or (now == exit_month and t.day >= p["day"]):
                for sym in list(ctx.positions()):
                    ctx.close(sym, at="close", tag="season exit")
                self.sector_entry = None
                self.buy_spy(ctx, bars)
            return

        event = (t.year, t.month)
        if t.month in p["entry_months"] and t.day >= p["day"] and self.used_event != event:
            self.used_event = event    # spec 3: used whether taken or skipped
            picks = self.rank(ctx, t)
            if picks:
                # spec 3: sell all SPY, then size each sector from the same cash amount, in rank order
                ctx.close("SPY", at="close", tag="swap to sectors")
                budget = p["cash_frac"] * ctx.cash / p["top_n"]
                for sym in picks:
                    qty = int(budget // bars[sym].c)
                    if qty > 0:
                        ctx.buy(sym, qty, at="close", tag="season buy")
                self.sector_entry = event
                return

        # spec 3: first call without a sector entry holds SPY
        if first_call:
            self.buy_spy(ctx, bars)

    def rank(self, ctx, t):
        """Top sectors by month-to-date return through the previous bar; None if any sector lacks a base bar."""
        first_of_month = t.date().replace(day=1)
        scores = []
        for sym in self.symbols[1:]:
            h = ctx.history(sym, self.params["history_bars"])
            base = [b for b in h if b.t.date() < first_of_month]
            if not base:
                return None
            scores.append((h[-2].c / base[-1].c - 1, sym))   # spec 3: ranking lagged one bar
        scores.sort(key=lambda x: -x[0])                     # stable sort: ties go to the earlier symbol
        return [sym for _, sym in scores[:self.params["top_n"]]]

    def buy_spy(self, ctx, bars):
        qty = int(self.params["cash_frac"] * ctx.cash // bars["SPY"].c)
        if qty > 0:
            ctx.buy("SPY", qty, at="close", tag="hold SPY")
