"""
0088 - Intra-region country-ETF reversal: weekly dollar-neutral long/short inside Europe and Asia-Pacific.
Signal bar = last SPY bar of each ISO week; orders fill at the next open (default).
"""
from datetime import date, timedelta


def easter(y):
    a, b, c = y % 19, y // 100, y % 100
    d, e = b // 4, b % 4
    f = (b + 8) // 25
    g = (b - f + 1) // 3
    h = (19 * a + b - d - g + 15) % 30
    i, k = c // 4, c % 4
    l = (32 + 2 * e + 2 * i - h - k) % 7
    m = (a + 11 * h + 22 * l) // 451
    mo = (h + l - 7 * m + 114) // 31
    day = (h + l - 7 * m + 114) % 31 + 1
    return date(y, mo, day)


def friday_closed(d):
    """True if NYSE is closed on Friday d (regular holidays only: Good Friday, Jan 1, Jul 4, Dec 25 incl. observed)."""
    if d == easter(d.year) - timedelta(days=2):
        return True
    if (d.month, d.day) in ((1, 1), (7, 4), (12, 25)):
        return True
    if d.year >= 2022 and (d.month, d.day) == (6, 19):              # Juneteenth on a Friday
        return True
    if (d.month, d.day) in ((7, 3), (12, 24), (6, 18)):              # Jul 4 / Dec 25 / Juneteenth on a Saturday -> observed Friday
        if (d + timedelta(days=1)).weekday() != 5:
            return False
        return d.month != 6 or d.year >= 2022
    return False                                                     # Sunday holidays are observed Monday: Friday stays open


class Strategy:
    EUROPE = ["EWD", "EWG", "EWI", "EWL", "EWN", "EWU"]
    ASIA = ["EWA", "EWH", "EWJ", "EWT", "EWY", "FXI"]
    symbols = ["SPY"] + EUROPE + ASIA
    timeframe = "1Day"
    warmup_bars = 10
    params = dict(lookback=5, n_long=2, n_short=2, legs=8, gross=0.98, fill="next_open")

    def __init__(self):
        self.last_signal_week = None
        self.cur_week = None
        self.cur_week_signalled = False

    def is_signal_bar(self, t):
        # spec 3: last SPY bar of the ISO week (calendar rule; no future bars are read)
        d = t.date()
        wd = d.weekday()
        if wd == 4:
            return True
        if wd == 3:
            return friday_closed(d + timedelta(days=1))
        return False

    def on_bar(self, ctx, t, bars):
        p = self.params
        if "SPY" not in bars:
            return
        wk = t.date().isocalendar()[:2]
        # fail-loud guard (known_bugs #25): a SPY week that ended with no signal means the holiday calendar is wrong
        if self.cur_week is not None and wk != self.cur_week and not self.cur_week_signalled:
            raise RuntimeError(f"0088: ISO week {self.cur_week} ended with no signal bar (holiday calendar incomplete)")
        if wk != self.cur_week:
            self.cur_week, self.cur_week_signalled = wk, False
        if not self.is_signal_bar(t):
            return
        self.cur_week_signalled = True
        if wk == self.last_signal_week:
            return
        self.last_signal_week = wk

        n = p["lookback"] + 1
        spy_dates = [b.t for b in ctx.history("SPY", n)]
        if len(spy_dates) < n:
            return
        held = ctx.positions()
        targets = {}                                   # sym -> +1 long / -1 short
        for region in (self.EUROPE, self.ASIA):
            elig = []
            for sym in region:
                if sym not in bars:
                    continue
                h = ctx.history(sym, n)
                if len(h) == n and [b.t for b in h] == spy_dates:   # spec 3: 6 bars, dates equal to SPY's
                    elig.append((h[-1].c / h[0].c - 1, sym))
            if len(elig) < 6:                          # spec 3: region has no target this week
                continue
            order = {s: i for i, s in enumerate(region)}
            for _, s in sorted(elig, key=lambda x: (x[0], order[x[1]]))[:p["n_long"]]:
                targets[s] = 1
            for _, s in sorted(elig, key=lambda x: (-x[0], order[x[1]]))[:p["n_short"]]:
                targets[s] = -1

        # spec 3: exits for every held ETF not a target on the same side (incl. flips)
        for sym, q in held.items():
            side = 1 if q > 0 else -1
            if targets.get(sym) != side:
                ctx.close(sym, at=p["fill"], tag="rebalance exit")

        # spec 3: open target legs not already held on that side (close was placed first so flips fill in order)
        for sym, side in targets.items():
            q = held.get(sym, 0)
            if q and (q > 0) == (side > 0):
                continue
            qty = int(p["gross"] * ctx.portfolio_value / p["legs"] // bars[sym].c)
            if qty <= 0:
                continue
            if not q and ctx.pending(sym):             # robustness: drop a stale unfilled entry (flips keep their close order)
                ctx.cancel(sym)
            if side > 0:
                ctx.buy(sym, qty, at=p["fill"], tag="long laggard")
            else:
                ctx.sell(sym, qty, at=p["fill"], tag="short leader")
