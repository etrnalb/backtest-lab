"""
0097 - Index drawdown stop with rebound re-entry (SPY, QQQ, IWM sleeves).
Exit at -8% from the 252-day closing high; re-enter after +6% off the post-exit low (and above the stop line).
Market orders, fills at the next open.
"""
import math


class Strategy:
    symbols = ["SPY", "QQQ", "IWM"]
    timeframe = "1Day"
    warmup_bars = 255
    params = dict(stop=0.08, rebound=0.06, high_window=252, sleeve=0.31, cash_use=0.97, fill="next_open")

    def __init__(self, *a, **k):
        self.state = {}   # sym -> "IN" / "OUT" (absent = not started)
        self.low = {}     # sym -> lowest close since the OUT state began

    def on_bar(self, ctx, t, bars):
        p = self.params
        if "SPY" not in bars:
            return
        spy_dates = [b.t for b in ctx.history("SPY", 255)]
        if len(spy_dates) < 255:
            return
        for sym in self.symbols:
            # past warmup (SPY has 255 bars): fail loud, never freeze a sleeve silently (#6/#37)
            if sym not in bars:
                raise RuntimeError(f"0097: no bar for {sym} at {t} (SPY has one)")
            hist = ctx.history(sym, 255)
            # spec 3: processed bar needs the last 255 bars to be on the same dates as SPY
            if len(hist) < 255 or [b.t for b in hist] != spy_dates:
                raise RuntimeError(f"0097: {sym} bars not aligned with SPY at {t}")
            c = bars[sym].c
            high = max(b.c for b in hist[-p["high_window"]:])   # spec 3: H includes t
            st = self.state.get(sym)

            if st == "OUT":
                self.low[sym] = min(self.low[sym], c)           # spec 3: L from exit bar through t
            if ctx.pending(sym):                                # any pending order (buy or sell): wait
                continue

            held = ctx.position(sym) > 0
            if st == "IN" and not held:
                st = None                                       # buy never produced a position: retry as start
                self.state[sym] = None

            if held:
                # spec 3: exit when close <= 0.92 * H (checked every bar, #6)
                if c <= (1 - p["stop"]) * high:
                    ctx.close(sym, at=p["fill"], tag="drawdown stop")
                    self.state[sym] = "OUT"
                    self.low[sym] = c
            elif st is None:
                self._buy(ctx, sym, c, p)                       # spec 3: start of test, sleeve IN
            elif st == "OUT":
                if c >= (1 + p["rebound"]) * self.low[sym] and c > (1 - p["stop"]) * high:
                    self._buy(ctx, sym, c, p)

    def _buy(self, ctx, sym, c, p):
        # spec 3 sizing; pending BUY notional only (#36: o.qty > 0)
        pend = 0.0
        for o in ctx.pending():
            if o.qty > 0:
                oc = ctx.closes(o.symbol, 1)
                pend += o.qty * (oc[0] if oc else c)
        avail = p["cash_use"] * ctx.cash - pend          # spec 3 (amended): 0.97*cash - P
        if avail <= 0:
            return
        qty =math.floor(min(p["sleeve"] * ctx.portfolio_value, avail) / c)
        if qty > 0:
            ctx.buy(sym, qty, at=p["fill"], tag="enter")
            self.state[sym] = "IN"
