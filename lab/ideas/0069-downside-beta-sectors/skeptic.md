# Skeptic — 0069 downside-beta sectors

Inputs: spec.md, strategy.py, review.md, analysis.md, results/{build,unseen,slip2,strict,delay1m}, lab/journal.csv,
0063 skeptic.md (method). My own checks use a standalone re-simulation of the spec rules. Every data row after 2022-12-31
is cut before loading, and an assert checks the cut. It reproduces the engine and ew_0069.py exactly: build 13.03% / -39.4%,
unseen 15.67% / -25.8%, EW 11.23% / 14.60%. No holdout and no `--final` were run, and no 2023+ data was seen. The scripts are
diagnostic only, in /tmp/claude-1000/s/773046910358/scratchpad/sk69/ (base.py, repro.py, t1.py to t4.py).

## The main question: does the rule add anything over holding all 14 equally?

| period | high-rdb 4 (strategy) | EW all 14 | random 4-of-14 monthly (1000 runs) | low-rdb 4 (opposite rule) | 0063 skew rule | SPY |
|---|---|---|---|---|---|---|
| build 2017-22 | 13.03% / -39.4% | 11.23% / -37.8% | median 9.98%; strategy at the 84.1st pct; its drop is deeper than 65% of them | 8.22% / -32.2% | 15.69% / -31.2% | 11.17% / -33.7% |
| unseen 2010-16 | 15.67% / -25.8% | 14.60% / -21.7% | median 13.26%; strategy at the 86.4th pct; its drop is deeper than 86% of them | 11.15% / -28.7% | 15.65% / -26.4% | 13.19% / -18.6% |

- **Monthly excess over EW-14**, Feb 2011 to Dec 2022 (143 months): mean +0.13% a month, **t = 0.78**. That is far below the
  t of about 2.4 that the spec itself sets for 74 tries. It is weaker than 0063 (t = 1.43), which was rejected.
  - Build alone: t = 0.61. Unseen alone: t = 0.49.
  - Without 2020: t = 0.64. Without 2021: 0.76. Without 2022: 0.76. Without 2020 and 2021: 0.61. Without 2020, 2021 and 2022:
    0.58. Without 2011 and 2020: 0.42.
  - **Without the 5 best months the mean excess is negative (t = -0.14).** The best months are Apr 2020 +5.8, Nov 2016 +5.3,
    May 2012 +3.8, Mar 2020 +3.7, Jun 2014 +3.4 and Jun 2022 +3.4 pts.
- **Strategy minus EW by year (pts):**
  - build: 2017 +5.9, 2018 +7.5, 2019 -12.1, 2020 +4.3, 2021 +1.1, 2022 +1.8
  - unseen: 2011 +7.5, 2012 +1.7, 2013 +5.3, 2014 +3.6, 2015 -6.0, 2016 -1.8
- **Random picks:** the strategy beats about 85% of random 4-of-14 picks made on the same schedule. Its drawdown is worse than
  most of them, and worse than both EW and SPY in both periods. That is a p of about 0.15 for one try, and it means nothing
  after 74 tries.
- **Is this the same bet as 0063?** Mostly yes.
  - The 0069 picks share on average 2.38 of 4 names with the 0063 skew picks. Random overlap would be 1.14.
  - Their monthly excess returns over EW have a correlation of 0.36.
  - Both lean on the same Apr 2020 to Jan 2021 XHB/XBI holding.
  - The opposite rule (lowest rdb) trails EW, with excess t = -1.31. High minus low gives t = 1.16. So the direction agrees
    with the story, but the spread is not significant, and the effect on this list is a second try at the 0063 bet.

## Checklist

1. **Gates:** all 7 pre-registered gates pass, per analysis.md, and I reproduced gates 6 and 7.
   - Build PF 1.84 on 96 rows; unseen 3.90 on 75 rows; slip2 1.81; delay1m 1.81 > 1.47. Strict equals build automatically.
   - Without best trade: 1.59 build, 3.49 unseen.
   - Gate 7 passes by +1.80 pts in build and +1.07 pts in unseen. No gate FAILs.
