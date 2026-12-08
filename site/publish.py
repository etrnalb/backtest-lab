#!/usr/bin/env python3
"""Publish new results to the portfolio site. Does nothing if nothing changed.

Updates two files in the website repo: backtest-lab/data.js and the numbers on the
Backtest Lab card in index.html. Changes to site/index.html are NOT published.

    python3 site/publish.py            # publish
    python3 site/publish.py --hook     # same, with output for a Claude Code hook
"""
import json
import re
import subprocess
import sys
from collections import Counter
from datetime import date
from pathlib import Path

SITE = Path(__file__).resolve().parent
REPO_URL = "https://github.com/etrnalb/etrnalb.github.io.git"
CLONE = Path.home() / ".cache" / "backtest-lab-site"
PAGE_URL = "https://etrnalb.github.io/backtest-lab/"

# The page's hand-written text describes exactly these survivors.
KNOWN_SURVIVORS = {"0006", "0013"}

# Publishing stops if the data looks like it holds something private.
PRIVATE = re.compile(
    r"/home/|[\w.+-]+@[\w-]+\.[a-z]{2,}|APCA|\b(?:PK|AK)[A-Z0-9]{16,}\b|BEGIN [A-Z ]*PRIVATE KEY")


def run(*cmd, cwd=None):
    done = subprocess.run(cmd, cwd=cwd, capture_output=True, text=True, timeout=60)
    if done.returncode:
        raise RuntimeError(f"{' '.join(cmd[:3])}: {(done.stderr or done.stdout).strip()}")
    return done.stdout.strip()


def unpushed():
    return int(run("git", "rev-list", "--count", "@{u}..HEAD", cwd=CLONE))


def update_card(html, ideas):
    """Refresh the numbers on the homepage card."""
    status = Counter(i["status"] for i in ideas)
    for pattern, new in (
        (r"<b>\d+</b>ideas tried", f"<b>{len(ideas)}</b>ideas tried"),
        (r"<b>\d+</b>rejected", f"<b>{status['rejected']}</b>rejected"),
        (r"As of \w+ \d{4}\.", f"As of {date.today():%B %Y}."),
    ):
        html, found = re.subn(pattern, new, html)
        if found != 1:
            raise RuntimeError(f"homepage card changed, expected one match for {pattern!r}")
    return html


def publish():
    run(sys.executable, str(SITE / "export.py"))
    data = (SITE / "data.js").read_text(encoding="utf-8")
    ideas = json.loads(data.removeprefix("window.LAB = ").rstrip().removesuffix(";"))["ideas"]

    if not CLONE.exists():
        run("git", "clone", "-q", REPO_URL, str(CLONE))
    live = CLONE / "backtest-lab" / "data.js"
    changed = live.read_text(encoding="utf-8") != data
    if not changed and not unpushed():
        return None

    survivors = {i["id"] for i in ideas if i["status"].startswith(("survivor", "paper"))}
    if survivors != KNOWN_SURVIVORS:
        raise RuntimeError(f"survivors are now {sorted(survivors)}; update the page's text, "
                           "then KNOWN_SURVIVORS in site/publish.py")
    hit = PRIVATE.search(data)
    if hit:
        raise RuntimeError(f"data may contain private text near character {hit.start()}")

    run("git", "pull", "-q", "--rebase", cwd=CLONE)
    if live.read_text(encoding="utf-8") != data:
        home = CLONE / "index.html"
        home.write_text(update_card(home.read_text(encoding="utf-8"), ideas), encoding="utf-8")
        live.write_text(data, encoding="utf-8")
        run("git", "commit", "-qm", f"Update Backtest Lab results ({len(ideas)} ideas)",
            "--", "index.html", "backtest-lab/data.js", cwd=CLONE)
    if not unpushed():
        return None
    run("git", "push", "-q", cwd=CLONE)
    return f"Published {len(ideas)} ideas to {PAGE_URL}"


def main():
    hook = "--hook" in sys.argv
    try:
        message = publish()
    except Exception as error:  # a failed publish must never block the lab
        message = f"Website NOT updated: {error}"
        if not hook:
            sys.exit(message)
    if hook:
        if message:
            print(json.dumps({"systemMessage": message}))
    else:
        print(message or "Website already up to date.")


if __name__ == "__main__":
    main()
