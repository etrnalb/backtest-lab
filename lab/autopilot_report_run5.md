# Autopilot report: run 5, 2026-12-05 (10 ideas)

Tries in the lab: 58 ideas, 59 journal rows. Survivors this run: 0. Holdout (--final) not run.
Earlier runs: `autopilot_report_run1.md` to `autopilot_report_run4.md`.
Figures are the build period (daily 2017-2022; SPY 11.17%/yr, worst drop -33.7%).

| id | idea | stage reached | profit factor | yearly / worst drop | verdict |
|---|---|---|---|---|---|
| 0049 | SPY, 2x (SSO) during oversold bounces | build | 1.65 | 11.63% / -36.8% | REJECTED: needed SPY + 1.0 pt |
| 0050 | 2x on Fed announcement days | build | 1.50 | 10.48% / -33.6% | REJECTED: vs SPY, overlay mean trade |
| 0051 | Half SSO + 30-ETF breakout sleeve | build | 1.96 | 10.90% / -33.2% | REJECTED: vs SPY |
| 0052 | Half SSO + trend-filtered bonds/gold/commodities/dollar | build | 2.34 | 11.28% / -29.9% | REJECTED: needed SPY + 1.0 pt |
| 0053 | Buy industries after a high-volume selloff day | build | 1.32 | 8.85% / -35.7% | REJECTED: vs SPY, overlay PF and mean trade |
| 0054 | 2x after a VIXY spike fades | build | 1.64 | 13.65% / -33.7% | REJECTED: 18 overlay trades, needed 20 |
| 0055 | Buyback-window tilt | build | 1.75 | 8.32% / -30.9% | REJECTED: vs SPY |
| 0056 | Move to bonds when sector correlation spikes | build | 2.17 | 8.09% / -19.8% | REJECTED: 21 trades (needed 30), PF without best trade 0.77. Passed vs SPY |
| 0057 | Sectors chosen by the direction of rates | unseen | 3.20 (unseen 3.12) | 15.85% / -31.1% | REJECTED: unseen 12.68% vs SPY 13.19% |
| 0058 | Sectors ranked by open-to-close return | build | 2.62 | 9.98% / -39.7% | REJECTED: vs SPY |

Analyst and skeptic were not run: no idea cleared its full pass bar.

## Closest calls (rejections stand; the bars were fixed before testing)
- **0057** passed every other gate, including 2x slippage and delayed start. 2021 supplied most of its build profit, and its
  sector baskets were chosen knowing what happened in 2022.
- **0054** beat SPY by 2.5 points a year but fell 2 overlay trades short. Without its best 3 rows, PF was 1.05.
- **0049 and 0052** returned slightly more than SPY, less than the extra 1.0 point their specs required.

Retesting any of these with a changed rule or bar needs a new id and counts as another try.

## Checks that were incomplete
- The permission system denied several reviewers' scratch scripts. They were not worked around.
  Trade traces were done by hand or from the code instead.
- 0053 and 0055 traces were later matched exactly against engine rows; 0056's first rows were consistent.
  Traces for 0049, 0050, 0052, 0054, 0057 and 0058 were never compared with engine rows.
- 0054: the scan of VIXY/SSO/SPY for split or adjustment errors was not run, so its figures are unverified on that point.
- 0050: Fed meeting dates were not checked against federalreserve.gov by the reviewer. The code stops at 2022.

## Other notes
- 0058's spec was ambiguous about one position size. It was clarified before any code or result existed.
- The idea-agent rewrote `lab/journal.csv` to add the new rows; all 49 earlier rows were compared and are unchanged.
- New data saved: LQD and UUP daily.
- The engine still does not check cash or pay interest on it.
