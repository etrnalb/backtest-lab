# 0069 — Downside-beta sectors: analysis

Saved by the orchestrator from the analyst's returned text (condensed; the analyst's file writes are refused for subagents).
No holdout run, no 2023+ data. Year and symbol figures were rebuilt by the analyst from trades.csv and closes cut at 2022-12-31.

| test | trades | PF | PF w/o best | yearly | worst drop | SPY yearly | SPY drop |
|---|---|---|---|---|---|---|---|
| build 2017-22 | 96 | 1.84 | 1.59 | 13.03% | -39.4% | 11.17% | -33.7% |
| unseen 2010-16 | 75 | 3.90 | 3.49 | 15.67% | -25.8% | 13.19% | -18.6% |
| slip2 | 96 | 1.81 | 1.56 | 12.57% | -39.5% | 11.17% | -33.7% |
| strict | 96 | 1.84 | 1.59 | 13.03% | -39.4% | 11.17% | -33.7% |
| delay1m | 95 | 1.81 | 1.56 | 12.48% | -39.4% | 11.13% | -33.7% |

All 7 spec gates pass (including gate 7 vs equal-weight: build +1.80 pp, unseen +1.07 pp; EW CAGR 11.23% / 14.60%
from ew_0069.py). Without best 3 trades: build PF 1.39, unseen 2.86. strict equals build (market orders only).

## Strategy minus SPY by year (points)
- Build: 2017 +6.9, 2018 +2.2, 2019 -12.2, 2020 +2.3, 2021 +1.1, 2022 +7.8. Without 2022 the build gap to SPY is 0.2 pp.
- Unseen: 2011 +7.2, 2012 +3.7, 2013 +6.9, 2014 +6.3, 2015 -7.7, 2016 +1.0. Without 2011 the gap is 1.4 pp.

## Concentration
- Build: XHB is 45.8% of net; one XHB row (Apr 2020 - Jan 2021, +$32,308) is 29.9%. 2021 is most of realized P&L.
- Unseen: broader (KRE 19.4%, XBI 17.0%); best row is KRE, closed by the engine at the end of the test.

## Risk
Worst drops are deeper than SPY in both periods (build 39.4% vs 33.7%; unseen 25.8% vs 18.6%).
Return / worst drop: build 0.33 (SPY 0.33); unseen 0.61 (SPY 0.71). Always invested.
Same ETF list as 0063 (rejected by its skeptic): a correlated try.
