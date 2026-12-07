# 0063 — Anti-lottery (low-skew) sectors: analysis

Saved by the orchestrator from the analyst's returned text (condensed): the analyst's own file write was refused.
Sources: `results/<test>/stats.json`, `trades.csv`, `results/summary.md`. No holdout run, no 2023+ data.
Year-by-year and days-held figures were rebuilt by the analyst from trades and closes (final equity matched).

| test | period | rows | PF | PF w/o best | yearly | worst drop | SPY yearly | SPY drop |
|---|---|---|---|---|---|---|---|---|
| build | 2017-2022 | 70 | 2.60 | 2.25 | 15.69% | -31.2% | 11.17% | -33.7% |
| unseen | Nov 2010-2016 | 77 | 2.99 | 2.82 | 15.65% | -26.4% | 13.19% | -18.6% |
| slip2 | 2017-2022 | 70 | 2.55 | 2.20 | 15.37% | -31.3% | 11.17% | -33.7% |
| strict | 2017-2022 | 70 | 2.60 | 2.25 | 15.69% | -31.2% | 11.17% | -33.7% |
| delay1m | Feb 2017-2022 | 69 | 2.58 | 2.22 | 15.50% | -31.2% | 11.13% | -33.7% |

All six spec gates pass. Gate 6 passes on return only; the drawdown branch fails in both periods.
`strict` equals build automatically (no limit orders). `delay1m` adds little independent evidence.

## Strategy minus SPY by calendar year (points)
- Build: 2017 +2.3, 2018 -2.5, 2019 -7.4, 2020 +22.9, 2021 +5.4, 2022 +7.4
- Unseen: 2010 (2 months) -0.1, 2011 +10.7, 2012 +8.4, 2013 +5.2, 2014 +3.7, 2015 -10.1, 2016 -0.2

Without 2020 the build margin falls from 4.5 to about 1.4 points a year. Without 2011 the unseen margin falls
from 2.5 to about 0.7 points.

## Concentration
- Build: XHB, XBI, SMH give 59.7% of net; the two largest rows (XHB, XBI, Apr 2020 - Jan 2021) give 41%.
- Unseen: largest symbol is KRE at 15.8%. XBI made +$24,897 in build and lost $9,253 in unseen.
- Unseen SPY fallback: 2 rows, $10,641.

## Risk
Return / worst drop: build 0.50 vs SPY 0.33; unseen 0.59 vs 0.71 (unseen drop 7.8 points deeper than SPY).
Always invested, so profit factor mostly reflects market drift.
