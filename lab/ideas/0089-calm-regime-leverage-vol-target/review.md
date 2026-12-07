# Review (round 2): 0089, calm-regime leverage vol target (SPY + SSO)

Reviewed: spec.md, strategy.py (77 lines), lab/known_bugs.md #1-35, FILL RULES and the Engine/Ctx code in tools/local_engine.py.
Data checked: SPY and SSO from 2010-01-04 to 2022-12-30 only. Nothing from 2023 or later was opened, and no performance numbers were looked at.
The instrumented runs below logged only cash, gross/equity and gaps at fill bars.

## Summary
The round-1 PROBLEM (cash cap with no gap allowance, #10/#18/#21/#34) is fixed at L62-77. Sell proceeds are haircut by
1.5% (SPY) and 3% (SSO). Buy prices are grossed up by the same amounts. `avail` is reduced by the grossed-up cost.
L1-60 (signal, sigma, e_target, weights, e_current, band, targets) are unchanged from round 1 and still match the spec.
I instrumented the engine (wrapper around `process_orders`/`on_bar`, strategy untouched) for unseen, build, slip2 and delay1m:
**cash was never negative after any fill bar, and holdings/equity at the fill-bar open never exceeded 99.52%.**
No PROBLEM remains.

## Cash/gross check at next-open fills (all fill bars, 2010-11-01..2022-12-31)

| Test | Fill bars | Negative-cash bars | Min cash (fraction of equity at open) | Max gross/equity at open |
|---|---|---|---|---|
| unseen (2010-11-01..2016) | 59 | 0 | 0.48% (2011-03-15, gap SPY -2.7% / SSO -5.4%, e 1.12) | 99.52% |
| build (2017..2022) | 64 | 0 | 0.87% (2018-03-13) | 99.13% |
| slip2 (10 bps) | 63 | 0 | 0.89% (2020-12-01) | 99.11% |
| delay1m (from 2017-02-01) | 64 | 0 | 0.96% (2020-12-01) | 99.04% |

- **2010-11-02 (unseen first fill, the round-1 failure):** SPY +0.75% / SSO +1.56% gap. Cash after the fills was +$1,019
  (1.02% of equity), gross 98.98%, e 1.48. Before the fix this was about -0.18% cash and 100.2% invested.
- **2014-03-04 (the largest buy-side gap while e > 1 found in round 1):** SPY +0.98% / SSO +1.93%. Cash +0.86%, gross 99.14%, e 1.38.
- **Largest SPY gaps on fill days:** 2020-03-10 (+3.8%), 2022-12-13 (+2.8%), 2020-06-16 (+2.7%), 2015-08-25 (+3.1%),
  2019-01-02 (-1.6%), 2011-03-15 (-2.7%). On all of these, cash stayed between 0.5% and 59% of equity.
- Within a bar, the engine fills SPY before SSO (#34). So a "sell SSO / buy SPY" bar can dip below zero for an instant
  between the two fills. Cash is unchecked and earns no interest inside a bar, so this has no economic effect. The table
  records cash after all fills on the bar.

Residual tail (note, not a PROBLEM): the cap is an estimate, because the open is unknown at signal time. A buy-day gap above
about 1.45% (SPY) / 2.95% (SSO), net of 5 bps slippage, on a bar where the book is near 99% invested could still make
cash slightly negative. The overshoot would be at most (gap - allowance) x buy notional. 2010-2022 never came close. The
allowances cover about 1.5x the largest buy-side gaps seen while e > 1. The skeptic may mention this for the holdout.

Side effect of the haircut, which the spec allows ("buys also capped by cash"): realised e falls slightly short of the
target on cap-binding bars. Examples: e 1.47-1.48 instead of 1.5 on the first bar; about 0.98 instead of 0.99 on a 1.5 -> 1.0 switch.
The shortfall is always far inside the 0.15 band, so it does not trigger extra rebalances. Gate 7's e_bar must come from the
**realised** daily exposure (as the spec says), not from e_target.

## Findings: known_bugs.md

| # | Status | Reason (lines) |
|---|---|---|
| 1 | OK | Data comes only from `ctx.closes`, `bars` and `ctx.position`. No file reads or future bars (L27, L46, L48). |
| 2 | OK | All orders use `at=p["fill"]` = "next_open" (L12, L67, L76). This matches spec section 5. |
| 3 | OK | Daily bars only. The ISO week comes from t's date (L24). |
| 4 | OK | L28 returns early if there are fewer than 22 closes. warmup_bars = 25 (L11). |
| 5 | OK | sigma is recomputed from the newest 22 closes on every signal bar (L27, L35-37). |
| 6 | OK | Both legs are re-targeted on every signal bar. A leg with weight 0 is sold to 0 (L56-59). |
| 7 | OK | 2 fixed symbols. `ctx.pending()` blocks stacking (L31). |
| 8 | OK | Same as #7. No stops or targets. |
| 9 | N/A | No stop or limit orders. |
| 10 | OK (fixed) | Targets from pv x 0.99 in whole shares (L58). Buys are capped with gap allowances (L63-77). Gross <= 99.52% in all tests. |
| 11 | N/A | Long only. A sell never exceeds the held quantity (delta >= -position). |
| 12 | N/A | ETFs only. |
| 13 | OK | L20 guards a missing symbol. SPY and SSO have identical 2010-2022 dates. |
| 14 | OK | Relative rules only. Adjusted SSO is about $2-10, which is fine-grained enough at $100k. |
| 15 | OK | Daily gauntlet periods. |
| 16 | OK | No prints. |
| 17 | OK | The engine's Params text carries dates, slippage and strict. |
| 18 | OK (fixed) | Cash after same-open sells is haircut, and buy cost is grossed up (L68, L73-77). 0 negative-cash bars in 250 fill bars. |
| 19 | OK (flag to analyst) | Rows are partial trims plus end-of-test marks. The spec already says gates 6-8 decide. |
| 20 | N/A | No MOC orders. |
| 21 | OK (fixed) | Flat first bar: cash +1.02% on 2010-11-02 (unseen), +1.9% on 2017-01-04 (build), +2.3% on 2017-02-02 (delay1m). |
| 22 | OK (flag to analyst) | Two legs per rebalance. Judge by equity curve, not per-row PF. |
| 23 | N/A | No same-bar round trips. |
| 24 | OK | Unchanged from round 1. SSO vs 2x SPY scan for 2010-2022 is clean. The March 2020 deviations of ±1.5 pt are real. |
| 25 | N/A | No calendars. |
| 26 | N/A | No volume rules. |
| 27 | N/A | No dollar volume. |
| 28 | N/A | Closes only. |
| 29 | OK (flag) | Market orders only, so `strict` = `build`. Gate 4 "strict" is not evidence. Only delay1m tests anything there. |
| 30 | N/A | Daily. |
| 31 | N/A | Daily. |
| 32 | N/A | ETFs only. |
| 33 | OK | The signal is "first bar of a new ISO week" (L24-30). It uses only the current bar, with no holiday list and no t+1 look-ahead. Every week with at least one bar gets a signal, so a closure cannot be skipped silently. |
| 34 | OK (fixed) | Per-leg allowances scale with leverage (SPY 1.5%, SSO 3%). I checked the first flat bar of every daily test (unseen, build, slip2, delay1m). The fill-order note is above. |
| 35 | N/A | Not a multi-package book. The analyst should group the two legs of one rebalance by Entry Time (#22). |

## Findings: spec rule by rule (round 2: L1-60 re-read, unchanged)

| Spec rule | Status | Lines |
|---|---|---|
| Signal = first SPY bar of each ISO week, plus the test's first bar | OK | L24-30 |
| Uses bar t close; fills at next open | OK | L46, L67, L76 |
| sigma = population sd of 21 simple returns x sqrt(252) | OK | L27, L35-37 (divides by n) |
| e_target = min(1.5, 0.17/sigma), no floor; sigma = 0 gives the cap | OK | L38 |
| Weights e<=1: SPY=e. e>1: SPY=2-e, SSO=e-1 | OK | L41-44 |
| e_current = (MV SPY + 2 MV SSO) / pv | OK | L48 |
| Band 0.15; first signal always rebalances | OK | L51-53 |
| Targets = w x 0.99 x pv, whole shares, max 2 positions | OK | L56-59 |
| Sell shrinking legs first, then buy, with buys capped by cash after sells | OK | L62-77. Orders are placed sells-first. The engine fills in symbol order, which is harmless (#34). |
| No stop/target; recheck every signal bar | OK | No extra rules. The gap dict at L63 is an implementation allowance for the cash cap, not a trading rule. It adds no tunable parameter to the spec's 4. |

## Trade trace (2017-01-01..2017-06-30, 5 bps)
1. Signal bar 2017-01-03 (first bar, ISO 2017-W01). sigma < 11.3%, so e_target = 1.5 and the weights are SPY 0.5 / SSO 0.5. This is the first-bar rebalance (L51-53).
2. Targets: SPY int(49,500 // 193.4877) = 255. SSO int(49,500 // 9.172) = 5,396. There are no sells, so avail = $100,000.
3. Cap: SPY cost 193.4877 x 1.015 = 196.39, and 255 x 196.39 = $50,079, which leaves avail $49,921. SSO cost 9.172 x 1.03 = 9.4472,
   so int(49,921 // 9.4472) = **5,284** (capped from 5,396). Both orders are next_open (L76).
4. Fill 2017-01-04 at the open plus 5 bps: SPY 193.8141 -> 193.911, SSO 9.2041 -> 9.2087. Cash after = +$1,894 (1.9%), e = 1.47.
5. There was no further rebalance through 2017-06-30, because |e_target - e_current| < 0.15.
6. End of test: closes at the last close less 5 bps. SPY 209.6342 -> 209.5294, so P&L (209.5294 - 193.911) x 255 = 3,982.69 (ids 1,3).
   SSO exit 10.6348, quantity 5,284 (ids 2,4). Both are mark-to-market rows (#19). This matches trades.csv.

## Notes for the backtest-runner, analyst and skeptic
- #19/#22: judge on gates 6-8 (equity curve). #29: `strict` = `build`.
- Gate 7 needs the strategy's realised daily exposure. The engine does not export it, so the analyst must rebuild it from fills and prices.
- The residual gap-tail note above applies to the holdout.

VERDICT: PASS
