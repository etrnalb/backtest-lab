"""
0105 - Bear-market rally fade: short SPY/QQQ/IWM for 5 bars after a +3% three-day bounce while below the 200-day average.
Spec: lab/ideas/0105-bear-rally-fade-short/spec.md. All orders are market orders filling at the next open.
"""
import math


class Strategy:
    symbols = ["SPY", "QQQ", "IWM"]          # SPY first: it is the calendar (engine warmup uses symbols[0])
    timeframe = "1Day"
    warmup_bars = 205
    params = dict(sma_n=200, rise_days=3, rise_min=0.03, hold_age=4, stop_mult=1.05,
                  weight=0.30, max_pos=3, gross_cap=0.95, fill="next_open")

    def __init__(self):
        self.state = {}      # sym -> {"age": int, "entry": float (fill-bar open)}

    def on_bar(self, ctx, t, bars):
        p = self.params
        if "SPY" not in bars:                # spec 3: processed bar needs SPY and X
            return

        # forget state of positions that are gone (covered)
        for sym in list(self.state):
            if ctx.position(sym) == 0:
                del self.state[sym]

        # spec 3 exit + stop: every held symbol is checked every bar (#6)
        for sym, qty in ctx.positions().items():
            if sym not in bars:
                continue
            bar = bars[sym]
            if sym not in self.state:        # first bar after the entry fill: age 0
                # entry reference = fill-bar open (engine's own fill adds slippage, not visible via ctx)
                self.state[sym] = {"age": 0, "entry": bar.o}
            else:
                self.state[sym]["age"] += 1
            st = self.state[sym]
            if any(o.qty > 0 for o in ctx.pending(sym)):   # cover already pending (#8, #36)
                continue
            if st["age"] >= p["hold_age"]:
                ctx.close(sym, at=p["fill"], tag="time exit")          # spec 3: age = 4 -> cover next open
            elif bar.c >= p["stop_mult"] * st["entry"]:
                ctx.close(sym, at=p["fill"], tag="stop")               # spec 3: close >= 1.05 x entry

        # spec 3 entries
        held = ctx.positions()
        pending_short = [o for o in ctx.pending() if o.qty < 0 and o.symbol not in held]   # new entries only (#36)
        n_open = len(held) + len(pending_short)
        pv = ctx.portfolio_value
        # gross = |long| + |short| at the current close, incl. entries already queued this bar
        gross = sum(abs(q) * ctx.closes(s, 1)[-1] for s, q in held.items())
        gross += sum(abs(o.qty) * ctx.closes(o.symbol, 1)[-1] for o in pending_short)
        gross_frac = gross / pv if pv > 0 else 1.0

        spy_hist = ctx.history("SPY", 205)
        if len(spy_hist) < 205:
            return
        spy_dates = [b.t for b in spy_hist]
        for sym in self.symbols:
            if sym not in bars or sym in held or ctx.pending(sym):
                continue
            if n_open >= p["max_pos"]:
                break
            hist = ctx.history(sym, 205)
            if len(hist) < 205 or [b.t for b in hist] != spy_dates:      # spec 3: last 205 bars share dates
                continue
            closes = [b.c for b in hist]
            c = closes[-1]
            sma = sum(closes[-p["sma_n"]:]) / p["sma_n"]
            rise = c / closes[-1 - p["rise_days"]] - 1
            if c < sma and rise >= p["rise_min"]:
                budget = min(p["weight"] * pv, p["gross_cap"] * (1 - gross_frac) * pv)
                qty = math.floor(budget / c)
                if qty > 0:
                    ctx.sell(sym, qty, at=p["fill"], tag="rally fade short")
                    n_open += 1
                    gross_frac += qty * c / pv
