"""
0095 - Silver/gold ratio gate: hold SPY while SLV/GLD is above its 100-day average, else IEF.
Weekly check (first processed bar of each ISO week), 2% band, switches fill at the next open.
"""
import math


class Strategy:
    symbols = ["SPY", "IEF", "SLV", "GLD"]
    timeframe = "1Day"
    warmup_bars = 105
    params = dict(window=100, band=0.02, haircut=0.97, align=105, fill="next_open")

    def __init__(self):
        self.state = "SPY"          # spec 3: state starts SPY
        self.last_week = None
        self.started = False        # True once the first buy is placed

    def on_bar(self, ctx, t, bars):
        p = self.params
        # spec 3: held ETF checked every bar (#6), before any alignment return:
        # anything held that is not the state ETF gets sold
        for sym, q in ctx.positions().items():
            if sym != self.state and q > 0 and not ctx.pending(sym):
                ctx.close(sym, at=p["fill"], tag="not state ETF")

        # spec 3: processed bar needs all four symbols, and the last 105 bars share identical dates
        # fail loud (#37): unconditional after warmup, whether or not the book is flat
        missing = [s for s in self.symbols if s not in bars]
        if missing:
            raise RuntimeError(f"0095: {t}: missing bar for {', '.join(missing)}")
        hist = {s: ctx.history(s, p["align"]) for s in self.symbols}
        short = [s for s, h in hist.items() if len(h) < p["align"]]
        if short:
            raise RuntimeError(f"0095: {t}: fewer than {p['align']} bars for {', '.join(short)}")
        dates = [b.t for b in hist["SPY"]]
        bad = [s for s in self.symbols if [b.t for b in hist[s]] != dates]
        if bad:
            raise RuntimeError(f"0095: {t}: dates misaligned with SPY for {', '.join(bad)}")

        # spec 3: weekly signal on the first processed bar of each ISO week
        week = t.isocalendar()[:2]
        new_week = week != self.last_week
        self.last_week = week
        can_check = ctx.position(self.state) > 0 and not ctx.pending()
        if new_week and not can_check and self.started:
            # fail loud (#37): weekly check cannot run after the first flat bar of the test
            raise RuntimeError(f"0095: weekly check on {t} cannot run (state {self.state} not held or orders pending)")
        if new_week and can_check:
            ratio = [s.c / g.c for s, g in zip(hist["SLV"][-p["window"]:], hist["GLD"][-p["window"]:])]
            r, m = ratio[-1], sum(ratio) / len(ratio)
            go = None
            if self.state == "SPY" and r < (1 - p["band"]) * m:
                go = "IEF"
            elif self.state == "IEF" and r > (1 + p["band"]) * m:
                go = "SPY"
            if go:
                old = self.state
                old_qty = ctx.position(old)
                # spec 3: sell old, buy new at next open; size from cash + haircut proceeds; buys only (#36)
                waiting = sum(o.qty * bars[o.symbol].c for o in ctx.pending() if o.qty > 0)
                avail = ctx.cash + p["haircut"] * old_qty * bars[old].c - waiting
                qty = math.floor(p["haircut"] * avail / bars[go].c)
                ctx.close(old, at=p["fill"], tag=f"{old}->{go}")
                self.state = go
                if qty > 0:
                    ctx.buy(go, qty, at=p["fill"], tag=f"buy {go}")
                return

        # spec 3: first bar of the test (or any flat book): buy state ETF with 0.97 x cash
        if not ctx.positions() and not ctx.pending():
            qty = math.floor(p["haircut"] * ctx.cash / bars[self.state].c)
            if qty > 0:
                ctx.buy(self.state, qty, at=p["fill"], tag=f"buy {self.state}")
                self.started = True
