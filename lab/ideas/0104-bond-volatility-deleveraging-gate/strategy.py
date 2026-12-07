"""
0104 - Bond-volatility deleveraging gate.
SPY/QQQ/IWM sleeves (31% each) go to cash while TLT 21-day realised vol is >= 1.5x its 252-day median
(release at <= 1.2x). Evaluated on the first processed bar of each ISO week; fills at the next open.
TLT is signal only, never traded.
"""
from statistics import median, stdev


class Strategy:
    symbols = ["SPY", "QQQ", "IWM", "TLT"]
    sleeves = ["SPY", "QQQ", "IWM"]
    timeframe = "1Day"
    warmup_bars = 280
    params = dict(vol_window=21, base_window=252, on_q=1.50, off_q=1.20, weight=0.31, cash_buf=0.97, check=280)

    def __init__(self):
        self.on = False            # spec 3: state starts OFF (invested)
        self.last_week = None      # ISO (year, week) of the last evaluated processed bar

    def _q(self, ctx):
        p = self.params
        need = p["base_window"] + p["vol_window"]            # 273 closes
        c = ctx.closes("TLT", need)
        if len(c) < need:
            return None
        rets = [b / a - 1.0 for a, b in zip(c[:-1], c[1:])]  # 272 returns
        w = p["vol_window"]
        vols = [stdev(rets[i - w + 1:i + 1]) * 252 ** 0.5 for i in range(w - 1, len(rets))]
        vols = vols[-p["base_window"]:]
        med = median(vols)
        if med <= 0:
            return None
        return vols[-1] / med

    def on_bar(self, ctx, t, bars):
        p = self.params
        # spec 3: processed bar = all four symbols have a bar and last 280 bars share dates
        if any(s not in bars for s in self.symbols):
            return
        n = p["check"]
        ref = [b.t.date() for b in ctx.history("SPY", n)]
        if len(ref) < n:
            return
        for s in ("TLT", "QQQ", "IWM"):
            if [b.t.date() for b in ctx.history(s, n)] != ref:
                # known_bugs #37: fail loud on any misalignment after warmup, flat or not
                raise RuntimeError(f"{s} dates misaligned with SPY in last {n} bars at {t.date()}")

        # first processed bar of each ISO week
        wk = tuple(t.isocalendar())[:2]
        if wk == self.last_week:
            return
        q = self._q(ctx)
        if q is None:
            return
        self.last_week = wk

        # spec 3: hysteresis state machine
        if not self.on and q >= p["on_q"]:
            self.on = True
        elif self.on and q <= p["off_q"]:
            self.on = False

        held = ctx.positions()
        if self.on:
            # spec 3: sell all sleeves at next open (checked every weekly bar, #6)
            for sym in self.sleeves:
                if held.get(sym) and not any(o.qty < 0 for o in ctx.pending(sym)):
                    ctx.close(sym, tag="gate ON exit")
            return

        # OFF: buy flat sleeves with no pending order
        for sym in self.sleeves:
            if held.get(sym) or ctx.pending(sym):
                continue
            # #36: pending BUY notional only (qty > 0)
            pend = sum(o.qty * ctx.history(o.symbol, 1)[-1].c for o in ctx.pending() if o.qty > 0)
            px = bars[sym].c
            budget = min(p["weight"] * ctx.portfolio_value, p["cash_buf"] * (ctx.cash - pend))
            qty = int(budget // px)
            if qty > 0:
                ctx.buy(sym, qty, tag="gate OFF buy")
