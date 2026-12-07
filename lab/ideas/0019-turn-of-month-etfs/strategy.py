"""
0019 - Turn-of-month on 4 equity ETFs (spec: lab/ideas/0019-turn-of-month-etfs/spec.md).
Buy at the open after the first bar dated day >= 27; sell at the open after the 3rd bar of the next month.
Daily bars, fills at the next open.
"""


class Strategy:
    symbols = ["SPY", "QQQ", "IWM", "MDY"]
    timeframe = "1Day"
    warmup_bars = 1          # need the previous bar's date to detect the first bar dated >= 27
    params = dict(dom_threshold=27, exit_day=3, weight=0.25, max_hold_bars=12,
                  cash_buffer=0.01, fill="next_open")

    def __init__(self):
        self.signal_ym = {}      # sym -> (year, month) of the entry-signal bar
        self.new_month_bars = {} # sym -> bars dated after the signal month
        self.held_bars = {}      # sym -> bars seen while holding

    def on_bar(self, ctx, t, bars):
        p = self.params
        held = ctx.positions()

        # forget finished trades (flat and nothing pending)
        for sym in list(self.signal_ym):
            if not held.get(sym) and not ctx.pending(sym):
                self.signal_ym.pop(sym, None)
                self.new_month_bars.pop(sym, None)
                self.held_bars.pop(sym, None)

        # exits: every held symbol checked every bar (known_bugs #6)
        exit_proceeds = 0.0
        for sym, qty in held.items():
            if sym not in bars:
                continue
            d = bars[sym].t.date()
            ym = self.signal_ym.get(sym)
            if ym is not None and (d.year, d.month) > ym:
                self.new_month_bars[sym] = self.new_month_bars.get(sym, 0) + 1
            self.held_bars[sym] = self.held_bars.get(sym, 0) + 1
            if any(o.qty < 0 for o in ctx.pending(sym)):
                continue
            # spec 3: exit at next open after the close of trading day 3 of the new month
            time_exit = self.new_month_bars.get(sym, 0) >= p["exit_day"]
            # spec 3: safety exit when older than 12 trading bars (or no entry state at all)
            safety = ym is None or self.held_bars[sym] > p["max_hold_bars"]
            if time_exit or safety:
                ctx.close(sym, at=p["fill"], tag="tom exit" if time_exit else "safety exit")
                exit_proceeds += qty * bars[sym].c

        # entries: first bar of the month dated day >= 27, not holding or pending
        pending_buy_cost = sum(o.qty * ctx.closes(o.symbol, 1)[-1] * (1 + p["cash_buffer"])
                               for o in ctx.pending() if o.qty > 0 and o.kind == "market")
        available = ctx.cash + exit_proceeds - pending_buy_cost
        for sym in self.symbols:
            if sym not in bars or held.get(sym) or ctx.pending(sym):
                continue
            hist = ctx.history(sym, 2)
            if len(hist) < 2:
                continue
            d, prev = hist[-1].t.date(), hist[-2].t.date()
            first_late_bar = d.day >= p["dom_threshold"] and (
                (prev.year, prev.month) != (d.year, d.month) or prev.day < p["dom_threshold"])
            if not first_late_bar:
                continue
            # spec 3: 25% of portfolio_value at signal close, whole shares, capped by cash (known_bugs #18)
            est_px = bars[sym].c * (1 + p["cash_buffer"])
            budget = min(p["weight"] * ctx.portfolio_value, available)
            qty = int(budget // est_px)
            if qty > 0:
                ctx.buy(sym, qty, at=p["fill"], tag="tom buy")
                available -= qty * est_px
                self.signal_ym[sym] = (d.year, d.month)
                self.new_month_bars[sym] = 0
                self.held_bars[sym] = 0
