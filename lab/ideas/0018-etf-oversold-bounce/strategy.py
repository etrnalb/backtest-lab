"""
0018 — Oversold bounce across 30 ETFs (daily Yahoo bars, split/dividend adjusted, run by tools/local_engine.py).

Spec rules: 2-day Wilder RSI < 10 AND close > 200-day SMA -> buy; exit when close > 5-day SMA;
up to 5 positions, each 1/5 of the account, lowest RSI first; all orders fill at the next day's open.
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
    # spec "Parameters": RSI length 2, threshold 10, averages 200 and 5, 5 slots
    params = dict(rsi_len=2, rsi_below=10, sma_trend=200, sma_exit=5, slots=5, fill="next_open")

    def on_bar(self, ctx, t, bars):
        p = self.params
        held = ctx.positions()

        # spec 3: exit a holding when its close > its 5-day SMA (checked every bar for every holding)
        exiting = set()
        for sym in held:
            if sym in bars and not ctx.pending(sym):
                cx = ctx.closes(sym, p["sma_exit"])
                if len(cx) == p["sma_exit"] and bars[sym].c > sum(cx) / p["sma_exit"]:
                    ctx.close(sym, at=p["fill"], tag="bounce exit")   # spec 4: next open
                    exiting.add(sym)

        # spec 2: up to 5 positions at once (count pending buys)
        waiting_buys = [o for o in ctx.pending() if o.qty > 0]
        free = p["slots"] - (len(held) - len(exiting)) - len(waiting_buys)
        if free <= 0:
            return

        # spec 1: ETFs not held with 2-day Wilder RSI < 10 and close > 200-day SMA
        # (ETFs without bars yet are skipped; they join once 200 bars exist)
        cands = []
        for sym in self.symbols:
            if sym not in bars or sym in held or ctx.pending(sym):
                continue
            closes = ctx.closes(sym, p["sma_trend"])
            if len(closes) < p["sma_trend"]:
                continue
            rsi = wilder_rsi(ctx.closes(sym, 60), p["rsi_len"])
            if rsi is not None and rsi < p["rsi_below"] and bars[sym].c > sum(closes) / p["sma_trend"]:
                cands.append((rsi, sym))

        # spec 2: lowest RSI first, each sized at 1/5 of the account, no leverage
        # (engine never checks cash: cap by cash + exit proceeds - pending buys; 2% buffer for gap/slippage)
        picks = sorted(cands)[:free]
        if not picks:
            return
        avail = (ctx.cash + sum(ctx.position(s) * bars[s].c for s in exiting)
                 - sum(o.qty * ctx.closes(o.symbol, 1)[-1] for o in waiting_buys))
        budget = min(ctx.portfolio_value / p["slots"], avail / len(picks))
        for rsi, sym in picks:
            qty = int(budget // (bars[sym].c * 1.02))
            if qty > 0:
                ctx.buy(sym, qty, at=p["fill"], tag="oversold buy")   # spec 4: next open
