"""
0058: own the sector/industry ETFs with the strongest 12-month open-to-close return (see spec.md).
Daily bars, monthly signal, market-on-close fills, score lagged one bar. SPY is held until ranking is possible.
"""
import math


class Strategy:
    # spec 2: SPY is the fallback holding and benchmark, never a candidate
    symbols = ["SPY", "XLK", "XLF", "XLE", "XLV", "XLI", "XLY", "XLP", "XLU", "XLB", "SMH", "XBI", "KRE", "XHB",
               "IYT"]
    timeframe = "1Day"
    warmup_bars = 0
    params = dict(lookback=252, hold=4, keep_rank=6, min_eligible=10, weight=0.25, cash_use=0.998)

    def init(self, ctx):
        self.first_call = True

    def on_bar(self, ctx, t, bars):
        p = self.params
        # spec 3: act only on bars where SPY has a bar
        if "SPY" not in bars:
            return

        # spec 3: signal on the first call of the test and on the first SPY bar of each new calendar month
        spy = ctx.history("SPY", 2)
        new_month = len(spy) == 2 and (spy[0].t.year, spy[0].t.month) != (t.year, t.month)
        signal = self.first_call or new_month
        self.first_call = False
        if not signal:
            return

        ranked = self.rank(ctx, bars)
        held = ctx.positions()

        # spec 3: fewer than 10 eligible -> hold SPY with the whole account, then stop
        if len(ranked) < p["min_eligible"]:
            if not held:
                self.buy(ctx, "SPY", p["cash_use"] * ctx.cash, bars["SPY"].c, "spy fallback")
            return

        # spec 3: otherwise sell SPY if held
        if "SPY" in held:
            ctx.close("SPY", at="close", tag="spy exit")

        # spec 3: sell held ETFs ranked 7 or worse or not eligible; a held ETF with no bar at t is kept
        rank_of = {sym: i for i, sym in enumerate(ranked, 1)}
        held_etfs = [sym for sym in held if sym != "SPY"]
        kept = 0
        for sym in held_etfs:
            if sym in bars and (sym not in rank_of or rank_of[sym] > p["keep_rank"]):
                ctx.close(sym, at="close", tag="rank exit")
            else:
                kept += 1

        # spec 3: fill free slots with the best-ranked ETFs not held (nothing sold on this bar is rebought)
        free = max(0, p["hold"] - kept)
        picks = [sym for sym in ranked if sym not in held_etfs][:free]
        for sym in picks:
            target = p["weight"] * ctx.portfolio_value
            self.buy(ctx, sym, min(target, p["cash_use"] * ctx.cash), bars[sym].c, "rank buy")

    def rank(self, ctx, bars):
        """Eligible candidates, best first."""
        n = self.params["lookback"]
        scored = []
        for sym in self.symbols:
            if sym == "SPY" or sym not in bars:
                continue
            hist = ctx.history(sym, n + 1)
            # spec 3: eligible = bar at t and at least 252 bars before t
            if len(hist) < n + 1:
                continue
            # spec 3: product of close/open over the 252 bars ending at t-1, minus 1
            score = math.prod(b.c / b.o for b in hist[:-1]) - 1
            scored.append((-score, sym))          # highest score first; tie: alphabetical
        return [sym for _, sym in sorted(scored)]

    def buy(self, ctx, symbol, dollars, price, tag):
        # spec 3 / 5: whole shares, market-on-close; qty 0 = no order
        qty = math.floor(max(0.0, dollars) / price)
        if qty > 0:
            ctx.buy(symbol, qty, at="close", tag=tag)
