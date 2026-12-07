# 0069 code review: downside-beta sectors

Files checked: spec.md, strategy.py (87 lines), lab/known_bugs.md (1-25), and the FILL RULES and Ctx/Engine code in tools/local_engine.py.
Smoke test: `run --start 2017-01-01 --end 2017-06-30 > /dev/null` exited 0. No performance was viewed and nothing from 2023+ was looked at.

## Known-bugs checklist
| # | Status | Reason |
|---|---|---|
| 1 | OK | Uses only `ctx.history`, `ctx.cash`, `ctx.positions` and `bars` (L30, 75, 79, 83, 85). No file reads or globals. |
| 2 | OK | `at="close"` (L78, 87), which spec §3/§5 allows because the orders are market-on-close. The signal uses only bars before the current one (L35). |
| 3 | OK | Daily bars only, and no time-of-day rules. |
| 4 | OK | Requires exactly 254 bars for both series (L31). warmup 0 matches the spec. If history is short (start of unseen), the strategy falls back to SPY, as the spec says. |
| 5 | OK | Recomputed on every signal bar from a fresh `history` call (L30), with no caching. The current bar is dropped (L35). |
| 6 | OK | Every holding is re-checked on every signal bar (L76-78). The spec has no exits between signals. Every bar in build and unseen is complete (see #13), so nothing gets frozen. |
| 7 | OK | MOC fills happen at once, so nothing is pending. `to_buy` is at most 4, or 1 in the fallback (L80). |
| 8 | OK | There are no pending orders and no stops. `ctx.close` cancels any orders. |
| 9 | N/A | No stop or target. |
| 10 | OK | Each buy is 0.998·cash/k at the close; including slippage that comes to at most 0.998·1.001 < 1 of cash. Shares are whole, and qty=0 is skipped (L85-86). |
| 11 | N/A | Long only. |
| 12 | N/A | ETFs only. The spec states that the list was picked with hindsight. |
| 13 | OK | Complete-bar guard at L50. Verified: all 15 symbols have identical date sets from 2010-01-04 to 2022-12-31 (3272 bars each, none missing or extra), so the guard never fires in unseen or build. Holdout dates were not checked (2023+ is off-limits). |
| 14 | OK | Only returns are used; no price levels. |
| 15 | OK | Daily data and the daily gauntlet. |
| 16 | OK | No prints. |
| 17 | OK | Set by the engine (`run_one` ptxt). |
| 18 | OK | Same-bar close fill, sized from cash after the sells (L79, 83). No gap, so no leverage. |
| 19 | N/A | No partial sells or adds. Each row is a full round trip. |
| 20 | OK | The last bars of build and unseen are 2016-12-30 and 2022-12-30, which are not signal bars. Holdout could end on a signal bar; see analyst notes. |
| 21 | OK | The fill is at the same close used for sizing, so the 0.2% buffer only has to cover slippage (5 or 10 bps). |
| 22 | N/A | No hedge legs. |
| 23 | N/A | Not same-bar round trips. |
| 24 | OK | ETFs, with no moves above 25% through 2022. The largest moves (XLE -20% on 2020-03-09, KRE/XHB around ±15-18% in March 2020, KRE +15% on 2020-11-09) are real market moves. |
| 25 | N/A | No hard-coded calendar. |

## Spec rules and the coder's interpretation choices
| Rule / choice | Status | Lines |
|---|---|---|
| Complete bars only; a non-complete bar changes no state (13) | OK | L50 returns before `prev_month` is updated. Never triggers through 2022 (see #13). |
| Signal = first complete bar, or month differs from the previous complete bar | OK | L52-57 |
| (3) 254 bars for both, `.t` identical element by element, last bar dropped, 253 closes -> 252 returns | OK | L30-37. Independent recompute: 252 returns. |
| (4) beta = OLS slope with means over all 252 days | OK | L7-14, L42 |
| (5) D = s_i < mean(s) over all 252 days; beta_down uses means over D only | OK | L38-39, L43 (`ols_beta` takes means over the lists it is given) |
| (6) Zero variance or fewer than 2 down days -> invalid -> SPY fallback | OK | The spec leaves division by zero undefined. With one down day the variance is already 0, so the guard just keeps 0/0 away. In practice it never triggers with 126 down days. |
| If any of the 14 is invalid -> wanted = {SPY} | OK | L63-68 |
| (7) Rank by -rdb, then list index (ties go to the earlier symbol) | OK | L66, L70 (tuple `(-v, i, sym)`) |
| (8) Reset on the first signal bar and the first signal bar of each year, even when wanted == held | OK | L72-78. The spec says "sell every holding, then buy every wanted symbol" with no exception. |
| Other signal bars: sell non-wanted, keep held wanted ones, buy the missing ones | OK | L76-80 |
| (9) B = 0.998·cash / number of buys, measured once after the sells | OK | L79-83 |
| (11) qty = floor(B/close); skip if 0 | OK | L85-86 |
| Buy in rank order | OK | `to_buy` keeps the order of `wanted` (L80) |
| No stop or target; max 4 positions (1 in the fallback) | OK | |

No missing, different or extra rules.

## Trade trace (build start, 2017-01-03; recomputed independently from lab/data)
1. 2017-01-03 is the first complete bar, so it is a signal bar and a reset (last_reset_year=None). The window is 2015-12-31..2017-01-03 (254 bars, dates aligned). The current bar is dropped, leaving 252 returns, of which 126 are SPY down days.
2. Top rdb: KRE 0.175, SMH 0.157, XBI 0.154, IYT 0.065 (5th is XLF 0.060). wanted = [KRE, SMH, XBI, IYT].
3. Nothing is held, so there are no sells. B = 0.998·100000/4 = 24950.
4. KRE close 43.42 -> 574 sh, filled at that close ×1.0005 ≈ 24938. SMH 757 sh, XBI 424 sh, IYT 687 sh. Total ≈ 99,765, which is less than 100,000 cash.
5. 2017-02-01 (first complete bar of February): new signal and rdb recomputed. Any holding that is no longer in the top 4 gets `ctx.close(at="close")` and fills at that close ×0.9995.
6. The engine records one row: Entry Time 2017-01-03 15:00 CT, Exit Time = the sell bar, P&L = (exit px - entry px, both after slippage) × qty.
7. Anything still held at the end of the test is closed at the last close, giving a mark-to-market row.
Limitation: `local_engine.py run` does not write trades.csv. The instructions forbid scratch engine scripts, and the summary output went to /dev/null, so steps 4-6 were confirmed from the engine code and the data, not from engine output rows.

## Analyst notes
- **strict is the same as build.** `strict_fills` only changes limit orders and this strategy uses only market orders. Gate 4 (strict) passes automatically; delay1m is the only meaningful part of gate 4.
- **January reset rows.** Every year every holding is sold and bought back at the same close, including symbols that stay wanted. Those rows are realizations forced by the calendar, not signal exits. They count toward Trades and PF and cost 2×slippage.
- **Gate 5:** each test ends with up to 4 rows closed by the engine at the last close (mark-to-market). If the best row is one of them, say so.
- **Unseen warm-up.** Data starts 2010-01-04, so 254 bars first exist around early January 2011. Unseen holds SPY from 2010-11-01 until roughly the 2011-02-01 signal. That stretch counts in unseen CAGR, PF and Trades (as the spec intends).
- **Holdout:** before `--final`, confirm that all 15 symbols still have aligned bars in 2023+, and whether the last holdout bar is a signal bar (that would trigger #20: rows with Entry Time == Exit Time on the last bar).
- **Gate 7 (EW benchmark)** has to come from a standalone script, not the engine. Follow spec §6 exactly:
  - Truncate the data to 2022-12-31 or earlier before computing anything.
  - Use SPY's calendar.
  - Rebalance on the first date of the period and on the first date of each month.
  - Fractional shares; 5 bps cost on |target - current|, scaled to target·(1 - cost/E).
  - Deduct 5 bps at the end.
  - years = (last - first).days / 365.25. This is the same basis as the engine's CAGR (first to last curve date, final cash / 100000).
  - The test needs CAGR ≥ EW + 0.5 pp in both build and unseen, with no drawdown alternative.
  - Every ETF has bars from 2010-01-04, so the eligibility clause never applies.
  - EW is fully invested from 2010-11-01, while the strategy holds SPY in its first months, so unseen compares two different exposures at the start.
  - Recompute the reference figures (about 11.3% build, 14.3% unseen); do not copy them.
- Correlated try with 0063 (same list, a "paid for crash risk" story). Per the spec, the skeptic should hold the excess over EW to a t of about 2.4.

VERDICT: PASS
