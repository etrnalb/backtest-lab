"""
0029: leveraged-ETF trend filter. Hold each 2x ETF only while its unleveraged index is above its 100-day average.
Rules: spec.md. Daily bars, fills at the next open.
"""
from math import floor

# spec 2: signal symbol (never traded) -> traded 2x ETF
PAIRS = {"SPY": "SSO", "QQQ": "QLD", "MDY": "MVV", "IWM": "UWM", "DIA": "DDM", "XLK": "ROM", "XLF": "UYG",
         "XLE": "DIG"}


class Strategy:
    symbols = ["SPY", "QQQ", "MDY", "IWM", "DIA", "XLK", "XLF", "XLE",
               "SSO", "QLD", "MVV", "UWM", "DDM", "ROM", "UYG", "DIG"]
    timeframe = "1Day"
    warmup_bars = 120
    params = dict(sma=100, band=0.01, buffer=0.02, slots=8, fill="next_open")

    def on_bar(self, ctx, t, bars):
        p = self.params
        if "SPY" not in bars:  # spec 3: no SPY bar, do nothing
            return

        entries = []  # (strength, traded symbol)
        proceeds = 0.0
        for signal, traded in PAIRS.items():
            # spec 3: both bars present, no pending order, 100 signal closes including t
            if signal not in bars or traded not in bars or ctx.pending(traded):
                continue
            closes = ctx.closes(signal, p["sma"])
            if len(closes) < p["sma"]:
                continue
            m = sum(closes) / p["sma"]
            c = bars[signal].c
            qty = ctx.position(traded)
            if qty:
                if c < (1 - p["band"]) * m:  # spec 3 exit: below the lower band, sell all
                    proceeds += qty * bars[traded].c
                    ctx.close(traded, at=p["fill"], tag="trend exit")
            elif c > (1 + p["band"]) * m:  # spec 3 entry: level-based, above the upper band
                entries.append((c / m - 1, traded))

        # spec 3 sizing: cash plus this bar's exits, less the buffer
        spendable = (1 - p["buffer"]) * (ctx.cash + proceeds)
        target = (1 - p["buffer"]) * ctx.portfolio_value / p["slots"]
        # spec 3 ranking: strongest c/m - 1 first, ties alphabetical
        for _, traded in sorted(entries, key=lambda e: (-e[0], e[1])):
            price = bars[traded].c
            qty = floor(max(0.0, min(target, spendable)) / price)
            if qty > 0:
                ctx.buy(traded, qty, at=p["fill"], tag="trend entry")
                spendable -= qty * price
