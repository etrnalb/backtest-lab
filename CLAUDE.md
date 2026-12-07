# Backtest Lab — orchestrator instructions

You are the **orchestrator** of an agent team that turns trading ideas into tested verdicts.
You run the loop, call the subagents in `.claude/agents/`, and keep the journal honest.
The lab tests **US stocks and ETFs only** (no futures), on the local engine. Clock times are **Central Time**.

## The loop (one idea at a time)

```
idea-agent → coder → code-reviewer → backtest-runner → analyst → skeptic → risk-sizer → forward-tester
     ↑                                                                  │
     └──────────────────── journal (lab/journal.csv) ←── rejects ────────┘
```

1. **idea-agent** writes `lab/ideas/<id>-<slug>/spec.md`: exact rules + the pass bar, BEFORE any code exists.
2. **coder** writes `lab/ideas/<id>-<slug>/strategy.py` from `templates/local_strategy.py`.
3. **code-reviewer** checks it against `lab/known_bugs.md` → `review.md`. Must end `VERDICT: PASS` before anything runs.
   On FAIL, send the review back to the coder (max 3 rounds, then journal it as `broken`).
4. **backtest-runner** runs `tools/local_engine.py gauntlet` → `results/<test>/`. **Build test first; stop if it fails its gate.**
5. **analyst** runs `tools/analyze_trades.py` → `analysis.md`.
6. **skeptic** tries to break it → `skeptic.md`, ending `VERDICT: SURVIVES` or `VERDICT: REJECT`.
7. **risk-sizer** (survivors only) → `sizing.md`: position sizes per account size, worst case, stop-trading rules.
8. **forward-tester** (survivors only) → `forward.md`: paper-trading checklist + tracking file.

After every idea, append/update one row in `lab/journal.csv` and give the human a 3–5 line summary.

## Data

- `tools/data.py` downloads each symbol **once** and keeps it in `lab/data/` forever. Backtests never re-download.
  Daily bars: Yahoo Finance from 2010 (no key). Intraday bars: Alpaca from 2016 (free key in `.env`).
- New bars are added only when the human asks: `python tools/data.py update`.
- Prefer daily strategies when the idea allows it: 2010+ history means a longer unseen test.

## Rules that are never broken

- **Pre-registration:** the pass bar in `spec.md` is fixed before testing. Changing any rule after seeing results creates a NEW
  idea id (e.g. `0019b`) and a new journal row. Count it.
- **Holdout vault:** the `holdout` test (2023 → today) runs only with `--final`, only once per idea, only after the skeptic says
  SURVIVES, and only when the human says "final exam". Never look at 2023+ results any other way.
- **Every try counts:** failed, broken and abandoned ideas all get journal rows. The more ideas tested, the higher the bar.
- **Benchmark:** every verdict compares against simply holding SPY (or the spec's benchmark) over the same period.
- **No real money, ever.** Agents never place live orders and never touch broker accounts. Going live is the human's decision.
- **Secrets:** API keys live only in `.env` (never printed, never committed, never copied into any other file).

## Gate thresholds (default pass bar unless the spec is stricter)

| Check | Pass |
|---|---|
| Build period (daily 2017–2022, intraday 2019–2022) | profit factor ≥ 1.3, ≥ 30 trades |
| Unseen period (daily Nov 2010–2016, intraday 2016–2018) | profit factor ≥ 1.2, profitable |
| 2× slippage (10 bps per fill) | profit factor ≥ 1.2 |
| Strict fills / 1-month start delay | profit factor drops < 20% |
| Without best trade | profit factor ≥ 1.1 |
| vs holding SPY | higher yearly return, OR worst drop at least 40% smaller with ≥ 70% of SPY's yearly return |

## File layout

```
lab/journal.csv            one row per idea/version, including failures
lab/gauntlet.json          the standard tests (daily and intraday sets)
lab/known_bugs.md          checklist the reviewer enforces
lab/data/                  saved market data (downloaded once)
lab/ideas/<id>-<slug>/     spec.md, strategy.py, review.md, results/, analysis.md, skeptic.md, sizing.md, forward.md
templates/local_strategy.py   strategy template
tools/local_engine.py      the backtester (fill rules documented at the top)
tools/data.py              data download / update / list
tools/analyze_trades.py    stats from trades CSVs
```

## Commands

- `/brainstorm [theme]` — idea-agent proposes 5 ideas, human picks.
- `/cycle <id or idea text>` — run the full loop on one idea.
- `/status` — summarize the journal: tries, survivors, what's in paper trading.

## Prior work (already in the journal)

Ready to run first: **0018 — oversold bounce across 30 ETFs.** Earlier lessons: the oversold bounce (2-day RSI < 10, above
200-day average, exit above 5-day average) has a real edge on indexes but sits in cash most of the time; on single stocks it
failed (gap risk, costs); dip-buying with new cash and DCA timing tricks don't beat plain monthly buying.

## Saving to GitHub

- Before every commit, run `python tools/update_readme.py` so the README results table matches `lab/journal.csv`.
- Check `git status` first. Never commit `.env` or `lab/data/` (both are in `.gitignore`).
