# Autopilot report: run 2, 2026-12-05 (5 ideas, daily ETFs)

Total ideas tried in the lab: 28. Survivors this run: 0. Holdout (--final) not run. Run 1 is in `autopilot_report_run1.md`.

| id | idea | stage reached | profit factor | verdict |
|---|---|---|---|---|
| 0024 | Month-end stock-to-bond switch | build period | build 1.64 | REJECTED: vs-SPY gate (10.45%/yr vs 11.17%, drop -28.6% vs -33.7%) |
| 0025 | Volatility-managed index core | build period | build 3.82 (inflated, see notes) | REJECTED: vs-SPY gate (7.15%/yr is 64% of SPY, needs 70%) |
| 0026 | Industry ETFs nearest 52-week high | unseen period (all 5 tests run) | build 2.40 / unseen 2.47 / slip2 2.30 | REJECTED: vs-SPY gate in unseen (11.73%/yr vs 13.19%) |
| 0027 | High-volume premium, 19 ETFs | build period | build 1.26 | REJECTED: PF < 1.3 and vs-SPY gate |
| 0028 | Utilities-led defensive rotation | build period | build 1.49 | REJECTED: vs-SPY gate (10.30%/yr vs 11.17%, same drop) |

## Notes for the human
- **The benchmark gate decided most of these.** 0024, 0025, 0026 and 0028 cleared the profit-factor gates they were run on.
  For mostly-long ETF strategies, a high PF largely reflects being in a rising market, not an edge.
- **0026 is the closest call:** it beat SPY in 2017-2022 (12.03% vs 11.17%) but trailed in 2010-2016, with about the same drop as SPY
  in both. It was designed after seeing 0020/0023 results. Any variant is a NEW id.
- **0025** cut the worst drop by 42% but missed the return floor (7.15% vs 7.82% needed). The engine pays no interest on cash;
  whether interest would close that gap has not been tested.
- **Partial resizing distorts trade stats** (new item 19 in `lab/known_bugs.md`, added by the code-reviewer): 0025's PF and
  trade count are not round trips.
- All 5 passed code review on the first round.
