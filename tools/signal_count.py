#!/usr/bin/env python3
"""Frequency check: how often does a signal change, using PRICES ONLY (no returns, no P&L, nothing from 2023 on).

Write a tiny rule file (a few lines straight from the spec), e.g. rule_0099.py:

    SYMBOLS = ["SPY", "GLD"]
    WARMUP = 155
    def state(h):                      # h = {symbol: list of closes up to and including today}
        return "SPY" if h["SPY"][-1] > sum(h["SPY"][-150:]) / 150 else "GLD"

`state` returns any hashable label for what the strategy would hold / do today (a symbol, a tuple of symbols, "cash", True/False...).
Every change of label counts as one event. Run:

    python tools/signal_count.py rule_0099.py [--daily-dir lab/data/1Day]

It reports events per period (build 2017-2022, unseen Nov 2010-2016), events per year, and the share of days in each state.
Compare with the class minimums in CLAUDE.md before any spec is accepted. Standard library only.
"""
import argparse
import csv
import importlib.util
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PERIODS = {"build": ("2017-01-01", "2022-12-31"), "unseen": ("2010-11-01", "2016-12-31")}
LIMIT = "2022-12-31"  # the holdout vault: never read past this date


def load_closes(path):
    out = {}
    with open(path, newline="") as f:
        for r in csv.DictReader(f):
            d = r["t"][:10]
            if d <= LIMIT:
                out[d] = float(r["c"])
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("rule_file")
    ap.add_argument("--daily-dir", default=str(ROOT / "lab" / "data" / "1Day"))
    a = ap.parse_args()

    spec = importlib.util.spec_from_file_location("rule", a.rule_file)
    rule = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(rule)
    symbols, warmup = list(rule.SYMBOLS), int(getattr(rule, "WARMUP", 0))

    series = {s: load_closes(Path(a.daily_dir) / f"{s}.csv") for s in symbols}
    dates = sorted(set.intersection(*[set(v) for v in series.values()]))
    if len(dates) <= warmup:
        sys.exit("not enough common history for WARMUP")
    closes = {s: [series[s][d] for d in dates] for s in symbols}

    states = [None] * len(dates)
    for i in range(warmup, len(dates)):
        states[i] = rule.state({s: closes[s][: i + 1] for s in symbols})

    print(f"rule: {a.rule_file}   symbols: {','.join(symbols)}   common bars: {len(dates)} ({dates[0]} .. {dates[-1]})")
    for name, (start, end) in PERIODS.items():
        idx = [i for i, d in enumerate(dates) if start <= d <= end and states[i] is not None]
        if not idx:
            print(f"{name}: no evaluable days (warmup eats the period?)")
            continue
        seq = [states[i] for i in idx]
        events = sum(1 for x, y in zip(seq, seq[1:]) if x != y)
        years = (len(seq)) / 252
        share = Counter(seq)
        mix = ", ".join(f"{k}: {v / len(seq):.0%}" for k, v in share.most_common(6))
        print(f"{name:7s} {dates[idx[0]]}..{dates[idx[-1]]}  events {events:4d}  per year {events / years:5.1f}  | {mix}")
    print("(events = changes of state; a strategy's trade count is usually events x legs. No returns are computed.)")


if __name__ == "__main__":
    main()
