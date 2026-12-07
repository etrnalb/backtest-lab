#!/usr/bin/env python3
"""
Trade statistics for QuantConnect trade CSVs (standard library only).

Usage:
  python tools/analyze_trades.py one path/to/trades.csv
  python tools/analyze_trades.py compare lab/ideas/<id>/results

--scale N        divide dollar figures by N (e.g. to show results per $10k unit)
--merge-rolls    join trades split at a futures contract roll (only for old QuantConnect futures CSVs)

Prints a markdown report; `compare` writes results/summary.md and summary.json too.
"""
import csv
import json
import sys
from collections import defaultdict
from datetime import datetime
from pathlib import Path


def parse_time(s):
    s = s.strip().replace("Z", "+00:00")
    try:
        return datetime.fromisoformat(s)
    except ValueError:
        return datetime.strptime(s[:19], "%Y-%m-%d %H:%M:%S")


def load(path, merge=True):
    rows = []
    with open(path, newline="") as f:
        for r in csv.DictReader(f):
            if not r.get("Entry Time"):
                continue
            net = float(r["P&L"] or 0) - float(r.get("Fees") or 0)
            rows.append({"entry": parse_time(r["Entry Time"]), "exit": parse_time(r["Exit Time"]),
                         "raw_entry": r["Entry Time"], "raw_exit": r["Exit Time"],
                         "side": "long" if r["Direction"].strip().lower() in ("buy", "long", "0") else "short",
                         "net": net, "entry_px": float(r["Entry Price"] or 0), "exit_px": float(r["Exit Price"] or 0),
                         "symbol": r.get("Symbols", "")})
    rows.sort(key=lambda x: x["entry"])
    if not merge:
        return rows
    merged = []
    for r in rows:   # a contract roll shows up as exit == next entry, same side
        if merged and merged[-1]["raw_exit"] == r["raw_entry"] and merged[-1]["side"] == r["side"] \
                and merged[-1]["symbol"].rstrip("0123456789HMUZ") == r["symbol"].rstrip("0123456789HMUZ"):
            merged[-1]["net"] += r["net"]
            merged[-1]["exit"], merged[-1]["raw_exit"] = r["exit"], r["raw_exit"]
            merged[-1]["exit_px"] = r["exit_px"]
        else:
            merged.append(dict(r))
    return merged


def pf(nets):
    w = sum(x for x in nets if x > 0)
    l = -sum(x for x in nets if x <= 0)
    return w / l if l > 0 else float("inf")


def stats(trades, scale=1.0):
    if not trades:
        return {"trades": 0}
    nets = [t["net"] for t in trades]
    years = max((trades[-1]["exit"] - trades[0]["entry"]).days / 365.25, 0.25)
    eq = peak = dd = 0.0
    for x in sorted(trades, key=lambda t: t["exit"]):
        eq += x["net"]
        peak = max(peak, eq)
        dd = min(dd, eq - peak)
    srt = sorted(nets, reverse=True)
    by_year, by_side = defaultdict(float), defaultdict(list)
    for t in trades:
        by_year[t["exit"].year] += t["net"]
        by_side[t["side"]].append(t["net"])
    wins = [x for x in nets if x > 0]
    losses = [x for x in nets if x <= 0]
    total = sum(nets)
    return {
        "trades": len(nets), "trades_per_year": round(len(nets) / years, 1),
        "net": round(total, 0), "win_rate": round(len(wins) / len(nets), 3),
        "profit_factor": round(pf(nets), 2), "pf_without_best": round(pf(srt[1:]), 2),
        "pf_without_best3": round(pf(srt[3:]), 2),
        "top3_share_of_profit": round(sum(srt[:3]) / total, 2) if total > 0 else None,
        "avg_win": round(sum(wins) / len(wins), 0) if wins else 0,
        "avg_loss": round(sum(losses) / len(losses), 0) if losses else 0,
        "max_drawdown": round(dd, 0), "worst_trade": round(min(nets), 0),
        "avg_hold_days": round(sum((t["exit"] - t["entry"]).total_seconds() for t in trades) / len(trades) / 86400, 1),
        "per_micro_per_year": round(total / scale / years, 0),
        "per_micro_worst_trade": round(min(nets) / scale, 0),
        "per_micro_max_drawdown": round(dd / scale, 0),
        "by_year": {str(k): round(v, 0) for k, v in sorted(by_year.items())},
        "by_side": {k: {"trades": len(v), "net": round(sum(v), 0), "pf": round(pf(v), 2)} for k, v in by_side.items()},
    }


