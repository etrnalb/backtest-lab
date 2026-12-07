"""
0089 - Volatility-targeted SPY with calm-regime leverage (SPY + SSO blend, exposure 0.2x to 1.5x).
Weekly signal on the first SPY bar of each ISO week; fills at next open (spec 5).
"""
import math


class Strategy:
    symbols = ["SPY", "SSO"]
    timeframe = "1Day"
    warmup_bars = 25
    params = dict(target_vol=0.17, window=21, cap=1.5, band=0.15, buffer=0.99, fill="next_open")

    def __init__(self):
        self.last_week = None      # ISO (year, week) of the last signal bar
        self.first_done = False    # spec 3: first signal bar of the test always rebalances

    def on_bar(self, ctx, t, bars):
        p = self.params
        if "SPY" not in bars or "SSO" not in bars:
            return

        # spec 3: signal bar = first SPY bar of each ISO calendar week
        week = t.isocalendar()[:2]
        if week == self.last_week:
            return
        closes = ctx.closes("SPY", p["window"] + 1)
        if len(closes) < p["window"] + 1:
            return
        self.last_week = week
        if ctx.pending():          # bug #7/#8: never stack orders
            return

        # spec 3: sigma = population sd of last 21 simple returns * sqrt(252)
        rets = [b / a - 1.0 for a, b in zip(closes[:-1], closes[1:])]
        mean = sum(rets) / len(rets)
        sigma = math.sqrt(sum((r - mean) ** 2 for r in rets) / len(rets)) * math.sqrt(252)
        e_target = p["cap"] if sigma <= 0 else min(p["cap"], p["target_vol"] / sigma)

        # spec 3: weights (SPY + SSO weights <= 1, SPY + 2*SSO = e_target)
        if e_target <= 1:
            w = {"SPY": e_target, "SSO": 0.0}
        else:
            w = {"SPY": 2 - e_target, "SSO": e_target - 1}

        px = {s: bars[s].c for s in ("SPY", "SSO")}
        pv = ctx.portfolio_value
        e_current = (ctx.position("SPY") * px["SPY"] + 2 * ctx.position("SSO") * px["SSO"]) / pv

        # spec 3: rebalance only if |e_target - e_current| >= band (first bar always)
        if self.first_done and abs(e_target - e_current) < p["band"]:
            return
        self.first_done = True

        # spec 3: dollar targets = weight * 0.99 * portfolio value, whole shares
        delta = {}
        for s in ("SPY", "SSO"):
            target_qty = int(w[s] * p["buffer"] * pv // px[s])
            delta[s] = target_qty - ctx.position(s)

        # sells first (shrinking legs), then buys (growing legs)
        # bug #18/#21: per-leg gap + slippage allowance for next-open fills
        gap = {"SPY": 0.015, "SSO": 0.03}
        proceeds = 0.0
        for s in ("SPY", "SSO"):
            if delta[s] < 0:
                ctx.sell(s, -delta[s], at=p["fill"], tag="rebalance sell")
                proceeds += -delta[s] * px[s] * (1 - gap[s])
        # cap buys by cash available after same-open sells (haircut proceeds, grossed-up buy cost)
        avail = max(0.0, ctx.cash + proceeds)
        for s in ("SPY", "SSO"):
            if delta[s] > 0:
                cost = px[s] * (1 + gap[s])
                qty = min(delta[s], int(avail // cost))
                if qty > 0:
                    ctx.buy(s, qty, at=p["fill"], tag="rebalance buy")
                    avail -= qty * cost
