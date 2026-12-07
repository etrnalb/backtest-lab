"""
0025 - Volatility-managed index core (see spec.md).

Weekly, each of SPY/QQQ/IWM/MDY targets 25% of equity, scaled down by min(1, target vol / realized vol).
All orders are market orders filled at the next open.
"""
from statistics import stdev


class Strategy:
    symbols = ["SPY", "QQQ", "IWM", "MDY"]
    timeframe = "1Day"
    warmup_bars = 30
    params = dict(vol_window=21, target_vol=0.15, band=0.025, sleeve=0.25, cash_use=0.99)

    def init(self, ctx):
        self.first_call = True

    def on_bar(self, ctx, t, bars):
        p = self.params

        # spec 3: rebalance on the first call, then when the ISO (year, week) differs from the previous SPY bar's
        previous = [b for b in ctx.history("SPY", 2) if b.t < t]
        new_week = bool(previous) and t.isocalendar()[:2] != previous[-1].t.isocalendar()[:2]
        if not (self.first_call or new_week):
            return
        self.first_call = False

        equity = ctx.portfolio_value
        sells, buys = {}, {}  # sells: symbol -> shares; buys: symbol -> desired dollars
        for sym in self.symbols:
            # spec 3: skip until the next rebalance if no bar, too little history, or an order is pending
            if sym not in bars or ctx.pending(sym):
                continue
            closes = ctx.closes(sym, p["vol_window"] + 1)
            if len(closes) < p["vol_window"] + 1:
                continue

            # spec 3: annualised sample standard deviation of the last 21 daily returns
            returns = [b / a - 1 for a, b in zip(closes[:-1], closes[1:])]
            vol = stdev(returns) * 252 ** 0.5
            scale = 1.0 if vol == 0 else min(1.0, p["target_vol"] / vol)

            price, held = bars[sym].c, ctx.position(sym)
            diff = p["sleeve"] * equity * scale - held * price
            # spec 3: trade only outside the band (first purchases included)
            if abs(diff) <= p["band"] * equity:
                continue
            if diff < 0:
                qty = min(int(-diff // price), held)  # spec 3: never sell more than held
                if qty > 0:
                    sells[sym] = qty
            else:
                buys[sym] = diff

        # spec 3: no leverage - buys fit within 99% of cash plus this bar's sells, scaled pro rata
        proceeds = sum(qty * bars[sym].c for sym, qty in sells.items())
        budget = max(0.0, p["cash_use"] * (ctx.cash + proceeds))
        wanted = sum(buys.values())
        ratio = budget / wanted if wanted > budget else 1.0

        for sym, qty in sells.items():
            ctx.sell(sym, qty, tag="vol trim")
        for sym, dollars in buys.items():
            qty = int(dollars * ratio // bars[sym].c)
            if qty > 0:
                ctx.buy(sym, qty, tag="vol add")