def fmt_one(name, s):
    if not s.get("trades"):
        return f"### {name}\nNo trades.\n"
    lines = [f"### {name}",
             f"- trades {s['trades']} ({s['trades_per_year']}/yr), win {s['win_rate']:.0%}, "
             f"PF {s['profit_factor']} (without best: {s['pf_without_best']}, without best 3: {s['pf_without_best3']})",
             f"- net ${s['net']:,.0f}, max drawdown ${s['max_drawdown']:,.0f}, worst trade ${s['worst_trade']:,.0f}, "
             f"avg win ${s['avg_win']:,.0f} / avg loss ${s['avg_loss']:,.0f}, avg hold {s['avg_hold_days']} days",
             f"- per year: ${s['per_micro_per_year']:,.0f} (scaled: worst trade ${s['per_micro_worst_trade']:,.0f}, "
             f"max drawdown ${s['per_micro_max_drawdown']:,.0f})",
             "- by year: " + " | ".join(f"{y}: ${v:,.0f}" for y, v in s["by_year"].items()),
             "- by side: " + " | ".join(f"{k}: {v['trades']} trades, ${v['net']:,.0f}, PF {v['pf']}"
                                        for k, v in s["by_side"].items())]
    return "\n".join(lines) + "\n"


def main():
    args = sys.argv[1:]
    if len(args) < 2 or args[0] not in ("one", "compare"):
        print(__doc__)
        return
    scale = float(args[args.index("--scale") + 1]) if "--scale" in args else 1.0
    merge = "--merge-rolls" in args
    if args[0] == "one":
        s = stats(load(args[1], merge), scale)
        print(fmt_one(Path(args[1]).parent.name or args[1], s))
        print(json.dumps(s, indent=1))
        return
    root = Path(args[1])
    order = ["build", "unseen", "slip2", "strict", "delay1m", "holdout"]
    found = sorted([d for d in root.iterdir() if (d / "trades.csv").exists()],
                   key=lambda d: order.index(d.name) if d.name in order else 99)
    summary, parts = {}, []
    table = ["| test | trades | /yr | win | PF | PF w/o best | net | max DD | worst | $/yr | yearly | bench yearly | bench worst drop |",
             "|---|---|---|---|---|---|---|---|---|---|---|---|---|"]
    for d in found:
        s = stats(load(d / "trades.csv", merge), scale)
        rt = {}
        if (d / "stats.json").exists():
            rt = (json.loads((d / "stats.json").read_text()).get("runtime") or {})
        s["cagr"], s["bench_return"], s["bench_max_dd"] = rt.get("CAGR"), rt.get("BenchCAGR"), rt.get("BenchMaxDD")
        summary[d.name] = s
        parts.append(fmt_one(d.name, s))
        if s.get("trades"):
            table.append(f"| {d.name} | {s['trades']} | {s['trades_per_year']} | {s['win_rate']:.0%} | {s['profit_factor']} | "
                         f"{s['pf_without_best']} | {s['net']:,.0f} | {s['max_drawdown']:,.0f} | {s['worst_trade']:,.0f} | "
                         f"{s['per_micro_per_year']:,.0f} | {s['cagr'] or '?'} | {s['bench_return'] or '?'} | {s['bench_max_dd'] or '?'} |")
        else:
            table.append(f"| {d.name} | 0 | | | | | | | | | | | |")
    report = "## Gauntlet summary\n\n" + "\n".join(table) + "\n\n" + "\n".join(parts)
    (root / "summary.md").write_text(report)
    (root / "summary.json").write_text(json.dumps(summary, indent=1))
    print(report)


if __name__ == "__main__":
    main()
