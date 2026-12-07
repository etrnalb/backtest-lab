"""
0070 - Illiquidity shock: monthly hold the top 4 of 13 sector ETFs (SMH dropped, spec amendment 2026-12-05;
known_bugs #26)
Monthly hold the 4 sector ETFs with the highest short/long Amihud ratio.
Market-on-close fills (at="close"), signal uses only bars before the current one for volume/illiquidity.
"""
import math


class Strategy:
    symbols = ["SPY", "XLK", "XLF", "XLE", "XLV", "XLI", "XLY", "XLP", "XLU", "XLB", "XBI", "KRE", "XHB", "IYT"]
    timeframe = "1Day"
    warmup_bars = 0
    params = dict(short=21, long=252, top=4, buffer=0.998)

    prev_month = None        # (year, month) of the previous complete bar
    last_reset_year = None   # year of the last full reset
    started = False

    def on_bar(self, ctx, t, bars):
        p = self.params
        # spec 3: act only on complete bars (all 14 symbols have a bar); otherwise change no state
        if not all(s in bars for s in self.symbols):
            return
        month = (t.year, t.month)
        is_first = not self.started
        is_signal = is_first or month != self.prev_month
        self.started = True
        self.prev_month = month
        if not is_signal:
            return

        sector = self.symbols[1:]
        scores = {}
        for sym in sector:
            h = ctx.history(sym, p["long"] + 2)          # 254 bars
            if len(h) < p["long"] + 2:
                continue
            h = h[:-1]                                    # drop current bar -> 253
            vals = []                                     # illiq per day for last 252, None if v == 0
            for d in range(1, len(h)):
                if h[d].v == 0:
                    vals.append(None)
                else:
                    vals.append(abs(h[d].c / h[d - 1].c - 1) / (h[d].c * h[d].v))
            long_u = [x for x in vals if x is not None]
            short_u = [x for x in vals[-p["short"]:] if x is not None]
            if len(long_u) < 250 or len(short_u) < 20:
                continue
            L = sum(long_u) / len(long_u)
            if L == 0:
                continue
            scores[sym] = (sum(short_u) / len(short_u)) / L

        if len(scores) == len(sector):
            ranked = sorted(sector, key=lambda s: (-scores[s], sector.index(s)))
            wanted = ranked[:p["top"]]
        else:
            wanted = ["SPY"]

        held = ctx.positions()
        reset = is_first or t.year != self.last_reset_year
        if reset:
            self.last_reset_year = t.year
            for sym in held:
                ctx.sell(sym, held[sym], at="close", tag="reset sell")
            to_buy = list(wanted)
        else:
            for sym in held:
                if sym not in wanted:
                    ctx.sell(sym, held[sym], at="close", tag="rotate sell")
            to_buy = [s for s in wanted if s not in held]

        if not to_buy:
            return
        B = p["buffer"] * ctx.cash / len(to_buy)          # measured once, after all sells
        for sym in to_buy:                                # rank order
            qty = math.floor(B / bars[sym].c)
            if qty > 0:
                ctx.buy(sym, qty, at="close", tag="buy")
