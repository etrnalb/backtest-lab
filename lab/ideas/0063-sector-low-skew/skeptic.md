# Skeptic — 0063 sector low skew

Inputs: spec.md, strategy.py, review.md, analysis.md, results/{build,unseen,slip2,strict,delay1m}, lab/journal.csv.
My own checks: a standalone re-simulation using the same rules, with every data row after 2022-12-31 cut before loading
(asserted). It reproduces the engine exactly: build 15.69% / -31.2%, unseen 15.65% / -26.4%. No holdout and no `--final`
were run, and no 2023+ data was seen. Scripts are in the session scratchpad (sim.py, c.py to f.py) and are diagnostic only.

## Baselines the gates do not cover (the main question)

| period | low-skew 4 (strategy) | equal-weight all 14 (no rule) | random 4-of-14, monthly (1000 runs) | random 4-of-14, held for each year (1000 runs) | SPY |
|---|---|---|---|---|---|
| build 2017-22 | 15.69% / -31.2% | 11.29% / -37.3% | median 9.95%; strategy at the 97.6th pct | median 10.85%; strategy at the 92.2nd pct | 11.17% / -33.7% |
| unseen 2010-16 | 15.65% / -26.4% | 14.28% / -21.3% | median 13.46%; strategy at the 83.7th pct | median 14.14%; strategy at the 77.5th pct | 13.19% / -18.6% |

- Unseen: the strategy beats about 4 out of 5 random picks. That is not significant. Its worst drop is deeper than 84-89%
  of the random portfolios and deeper than both equal-weight (-21%) and SPY (-19%).
- In unseen, most of the margin over SPY comes from equal-weighting sectors (+1.1 pts). The skew rule itself adds only
  +1.4 pts a year over equal-weight.
- Monthly excess over equal-weight-14, Feb 2011 to Dec 2022 (143 months): mean +0.24%, **t = 1.43**. Without 2020,
  t = 0.69. Without 2020 and 2011, t = 0.18. Without the 5 best months, t = 0.25. April 2020 alone adds +11.2 pts and
  March 2020 adds +6.6.
- Strategy minus equal-weight by year:
  - build: 2017 +1.5, 2018 +2.8, 2019 -6.9, **2020 +24.8**, 2021 +5.9, 2022 +0.4
  - unseen: 2011 +11.3, 2012 +6.6, 2013 +3.9, 2014 +1.1, 2015 -8.0, 2016 -2.5

## Checklist

1. **Gates:** all six pre-registered gates pass. Build PF 2.60/70 rows; unseen 2.99/77; slip2 2.55; delay1m 2.58 > 2.08
   (strict equals build automatically). No-best: 2.25 / 2.82. Gate 6 passes on return in both periods
   (15.69 ≥ 11.67; 15.65 ≥ 13.69); the drawdown branch fails in unseen. No gate FAIL.
2. **Luck concentration:** build top 3 rows = 50.4% of net (XHB and XBI held Apr 2020 to Jan 2021 = 41%); PF without the
   top 3 = 1.79. Unseen top 3 = 24%; PF without the top 3 = 2.51. Build depends on one year (2020, +24.8 pts vs
   equal-weight); unseen depends mostly on 2011. XBI: +$24.9k in build, -$9.3k in unseen.
3. **Multiple testing:** the journal has 69 rows (68 ideas plus 0037b). The bar is 1.3 + 0.02×69 = 2.68, capped at
   **2.0**. Build PF 2.60 clears it, but PF here measures market drift: an always-invested sector basket gets a high PF
   with no rule at all. Against its own no-rule baseline the evidence is t = 1.43 over 12 years. After 69 tries, noise
   alone should produce a best t of roughly 2.4, so this is not enough.
4. **Tuning smell:** there are no version letters and no rule changes after results. "4 holdings" is arbitrary.
   Diagnostic grid (lookback 63-504 × holdings 2-7) for build/unseen CAGR:
   - Lookbacks of 126-252 days are broadly ≥ equal-weight in both periods. Holdings of 3-5 give 0.15-0.18 in build and
     0.14-0.16 in unseen.
   - 378-504 days fall to equal-weight or below, for example L504 k2: 9.0% unseen.
   - So the result is not a single cliff-edge cell. In unseen, the advantage over equal-weight is mostly 0-2 pts.
5. **Robustness:**
   - Leave one ETF out: all 14 versions still beat equal-weight-13 (build +2.8 to +6.5 pts, unseen +0.5 to +3.3 pts).
   - Mirror (highest skew 4): 10.2% build, 11.4% unseen. That is below equal-weight, so the direction is consistent.
   - Different symbol set, 17 country ETFs, low-skew 4: build 7.2% vs EW 5.3% (85.7th pct of 300 randoms); unseen 5.1%
     vs EW 1.6% (94.7th pct).
   - The direction replicates. The size is small, and in country ETFs it is far below SPY.
6. **Cost sensitivity:** mean row +6.4% in build and +4.7% in unseen (medians 3.4% and 3.8%), against 0.20% round trip at 2×
   slippage. That is more than 20× costs, so costs are not the problem.
7. **Survivorship / list chosen today:**
   - ETFs, not single stocks, but the industry list (SMH, XBI, KRE, XHB, IYT) was picked in 2026. It is the same list as
     0058, and it includes funds known to have had big runs.
   - The leave-one-out test limits the damage from any one name.
   - The list is still a hindsight choice. Treat the absolute returns as inflated by perhaps 1-2 pts, which is the size
     of the whole unseen edge over equal-weight.
8. **Tail risk:**
   - Worst row: -25.2% (build) and -24.9% (unseen). Worst drop: -31% (build) and -26% (unseen, 7.8 pts deeper than SPY).
   - All four slots are concentrated, high-beta industry funds that are often correlated (homebuilders, biotech, banks,
     semis), so all slots get hit at once in a selloff.
   - The strategy has no stop and no cash state. A crash twice as bad as 2020 would likely mean a drop of about -55% to
     -65% for this basket, against about -50% for SPY.
9. **vs buy & hold:** build beats SPY on both return and drop. Unseen beats SPY on return (+2.5 pts) but loses on drop
   (-26.4% vs -18.6%). It does not lose on both, so this is not an automatic reject.

## Single biggest risk

The part this strategy adds, skew-based selection, cannot be told apart from luck. Over equal-weighting the same 14 ETFs
it adds t = 1.43 over 12 years, and that falls to t ≈ 0.2 once 2020 and 2011 are removed. It sits at only the 78th-84th
percentile of random 4-of-14 picks in the unseen period, with a worse drawdown than most of them.

The build result is mostly one trade cluster: buying XHB and XBI in April 2020 off a skew window dominated by the March
2020 crash. With real money, the likely outcome is equal-weight-sector returns (about SPY) with a deeper drawdown than
SPY. The robustness checks agree on the direction but say the size is about 1 pt a year, which does not justify the
extra drawdown after 69 tries.

VERDICT: REJECT
