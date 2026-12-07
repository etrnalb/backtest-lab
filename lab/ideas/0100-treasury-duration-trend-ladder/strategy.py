"""0100 - Treasury duration ladder: TLT while trending up, else IEF while trending up, else SHY."""


class Strategy:
    symbols = ["SPY", "TLT", "IEF", "SHY"]
    timeframe = "1Day"
    warmup_bars = 155
    params = dict(window=150, band=0.01, cash_frac=0.97, fill="next_open")

    def on_bar(self, ctx, t, bars):
        p = self.params
        n = p["window"]
        # spec 3: processed bar needs all four symbols, with the last 155 bars on the same dates
        # held ETF is read from the engine every bar (#6)
        held = [s for s in ("TLT", "IEF", "SHY") if ctx.position(s) > 0]
        cur = held[0] if held else None

        # known_bugs #37: skipping a bar while holding or with an order pending would freeze exit logic
        exposed = bool(held) or bool(ctx.pending())

        def skip():
            if exposed:
                raise RuntimeError(f"0100: dates misaligned at {t}")
            return

        if any(s not in bars for s in self.symbols):
            return skip()
        hists = {s: ctx.history(s, 155) for s in self.symbols}
        if any(len(h) < 155 for h in hists.values()):
            return  # warmup skip
        dates = [b.t for b in hists["SPY"]]
        if any([b.t for b in hists[s]] != dates for s in self.symbols):
            return skip()

        # one-order-at-a-time: any pending order (buys or sells, #36) blocks a new switch
        if ctx.pending():
            return

        def trend(sym, holding):
            c = bars[sym].c
            avg = sum(b.c for b in hists[sym][-n:]) / n
            # spec 3: hysteresis band of 1% around the 150-day mean
            return c >= p["band_lo"] * avg if holding else c > p["band_hi"] * avg

        p = dict(p, band_lo=1 - p["band"], band_hi=1 + p["band"])
        # spec 3: exit TLT only if close < 0.99*sT; enter only if close > 1.01*sT
        if trend("TLT", cur == "TLT"):
            want = "TLT"
        elif trend("IEF", cur == "IEF"):
            want = "IEF"
        else:
            want = "SHY"
        if want == cur:
            return

        # spec 3: sell held at next open, buy D at next open with 0.97 x (cash + 0.97 x old value)
        proceeds = 0.0
        if cur:
            qty_old = ctx.position(cur)
            proceeds = p["cash_frac"] * qty_old * bars[cur].c
            ctx.sell(cur, qty_old, at=p["fill"], tag="duration step-out")
        qty = int(p["cash_frac"] * (ctx.cash + proceeds) // bars[want].c)
        if qty > 0:
            ctx.buy(want, qty, at=p["fill"], tag="duration buy " + want)
