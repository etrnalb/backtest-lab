#!/usr/bin/env python3
"""Checks for the optional engine models (leverage cap, margin call, financing, commission, regular hours).
    python tools/test_engine_models.py
Uses fake data only; nothing here reads lab/data."""
import csv
import sys
import tempfile
import types
import unittest
from datetime import datetime, timedelta
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import local_engine as le  # noqa: E402


def daily(prices, start=datetime(2020, 1, 6, 15, 0, tzinfo=le.CT)):
    out, t = [], start
    for p in prices:
        out.append(le.Bar(t, p, p, p, p, 1e6))
        t += timedelta(days=1)
    return out


class Fake:
    """Strategy that does what `script` says on bar number i: {i: [("buy"|"sell", qty)]}"""
    symbols = ["XYZ"]
    timeframe = "1Day"

    def __init__(self, script=None):
        self.script, self.i = script or {}, 0

    def on_bar(self, ctx, t, bars):
        for kind, q in self.script.get(self.i, []):
            (ctx.buy if kind == "buy" else ctx.sell)("XYZ", q)
        self.i += 1


def run(script, prices, engine=None, bench_prices=None):
    le.Order._ids = 0
    le.DATA_LOADER = lambda s, tf: daily(prices if s == "XYZ" else (bench_prices or prices))

    class S(Fake):
        pass
    S.engine = engine or {}
    inst = S(script)
    strat_cls = lambda: inst
    eng = le.Engine(strat_cls, {"slippage_bps": 0, "benchmark": "XYZ", "cash": 100_000, "engine": engine or {}})
    eng.run("2020-01-01", "2020-12-31")
    return eng


class Models(unittest.TestCase):
    def test_off_by_default(self):
        e = run({0: [("buy", 5000)]}, [100] * 5)          # 500k notional on 100k cash: no cap -> allowed, as before
        self.assertEqual(len(e.trades), 1)
        self.assertEqual(e.trades[0][6], 5000)

    def test_leverage_cap_cuts_open(self):
        e = run({0: [("buy", 5000)]}, [100] * 5, {"max_leverage": 2.0})
        self.assertEqual(e.trades[0][6], 2000)              # 2x of 100k equity at $100
        self.assertEqual(e.lev_trimmed, 1)

    def test_leverage_cap_never_cuts_closing(self):
        e = run({0: [("buy", 1500)], 2: [("sell", 1500)]}, [100] * 6, {"max_leverage": 2.0})
        self.assertEqual(e.trades[0][6], 1500)
        self.assertEqual(e.lev_trimmed, 0)

    def test_leverage_cap_applies_to_shorts(self):
        e = run({0: [("sell", 5000)]}, [100] * 5, {"max_leverage": 4.0})
        self.assertEqual(e.trades[0][6], 4000)

    def test_margin_call_liquidates(self):
        prices = [100, 100, 100, 80, 80, 80]
        e = run({0: [("buy", 4000)]}, prices, {"max_leverage": 4.0, "maintenance_margin": 0.25})
        self.assertEqual(e.margin_calls, 1)
        self.assertEqual(len(e.trades), 1)
        self.assertFalse(e.pos["XYZ"]["qty"])

    def test_margin_call_cancels_all_pending(self):
        class Two(Fake):
            def on_bar(self, ctx, t, bars):
                if self.i == 0:
                    ctx.buy("XYZ", 4000)
                    ctx.stop("XYZ", -4000, 10.0, "far stop")       # resting order that must disappear with the margin call
                self.i += 1
        le.Order._ids = 0
        le.DATA_LOADER = lambda s, tf: daily([100, 100, 100, 80, 80, 80])
        eng = le.Engine(lambda: Two(), {"slippage_bps": 0, "benchmark": "XYZ", "cash": 100_000,
                                         "engine": {"max_leverage": 4.0, "maintenance_margin": 0.25}})
        eng.run("2020-01-01", "2020-12-31")
        self.assertEqual(eng.margin_calls, 1)
        self.assertEqual(eng.orders, [])

    def test_report_hook_lands_in_stats(self):
        class Rep(Fake):
            def report(self):
                return {"SkippedDays": 3}
        le.Order._ids = 0
        le.DATA_LOADER = lambda s, tf: daily([100] * 5)
        eng = le.Engine(lambda: Rep(), {"slippage_bps": 0, "benchmark": "XYZ", "cash": 100_000, "engine": {}})
        eng.run("2020-01-01", "2020-12-31")
        self.assertEqual(eng.stats("")["SkippedDays"], "3")

    def test_no_margin_call_when_safe(self):
        e = run({0: [("buy", 2000)]}, [100, 100, 95, 95, 95], {"max_leverage": 4.0, "maintenance_margin": 0.25})
        self.assertEqual(e.margin_calls, 0)

    def test_interest_on_borrowed_cash(self):
        # 3000 shares at 100 on 100k cash -> cash -200k; 3.65%/yr = 0.01%/day -> $20 per overnight day
        e = run({0: [("buy", 3000)]}, [100] * 5, {"margin_interest_annual": 0.0365})
        self.assertGreater(e.financing, 0)
        self.assertAlmostEqual(e.financing, 20.0 * 3, delta=25.0)

    def test_borrow_fee_on_shorts(self):
        e = run({0: [("sell", 1000)]}, [100] * 5, {"borrow_fee_annual": 0.0365})   # 100k short, 0.01%/day = $10/day
        self.assertAlmostEqual(e.financing, 10.0 * 3, delta=15.0)

    def test_commission(self):
        e = run({0: [("buy", 1000)], 2: [("sell", 1000)]}, [100] * 5, {"commission_per_share": 0.0035})
        self.assertAlmostEqual(e.trades[0][8], 7.0, places=2)                    # 1000 sh x 0.0035 x 2 fills

    def test_regular_hours_filter(self):
        import data as real_data
        rows = []
        for day, start_utc in (("2019-11-27", 9), ("2019-11-29", 9)):               # Wed normal, Fri half day (EST: UTC = ET+5)
            base = datetime.fromisoformat(day + "T00:00:00+00:00") + timedelta(hours=start_utc)
            for k in range(0, 16 * 12):                                           # 04:00..20:00 ET every 5 min
                t = base + timedelta(minutes=5 * k)
                rows.append([t.strftime("%Y-%m-%dT%H:%M:%SZ"), 10, 10, 10, 10, 100])
        with tempfile.TemporaryDirectory() as d:
            f = Path(d) / "AAA.csv"
            with open(f, "w", newline="") as fh:
                w = csv.writer(fh)
                w.writerow(["t", "o", "h", "l", "c", "v"])
                w.writerows(rows)
            fake = types.SimpleNamespace(download=lambda s, tf: f)
            sys.modules["data"] = fake
            le.DATA_LOADER = None
            try:
                bars = le.load_bars("AAA", "5Min", regular_only=True)
            finally:
                sys.modules["data"] = real_data
        by_day = {}
        for b in bars:
            by_day.setdefault(b.t.date().isoformat(), []).append(b.t)
        self.assertEqual(len(by_day["2019-11-27"]), 78)                           # 9:30-16:00 ET
        self.assertEqual(len(by_day["2019-11-29"]), 42)                           # 9:30-13:00 ET half day
        self.assertEqual(by_day["2019-11-27"][0].strftime("%H:%M"), "08:30")      # Chicago label
        self.assertEqual(by_day["2019-11-27"][-1].strftime("%H:%M"), "14:55")


if __name__ == "__main__":
    unittest.main(verbosity=2)
