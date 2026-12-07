"""0074 - Close-location accumulation: monthly hold the 4 of 13 sector ETFs with the highest 63-day
volume-weighted close location value (CLV). All orders are market-on-close (at="close"), as the spec says."""


class Strategy:
    symbols = ["SPY", "XLK", "XLF", "XLE", "XLV", "XLI", "XLY", "XLP", "XLU", "XLB", "XBI", "KRE", "XHB", "IYT"]
    timeframe = "1Day"
    warmup_bars = 0
    params = dict(lookback=63, holdings=4, buffer=0.998)

    def __init__(self):
        self.prev_month = None       # (year, month) of the previous complete bar
        self.last_reset_year = None  # calendar year of the last full reset

    def on_bar(self, ctx, t, bars):
        p = self.params
        # spec 3: act only on complete bars (all 14 symbols have a bar), else change no state
        if any(s not in bars for s in self.symbols):
            return
        ym = (t.year, t.month)
        is_signal = self.prev_month is None or ym != self.prev_month
        self.prev_month = ym
        if not is_signal:
            return

        sector = self.symbols[1:]
        n = p["lookback"]
        scores = []
        for i, sym in enumerate(sector):
            h = ctx.history(sym, n + 1)
            if len(h) != n + 1:
                continue
            h = h[:-1]  # drop the current bar -> 63 bars
            vol = sum(b.v for b in h)
            if vol == 0:
                continue
            # spec 3: clv = ((c-l)-(h-c))/(h-l), 0 if h == l; score = sum(clv*v)/sum(v)
            num = 0.0
            for b in h:
                if b.h != b.l:
                    num += ((b.c - b.l) - (b.h - b.c)) / (b.h - b.l) * b.v
            scores.append((-num / vol, i, sym))
        if len(scores) == len(sector):
            wanted = [s for _, _, s in sorted(scores)[:p["holdings"]]]  # highest score, ties -> earlier symbol
        else:
            wanted = ["SPY"]

        # spec 3: full reset on first signal bar of the test and of each calendar year
        full_reset = self.last_reset_year is None or t.year != self.last_reset_year
        if full_reset:
            self.last_reset_year = t.year

        for sym, q in ctx.positions().items():
            if full_reset or sym not in wanted:
                ctx.sell(sym, q, at="close", tag="sell")
        held = ctx.positions()
        to_buy = [s for s in wanted if s not in held]
        if not to_buy:
            return
        budget = p["buffer"] * ctx.cash / len(to_buy)  # measured once, after all sells
        for sym in to_buy:  # rank order
            qty = int(budget // bars[sym].c)
            if qty > 0:
                ctx.buy(sym, qty, at="close", tag="buy")
