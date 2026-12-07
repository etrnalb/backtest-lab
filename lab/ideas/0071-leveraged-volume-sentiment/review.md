# 0071 review: leveraged-volume sentiment

Files I checked: spec.md, strategy.py (84 lines), known_bugs.md #1-26, the engine FILL RULES and `place()`/`fill()` code (a `market` order with `at="close"` fills right away inside `place()`, so `ctx.cash` already includes the proceeds of earlier sells on the same bar).

## known_bugs.md

| # | Status | Reason (lines) |
|---|---|---|
| 1 | OK | Uses only `ctx.history` and `bars` (L23, 68, 75, 82). |
| 2 | OK | All orders use `at="close"`, and the spec asks for market-on-close (L66, 70, 77, 81, 84). |
| 3 | OK | Daily bars are labelled 15:00 CT. ISO week comes from `t.isocalendar()` (L48). |
| 4 | OK | `warmup_bars=0` follows the spec. The length check is `len == 273`, and anything shorter goes to NEUTRAL (L24). |
| 5 | OK | Recomputed on every signal bar. The current bar is dropped (L26), so the gauge only uses bars up to t-1. |
| 6 | OK | The spec has no stop or target. Every signal bar runs the exits (reset/flip). Positions are left alone only on non-complete bars, as the spec says. Data has no missing dates in 2010-2022 for all 5 symbols, so the strategy never freezes. |
| 7 | OK | All fills are immediate MOC, so there are never pending buys. At most 2 positions. |
| 8 | OK | No resting orders. `ctx.close` cancels first anyway. |
| 9 | N/A | No stop or target. |
| 10 | OK | Sizes from `ctx.cash` after the sells, as the spec says (that equals equity at a reset). Uses floor, and skips qty 0 (L68-77, 82-84). |
| 11 | N/A | Long only. |
| 12 | N/A | ETFs only. |
| 13 | OK | All 5 symbols exist from 2010-01-04 in the data. A missing symbol means the bar is not complete, so the strategy returns (L46). |
| 14 | OK (note) | No price levels are used. Note: dollar volume = dividend-adjusted c times v. Older bars of high-yield symbols (SPY) are scaled down more than SSO/QLD, so older G values come out about 1-1.5% too high relative to G_now. This tilts slightly toward ON. It follows the spec as written and is small next to G's weekly moves (about 5%). Skeptic: be aware of it. |
| 15 | OK | Daily strategy, daily gauntlet periods. |
| 16 | OK | No prints. |
| 17 | N/A | Runner's job. |
| 18 | OK | MOC fills at the same close used for sizing. The 0.998 buffer covers 5 or 10 bps slippage, so cash never goes negative. |
| 19 | OK | No partial sells or adds. Every sell closes the whole position. |
| 20 | FLAG for analyst | If the last bar of a test is a reset or flip bar, the buy becomes a zero-length row. Drop rows where Entry Time == Exit Time on the final bar only. |
| 21 | OK | No overnight gap: entry is at the same close used for sizing. |
| 22 | FLAG for analyst | Multi-leg: SPY and SSO/IEF are separate rows. Each annual reset books a roughly 1-year SPY row, and the end-of-test closes are mark-to-market rows. Trades, PF, and "without best trade" are per leg (the best row is likely a long SPY or SSO hold). Judge on the equity-curve gates (6, 7, 8). |
| 23 | N/A | No same-bar round trips except the #20 case. |
| 24 | N/A | No single stocks. Price scan of \|ret\| > 12% found only real moves (2011-08-08, 2020-03, 2018-12-26, 2022-11-10). |
| 25 | N/A | No hard-coded calendar. |
| 26 | OK | Scan of 60-day median dollar volume, pre-2023, for steps over 3x vs 60 days earlier. SPY, SSO, QLD: none (max 2.91x, 2.79x, 2.88x). QQQ: 12 days, 2020-04-14..04-27, 3.06-3.48x. That is the real COVID volume surge: it builds gradually, no single day is over 6x its 20-day median, and SPY moved 2.91x at the same time. Splits: a scan of SSO/SPY and QLD/QQQ relative dollar volume (20d vs 20d, more than 1.8x or less than 0.55x) found only short-lived blips (2012-05, 2015-05-22, 2020-02/04, 2022-01-11). There is no lasting step, so volume is split-adjusted consistently (Yahoo split-adjusts v). |

