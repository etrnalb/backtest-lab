"""
0041 - Predicted-announcement premium: buy a few bars before a past "news day" is expected to recur.
See spec.md. SURVIVORSHIP BIAS: the universe is today's S&P 100.
"""


def event_volume_ratio(hist, j):
    """spec 3: volume_j / V_j if bar j of hist is an event bar, else None. Needs j >= 61."""
    avg_vol = sum(b.v for b in hist[j - 50:j]) / 50
    if avg_vol <= 0 or hist[j].v < 2 * avg_vol:
        return None
    rets = [hist[i].c / hist[i - 1].c - 1 for i in range(j - 60, j)]  # 60 returns ending at j-1
    mean = sum(rets) / 60
    sd = (sum((r - mean) ** 2 for r in rets) / 60) ** 0.5           # population sd
    if sd <= 0 or abs(hist[j].c / hist[j - 1].c - 1) < 2 * sd:
        return None
    return hist[j].v / avg_vol


class Strategy:
    # spec 2: SPY first (calendar/benchmark, never traded), then sp100.txt order with BK -> BNY
    symbols = ["SPY"] + """
        AAPL ABBV ABT ACN ADBE AMAT AMD AMGN AMT AMZN AVGO AXP BA BAC BNY BKNG BLK BMY BRK.B C
        CAT CL CMCSA COF COP COST CRM CSCO CVS CVX DE DHR DIS DUK EMR FDX GD GE GEV GILD
        GM GOOG GOOGL GS HD HON IBM INTC INTU ISRG JNJ JPM KO LIN LLY LMT LOW LRCX MA MCD
        MDLZ MDT META MMM MO MRK MS MSFT MU NEE NFLX NKE NOW NVDA ORCL PEP PFE PG PLTR PM
        QCOM RTX SBUX SCHW SO SPG T TMO TMUS TSLA TXN UBER UNH UNP UPS USB V VZ WFC WMT
        XOM
    """.split()
    timeframe = "1Day"
    warmup_bars = 320
    params = dict(hold_bars=10, slots=10)  # spec 4: the 2x volume and 2 sd thresholds are in event_volume_ratio

    def __init__(self):
        self.age = {}

    def on_bar(self, ctx, t, bars):
        p = self.params
        if "SPY" not in bars:  # spec 3: nothing happens, counters do not advance
            return
        held = ctx.positions()

        # spec 3 exit (first): age counts the stock's bars since the buy order; sell at age 10
        exiting = []
        for sym in held:
            if sym in bars and sym in self.age:
                self.age[sym] += 1
                if self.age[sym] >= p["hold_bars"]:
                    ctx.close(sym, tag="time exit")
                    del self.age[sym]
                    exiting.append(sym)

        # spec 3: free slots
        pending_buys = [o for o in ctx.pending() if o.qty > 0]
        free = p["slots"] - (len(held) - len(exiting)) - len(pending_buys)
        if free <= 0:
            return

        cands = []
        for sym in self.symbols[1:]:
            if sym not in bars or sym in held or ctx.pending(sym):
                continue
            hist = ctx.history(sym, 311)
            if len(hist) < 311:
                continue
            last = len(hist) - 1  # offset 0
            # spec 3 signal: event bar at offsets 55-60 AND at offsets 244-249
            recent = [event_volume_ratio(hist, last - k) for k in range(55, 61)]
            recent = [x for x in recent if x is not None]
            if recent and any(event_volume_ratio(hist, last - k) is not None for k in range(244, 250)):
                cands.append((-max(recent), sym))  # spec 3 ranking: highest ratio, then ticker

        # spec 3 sizing: 12% cash buffer
        cash = ctx.cash + sum(held[s] * bars[s].c for s in exiting)
        spendable = 0.88 * cash
        slot_size = 0.88 * ctx.portfolio_value / p["slots"]
        for _, sym in sorted(cands)[:free]:
            close = bars[sym].c
            qty = int(max(0, min(slot_size, spendable)) // close)
            spendable -= qty * close
            if qty > 0:
                ctx.buy(sym, qty, tag="pre-announcement buy")
                self.age[sym] = 0
