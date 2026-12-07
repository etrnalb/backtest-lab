# 0039 — Skeptic review (12-1 momentum, top 10 of today's S&P 100)

Data used: saved daily bars truncated to <= 2022-12-31 at load time. No 2023+ data was read or computed, and `--final` was not run.
Diagnostics come from a standalone simulator (scratch, not a strategy) that reproduces the engine exactly:
build 21.68% / -34.0% / PF 2.66 / 194 rows, unseen 25.75% / -23.5% / PF 5.56 / 196 rows, the same as results/.
Every variant below is a diagnostic only, not a new idea. No abba/audit.md exists.

## Attack checklist

1. **Gates.** All 7 pre-registered gates pass as written (build PF 2.66, unseen PF 5.56, slip2 2.62, strict 2.66,
   delay1m 2.63, without best 2.19 / 4.56, return route +10.5 / +12.6 points over SPY). No literal gate FAIL.
2. **Luck concentration.** The top 3 rows are 47% (build) and 44% (unseen) of net. PF without the best 3 is 1.88 / 3.57.
   One year dominates each period: 2021 brought $151.6k of $223.8k realized in build (68%), and 2016 brought $157k of $310k in unseen.
   One symbol leads each period: TSLA is 24% of build net and NVDA 21% of unseen. "Late joiners" (list below) give **56% of build and 67% of unseen P&L**.
3. **Multiple testing.** N is about 49 tries (0001-0048 plus 0037b). Required build PF = 1.3 + 0.02×49 = 2.28, capped at **2.0**. The strategy has 2.66, so it passes.
   This bar means little here. Random 10-stock picks from the same list with similar turnover (keep 80% a month) reach a
   median build PF of **2.25** (95th percentile 3.21) and an unseen median of 3.85. 100% of random portfolios pass the PF ≥ 1.3 gate.
   On this list, the PF gates measure the list, not the rule.
4. **Tuning smell.** Low. 252/21 are textbook values, 10 holdings is arbitrary, and there are no version letters. The spec admits it was designed after 0020/0026.
5. **Robustness on a related symbol set.** **FAILS.** I removed 18 names that were clearly NOT among the ~100 largest US stocks
   when the tests start and are in the list because of their later run: TSLA NVDA AMD MU AVGO NOW LRCX AMAT ISRG INTU NFLX BKNG
   ADBE CRM TMUS UBER PLTR GEV. On the remaining 83 "old-guard" names:
   build momentum **12.61%** vs equal-weight of the same names **12.71%** (SPY 11.17%); unseen **14.81%** vs EW **15.22%** (SPY 13.19%).
   Here momentum beats only 77-79% of random-pick runs, which is not significant. It would also fail spec gate 7 (needs SPY + 5 points)
   in both periods (+1.4 / +1.6 points).
6. **Cost sensitivity.** The mean trade is +8.3% (build) and +10.1% (unseen); the medians are +3.1% / +2.7%. That is far above 3× the 0.20% round trip, so costs are not the problem.
7. **Survivorship.** This is the central problem, and it is severe. The list is the S&P 100 as of March 2026. TSLA was not in the S&P 500 until Dec 2020,
   GEV/PLTR/UBER/NOW/META/ABBV did not trade at the start of unseen, and AMD/NVDA/MU/AVGO were roughly $2-10B companies in 2010.
   A 12-1 momentum rule is the tool that captures exactly these names: they entered today's list *because* their run continued.
   The list itself is worth +3.5 to +3.7 points a year over SPY with no rule at all (see the table below).
8. **Tail risk.** The worst row is -$11.9k (-41%), and one unseen row lost -55%. The worst drop was -34.0% (2020), against SPY's -33.7%, so there is no protection.
   Ten concentrated names clustered in semis and tech (2021: NVDA, AMD, LRCX, AMAT, TSLA together) fall together. A crash 2× worse gives roughly a 60-70% drawdown.
   Momentum crashes (2009-style junk rally) are not in the sample at all.
9. **vs buy & hold.** It beats SPY on return but not on worst drop (-34.0% vs -33.7%; -23.5% vs -18.6%). It does not meet the auto-REJECT rule.
   It does lose to equal-weight holding of its own list on worst drop in both periods (-32.5% build, -17.0% unseen).

## Requested diagnostics (data ≤ 2022-12-31, same sizing and 5 bps per fill)

**(a) Equal-weight monthly hold of the same eligible list**

| | build CAGR / DD | unseen CAGR / DD |
|---|---|---|
| strategy | 21.68% / -34.0% | 25.75% / -23.5% |
| EW 98% invested | 14.65% / -32.5% | 16.90% / -17.0% |
| EW 88% invested | 13.16% / -29.2% | 15.12% / -15.4% |
| SPY | 11.17% / -33.7% | 13.19% / -18.6% |

**(b) Random 10 picks, 200 seeds, same sizing and costs.** Full redraw each month: build median 12.57% (p95 17.06%, max 18.98%) and unseen median 13.90%
(p95 18.40%). The strategy ranks above 100% of seeds in both periods. Sticky redraw (each holding kept with p = 0.8): build median 13.04% (max 25.28%)
and unseen 14.89%. The strategy beats 98% / 100%. On the full list the rule does beat random. That skill disappears when the late joiners are removed (item 5).

**(c) Removing top contributors (rerun, not row deletion)**

| excluded | build CAGR | unseen CAGR |
|---|---|---|
| none | 21.68% | 25.75% |
| TSLA | 16.80% | 24.10% |
| TSLA, NVDA | 14.93% | 20.68% |
| TSLA, NVDA, AMD | 14.83% | 18.20% |
| own top-5 tickers | 12.18% | 14.77% |
| TSLA NVDA AMD MU AVGO NOW | 13.05% (EW same: 13.18%) | 14.73% (EW same: 15.92%) |

Removing six hindsight names is enough for the rule to fall to or below a no-skill equal-weight hold.

**(d) Membership depending on later success.** At least 18 of the 101 names (about 18%) would not have been in a top-100 list
at the test starts. They provide 56% (build) and 67% (unseen) of the strategy's P&L. Without them the edge over equal-weight is
-0.1 / -0.4 points a year. No point-in-time S&P 100 membership data is in the lab, so the true historical list (which held names
later dropped, such as F, HPQ, SLB, OXY, FCX, HAL, WBA, X, and some momentum winners that later crashed) cannot be tested. That would
probably lower the result further.

**DHR data error (coordinator note).** lab/data/1Day/DHR.csv has a fake +61.2% move on 2016-07-05 (missing Fortive spin-off adjustment).
Effect: excluding DHR gives build 21.79% / unseen 25.65%. Rescaling DHR's pre-2016-07-05 prices by 1.612 gives build 21.90% / unseen 25.65%,
PF 2.67 / 5.49. That is a ±0.2-point effect, so it is not material. A scan of all 101 names for one-day moves over 25% found no other fake jump; the other 16 are real events
(AMD 2016-04, CRM 2020-08, META, NFLX, NVDA 2016-11, TMUS/PCS 2011-12, 2020 crash and rebound days). DHR.csv should still be fixed or flagged in known_bugs.

## Single biggest risk

The excess return comes from the hindsight stock list, not from momentum. The 83 names that were real large caps at the
test starts earn momentum 12.6% / 14.8% vs 12.7% / 15.2% for equal-weight holding, and the whole margin comes from ~18 names
chosen because they later became mega caps. With real money in a point-in-time universe you cannot know which names those are,
and the live expectation is about SPY-like return with a similar or deeper drawdown and 10-stock concentration.

VERDICT: REJECT
