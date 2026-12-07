# Autopilot report: run 6, 2026-12-05 (10 ideas)

Tries in the lab: 68 ideas, 69 journal rows. Survivors this run: 0. Holdout (--final) not run.
Earlier runs: `autopilot_report_run1.md` to `autopilot_report_run5.md`.
SPY: build (2017-2022) 11.17%/yr, worst drop -33.7%; unseen (Nov 2010-2016) 13.19%/yr, worst drop -18.6%.

| id | idea | stage reached | profit factor | yearly / worst drop | verdict |
|---|---|---|---|---|---|
| 0059 | 2x stocks in even weeks of the Fed cycle | build | 0.81 | -8.84% / -60.7% | REJECTED: lost money |
| 0060 | Industries led by a customer/supplier industry | build | 1.51 | 11.33% / -35.0% | REJECTED: vs SPY |
| 0061 | 2x stocks or bonds by oil's direction | build | 0.81 | -5.20% / -62.8% | REJECTED: lost money |
| 0062 | Quarter-end sector leaders | build | 1.24 | 6.1% / -34.0% | REJECTED: PF, vs SPY, sector excess |
| 0063 | 4 sectors with the lowest return skew | skeptic (all gates passed) | build 2.60 / unseen 2.99 | build 15.69% / -31.2%; unseen 15.65% / -26.4% | REJECTED by skeptic |
| 0064 | Earnings-season sector leaders | unseen | build 2.06 / unseen 2.29 | unseen 13.76% / -22.3% | REJECTED: sector excess 0.30%, needed 0.40% |
| 0065 | 2x small caps after a large-cap up week | build | 0.84 | -7.9% / -58.0% | REJECTED: lost money |
| 0066 | Emerging markets when the dollar falls | unseen | build 1.77 / unseen 1.46 | unseen 6.6% / -26.7% | REJECTED: vs SPY, EEM trades PF 0.74 |
| 0067 | Sector trend confirmed by bonds | build | 2.70 | 4.18% / -27.3% | REJECTED: vs SPY |
| 0068 | Momentum across 6 style ETFs | unseen | build 1.91 / unseen 1.48 | unseen 7.51% / -24.7% | REJECTED: vs SPY |

## 0063: passed every gate, then rejected (details in its skeptic.md)
- Same 14 ETFs held equal-weight with no rule: 11.29% (build) and 14.28% (unseen), against 15.69% and 15.65%.
- The lead over equal-weight rests on 2020 and 2011 (monthly t-statistic 1.43; 0.18 without both years).
- Unseen worst drop -26.4%, deeper than both SPY (-18.6%) and equal-weight (-21.3%).
- The ETF list was chosen today.
- The skeptic's figures come from its own re-simulation, which it reports matches the engine's two headline results.

## Checks that were incomplete
- Reviewers could not produce engine trade rows, so most traced trades by hand. 0060, 0062 and 0064 were later
  matched against engine rows by the runner. The others were not.
- 0059: Fed meeting dates were not checked against federalreserve.gov. The code stops at 2022.
- Paper citations in the specs came from the idea-agent's memory and were not checked.

## Other notes
- 0063's `analysis.md` is a condensed copy saved by the orchestrator: the analyst's file write was refused.
- One idle `cat` process left by the skeptic was stopped.
- New data saved: USO, IWF, IWD, IWP, IWS, IWO, IWN daily.
- `lab/known_bugs.md` gained item #25 (hard-coded calendars that end before the test window).
- The first 59 journal rows are unchanged.
