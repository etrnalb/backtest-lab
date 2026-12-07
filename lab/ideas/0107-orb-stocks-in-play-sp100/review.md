# 0107 code review (round 1): ORB on Stocks in Play, S&P 100

Reviewed: `strategy.py` (193 lines), `spec.md`, `lab/known_bugs.md` (items 1-41; numbers 37-41 appear more than once in
the file, so they are labelled a/b/c/d in file order), the FILL RULES and OPTIONAL MODELS in `tools/local_engine.py`, and
`tools/test_engine_models.py` (10/10 pass).
Evidence, all from data up to 2022-12-31 only. Nothing else was run, and no performance numbers were read except trade rows.
- Instrumented `run` for 2017-01-01..2017-06-30 (exit tags, orders per day, margin calls). Scripts are in
  /tmp/claude-1000/s/752982250201/scratchpad/r0107/.
- The orchestrator's smoke trades.csv for Jan 2019, used only for the ABT/GM rows.
- Price and volume scans of all 100 symbols for 2016-2022: jumps, ranges, gaps, volume steps, and how often each filter excludes a symbol.
- Synthetic dropped-bar runs.

**Short version:** the code implements the spec rule by rule, and the one-trade trace matches to the cent. The FAIL comes
from three things that silently change results:
1. The spec's 4x cap combined with 25% maintenance margin margin-calls the book on more than half of all days. In practice
   this replaces the 0.10 ATR stop.
2. The absolute $0.50 ATR filter is applied to split-adjusted prices, including splits from 2024. It drops AAPL, WMT and
   others from most of the unseen period.
3. Reused tickers (DOW) carry a different company's statistics into the ranking.

Two engine items also need action.

## Findings: known_bugs.md

