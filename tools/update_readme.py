#!/usr/bin/env python3
"""Refresh the results table in README.md from lab/journal.csv.

Replaces everything between <!-- RESULTS:START --> and <!-- RESULTS:END --> and nothing else,
so it is safe to run as often as you like. Standard library only.

    python tools/update_readme.py
"""
import csv
import re
import sys
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
JOURNAL = ROOT / "lab" / "journal.csv"
README = ROOT / "README.md"
START, END = "<!-- RESULTS:START -->", "<!-- RESULTS:END -->"

EMOJI = {
    "survivor": "🟢",
    "survivor-weak": "🟡",
    "paper": "🔵",
    "rejected": "🔴",
    "broken": "⚫",
    "spec": "⚪",
    "info": "ℹ️",
}
MAX_KEY = 160


def cell(text, limit=None):
    """One-line, pipe-safe table cell."""
    text = re.sub(r"\s+", " ", (text or "").strip()).replace("|", "/")
    if limit and len(text) > limit:
        text = text[: limit - 1].rstrip() + "…"
    return text or "–"


def sort_key(row):
    m = re.match(r"(\d+)(.*)", row["id"].strip())
    return (int(m.group(1)), m.group(2)) if m else (-1, row["id"])


def build_block(rows):
    count = lambda *s: sum(1 for r in rows if r["status"].strip() in s)
    survivors = count("survivor", "survivor-weak", "paper")
    summary = (
        f"**{len(rows)} ideas tried · {survivors} survivors · {count('rejected')} rejected · "
        f"{count('broken')} broken · updated {date.today().isoformat()}**"
    )
    lines = [summary, "", "| # | Idea | Market | Result | Reached | Key numbers |", "|---|---|---|---|---|---|"]
    for r in sorted(rows, key=sort_key, reverse=True):
        status = r["status"].strip()
        result = f"{EMOJI.get(status, '❔')} {status}"
        lines.append(
            "| {} | {} | {} | {} | {} | {} |".format(
                cell(r["id"]),
                cell(r["name"], 90),
                cell(r["market"]),
                result,
                cell(r["stage_reached"], 40),
                cell(r["key_result"], MAX_KEY),
            )
        )
    lines += ["", "🟢 survivor · 🟡 weak survivor · 🔵 paper trading · 🔴 rejected · ⚫ broken · ⚪ spec only · ℹ️ info"]
    return "\n".join(lines)


def main():
    if not JOURNAL.exists() or not README.exists():
        sys.exit("need lab/journal.csv and README.md")
    with JOURNAL.open(newline="", encoding="utf-8") as f:
        rows = list(csv.DictReader(f))
    text = README.read_text(encoding="utf-8")
    if text.count(START) != 1 or text.count(END) != 1 or text.index(START) > text.index(END):
        sys.exit(f"README.md must contain exactly one {START} followed by one {END}")
    head, rest = text.split(START, 1)
    _, tail = rest.split(END, 1)
    new = f"{head}{START}\n{build_block(rows)}\n{END}{tail}"
    if new != text:
        README.write_text(new, encoding="utf-8")
    print(f"README results updated: {len(rows)} ideas")


if __name__ == "__main__":
    main()