2. **Luck concentration:**
   - Build: the top 3 rows are 53.8% of net. XHB Apr 2020 to Jan 2021 alone is $32.3k, or 29.9%. PF without the top 3 is 1.39.
     XHB makes $49.6k of the $108k build net. Realized build P&L is mostly 2021 ($76.7k of $108k).
   - Leave one ETF out: without XHB, the strategy trails EW-13 by 0.3 pts in build. Without XBI it trails by 0.8 pts. Either way
     gate 7 would fail. So the build pass rests on one or two names in 2020-21.
   - Unseen is broader. The top 3 are 35.9% of net, and the PF without the top 3 is 2.86.
3. **Multiple testing:** the journal has 75 rows (0001 to 0074 plus 0037b), so N = 75. The bar is 1.3 + 0.02×75 = 2.8, capped at
   **2.0**. **Build PF 1.84 < 2.0, so it FAILS this bar.** Even on the metric that matters (excess over EW), t = 0.78 against
   about 2.4 needed.
4. **Tuning smell:** there are no version letters and no rule changes after results. The 252-day lookback and "below the mean"
   are conventional. "4 holdings" was copied from 0063, which already passed, so the design leans on 0063's outcome. Diagnostic
   grid (lookback 63-504 × holdings 2-7), against EW 11.23 / 14.60:
   - Build is above EW in most cells, but L378-504 with k = 3-6 falls to 8.6-11.4%.
   - **Unseen is below EW in many cells:** all of L63 (11.7-13.8), L126 k3/k4, and L189 k2/k5/k6. Only L252 and the longer
     lookbacks clear EW in unseen.
   - So the spec's choice of 252 days falls in the favorable part of the grid for unseen, and the effect is not stable.
5. **Robustness:** I tested a different but related set, 17 country ETFs (EWA ... EWZ), with downside beta measured vs SPY.
   - Build: 5.90% vs EW 5.66%, at the 70th percentile of 300 random picks.
   - **Unseen: -1.13% vs EW 1.76%, at the 13th percentile of random picks.** The opposite rule (low rdb) earned 4.42%.
   - **It does not replicate.** In unseen it goes the wrong way. 0063's skew rule at least kept its direction on countries.
6. **Cost sensitivity:** the mean row is +3.9% in build (median 1.7%) and +4.7% in unseen (median 4.4%), against 0.20% for a
   round trip at 2× slippage. Costs are not the problem: slip2 PF is 1.81.
7. **Survivorship / list chosen today:**
   - These are ETFs, not single stocks. But the industry list (SMH, XBI, KRE, XHB, IYT) was picked in 2026 and is the same list
     as 0058 and 0063.
   - The build pass depends on XHB and XBI, two of the hindsight-chosen industry funds. Discount the edge over EW by roughly
     the whole of its size (1-2 pts).
8. **Tail risk:**
   - Worst row: -33.2% in build and -15.5% in unseen. Worst drop: -39.4% in build (SPY -33.7%) and -25.8% in unseen
     (SPY -18.6%).
   - The rule deliberately buys the funds that fall hardest when the market falls. It is always fully invested in 4 correlated,
     high-beta industry funds, with no stop and no cash state.
   - A crash twice as bad as 2020 would plausibly mean a drop of -65% to -75%, against about -55% for SPY. All four slots get
     hit at once by design.
9. **vs buy & hold:** it beats SPY on return in both periods (+1.9 and +2.5 pts) but loses on worst drop in both (5.7 and
   7.2 pts deeper). It does not lose on both, so this is not an automatic reject.

## Single biggest risk

The selection rule adds nothing you can tell apart from noise. Over simply equal-weighting the same 14 ETFs:
- the monthly excess has t = 0.78 over 12 years, against the spec's own bar of about 2.4;
- it turns negative without its 5 best months;
- the build pass disappears if XHB or XBI is removed;
- the effect reverses on country ETFs in unseen.

It is largely the same bet as the already-rejected 0063, about 2.4 of 4 names in common, but weaker. With real money the
likely result is equal-weight-sector returns, roughly SPY's, with a deeper drawdown than SPY, because the rule buys exactly
the funds that fall hardest in crashes. Separately, build PF 1.84 is below the multiple-testing bar of 2.0 for N = 75.

VERDICT: REJECT
