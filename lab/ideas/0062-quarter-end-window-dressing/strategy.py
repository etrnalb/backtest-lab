"""
0062 - Quarter-end window dressing: swap SPY for the quarter's 3 best sector ETFs from about the 15th of the
quarter-end month until the last weekday of the quarter. All orders are market-on-close (spec 3, 5).
"""
import math
from datetime import date, timedelta

SECTORS = ["XLK", "XLF", "XLE", "XLV", "XLI", "XLY", "XLP", "XLU", "XLB", "SMH", "XBI", "KRE", "XHB", "IYT"]
QUARTER_END_MONTHS = (3, 6, 9, 12)
CASH_BUFFER = 0.998     # spec 3: share of cash used for buys
HISTORY_BARS = 80       # spec 3: ranking history length


def last_weekday(year, month):
    """spec 3: LW(Q) = last Monday-to-Friday date of the month (holidays ignored)."""
    d = date(year + month // 12, month % 12 + 1, 1) - timedelta(days=1)
    while d.weekday() > 4:
        d -= timedelta(days=1)
    return d


class Strategy:
    symbols = ["SPY"] + SECTORS
    timeframe = "1Day"
    warmup_bars = 0
    params = dict(entry_day=15, top_n=3)

    def init(self, ctx):
        self.started = False
        self.entry = None       # (year, month) while holding sectors
        self.used = set()       # (year, month) events already entered or skipped

    def on_bar(self, ctx, t, bars):
        # spec 3: act only on complete bars, otherwise change no state
        if any(s not in bars for s in self.symbols):
            return
        first = not self.started
        self.started = True

        if self.entry:
            year, month = self.entry
            # spec 3: exit on/after LW of the entry month, or once the month changes
            if t.date() >= last_weekday(year, month) or t.month != month:
                for sym in SECTORS:
                    ctx.close(sym, at="close", tag="quarter-end exit")
                self.buy_spy(ctx, bars)
                self.entry = None
            return

        # spec 3: entry condition
        event = (t.year, t.month)
        if (t.month in QUARTER_END_MONTHS and t.day >= self.params["entry_day"]
                and t.date() < last_weekday(t.year, t.month) and event not in self.used):
            self.used.add(event)
            picks = self.rank(ctx, t)
            if picks:
                ctx.close("SPY", at="close", tag="swap out of SPY")
                budget = CASH_BUFFER * ctx.cash / self.params["top_n"]    # spec 3: B measured once
                for sym in picks:
                    qty = math.floor(budget / bars[sym].c)
                    if qty > 0:
                        ctx.buy(sym, qty, at="close", tag="window dressing")
                self.entry = event
                return

        # spec 3: first call without a sector entry buys SPY
        if first:
            self.buy_spy(ctx, bars)

    def rank(self, ctx, t):
        """spec 3: top quarter-to-date sectors, lagged one bar; None if any sector lacks a base bar."""
        quarter_start = date(t.year, (t.month - 1) // 3 * 3 + 1, 1)
        scores = {}
        for sym in SECTORS:
            h = ctx.history(sym, HISTORY_BARS)
            before = [b for b in h if b.t.date() < quarter_start]
            if not before:
                return None
            scores[sym] = h[-2].c / before[-1].c - 1
        # stable sort: ties go to the earlier symbol in the list
        return sorted(SECTORS, key=lambda s: -scores[s])[:self.params["top_n"]]

    def buy_spy(self, ctx, bars):
        qty = math.floor(CASH_BUFFER * ctx.cash / bars["SPY"].c)
        if qty > 0:
            ctx.buy("SPY", qty, at="close", tag="hold SPY")
