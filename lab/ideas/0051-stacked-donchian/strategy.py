"""
0051 - Stacked: half in SSO plus the 0023 Donchian trend sleeve (100-day high in, 50-day low out) in the other half.
Spec: lab/ideas/0051-stacked-donchian/spec.md. Market-on-close fills, signals lagged one bar.
"""


class Strategy:
    # spec 2: SPY first, SSO is the core, the other 30 symbols are the sleeve universe; daily bars
    symbols = ["SPY", "SSO", "QQQ", "IWM", "DIA", "MDY", "XLK", "XLF", "XLE", "XLV", "XLI", "XLY", "XLP", "XLU",
               "XLB", "SMH", "XBI", "KRE", "XHB", "IYT", "EFA", "EEM", "EWJ", "FXI", "EWZ", "TLT", "IEF",
               "HYG", "GLD", "SLV", "VNQ"]
    timeframe = "1Day"
    warmup_bars = 102
    params = dict(entry_window=100, exit_window=50, max_positions=10, core_weight=0.50, sleeve_weight=0.049,
                  cash_use=0.998, core="SSO", fill="close")

    def on_bar(self, ctx, t, bars):
        # spec 3: act only on bars where SPY has a bar
        if "SPY" not in bars:
            return
        p = self.params
        core = p["core"]
        n_in, n_out = p["entry_window"], p["exit_window"]

        # spec 3 RESET BAR: first call of the test, or SPY's calendar year changed since its previous bar
        spy = ctx.history("SPY", 2)
        reset = not getattr(self, "started", False) or spy[-1].t.year != spy[-2].t.year
        self.started = True

        # (1) sleeve exits: close_s < min of the 50 closes before s (s = the symbol's previous bar)
        sold = set()
        for sym in ctx.positions():
            if sym == core or sym not in bars:
                continue
            closes = ctx.closes(sym, n_out + 2)             # 50 before s, then s, then today (unused)
            if len(closes) == n_out + 2 and closes[-2] < min(closes[:-2]):
                ctx.close(sym, at=p["fill"], tag="50d low exit")
                sold.add(sym)

        # (2) and (3): annual core reset; also buy the core on any bar where none is held
        if core in bars:
            if reset and ctx.position(core):
                ctx.close(core, at=p["fill"], tag="core reset sell")
            if not ctx.position(core):
                self.buy_at_close(ctx, bars, core, p["core_weight"], "core buy")

        # (4) sleeve entries: close_s > max of the 100 closes before s
        held = ctx.positions()
        free = p["max_positions"] - len([s for s in held if s != core])
        if free <= 0:
            return
        cands = []
        for sym in self.symbols:
            if sym == core or sym not in bars or sym in held or sym in sold:
                continue
            closes = ctx.closes(sym, n_in + 2)              # s-100 ... s, then today (unused)
            if len(closes) == n_in + 2 and closes[-2] > max(closes[:-2]):
                ret = closes[-2] / closes[0] - 1            # spec 3 ranking: close_s / close_(s-100) - 1
                cands.append((-ret, sym))                   # highest return first; ties alphabetical
        for _, sym in sorted(cands)[:free]:
            self.buy_at_close(ctx, bars, sym, p["sleeve_weight"], "100d high entry")

    def buy_at_close(self, ctx, bars, sym, weight, tag):
        # spec 3 sizing: floor(max(0, min(weight * portfolio_value, 0.998 * cash)) / close_t); known_bugs #18
        dollars = max(0.0, min(weight * ctx.portfolio_value, self.params["cash_use"] * ctx.cash))
        qty = int(dollars // bars[sym].c)
        if qty > 0:
            ctx.buy(sym, qty, at=self.params["fill"], tag=tag)
