"""
LOCAL STRATEGY TEMPLATE (US stocks & ETFs via Alpaca data, run by tools/local_engine.py)

How it works:
  - symbols / timeframe ("1Day", "1Hour", "15Min", "1Min") / warmup_bars / params are class settings.
  - on_bar(ctx, t, bars) is called once per bar time. `bars` = {symbol: Bar(t, o, h, l, c, v)} for symbols
    that traded at t. t is the 3:00 pm CT close for daily bars, the bar START (Chicago) for intraday bars.
  - ctx.buy / ctx.sell / ctx.close default to at="next_open" (fills next bar's open). at="close" = this close.
  - ctx.stop / ctx.limit place resting orders; give them the same oco="..." to make a bracket.
  - ctx.positions(), ctx.position(sym), ctx.pending(sym), ctx.closes(sym, n), ctx.history(sym, n),
    ctx.portfolio_value, ctx.cash.
Keep params few and fixed in spec.md. Never read data beyond what ctx gives you (no look-ahead).

EXAMPLE: oversold bounce across an ETF list (2-day RSI < 10, above 200-day average, exit above 5-day average),
up to `slots` positions, equal weight, fills at the next open.
"""


def wilder_rsi(closes, n=2):
    if len(closes) < n + 1:
        return None
    gains = [max(b - a, 0.0) for a, b in zip(closes[:-1], closes[1:])]
    losses = [max(a - b, 0.0) for a, b in zip(closes[:-1], closes[1:])]
    ag, al = sum(gains[:n]) / n, sum(losses[:n]) / n
    for g, l in zip(gains[n:], losses[n:]):
        ag, al = (ag * (n - 1) + g) / n, (al * (n - 1) + l) / n
    return 100.0 if al == 0 else 100 - 100 / (1 + ag / al)


class Strategy:
    symbols = ["SPY", "QQQ", "IWM", "DIA", "MDY", "XLK", "XLF", "XLE", "XLV", "XLI", "XLY", "XLP", "XLU",
               "XLB", "SMH", "XBI", "KRE", "XHB", "IYT", "EFA", "EEM", "EWJ", "FXI", "EWZ", "TLT", "IEF",
               "HYG", "GLD", "SLV", "VNQ"]
    timeframe = "1Day"
    warmup_bars = 200
    params = dict(rsi_below=10, slots=5, fill="next_open")

    def on_bar(self, ctx, t, bars):
        p = self.params
        held = ctx.positions()

        # 1. exits: closed above the 5-day average
        exiting = set()
        for sym in held:
            if sym in bars and not ctx.pending(sym):
                c5 = ctx.closes(sym, 5)
                if len(c5) == 5 and bars[sym].c > sum(c5) / 5:
                    ctx.close(sym, at=p["fill"], tag="bounce exit")
                    exiting.add(sym)

        # 2. entries: most oversold first, while slots are free
        waiting_buys = [o for o in ctx.pending() if o.qty > 0]
        free = p["slots"] - (len(held) - len(exiting)) - len(waiting_buys)
        if free <= 0:
            return
        cands = []
        for sym in self.symbols:
            if sym not in bars or sym in held or ctx.pending(sym):
                continue
            closes = ctx.closes(sym, 200)
            if len(closes) < 200:
                continue
            rsi = wilder_rsi(ctx.closes(sym, 60), 2)
            if rsi is not None and rsi < p["rsi_below"] and bars[sym].c > sum(closes) / 200:
                cands.append((rsi, sym))
        size = ctx.portfolio_value / p["slots"]
        for rsi, sym in sorted(cands)[:free]:
            qty = int(size // bars[sym].c)
            if qty > 0:
                ctx.buy(sym, qty, at=p["fill"], tag="oversold buy")