| # | Status | Reason (lines) |
|---|---|---|
| 1 | OK | Only `ctx` bars are used for prices. The import-time file reads (l.14-21) are the universe list and file existence, which is the spec's universe rule and contains no prices. |
| 2 | OK | `at="close"` only for the last-bar exit (l.142), as authorised by spec §3/§5. Entries are stop orders, so they fill from the next bar. |
| 3 | OK | 08:30 = opening-range bar, last label 14:55 / 11:55 (l.24-32). Verified on raw bars. |
| 4 | OK | `_stats` returns None with fewer than 14 complete sessions (l.101). `warmup_bars=0` is correct because `_bootstrap` rebuilds about 40 sessions from the 60-day lookback (l.58-75). |
| 5 | OK | Stats are recomputed at every 08:30 from banked previous sessions. Today is excluded (sessions are banked in `_roll_day`, l.83-85, and `d < today` in the bootstrap, l.64). |
| 6 | OK | Every held symbol gets its exit and stop checked on every bar (l.136-144). A held symbol with no bar raises (l.139). Synthetic test: dropping MDT 2017-01-03 08:45 while held raised `held MDT has no bar`. |
| 7 | OK | Pending entry notional is counted before each new order (l.182-188). |
| 8 | OK | A stop is placed only if no opposite-side stop is pending (l.143). `ctx.close` cancels the stop (l.142). Leftover entries are cancelled at the last bar (l.146). |
| 9 | N/A | No target. |
| 10 | OK | Sized from `portfolio_value` at 08:30 with whole shares; leverage is allowed by the spec (l.171-191). See PROBLEM P1 for what the cap does. |
| 11 | N/A | One entry per symbol per day, so no reversal is possible. |
| 12 | OK | The spec states the survivorship risk (§2, §7). |
| 13 | OK | A symbol missing from `bars` at 08:30 is skipped and counted (l.157-159). Missing later bars make the session incomplete and it is excluded (l.89). Not reported anywhere: see P4. |
| 14 | **PROBLEM** | The $5 and **ATR > $0.50** thresholds (l.165) are applied to Alpaca `adjustment=all` bars, which are split- **and** dividend-adjusted as of the download date in 2026. 16,250 of 163,860 symbol-days (10%) are excluded by the ATR filter, mostly in 2016-2018. Examples: AAPL (4:1 split in 2020) is excluded 174/213 days in 2016 and 127/251 in 2017. WMT (3:1 split in **2024**, which is future information) is excluded 213/213 in 2016 and 237/251 in 2017, although its real price was about $70 with ATR about $1. Also excluded in 2016: GOOG/GOOGL (20:1 in 2022) 71/52 days and AMZN 33 days. T is excluded nearly every day of 2016-2022 (its adjustment includes the 2022 WBD spin-off). A trader at the time would have included these names. See P2. |
| 15 | OK | Uses the intraday gauntlet set (unseen 2016-03 to 2018, build 2019-2022). |
| 16 | OK | No prints. |
| 17 | OK | The smoke stats.json `Params` line shows dates and slippage. |
| 18 | OK | Leverage is intended. The engine's `max_leverage` is the backstop. |
| 19 | N/A | No scaling in or out; one entry, one exit. |
| 20 | N/A | The book is flat at every 14:55 close, so there is no end-of-test artefact. |
| 21 | OK | A gap above the trigger is handled by the engine's `max_leverage` trim (58 trims in 2017 H1, mostly a few shares). |
| 22 | N/A | Not a multi-leg strategy. Trades are independent, so each row is one trade. |
| 23 | NOTE | Rows with Entry Time == Exit Time are **legitimate**. In 2017 H1, 59 of 127 rows were margin calls on the fill bar. The analyst must NOT drop them as #20 artefacts. |
| 24 | NOTE | Every jump > 25% from 2016-2022 is a real event (BIIB 2019-03-21/2019-10-22/2020-11-04/2020-11-09/2021-06-07/2022-09-28, AGN 2019-06-25, FB 2022-02-03, OXY/HAL/SLB/COP/SPG Mar-Jun 2020, SPG 2020-11-09), except **MON 2021-03-16 -92%**, which is ticker reuse (#32). |
| 25 | OK | `early_close_days` is rule-based. Checked against the NYSE half days 2016-2026: all correct (Jul 3 Mon-Thu, the Friday after Thanksgiving, Dec 24 Mon-Thu). No list ends early. |
| 26 | OK/NOTE | Volume steps > 3x are only the real 2020 Covid surge and MON (reuse). The RV baseline is 14 sessions. NOTE for the skeptic: the most extreme RVs (30-46x) are all third Fridays of Mar/Jun/Sep/Dec (opening-auction index/expiry volume lands in the 08:30 bar), not news. |
| 27 | N/A | No dollar volume. |
| 28 | NOTE | **AMGN 2016-10-25** has bad prints in the 09:20/09:25 CT bars (low 62.55 against about $117). The session range of 47% inflates AMGN's ATR14 by about $3.9 for the next 14 sessions (unseen period, Oct 26 to Nov 14 2016). That changes AMGN's size and stop distance if it ranks. The Mar 2020 ranges and MO 2017-07-28, MO 2019-08-27, QCOM, FOXA and KMI days are real moves. Tell the skeptic. |
| 29 | NOTE | `strict_fills` affects only limit orders. This strategy uses stop and market orders only, so **`strict` = `build`** and that gate is not evidence. Spec §5 ("strict_fills is meaningful here") is wrong. Analyst and skeptic: do not count it. |
| 30 | OK | `regular_hours_only` drops extended-hours bars. The strategy checks the first label (l.94), that no bar comes after the last label (l.122), and the last label against the calendar (l.80). |
| 31 | NOTE | The 14:55 close stands in for the 16:00 ET auction (spec §3 says so). |
| 32 | **PROBLEM** | **DOW** = Dow Chemical until 2017-08-31, then no bars, then Dow Inc. from 2019-04-02. The session deque spans the gap, so Dow Inc.'s first 14 sessions use Dow Chemical 2017 volumes and closes. It passes all filters on 15 days from 2019-04-03 (build period). On 2019-04-03 its RV of 2.97 is measured against Dow Chemical's opening volumes. **MON** = Monsanto until 2018-06-06, then a SPAC from 2021-03-16 (-92%). It never passes the volume filter in 2016-2022, but nothing guards it. Also, without any error: FB ends 2022-06-08 (META rename), RTN and UTX end 2020-04-02, CELG, AGN, PCLN, TWX and EMC end on their delisting dates. They drop out of the ranking, which is the spec's intent. `sp100_2016_missing.txt` (spec §2) does not exist; all 100 symbols have files. See P3. |
| 33 | N/A | No "next bar" calendar substitution. The day check fails loudly. |
| 34 | NOTE | Same-bar entries fill in `symbols` order (alphabetical), not RV order. The spec acknowledges this, and `max_leverage` trims the later one. |
| 35 | N/A | Not a package strategy. |
| 36 | OK | The pending filter is `kind == "stop"` and on the entry side (l.185). At 08:30 the book is always flat (l.151-152), so no exit order can be counted. |
| 37a-d | OK | No alignment window, latch or early `return` before the exit sweep. The sweep (l.136-147) runs before the `return` at l.149. A dropped bar while flat (MDT 10:45) does not freeze anything: that session is excluded and counted. A dropped 08:30 bar excludes the symbol for one day and is counted. |
| 38a-c | N/A | No once-per-period latch, no rebalancing book. Short-book gross drift does not apply: positions last at most one session and gross is capped. |
| 39a | N/A (OK) | The first processed bar is the test start; the bootstrap covers warmup. |
| 39b | See #14 | Adjusted prices break the absolute thresholds (P2). |
| 40 | N/A | No named tail event. |
| 41a-b | OK | A file that ends early while the symbol is held raises (l.139). When flat the symbol is skipped and counted. A bar dropped before the start only costs one of about 40 bootstrap sessions. |

## Findings: spec rule by rule

| Spec rule | Status | Lines |
|---|---|---|
| Complete session = 78 / 42 bars, at least 14 prior complete sessions | OK | 27-28, 68-74, 82-89, 101 |
| 1 Open of the 08:30 bar > $5 | OK as coded. Threshold on adjusted prices: P2 | 165 |
| 2 AvgVol14 >= 1M | OK | 112, 165 |
| 3 ATR14, simple mean, TR from the previous close | OK. The trace recomputed MDT ATR = 0.70 exactly | 104-112 |
| 4 RV >= 1.0, baseline excludes today | OK | 167-168 |
| 5 Top 5 by RV, ties alphabetical, doji not replaced | OK (sort on `(-rv, s)`; doji test after `[:5]`) | 169-176 |
| Direction, stop at the 08:30 high or low | OK | 177-178, 191 |
| Entry lives to the last bar, at most one entry per day | OK | 146, 149 |
| Stop at the trigger ±0.10 ATR, placed on the first on_bar after the fill | OK | 143-144, 192 |
| Exit at the close of the last regular bar, stop cancelled | OK | 141-142 |
| Sizing floor(1% x equity / 0.10 ATR), equity at 08:30 | OK | 171, 180 |
| 4x cap in RV order, entry-only pending filter | OK as coded. Its effect: P1 | 172, 181-190 |
| Engine attributes | OK, identical to spec | 41-42 |
| Fail loud on a calendar mismatch | OK. The last day of a test is not checked (it is only checked at the next day's first bar). Harmless. | 79-81 |
| Missing bars: "excluded explicitly **and logged**" | **PROBLEM (minor)**: `incomplete_days` and `skipped_no_open_bar` exist but never reach stats.json or any output (P4) | 55-56, 89, 158 |

## Engine OPTIONAL MODELS review

| Item | Status | Detail |
|---|---|---|
| E1 margin call cancels ALL pending orders (l.372) | **PROBLEM (undocumented)** | Every other symbol's unfilled entry stop is wiped too, and the strategy never re-places it. In 2017 H1, 14 of 185 entry orders were cancelled this way. The docstring (l.32) says only "whole book is liquidated". This may be a reasonable model (an account that was just margin-called usually can't add risk), but it must be documented and unit-tested, and the spec must accept it. |
| E2 liquidation skips positions with no bar at t (l.374) | **PROBLEM (engine, not 0107)** | `self.orders = []` has already removed that position's stop, so it stays open with no protection and no error. Under the margin call the book stays below maintenance, so the call repeats on every later bar. 0107 is safe because it raises right after on a held symbol with no bar (l.139). Any other strategy is exposed to a silent #6. Fix: liquidate at `last_px` when there is no bar, or raise. |
| E3 order of operations (l.358-378) | OK | All fills (entries and stops at their intrabar prices), then marks to close, then the margin check, then `on_bar`. A stop hit inside the bar is filled before the margin test, which is correct. The check uses closes only: an intrabar breach that recovers by the close is ignored, and liquidation is at the close, not at the breach. This is documented and approximate (optimistic on intrabar spikes). |
| E4 liquidation price | OK | `last_px[s]` = this bar's close (updated at l.362 before the check), with slippage and commission through `fill`. `cut_to_leverage` never cuts closing trades. |
| E5 `cut_to_leverage` (l.231-250) | OK | Room = max_lev x equity - gross after closing, with px including slippage. During the fill loop, positions are marked at the previous bar's close (`last_px` updates after the loop). That is consistent and at most one bar stale. `LevTrimmed` also counts trims of 1-5 shares and cuts to zero (8 in 2017 H1). Read it as "fills touched", not "big cuts". |
| E6 accrual (l.320-330, 348-350) | OK | Runs on a CT date change, using the previous bar's book, for calendar days (Fri to Mon = 3). Intraday-flat books pay 0 (smoke: Financing 0). `test_interest_on_borrowed_cash` uses delta 25 on 60, which is too loose to catch a 1-day off-by-one. Suggest delta 1. |
| E7 regular-hours filter (l.91-98) | OK | Bar START in NY time in [09:30, 16:00) or [09:30, 13:00) on half days. Weekends dropped. Correct for 2016-2026. Limitation: the strategy's calendar guard uses the same `early_close_days`, so it can only catch a half day missing from the list, never a full day wrongly listed (whose 13:00-16:00 bars the filter would drop silently). No such day in 2016-2026. |
| E8 commission | NOTE | No IB per-order minimum ($0.35). The 1-share residual trades pay $0.0035. Commission is charged per ADJUSTED share, so split names pay it on 4-20x more shares than really traded (e.g. AMZN 2017: 20x). That is conservative. |
| E9 MAE/MFE | NOTE | The entry bar's full high and low (including the part before the fill) feed MAE/MFE (e.g. GM 2019-01-02 MAE -3,888). Reporting only. |
| E10 unit tests | NOTE | 10/10 pass. Not covered: E1 (cancelling orders), E2 (no bar), a margin call on the fill bar, and half days for any year other than 2019. |

## The orchestrator's questions

**(1) Why 36 trades in Jan 2019 instead of about 75: no entry, doji or stop bug.** The cause is the spec's own 4x cap.
- Size is floor(1% x E / (0.10 x ATR)), so the notional is 0.10 x E x price/ATR. For S&P 100 names, ATR is about 1.5-2.5% of
  price, which gives about **4-7x equity for ONE position**.
- So the top-ranked order uses the whole 4x by itself. In 2017 H1, 98% of first orders were at 3.9-4.0x.
- Every later candidate gets `room <= 0` (skipped) or a residual of 1-25 shares. That is the origin of the 1-share GM, VZ,
  INTC and CMCSA rows; 29 of 127 rows in 2017 H1 had fewer than 50 shares.
- The top order's pending notional keeps reserving the room all day, even if it never triggers.
- 2017 H1 counts: 1.48 entry orders per day (69 days with 1, 49 with 2, 6 with 3) against about 4.8 picks. Of 185 orders,
  127 became trades, 36 never triggered, 14 were cancelled by margin calls (E1) and 8 were cut to zero by `max_leverage`.
- So margin-call cancellation explains only a small part. The frequency check counted trigger touches without the cap.
- Doji handling, one entry per day and stop placement were all checked and are correct.

**(2) ABT and GM, 2019-01-02, entry and exit on the 08:35 bar: margin call, legitimate under the engine rules.**
- The 08:35 fills: ABT bought at 61.07 x 1.0005 = 61.1005 (2,493 sh). GM shorted at 29.41 x 0.9995 = 29.3953 (8,368 sh).
  Gross = $398,303, about 4.0x.
- At the 08:35 close (ABT 60.97, GM 29.72): equity = $96,920, gross = $400,695, 0.25 x gross = $100,174.
  Equity is below that, so the whole book was liquidated at the close: ABT 60.97 x 0.9995 = 60.9395, GM 29.72 x 1.0005 = 29.7349.
- Neither row is a stop fill. The protective stops are only placed by that bar's on_bar, which runs after the margin check.
  ABT's close was even above where its stop would have been.
- MarginCalls = 4 matches exactly the 4 days with same-bar 08:35 exits (Jan 2, 7, 17, 23). GE and HD were winners and
  were liquidated anyway.

**(3) Arithmetic: yes. At the cap, any adverse close at all triggers liquidation.**

With leverage L = gross/equity at the fill price, and ignoring costs, a margin call happens when:

| | condition | L=4 | 3.75 | 3.5 | 3 | 2 |
|---|---|---|---|---|---|---|
| long | adverse move x > (4/L - 1)/3 | **0%** | 2.2% | 4.8% | 11.1% | 33% |
| short | adverse move x > (4/L - 1)/5 | **0%** | 1.3% | 2.9% | 6.7% | 20% |

Costs make it worse than zero tolerance. At L = 4 after slippage, the 5 bps slippage and about 1 bp of commission are
already lost, so to survive a bar:
- a long needs close >= trigger x 1.0005 x (1 + fee/3E), about **+6 bps above the trigger**;
- a short needs close <= about **-5.6 bps below the trigger**.

Measured: the 2017-01-04 call fired at gross/equity = 4.003 with an $80 shortfall.

Compare the spec's stop of 0.10 ATR, about 15-30 bps from the trigger, and typical 5-minute noise of 10-20 bps. The
binding exit is "any 5-minute close on the wrong side of the fill". In 2017 H1:
- 68 margin calls in 125 sessions;
- exits were 72 margin call / 43 protective stop / 12 close.

This is not an engine bug. A real broker computing maintenance in real time would also liquidate an account at exactly 4x
(4x day-trading buying power = 25% maintenance). But it is not the rule in spec §3, and spec §7 expected margin calls only
"on bad days".

## One-trade trace (2017-01-03 MDT, short; raw bars checked)
1. Signal bar 08:30 CT (09:30-09:35 ET): o 55.40, h 55.64, l 55.13, c 55.36, so close < open and the side is short.
   RV = 806,231 / 14-session mean = 2.50 (ranked). ATR14 = 0.700 (previous 14 complete sessions to 2016-12-30, recomputed independently).
2. Order at 08:30: sell stop at the low, 55.13. Size floor(1,000/0.07) = 14,285, capped to floor(400,000/55.13) = **7,255** (l.188).
   stop_px = 55.13 + 0.07 = 55.20 (l.192).
3. Fill on the 08:35 bar (o 55.33, l 54.99 <= 55.13): min(open, stop) = 55.13 x (1 - 0.0005) = **55.1024**. trades.csv matches.
4. On_bar at 08:35 sees the position and places a buy stop of 7,255 at 55.20, active from 08:40. Closes at 08:35/08:40/08:45
   (55.06/54.95/55.06) are favourable, so no margin call.
5. 08:40 h 55.15, 08:45 h 55.07: not hit. 08:50 h 55.25 >= 55.20, so the stop fills at max(55.07, 55.20) x 1.0005 = **55.2276**.
6. Recorded P&L: (55.1024 - 55.2276) x 7,255 = **-908.07**. Fees: 2 x 7,255 x 0.0035 = **50.79**. Both match the row.
   The loss is below 1R ($1,000) because the cap cut the size.
7. Second check, QCOM 2017-01-23 short: trigger 42.92, fill 42.8985, held to the 14:55 close of 41.63, exit 41.6508 x 8,017 sh. Matches.

## For the analyst and skeptic (if this ever runs)
- Same-bar rows are margin calls and are legitimate (#23). Do not drop them.
- About 23% of rows are 1-25 share cap residuals. Report trade count and average R both with and without them. Average R
  per trade (Replication section) must be risk-weighted, or the residuals count as full trades.
- `strict` = `build` (#29), so that gate is not evidence.
- AMGN 2016-10-25 bad print (#28).
- The quad-witching RV spikes (#26 note).
- Financing is about 0 by construction.

## Fix list (VERDICT: FAIL)

Spec level (orchestrator decision; I did not change any parameter):
1. **P1, the 4x cap with 25% maintenance.** The spec as written makes the margin call, not the 0.10 ATR stop, the main exit
   (arithmetic above). The orchestrator must decide before the build runs:
   - accept it, and state it in the spec as the intended IB-realistic rule; or
   - register a corrected rule.

   The smoke test already showed P&L, so under pre-registration a changed cap or margin setting must be a new id (e.g. 0107b)
   with its own journal row. Possible corrections: a strategy cap below the maintenance threshold (see the L table), or
   `maintenance_margin` off to match the paper, which modelled none.
2. **P2 (#14), absolute thresholds on adjusted prices.** The ATR > $0.50 and price > $5 filters (l.165) must be evaluated on
   prices as quoted at the time. Options:
   - fetch raw (`adjustment=raw`) bars, or a split-factor table up to 2022-12-31, and divide the thresholds by the
     cumulative split factor after that date (a dividend factor too, if the exact paper rule is wanted);
   - otherwise make it a pre-test spec erratum to a relative threshold (a rule change, so the orchestrator decides the id).

   Also note that the 2024 WMT split is post-2022 information reaching the 2016-2022 universe.

Code level:

3. **P3 (#32), ticker reuse.** In `_roll_day` (l.83-85) and `_bootstrap` (l.66-74), store each session's date and clear
   `self.sessions[s]` when the gap from the previous complete session of `s` is more than 10 calendar days. DOW then needs 14
   fresh Dow Inc. sessions from 2019-04-02, and MON after 2021-03-16 is reset. Add a test with DOW 2019-04-03 showing `_stats`
   returns None.
4. **P4, "logged".** Make `incomplete_days` and `skipped_no_open_bar` (per symbol) visible in the output. Simplest is an
   engine hook that copies `getattr(S, "report", {})` into stats.json; a raise is not wanted here.

Engine (before any strategy relies on maintenance_margin):

5. **E1.** Document in OPTIONAL MODELS (l.32) that a margin call also cancels all pending orders, including other symbols'
   entries, and add a unit test. The spec should acknowledge it.
6. **E2.** l.373-376: liquidate positions with no bar at `last_px[s]`, or raise, instead of leaving them open with their
   stops deleted. Add a unit test.

VERDICT: FAIL
