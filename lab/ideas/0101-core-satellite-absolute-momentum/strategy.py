"""
0101 - Core-satellite: 70% SPY held always + 30% satellite in the best absolute-momentum ETF of six.
Daily, fills at next open. See spec.md.
"""
import math


class Strategy:
    # SPY must stay first (engine uses symbols[0] for the warmup check)
    symbols = ["SPY", "QQQ", "IWM", "EFA", "EEM", "VNQ", "GLD"]
    satellites = ["QQQ", "IWM", "EFA", "EEM", "VNQ", "GLD"]    # tie-break = list order
    timeframe = "1Day"
    warmup_bars = 130
    params = dict(lookback=126, core_pct=0.68, sat_pct=0.29, cash_buffer=0.97, fill="next_open")

    def on_bar(self, ctx, t, bars):
        p = self.params
        # known_bugs #37: fail loud on a missing bar (engine already enforces warmup before on_bar)
        missing = [s for s in self.symbols if s not in bars]
        if missing:
            raise RuntimeError(f"{t}: no bar for {missing}")

        # spec 3: core, bought once on the first processed bar, never sold or rebalanced
        if not getattr(self, "core_done", False):
            self.core_done = True
            qty = math.floor(p["core_pct"] * ctx.portfolio_value / bars["SPY"].c)
            if qty > 0:
                ctx.buy("SPY", qty, at=p["fill"], tag="core buy")

        # spec 3: satellite decision only on the first processed bar of each calendar month
        month = (t.year, t.month)
        if getattr(self, "last_month", None) == month:
            return
        self.last_month = month

        n = p["lookback"] + 1
        spy_dates = [b.t for b in ctx.history("SPY", n)]
        if len(spy_dates) < n:
            return
        best, best_r = None, None
        for sym in self.satellites:                       # list order breaks ties (strict >)
            if sym not in bars:
                continue
            h = ctx.history(sym, n)
            if len(h) < n:
                continue
            if [b.t for b in h] != spy_dates:     # known_bugs #37: fail loud, never skip silently
                raise RuntimeError(f"{t}: {sym} last {n} bar dates differ from SPY")
            r = h[-1].c / h[0].c - 1
            if best_r is None or r > best_r:
                best, best_r = sym, r
        target = best if (best is not None and best_r > 0) else None

        held = [s for s in ctx.positions() if s != "SPY"]
        old = held[0] if held else None
        if target == old:                                  # includes both None
            return

        old_proceeds = 0.0
        if old is not None:
            ctx.close(old, at=p["fill"], tag="satellite exit")
            old_px = ctx.closes(old, 1)[-1]
            old_proceeds = p["cash_buffer"] * ctx.position(old) * old_px
        if target is None:
            return

        # #36: only pending BUY orders (qty > 0) count against cash
        pending_buys = sum(o.qty * ctx.closes(o.symbol, 1)[-1] for o in ctx.pending() if o.qty > 0)
        avail = p["cash_buffer"] * (ctx.cash - pending_buys + old_proceeds)
        size = min(p["sat_pct"] * ctx.portfolio_value, avail)
        qty = math.floor(size / bars[target].c)
        if qty > 0:
            ctx.buy(target, qty, at=p["fill"], tag="satellite buy")
