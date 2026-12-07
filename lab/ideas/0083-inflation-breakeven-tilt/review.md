# 0083 inflation-breakeven-tilt: code review

Reviewed `strategy.py` (70 lines) against `spec.md`, `lab/known_bugs.md` #1-28 and the FILL RULES in `tools/local_engine.py`.
The engine was run on 2017-01-01..2017-06-30 only, to check the trace. Performance output was not looked at.

## Known-bugs checklist

| # | Status | Reason (line numbers in strategy.py) |
|---|---|---|
| 1 | OK | Data comes only from `ctx.history` (l.29) and `bars` (l.38, 68). No file reads, no globals. |
| 2 | OK | `at="close"` (l.12, 65, 70). Spec 3 and 5 require market-on-close. |
| 3 | OK | Daily bars use the 15:00 CT label, so `t.year/t.month` (l.40) is the trading date. The signal uses only bars before `t`. |
| 4 | OK | `len(h) != n+1` guard (l.30). `warmup_bars = 0` follows the spec. The engine loads data from 2010-01-04, so the first unseen signal bar (2010-11-01) has about 210 prior bars. |
| 5 | OK | BE is recomputed on every signal bar. `ctx.history(sym, 65)` includes the current bar (engine `history`), and `[:-1]` drops it, leaving 64 closes = 63 returns (l.29). I recomputed six signal bars by hand and they match (see trace). |
| 6 | OK | Every holding is sold at every execution (l.64-65), and the annual reset forces at least one full turnover a year. Every held symbol (SPY/QQQ/XLE/XLB) is always a target symbol. There is no stop or target by design (spec 3). |
| 7 | OK | MOC orders fill at once inside `place()`, so nothing is pending. A book holds at most 3 symbols (UP). |
| 8 | OK | `ctx.close` cancels first. No pending orders ever exist. |
| 9 | N/A | No stops or targets. |
| 10 | OK | The spec sizes from `V = ctx.cash` after selling everything. MOC sells fill immediately, so cash = equity (l.66). Total buy cost is at most 0.998 x (1 + slip): 99.85% at 5 bps, 99.90% at 10 bps. Never above 100%. |
| 11 | N/A | Long only. |
| 12 | N/A | ETFs only. |
| 13 | OK | Complete-bar guard (l.38). All 6 files have the same 4257 dates (2010-01-04..2026-12-04), with no gaps. |
| 14 | OK | The signal is a log ratio of relative changes. There are no price-level thresholds. |
| 15 | OK | Daily strategy on the daily gauntlet periods. Note: the spec says TIP has data "from 2003", but lab/data starts 2010-01-04 (`DAILY_START`). That is enough for every test. |
| 16 | OK | No prints or file writes. |
| 17 | N/A | Runner check. |
| 18 | OK | Sized from the same close it fills at (MOC), after all sells have filled. Cash cannot go negative (see #10). |
| 19 | OK | No partial sells or adds. Every exit is a full close, so rows are clean. |
| 20 | OK (note) | Build/unseen/delay1m end on 2016-12-30 / 2022-12-30, which are not signal bars, so there is no zero-length row. Holdout: if its last bar is the first trading day of a month, analyst must drop rows with Entry Time == Exit Time. |
| 21 | OK | MOC entries have no overnight gap, so the 0.2% buffer only covers slippage. |
| 22 | APPLIES (analyst note) | Multi-leg. Each regime spell books one row per leg (SPY + XLE + XLB, SPY + QQQ, or SPY alone), sharing one Entry Time. The SPY half is sold and rebought at every change and reset (the spec requires this). Trades, per-row PF and "without best trade" measure legs. Analyst: judge on packages (sum P&L - Fees by Entry Time) and on equity-curve gates (CAGR/MaxDD vs SPY and vs CM). |
| 23 | N/A | No same-bar round trips. |
| 24 | OK (scan done) | See the data scan below. No artifacts in TIP/IEF or in the traded ETFs. |
| 25 | N/A | No hard-coded calendar. |
| 26 | N/A | No volume rules. |
| 27 | N/A | No dollar volume. |
| 28 | N/A | No range indicators. |

## Spec rule by rule

| Spec rule | Code | Status |
|---|---|---|
| Symbols order SPY, QQQ, XLE, XLB, TIP, IEF; daily; warmup 0 | l.9-11 | OK |
| Act only on complete bars (all 6) | l.38-39 | OK |
| Signal bar = first complete bar of the test, or month differs from the previous complete bar | l.40-44 (`prev_month` updated on every complete bar) | OK |
| BE = ln((TIP_last/TIP_first)/(IEF_last/IEF_first)) over 64 prior closes | l.25-33 | OK |
| Invalid -> no signal change | l.30-31, 47-48 | OK (see adjudication 1) |
| UP >= +0.010, DOWN <= -0.010, else FLAT | l.50-55 | OK (inclusive edges as specified) |
| Targets FLAT/UP/DOWN | l.14-18 | OK |
| Execute on regime change, at the first signal bar, or at the first signal bar of each calendar year; otherwise let weights drift | l.57-62 | OK (see adjudication 2) |
| Sell everything; V = ctx.cash; qty = floor(w x 0.998 x V / close); MOC | l.64-70 | OK |
| TIP/IEF never bought | Not in TARGETS | OK |
| Max 3 positions, no stop/target | l.14-18 | OK |
| Tunable numbers: 3 (window, threshold, tilt) | `params` / `TARGETS` | OK. `buffer` is spec-fixed, not tuned. |

There are no missing, changed or extra rules.

## Adjudication of the coder's ambiguities

1. **Invalid BE skips the bar without updating `regime`/`reset_year`, but `prev_month` is updated (l.42 before l.47).**
   This is correct. The spec says "Invalid = no signal change". The month's signal bar is used up and nothing happens; there is no
   retry later in the month. If a January signal bar were invalid, the annual reset would move to the next valid signal bar of the
   same year (`reset_year` is still the old year). That is a reasonable reading of "first signal bar of the year". In practice
   this branch cannot trigger: all 6 series share identical dates from 2010-01-04 with no gaps and no non-positive closes, and
   the earliest signal bar in any test (2010-11-01) has about 210 prior bars. Accepted.
2. **Annual reset keyed on calendar year (`reset_year != t.year`).** This is correct. `reset_year` is None at start, so the
   same flag also covers "first signal bar of the test", including delay1m (first bar 2017-02-01). The reset sells everything and
   rebuys at current weights even when the regime is unchanged, as the spec says ("full reset"). It adds one set of rows per year,
   which the spec's row estimate already counts.
3. **Regime log for the CM comparison (gate 7).** The strategy writes no log, which is correct under #16. The log can be fully
   rebuilt from `trades.csv`. XLE rows exist only in UP spells (always together with XLB), and QQQ rows exist only in DOWN spells.
   A spell with neither is FLAT (SPY row only). Every target leg always gets qty > 0: the smallest leg is about $25k of equity,
   and each ETF costs under $500 per share. So no spell can disappear. Runner convention, to fix before computing CM:
   - Date D counts as UP if some XLE row has Entry date <= D < Exit date. D counts as DOWN on the same rule using QQQ rows. Holdings
     are set at D's close.
   - The denominator is all SPY dates from the test's first to last bar.
   - Annual-reset rows that end and restart on the same date are joined by taking the union.
   - The engine's end-of-test close ends the last spell on the final bar.
   - The `Symbols` column is enough for this. Tags are not in trades.csv and are not needed.
   - f_UP, f_DOWN and the CM data must come from the same test (build or unseen) separately. Never from holdout.

## Data scan (spec section 7, #24)

- **TIP |daily close-to-close return| > 3%:** one day, 2020-03-20 at +4.45%. It is a real move. IEF rose +2.55% the same day,
  and TIP had fallen about 10% from 2020-03-06 to 03-19 during the March 2020 TIPS liquidity crunch. It is not a distribution or
  adjustment artifact. It is part of a real breakeven collapse and rebound that the signal is meant to see. Skeptic: the
  2020-03/04 signal bars rest on a few dislocated days. IEF has no day above 3% (largest +2.64% on 2020-03-16).
- **Distribution artifacts (TIPS pay income, large in 2021-22):** none found. The largest TIP overnight gap is -1.38%
  (2013-06-24, taper tantrum, a real move). All |TIP - IEF| daily differences above 1% fall on real market-stress days (2020-03,
  2022-03-17 FOMC, etc.). The mean TIP - IEF difference over the first 3 trading days of each month (when ex-dates fall) is
  +0.011%, vs -0.001% on other days, so there is no systematic ex-date drop. The adjusted series behaves like total return, which
  is the right input for the ratio. Analyst/skeptic: BE is a total-return ratio, so TIPS inflation accruals help TIP directly. This is
  intended and is not a bug.
- **Traded ETFs:** every daily move above 10% (XLE 2020-03 and 2020-11-09, SPY/QQQ 2020-03-16 and 2025-04-09, XLB 2020-03) is a
  real market event.

## Trace (2017-01-01..2017-06-30 run)

1. Signal bar 2017-01-03 (first complete bar; Jan 2 was a holiday). Window 2016-09-30..2016-12-30 (64 closes, current bar
   excluded). BE = +0.03268 >= 0.010, so UP. Execution happens because this is the first signal bar.
2. Book is flat, so V = 100,000. SPY qty = floor(0.5 x 0.998 x 100000 / 193.4877) = 257. XLE = floor(0.25 x 0.998 x 1e5 / 25.5087) = 978.
   XLB = 1210. All three match trades.csv.
3. Fills at the 2017-01-03 close plus 5 bps: SPY 193.4877 x 1.0005 = 193.5844, which is the recorded Entry Price. Total cost is about
   99.85% of cash.
4. 2017-02-01: BE = +0.03081, still UP, same year, so no trade. Weights drift.
5. 2017-03-01: BE = +0.00851, so FLAT. The regime changed, so everything is sold at that close: SPY exits at 205.9779 x 0.9995 =
   205.8749, as recorded. SPY row P&L = (205.8749 - 193.5844) x 257 = 3158.65, as recorded. Then 502 SPY are bought at 206.0809.
6. 2017-04-03: BE = +0.0031, still FLAT, so no trade. 2017-05-01: BE = -0.01175, so DOWN: sell SPY, buy 250 SPY + 400 QQQ.
   2017-06-01: still DOWN, no trade.
7. 2017-06-30 is the last bar: the engine closes the remaining positions at the last close (end-of-test rows).

## Notes for runner, analyst and skeptic

- **strict test = build test.** `strict_fills` only changes limit orders, and this strategy uses MOC market orders only. So gate 4
  "strict" passes trivially and carries no information. Only delay1m tests anything there. Added to known_bugs as #29.
- Analyst: use per-package and equity-curve judging (#22). The Trades count is legs, not regime changes.
- Gate 7 CM must use the convention in adjudication 3.

VERDICT: PASS
