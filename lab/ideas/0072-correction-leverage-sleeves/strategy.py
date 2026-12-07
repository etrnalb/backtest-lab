"""
0072 - Correction leverage: five index sleeves hold the 1x ETF normally and the 2x ETF from a 10% correction
(vs the prior 252-day high) until the index is within 2% of that high. All orders market-on-close (at="close").
"""

SLEEVES = [("SPY", "SSO"), ("QQQ", "QLD"), ("IWM", "UWM"), ("MDY", "MVV"), ("DIA", "DDM")]


class Strategy:
    symbols = ["SPY", "QQQ", "IWM", "MDY", "DIA", "SSO", "QLD", "UWM", "MVV", "DDM"]
    timeframe = "1Day"
    warmup_bars = 0
    params = dict(enter_dd=0.10, exit_dd=0.02, window=252)

    def init(self, ctx):
        self.state = ["NORMAL"] * len(SLEEVES)      # spec 3: every sleeve starts NORMAL
        self.last_year = None                       # year of the last full reset

    def on_bar(self, ctx, t, bars):
        p = self.params
        # spec 3: act only on complete bars (all 10 symbols have a bar); otherwise change nothing
        if any(s not in bars for s in self.symbols):
            return

        # spec 3: update each sleeve's state from its 1x ETF, excluding the current close
        for i, (one_x, _) in enumerate(SLEEVES):
            cl = ctx.closes(one_x, p["window"] + 1)
            if len(cl) < p["window"] + 1:
                continue                            # state stays as is (NORMAL)
            prior = cl[:-1]
            dd = prior[-1] / max(prior) - 1
            if self.state[i] == "NORMAL" and dd <= -p["enter_dd"]:
                self.state[i] = "DIP"
            elif self.state[i] == "DIP" and dd >= -p["exit_dd"]:
                self.state[i] = "NORMAL"

        wanted = [SLEEVES[i][0] if self.state[i] == "NORMAL" else SLEEVES[i][1] for i in range(len(SLEEVES))]

        if self.last_year != t.year:
            # spec 3: full reset (first complete bar of test and of each calendar year)
            self.last_year = t.year
            for sym in list(ctx.positions()):
                ctx.close(sym, at="close", tag="reset sell")
            budget = 0.998 * ctx.cash / len(SLEEVES)     # measured once after the sells
            for sym in wanted:
                qty = int(budget // bars[sym].c)
                if qty > 0:
                    ctx.buy(sym, qty, at="close", tag="reset buy")
            return

        # spec 3: other bars - switch sleeves whose held symbol differs from the wanted symbol
        held = ctx.positions()
        for i, pair in enumerate(SLEEVES):
            cur = next((s for s in pair if held.get(s)), None)
            if cur is None or cur == wanted[i]:      # nothing held -> waits for next reset
                continue
            before = ctx.cash
            ctx.close(cur, at="close", tag="switch sell")
            proceeds = ctx.cash - before
            qty = int(0.998 * min(proceeds, ctx.cash) // bars[wanted[i]].c)
            if qty > 0:
                ctx.buy(wanted[i], qty, at="close", tag="switch buy")
