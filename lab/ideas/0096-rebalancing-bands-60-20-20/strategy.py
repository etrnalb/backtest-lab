"""
0096 - Threshold-band rebalancing: 60% SPY / 20% TLT / 20% GLD, rebalance when any weight drifts >= 4 points.
All orders fill at the next open.
"""
import math


class Strategy:
    symbols = ["SPY", "TLT", "GLD"]
    timeframe = "1Day"
    warmup_bars = 5
    params = dict(weights={"SPY": 0.60, "TLT": 0.20, "GLD": 0.20}, band=0.04, buffer=0.97, fill="next_open")

    def on_bar(self, ctx, t, bars):
        p = self.params
        w = p["weights"]
        # spec 3: processed bar = all three symbols have a bar
        if any(s not in bars for s in self.symbols):
            return
        # spec 3: no pending orders in any of the three
        if any(ctx.pending(s) for s in self.symbols):
            return
        px = {s: bars[s].c for s in self.symbols}
        shares = {s: ctx.position(s) for s in self.symbols}

        # spec 3: first processed bar of a test -> initial buy
        if not getattr(self, "started", False):
            self.started = True
            pv = ctx.portfolio_value
            for s in self.symbols:
                qty = math.floor(p["buffer"] * w[s] * pv / px[s])
                if qty > 0:
                    ctx.buy(s, qty, at=p["fill"], tag="initial buy")
            return

        # spec 3: weights on closes, checked every bar
        V = sum(shares[s] * px[s] for s in self.symbols)
        if V <= 0:
            return
        if max(abs(shares[s] * px[s] / V - w[s]) for s in self.symbols) < p["band"] - 1e-12:
            return

        # spec 3: REBALANCE to target shares
        sells, buys = {}, {}
        for s in self.symbols:
            target = math.floor(w[s] * V / px[s])
            if shares[s] > target:
                sells[s] = shares[s] - target
            elif shares[s] < target:
                buys[s] = target - shares[s]
        sell_notional = sum(q * px[s] for s, q in sells.items())
        # spec 3 / known_bugs #18, #21, #34: cap total buy notional by cash plus haircut sell proceeds
        cap = p["buffer"] * (ctx.cash + p["buffer"] * sell_notional)
        buy_notional = sum(q * px[s] for s, q in buys.items())
        scale = max(0.0, min(1.0, cap / buy_notional)) if buy_notional > 0 else 1.0
        for s, q in sells.items():
            ctx.sell(s, q, at=p["fill"], tag="rebalance sell")
        for s, q in buys.items():
            q = math.floor(q * scale)
            if q > 0:
                ctx.buy(s, q, at=p["fill"], tag="rebalance buy")
