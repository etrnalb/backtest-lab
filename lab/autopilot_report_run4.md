# Autopilot report: run 4, 2026-12-05 (10 ideas)

Tries in the lab: 48 ideas, 49 journal rows. Survivors this run: 0. Holdout (--final) not run.
Earlier runs: `autopilot_report_run1.md` to `autopilot_report_run3.md`.
Figures are the build period (daily 2017-2022, SPY 11.17%/yr; 0043 intraday 2019-2022, SPY 13.6%/yr).

| id | idea | stage reached | profit factor | yearly / worst drop | verdict |
|---|---|---|---|---|---|
| 0039 | 12-1 momentum, top 10 of S&P 100 | skeptic (all 5 tests passed) | build 2.66 / unseen 5.56 / slip2 2.62 | 21.68% / -34.0% | REJECTED by skeptic: hindsight stock list |
| 0040 | 2x stocks + 2x bonds (SSO/UBT) | build | 1.16 | 7.22% / -43.5% | REJECTED: PF, vs SPY, drop limit |
| 0041 | Predicted earnings premium | build | 1.07 | 1.62% / -17.3% | REJECTED: PF, vs SPY, mean trade |
| 0042 | Seasonal sector rotation | build | 1.43 | 9.22% / -33.1% | REJECTED: vs SPY |
| 0043 | Late-day momentum (30-min) | build | 0.65 | -6.54% / -26.7% | REJECTED: lost money |
| 0044 | Pre-holiday drift | build | 1.45 | 0.95% / -2.4% | REJECTED: vs SPY, mean trade |
| 0045 | December losers switch | build | 2.67 | 10.84% / -30.9% | REJECTED: vs SPY, loser-leg mean |
| 0046 | Same-month seasonality | build | 1.01 | 0.36% / -32.9% | REJECTED: PF, vs SPY |
| 0047 | Residual reversal, S&P 100 | build | 1.38 | 11.27% / -38.7% | REJECTED: needed SPY + 5% (stock list) |
| 0048 | Country long-term reversal | build | 1.22 | 5.61% / -38.7% | REJECTED: PF, vs SPY |

## 0039: why a pass on every gate was still rejected (details in its skeptic.md and audit.md)
- Holding the same list equal-weight with no rule made 14.65% (build) / 16.90% (unseen), already above SPY.
- The rule beat 98-100% of 200 random 10-stock picks from the same list.
- With ~18 names removed that the skeptic judged were not large caps at the test starts (general knowledge, made with
  hindsight; the lab has no historical membership data), the rule made 12.61% / 14.81% vs 12.71% / 15.22% equal-weight.
- Removing TSLA, NVDA, AMD, MU, AVGO, NOW erases the excess (removing a momentum rule's best names is a harsh test).
- Fills, P&L and cash checked out. A fair retest needs index membership as it was at each date, which the lab lacks.

## For the human
- **Bad data:** `lab/data/1Day/DHR.csv` has a fake +61% jump on 2016-07-05 (spin-off adjustment). Effect on 0039 <= 0.2 pts/yr.
  Saved data was NOT edited. It may affect other S&P 100 ideas (0015, 0031, 0041, 0045, 0047); not measured for those.
- `lab/universes/sp100.txt` is today's list. Any single-stock result from it is inflated.
- Engine still does not check cash. This run's specs used 8-18% buffers.
- `lab/known_bugs.md` gained items #23 and #24.
