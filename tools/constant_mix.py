#!/usr/bin/env python3
"""Benchmark for Class A ideas: the same assets WITHOUT the timing signal.

Constant mix = equal weight in the given symbols, rebalanced daily, holding a fixed fraction F of the account
(F = the strategy's average exposure, e.g. stats.json TimeInvested); the rest sits in cash at 0%. Zero costs.
Also prints SPY buy & hold for the same dates. Prices only; never reads past 2022-12-31 (the holdout vault).

    python tools/constant_mix.py --symbols SPY,EFA,IEF --fraction 0.78 --period build
    python tools/constant_mix.py --symbols SPY,EFA,IEF --fraction 0.88 --period unseen

Output: CAGR, max drawdown, CAGR/|max drawdown| for the mix and for SPY. Standard library only.
"""
import argparse
import csv
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PERIODS = {"build": ("2017-01-01", "2022-12-31"), "unseen": ("2010-11-01", "2016-12-31")}
LIMIT = "2022-12-31"


def closes(path):
    out = {}
    with open(path, newline="") as f:
        for r in csv.DictReader(f):
            d = r["t"][:10]
            if d <= LIMIT:
                out[d] = float(r["c"])
    return out


def stats(equity, n_days):
    peak, dd = equity[0], 0.0
    for e in equity:
        peak = max(peak, e)
        dd = min(dd, e / peak - 1)
    cagr = (equity[-1] / equity[0]) ** (252 / n_days) - 1
    return cagr, dd


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--symbols", required=True)
    ap.add_argument("--fraction", type=float, required=True, help="average exposure of the strategy, 0..1")
    ap.add_argument("--period", choices=PERIODS, required=True)
    ap.add_argument("--daily-dir", default=str(ROOT / "lab" / "data" / "1Day"))
    a = ap.parse_args()
    syms = a.symbols.split(",")
    start, end = PERIODS[a.period]
    data = {s: closes(Path(a.daily_dir) / f"{s}.csv") for s in set(syms) | {"SPY"}}
    dates = [d for d in sorted(set.intersection(*[set(v) for v in data.values()])) if start <= d <= end]
    if len(dates) < 2:
        sys.exit("no common dates in that period")

    mix, spy = [1.0], [1.0]
    for p, d in zip(dates, dates[1:]):
        r = sum(data[s][d] / data[s][p] - 1 for s in syms) / len(syms)
        mix.append(mix[-1] * (1 + a.fraction * r))
        spy.append(spy[-1] * data["SPY"][d] / data["SPY"][p])
    n = len(dates) - 1
    print(f"{a.period} {dates[0]}..{dates[-1]}  assets {','.join(syms)}  fraction {a.fraction:.2f}")
    for name, eq in (("constant mix", mix), ("SPY buy&hold", spy)):
        cagr, dd = stats(eq, n)
        print(f"  {name:13s} CAGR {cagr:7.2%}   max drawdown {dd:7.2%}   CAGR/|DD| {cagr / abs(dd) if dd else float('inf'):5.2f}")


if __name__ == "__main__":
    main()
