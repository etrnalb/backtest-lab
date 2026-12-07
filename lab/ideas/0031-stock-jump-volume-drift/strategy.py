"""
0031: news-jump drift on large stocks. Buy after an unusual up day on heavy volume, hold 40 sessions.
Daily bars, fills at the next open. Rules are in spec.md.

SURVIVORSHIP BIAS: the universe is today's S&P 100, so results are optimistic.
"""
from statistics import pstdev


class Strategy:
    # spec 2: SPY first (calendar/benchmark, never traded), then lab/universes/sp100.txt in file order.
    # BK has been renamed and its data is saved as BNY, so BNY stands in BK's place (orchestrator ruling).
    symbols = """SPY
        AAPL ABBV ABT ACN ADBE AMAT AMD AMGN AMT AMZN AVGO AXP BA BAC BNY BKNG BLK BMY BRK.B C
        CAT CL CMCSA COF COP COST CRM CSCO CVS CVX DE DHR DIS DUK EMR FDX GD GE GEV GILD
        GM GOOG GOOGL GS HD HON IBM INTC INTU ISRG JNJ JPM KO LIN LLY LMT LOW LRCX MA MCD
        MDLZ MDT META MMM MO MRK MS MSFT MU NEE NFLX NKE NOW NVDA ORCL PEP PFE PG PLTR PM
        QCOM RTX SBUX SCHW SO SPG T TMO TMUS TSLA TXN UBER UNH UNP UPS USB V VZ WFC WMT
        XOM""".split()
    timeframe = "1Day"
    warmup_bars = 65
    params = dict(jump_sd=3, volume_mult=2, hold_days=40, slots=10,
                  sd_lookback=60, volume_lookback=50, cash_use=0.98)

    def init(self, ctx):
        self.age = {}

    def signal_score(self, ctx, sym):
        """spec 3: r / sd if the jump + volume signal fires on this bar, else None."""
        p = self.params
        n = p["sd_lookback"] + 2                      # spec 3: at least 62 bars up to and including t
        hist = ctx.history(sym, n)
        if len(hist) < n:
            return None
        rets = [b.c / a.c - 1 for a, b in zip(hist[:-1], hist[1:])]
        r = rets[-1]
        sd = pstdev(rets[:-1])                        # spec 3: 60 returns ending at t-1
        prior = hist[-p["volume_lookback"] - 1:-1]    # spec 3: 50 bars ending at t-1
        avg_volume = sum(b.v for b in prior) / len(prior)
        if sd > 0 and r > p["jump_sd"] * sd and hist[-1].v >= p["volume_mult"] * avg_volume:
            return r / sd
        return None

    def on_bar(self, ctx, t, bars):
        p = self.params
        if "SPY" not in bars:                         # spec 3: do nothing, counters do not advance
            return
        held = ctx.positions()

        # spec 3 exits (before entries): age counts the stock's bars while held
        exiting = []
        for sym in held:
            if sym not in bars:
                continue
            self.age[sym] += 1
            if self.age[sym] >= p["hold_days"]:
                ctx.close(sym, tag="time exit")
                del self.age[sym]
                exiting.append(sym)

        # spec 3: free slots
        pending_buys = [o for o in ctx.pending() if o.qty > 0]
        free = p["slots"] - (len(held) - len(exiting)) - len(pending_buys)
        if free <= 0:
            return

        cands = []
        for sym in self.symbols[1:]:                  # spec 2: SPY is never traded
            # spec 3 eligibility; this also blocks stocks exiting on this bar (still held)
            if sym not in bars or sym in held or ctx.pending(sym):
                continue
            score = self.signal_score(ctx, sym)
            if score is not None:
                cands.append((-score, sym))           # spec 3: highest r / sd first, tie by ticker

        # spec 3 sizing: spend at most 98% of cash plus this bar's sale proceeds (valued at the close)
        spendable = p["cash_use"] * (ctx.cash + sum(held[s] * bars[s].c for s in exiting))
        target = p["cash_use"] * ctx.portfolio_value / p["slots"]
        for _, sym in sorted(cands)[:free]:           # unfilled signals are discarded
            close = bars[sym].c
            qty = int(max(0, min(target, spendable)) // close)
            spendable -= qty * close
            if qty > 0:                               # qty 0: slot is not passed to the next candidate
                ctx.buy(sym, qty, tag="jump buy")
                self.age[sym] = 0
