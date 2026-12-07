"""
0046: same-calendar-month seasonality across ETFs. Rules: spec.md.

On the first SPY bar of each month, rank 30 ETFs by their average return in this calendar month over the
past 5 years, and hold the top 5. Fills at the next open.
"""
import math


def same_month_score(history, year, month, years, min_years):
    """spec 3: mean of R(y, month) for y = year-1 down to year-years; None if too few are defined."""
    month_close = {(b.t.year, b.t.month): b.c for b in history}  # later bars overwrite: last close of each month
    returns = []
    for y in range(year - 1, year - years - 1, -1):  # past years only, so every month used is complete
        end = month_close.get((y, month))
        prev = month_close.get((y, month - 1) if month > 1 else (y - 1, 12))
        if end is not None and prev is not None:
            returns.append(end / prev - 1)
    return sum(returns) / len(returns) if len(returns) >= min_years else None


class Strategy:
    # spec 2: SPY is calendar/benchmark only; the other 30 are tradable
    symbols = ["SPY", "XLK", "XLF", "XLE", "XLV", "XLI", "XLY", "XLP", "XLU", "XLB", "SMH", "XBI", "KRE", "XHB",
               "IYT", "EFA", "EEM", "EWJ", "FXI", "EWZ", "EWG", "EWU", "EWA", "EWH", "EWY", "EWT", "EWC", "GLD",
               "SLV", "DBC", "TLT"]
    timeframe = "1Day"
    warmup_bars = 400
    params = dict(years=5, min_years=2, slots=5)

    def init(self, ctx):
        self.started = False

    def on_bar(self, ctx, t, bars):
        p = self.params
        if "SPY" not in bars:
            return

        # spec 3: signal bar = first SPY call of the test, then each change of SPY's calendar month
        spy = ctx.history("SPY", 2)
        new_month = len(spy) == 2 and (spy[0].t.year, spy[0].t.month) != (t.year, t.month)
        signal = new_month or not self.started
        self.started = True
        if not signal:
            return

        held = ctx.positions()
        if ctx.pending() or any(sym not in bars for sym in held):  # spec 3: skip this month
            return

        scores = {}
        for sym in self.symbols:
            if sym == "SPY" or sym not in bars:
                continue
            score = same_month_score(ctx.history(sym, 1600), t.year, t.month, p["years"], p["min_years"])
            if score is not None:
                scores[sym] = score
        if len(scores) < 15:  # spec 3: keep any holdings
            return
        target = sorted(scores, key=lambda s: (-scores[s], s))[:p["slots"]]  # tie: ticker alphabetical

        # spec 3: sell holdings that left the target (before buys); keep the others untouched
        proceeds = 0.0
        for sym, qty in held.items():
            if sym not in target:
                ctx.close(sym, tag="left top 5")
                proceeds += qty * bars[sym].c

        # spec 3: sizing with a 10% cash buffer
        pv = ctx.portfolio_value
        spendable = 0.90 * (ctx.cash + proceeds)
        for sym in target:
            if sym in held:
                continue
            close = bars[sym].c
            qty = math.floor(max(0.0, min(0.90 * pv / p["slots"], spendable)) / close)
            spendable -= qty * close
            if qty > 0:
                ctx.buy(sym, qty, tag="seasonal top 5")
