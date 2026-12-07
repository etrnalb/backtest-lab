# Autopilot report: run 3, 2026-12-05 (10 ideas, daily bars)

Tries in the lab: 38 ideas, 39 journal rows (0037b is a second version). Survivors this run: 0. Holdout (--final) not run.
Earlier runs: `autopilot_report_run1.md`, `autopilot_report_run2.md`.
All figures are the build period 2017-2022. Holding SPY: 11.17%/yr, worst drop -33.7%. No idea passed build, so no other test was run.

| id | idea | stage reached | profit factor | yearly / worst drop | verdict |
|---|---|---|---|---|---|
| 0029 | 2x ETF trend (100d band) | build | 1.56 | 8.88% / -35.1% | REJECTED: vs SPY |
| 0030 | VIX futures roll premium (SVXY) | build | 1.22 | 5.07% / -26.0% | REJECTED: PF, vs SPY |
| 0031 | Jump + volume drift, S&P 100 | build | 1.68 | 11.42% / -33.6% | REJECTED: survivorship haircut (needed SPY + 2%) |
| 0032 | Low-volatility sectors | build | 1.56 | 11.16% / -32.7% | REJECTED: vs SPY (short by 0.01%/yr) |
| 0033 | Country ETF fade, hedged with SPY | build | 0.87 | -5.51% / -29.8% | REJECTED: lost money |
| 0034 | Overnight selloff reversal | build | 0.91 | -1.33% / -14.6% | REJECTED: lost money |
| 0035 | Substitute ETF pairs | build | 1.06 | 0.61% / -3.9% | REJECTED: PF, vs SPY |
| 0036 | Inverse-volatility multi-asset | build | 1.28 | 5.49% / -20.2% | REJECTED: PF, vs SPY |
| 0037 | Option-expiry week (2% buffer) | code review | - | - | BROKEN: spec sizing allowed ~104% exposure |
| 0037b | Option-expiry week (6% buffer) | build | 0.83 | -2.16% / -24.2% | REJECTED: lost money |
| 0038 | Treasury month-end | build | 1.37 | 1.49% / -6.9% | REJECTED: vs SPY, mean trade |

## Decisions the orchestrator made (all before any gauntlet result for that idea)
- 0031: ticker BK now downloads as BNY; used BNY. Recorded in its review.md.
- 0037 -> 0037b: only the cash buffer changed. A reviewer smoke run had printed a short-window summary line for 0037; not used.

## For the human
- **Engine does not check cash** (known_bugs #18, #21). A % buffer can still borrow for free on overnight gaps. Reviewers did not
  treat this consistently: 0037 was failed for it, while 0029 (2x ETFs) passed with a warning. Minimum cash was not measured in
  the build runs. A cash check in the engine would settle it. Not changed on autopilot.
- `local_engine.py run` prints performance, so reviewers saw summary lines during several smoke runs.
- `lab/known_bugs.md` gained items from this run's reviewers (#20-#22; I renumbered duplicates).
- BNY data was added under its new ticker; `lab/universes/sp100.txt` still says BK.
- No interest on cash or short proceeds: may understate low-exposure or hedged ideas (0035, 0038). Not tested whether it would matter.