## Spec rules

| Rule | Status | Lines |
|---|---|---|
| Complete bars only, no state change otherwise | OK | 46-47. `prev_week` is updated only after this check. |
| Signal bar = first complete bar, or the ISO (year, week) changed vs the previous complete bar | OK | 48-53 |
| Choice 4: history 273 bars, each must have 273, drop the current bar, then identical dates across 4 symbols | OK | 23-29. The current bar is t for all 4 because the bar is complete. |
| num/den, 21-day sums, 252 G values, den > 0 | OK | 30-38. Range is 20..271, giving 252 values. den ≤ 0 goes to NEUTRAL (the spec gives no other choice). |
| Choice 4: median of all 252 including G_now, even count = mean of the middle two; ON if G_now <= M | OK | 39-42 |
| Choice 3: reset on the first signal bar of each calendar year | OK | 57-58 store the year of the previous signal bar. If 1-2 Jan fall in the ISO week of late December, the reset waits for the first signal bar in January. That matches the spec wording. |
| Choice 5: reset triggers are the first bar, a new year, or moving into or out of NEUTRAL | OK | 62-63. Sells all (65-66), then NEUTRAL buys floor(0.998·cash/c) SPY (68). ON/OFF sets B = 0.998·cash/2 once and buys floor(B/c) SPY, then floor(B/c) SSO or IEF (72-77). |
| Choice 6: ON<->OFF flip without a reset | OK | 78-84. Sells the second leg only, then buys floor(0.998·cash/c) of the other with cash after the sale. SPY is untouched. |
| State unchanged: no orders. Max 2 positions. No stop or target. Skip qty 0 | OK | |
| Extra rules | None | |

## Trace (hand-computed from lab/data/1Day; `run` writes no trades file and its stdout was sent to /dev/null)

1. 2017-01-03 is the first complete bar of the test, so it is a signal bar. Gauge from the 272 bars to 2016-12-30: G=0.01512 > M=0.01499, so state = OFF. Reset.
2. Cash is 100000, so B = 49900. Buy SPY floor(49900/193.4877)=257 at 193.4877·1.0005. Buy IEF floor(49900/82.775)=602 at 82.775·1.0005. Cash left ≈ 393.
3. 2017-01-04..06 are the same ISO week, so no action.
4. 2017-01-09 is a new week. G=0.01462 ≤ M=0.01499, so state = ON, a flip (no reset). Close IEF 602 at 83.3439·0.9995. The IEF row has P&L ≈ +292.48 (gross, slippage in prices). Cash is now ≈ 50541.
5. Buy SSO floor(0.998·50541.27/9.2694)=5441 at the close. Cash ≈ 81. SPY is not touched.
6. 2017-01-17 flips to OFF (sell SSO, buy IEF). 2017-03-27 flips to ON. The 2017 H1 smoke run of the engine completed without errors (rc=0).

## Analyst notes

- Gate 7 (CM, standalone script): take the date part of Entry/Exit Time (ISO with a −05/−06 offset). Count day d as held if entry date ≤ d < exit date. MOC entry counts the entry day, and the exit day is not counted. At year resets an SSO row ends on d and a new one starts on d, so d is still counted. Cut the data after 2022-12-31 before computing. n includes the NEUTRAL warm-up at the start of unseen (gauge valid from about late Jan 2011).
- Gate 8: |MaxDDPct| ≤ |BenchMaxDD| + 0.08, using both values from the same stats.json. Both come from close-to-close series. When ON, exposure is 1.5x SPY, so check this gate separately for build and for unseen, and do not round.
- Gates 1, 2, 5: these counts are per leg and include annual SPY rows (#22). Drop the final-bar zero-length row if there is one (#20).

VERDICT: PASS
