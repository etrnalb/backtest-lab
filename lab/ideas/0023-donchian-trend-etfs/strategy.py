"""
0023 - Donchian trend following across 30 ETFs (100-day high in, 50-day low out).
Spec: lab/ideas/0023-donchian-trend-etfs/spec.md. Fills at the next bar's open.
"""


class Strategy:
    # spec 2: same 30 ETFs as 0018, daily bars
    symbols = ["SPY", "QQQ", "IWM", "DIA", "MDY", "XLK", "XLF", "XLE", "XLV", "XLI", "XLY", "XLP", "XLU",
               "XLB", "SMH", "XBI", "KRE", "XHB", "IYT", "EFA", "EEM", "EWJ", "FXI", "EWZ", "TLT", "IEF",
               "HYG", "GLD", "SLV", "VNQ"]
    timeframe = "1Day"
    warmup_bars = 100          # SPY needs 101 bars (today + previous 100); other symbols checked per bar
    params = dict(entry_window=100, exit_window=50, max_positions=10, cash_buffer=0.005, fill="next_open")

    def on_bar(self, ctx, t, bars):
        p = self.params
        n_in, n_out = p["entry_window"], p["exit_window"]
        held = ctx.positions()

        # spec 3 EXIT: close_t < min of previous 50 closes; checked every bar for every held symbol (known_bugs #6)
        exiting = set()
        exit_proceeds = 0.0
        for sym, qty in held.items():
            if sym not in bars:
                continue                               # no new bar today: nothing new to evaluate
            if ctx.pending(sym):
                if any(o.qty < 0 for o in ctx.pending(sym)):
                    exiting.add(sym)                   # exit already pending (known_bugs #8)
                    exit_proceeds += qty * bars[sym].c
                continue
            closes = ctx.closes(sym, n_out + 1)
            if len(closes) < n_out + 1:
                continue
            if bars[sym].c < min(closes[:-1]):
                ctx.close(sym, at=p["fill"], tag="50d low exit")
                exiting.add(sym)
                exit_proceeds += qty * bars[sym].c

        # pending buys count against slots (known_bugs #7) and against cash (known_bugs #18)
        waiting_buys = [o for o in ctx.pending() if o.qty > 0]
        free = p["max_positions"] - (len(held) - len(exiting)) - len(waiting_buys)
        if free <= 0:
            return
        pending_cost = 0.0
        for o in waiting_buys:
            last = ctx.closes(o.symbol, 1)
            pending_cost += o.qty * (last[-1] if last else 0.0)

        # spec 3 ENTRY: close_t > max of previous 100 closes; not held or pending; needs 101 bars (known_bugs #13)
        cands = []
        for sym in self.symbols:
            if sym not in bars or sym in held or ctx.pending(sym):
                continue
            closes = ctx.closes(sym, n_in + 1)
            if len(closes) < n_in + 1:
                continue
            if bars[sym].c > max(closes[:-1]):
                ret = bars[sym].c / closes[0] - 1      # spec 3 ranking: close_t / close_(t-100) - 1
                cands.append((-ret, sym))              # highest return first; ties alphabetical

        # spec 3 sizing: portfolio_value/10 at signal close, whole shares, capped by available cash with 0.5% buffer
        size = ctx.portfolio_value / p["max_positions"]
        avail = ctx.cash + exit_proceeds - pending_cost
        for _, sym in sorted(cands)[:free]:
            px = bars[sym].c
            qty = int(size // px)
            qty = min(qty, int(max(avail, 0.0) // (px * (1 + p["cash_buffer"]))))
            if qty > 0:
                ctx.buy(sym, qty, at=p["fill"], tag="100d high entry")
                avail -= qty * px * (1 + p["cash_buffer"])
