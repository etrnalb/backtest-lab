"""
0092 GTAA-5: SPY, EFA, IEF, DBC, VNQ, each held only while close > SMA210 (checked on the first processed bar of each month).
Fills at next open (default). Equal 19% sleeves, no resizing, no leverage.
"""
import math


class Strategy:
    symbols = ["SPY", "EFA", "IEF", "DBC", "VNQ"]
    timeframe = "1Day"
    warmup_bars = 215
    params = dict(sma=210, hist=215, sleeve=0.19, cash_buffer=0.97, fill="next_open")

    def on_bar(self, ctx, t, bars):
        p = self.params
        # spec 3: processed bar requires an SPY bar (calendar symbol)
        if "SPY" not in bars:
            return
        # spec 3: rebalance bar = first processed bar of a calendar month (known at its own close)
        month = (t.year, t.month)
        spy_dates = [b.t for b in ctx.history("SPY", p["hist"])]
        if len(spy_dates) < p["hist"]:
            return  # warmup: nothing marked done

        # per-sleeve "done this month" flags; SPY bars counted within the month
        if getattr(self, "_month", None) != month:
            self._month = month
            self._nbars = 0
            self._done = {}
        self._nbars += 1
        if len(self._done) == len(self.symbols):
            return

        held = ctx.positions()
        # P = notional of OTHER pending BUY orders only (known_bugs #36)
        pending_buy_notional = 0.0
        for o in ctx.pending():
            if o.qty > 0:
                h = ctx.history(o.symbol, 1)
                if h:
                    pending_buy_notional += o.qty * h[-1].c

        for sym in self.symbols:
            if self._done.get(sym):
                continue
            hist = ctx.history(sym, p["hist"]) if sym in bars else []
            # spec 3: sleeve needs a bar and its last 215 bars must have the same dates as SPY
            if len(hist) < p["hist"] or [b.t for b in hist] != spy_dates:
                if held.get(sym, 0) > 0:
                    raise RuntimeError(f"{sym} held but not evaluable on {t}")
                continue  # not held: retry on the next SPY bar of the month
            self._done[sym] = True  # checked this month
            closes = [b.c for b in hist[-p["sma"]:]]
            sma = sum(closes) / p["sma"]
            c = bars[sym].c
            orders = ctx.pending(sym)

            if c > sma:
                # spec 3: buy if flat and no pending order
                if held.get(sym, 0) == 0 and not orders:
                    a = p["sleeve"] * ctx.portfolio_value
                    b = p["cash_buffer"] * ctx.cash - pending_buy_notional
                    qty = math.floor(min(a, b) / c)
                    if qty > 0:
                        ctx.buy(sym, qty, at=p["fill"], tag="above SMA210")
                        pending_buy_notional += qty * c
            else:
                # spec 3: sell all if held and no pending sell (known_bugs #36: side filter)
                if held.get(sym, 0) > 0 and not any(o.qty < 0 for o in orders):
                    ctx.sell(sym, held[sym], at=p["fill"], tag="at/below SMA210")

        # fail loudly: a sleeve still unchecked 5 bars into the month
        if self._nbars >= 5:
            missing = [s for s in self.symbols if not self._done.get(s)]
            if missing:
                raise RuntimeError(f"{missing[0]} not evaluable on {t}")
