#!/usr/bin/env python3
"""Export the lab's records to site/data.js for the portfolio page.

Reads lab/ only and writes site/data.js only. Standard library only.
Publishes our own results and rules: no price bars, no trade lists, no journal notes.
The holdout test is never read.

    python3 site/export.py
"""
import csv
import json
import re
from pathlib import Path

SITE = Path(__file__).resolve().parent
LAB = SITE.parent / "lab"

# Text removed from anything published.
SCRUB = [(re.compile(r"\s*\(brother-in-law\)", re.I), "")]

# Ideas from this number on went through the standard gauntlet.
FIRST_GAUNTLET_ID = 18


def scrub(text):
    for pattern, repl in SCRUB:
        text = pattern.sub(repl, text)
    return text.strip()


def stage(row):
    """Where an idea stopped, as one of a few plain buckets."""
    if int(re.match(r"\d+", row["id"]).group()) < FIRST_GAUNTLET_ID:
        return "early"
    if row["status"] in ("broken", "info"):
        return "not_run"
    reached = row["stage_reached"].lower()
    for prefix, name in (("build", "build"), ("unseen", "unseen"),
                         ("benchmark", "benchmark"), ("skeptic", "skeptic")):
        if reached.startswith(prefix):
            return name
    raise SystemExit(f"unknown stage for {row['id']}: {row['stage_reached']!r}")


def section(spec, number):
    """Body of the '## <number>. ...' section of a spec, or ''."""
    m = re.search(rf"^## {number}\..*?\n(.*?)(?=^## |\Z)", spec, re.M | re.S)
    return scrub(m.group(1)) if m else ""


def build_stats(folder):
    path = folder / "results" / "build" / "stats.json"
    if not path.exists():
        return None
    data = json.loads(path.read_text())
    run = data["runtime"]
    return {
        "cagr": float(run["CAGR"]),
        "dd": float(run["MaxDDPct"]),
        "spyCagr": float(run["BenchCAGR"]),
        "spyDd": float(run["BenchMaxDD"]),
        "trades": int(run["Trades"]),
        "start": data["test"]["start"],
        "end": data["test"]["end"],
    }


def main():
    with (LAB / "journal.csv").open(newline="", encoding="utf-8") as f:
        rows = list(csv.DictReader(f))
    folders = {p.name.split("-")[0]: p for p in (LAB / "ideas").iterdir() if p.is_dir()}
    ideas = []
    for r in rows:
        folder = folders.get(r["id"])
        spec_path = folder / "spec.md" if folder else None
        spec = spec_path.read_text(encoding="utf-8") if spec_path and spec_path.exists() else ""
        ideas.append({
            "id": r["id"],
            "name": scrub(r["name"]),
            "market": r["market"],
            "status": r["status"],
            "stage": stage(r),
            "result": scrub(r["key_result"]),
            "thesis": section(spec, 1),
            "rules": section(spec, 3),
            "build": build_stats(folder) if folder else None,
        })
    out = "window.LAB = " + json.dumps({"ideas": ideas}, ensure_ascii=False) + ";\n"
    (SITE / "data.js").write_text(out, encoding="utf-8")
    print(f"wrote site/data.js: {len(ideas)} ideas, "
          f"{sum(1 for i in ideas if i['build'])} with build results")


if __name__ == "__main__":
    main()
