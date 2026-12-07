# 0105 skeptic review: bear-rally fade short (SPY/QQQ/IWM)

Inputs: spec.md, strategy.py, review.md (PASS), results/ (build, unseen, slip2, strict, delay1m), analysis.md, lab/journal.csv.
I used no 2023+ data and did not run --final. I ran one extra robustness test (item 5) from a scratch copy of the idea folder, outside the lab tree.

## Attack checklist

1. **Gates.** Spec gates 1-5 and 6S(a-d) all pass. The CLAUDE.md default vs-SPY gate fails in both periods: 3.4%/yr vs SPY's 11.2% (build) and 1.4% vs 13.2% (unseen). That is only 30% and 10% of SPY's yearly return, against the required 70%. CLAUDE.md applies the default bar "unless the spec is stricter". 6S is not stricter. It is a different, easier test that never compares the strategy's return with SPY's. The spec does count as pre-registered, because the journal row shows 6S before any results. Still, a pre-registered loosening is a loosening. Under the lab rules the default gate still binds, so this is a gate FAIL.
2. **Luck concentration.**
   - Build: 2022 brings 107% of net; outside 2022 the build lost $1,584. The top 3 trades are 58% of net, and three of the top four are the same 2022-05-05 event. PF without the best 3 is 1.32.
   - Unseen: Aug-Oct 2011 is 77% of net and the top 3 trades are 88%. PF without the best 3 is 1.07.
   - There are about 4 independent episodes in 12 years (2011, early 2016, Mar 2020, 2022). That is too few to separate an edge from luck.
3. **Multiple testing.** The journal has 106 rows, so N ≈ 105. The required build PF is 1.3 + 0.02 × 105 = 3.4, capped at **2.0**. The build PF is **1.77 < 2.0, so it FAILS**. slip2 PF is 1.65 and the robustness set's PF is 1.51, both further below.
4. **Tuning smell.** There is no version letter, so no rule was changed after results. The 3%, 3-day, 5-bar and 5% numbers are labelled "arbitrary" (3 tunables). Gate 6S, though, was custom-built for a low-exposure short idea that the default gate would obviously fail. That is designing the bar to fit the idea.
5. **Robustness (extra run).** I traded DIA/MDY/EFA short with the same rules (SPY used as the calendar only, not traded). Results:
   - Build: PF 1.51, 69 trades, +$12.8k, 2.0%/yr, DD -8.1%.
   - Unseen: PF 1.47, 48 trades, +$8.5k.
   - slip2: PF 1.40.

   The direction holds, but it is luck-driven again. In build, the top 3 trades are **106%** of net and PF without the best 3 is **0.97**. In unseen, the top 3 are 89% of net and PF without the best 3 is 1.05. Build lost money in 2018 (-$2.6k) and 2019 (-$1.6k). The fade looks real in crashes, but the profit is still a handful of trades.
6. **Cost sensitivity.** The mean net trade is +0.93% (build) and +0.78% (unseen), which is 4.7× and 3.9× the 0.20% round trip at 2× slippage. It passes. Unmodelled short costs are small:
   - borrow: about 0.006-0.06% per trade
   - dividends owed on the short: about 0.03% per trade

   Margin requirements are not modelled. A real Reg-T account needs 150% collateral on a 90% gross short. The 2020-03-26 close at 101.4% gross means about 100% short on $100k equity, which is a margin-call risk in a squeeze.
7. **Survivorship.** None. These are index ETFs, not stocks picked today.
8. **Tail risk.**
   - Worst trade is -$2.1k, about -2.1% of the account. Worst drop is -10.7%.
   - The 5% stop only checks at the close and fills at the next open, so it gaps through.
   - Three correlated ETFs fire on the same days (e.g. 2022-05-05), so the 3 slots act as one 90% gross short bet.
   - A squeeze 2× worse than the test's worst: the 3 slots would hold 90% gross short, with +8-10% gaps per ETF before the stop fills (Mar 24-26 2020: IWM +17% in 3 days). That costs about -14% to -16% of the account in one event, past the spec's own -12% DD bar.
   - The loss on a short has no limit.
9. **vs buy & hold.** It loses badly to SPY on return: 3.4% vs 11.2%, and 1.4% vs 13.2%. It wins on worst drop: -10.7% vs -33.7%, and -9.8% vs -18.6%. So it does not trigger this item's "loses on both" rule. On return per unit of drop it ties SPY in build (0.32 vs 0.33) and loses badly in unseen (0.14 vs 0.71). Since the account sits in cash 86-94% of the time, a 15/85 SPY/T-bill mix would likely match or beat it with less work. That comparison was not tested.

## Single biggest risk
The edge rests on about 4 crash episodes in 12 years: 2022 is 107% of build net, and 2011 is 77% of unseen net. It fails the multiple-testing bar after ~105 ideas (PF 1.77 < 2.0). Its pre-registered gate swapped out the default vs-SPY test, which it fails at 10-30% of SPY's return.

What happens in real money: years of small losses between bear markets, then one squeeze with 90% gross short (three correlated ETFs) can take back several years of gains overnight.

VERDICT: REJECT
