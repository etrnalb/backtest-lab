# Review — 0104 bond-volatility deleveraging gate (round 1)

Files read: spec.md (with gate-7 clarification), strategy.py (82 lines), lab/known_bugs.md #1-36, FILL RULES in tools/local_engine.py.
Checks run (scratch scripts, no performance numbers looked at): date alignment of SPY/QQQ/IWM/TLT 2010-01-04..2022-12-30,
independent recomputation of Q, largest blended entry gaps 2010-2022, a 2017-01-01..2017-06-30 engine run (trades rows only),
and a synthetic-data engine run (TLT volatility spike, plus one missing TLT bar). No 2023+ data read.

## Known-bugs checklist

| # | Status | Reason (lines) |
|---|---|---|
| 1 | OK | Only `ctx` data; `statistics` import only (7, 24, 42-46, 77). |
| 2 | OK | All orders are `ctx.buy`/`ctx.close` with default next_open (69, 82); spec section 5 says next open both ways. |
| 3 | OK | Daily bars at 15:00 CT; ISO week taken from `t` (CT, same calendar date) (50). |
| 4 | OK | `warmup_bars=280` (14); `_q` returns None if < 273 closes (25-26); verified 272 closes -> None, 273 -> value. |
| 5 | OK | Q recomputed from scratch on every evaluation from `ctx.closes` ending at t (21-34); nothing cached. |
| 6 | **PROBLEM** | Held sleeves are checked every weekly bar (65-70) *only while the 280-date alignment holds*. Line 46-47 `return` silently when any of TLT/QQQ/IWM has a date mismatch in the last 280 bars, so ONE missing or extra bar in any file freezes all exit logic for ~280 trading days with positions held and no error. Confirmed on synthetic data: one TLT bar dropped while invested -> sleeves held straight through a TLT vol spike to the end of the run, no exit, no error. Real data 2010-2022 is 100% aligned (all four date lists identical, 3270 bars), so build/unseen are unaffected; the risk is holdout/paper after `data.py update`. Fix below. |
| 7 | OK | Per-sleeve: skip if held or any pending order (74); pending BUY notional subtracted from cash (77). |
| 8 | OK | Exit only if held and no pending sell (68); `ctx.close` cancels other orders for the symbol. |
| 9 | N/A | No stops/targets. |
| 10 | OK | qty = floor(min(0.31 x PV, 0.97 x (cash - P)) / close) (77-81); `qty > 0` check (81). |
| 11 | N/A | Long only. |
| 12 | N/A | ETFs only. |
| 13 | OK | Missing symbol in `bars` -> return (39-40); all four have data from 2010-01-04. |
| 14 | OK | Relative rule only (returns, ratio of vols). |
| 15 | OK | Daily, 2010+ data, daily gauntlet periods in spec. |
| 16 | OK | No prints. |
| 17 | N/A at review | Runner must confirm the Params line. |
| 18 | OK | Flat-book entry: 3 x 31% = 93% at the signal close. Largest blended (SPY/QQQ/IWM average) open-vs-prior-close gap 2010-2022 = +5.73% (2020-03-13) -> ~98.4% gross incl. 5 bps slip; break-even blended gap = +7.47%. Largest single-sleeve gap IWM +8.15% (2020-11-09) but blend only +4.37%. Sleeves are only ever all-held or all-flat (ON sells all three on the same bar), so no drifted-equity sizing case. |
| 19 | N/A | No partial sells or adds. |
| 20 | N/A | No MOC orders. |
| 21 | OK | The 0.97 cash buffer never binds on a flat book (third sleeve: 0.97 x 38% > 31%); the effective buffer is the 7% unallocated cash, checked against real gaps in #18. |
| 22 | NOTE | Three sleeve rows per entry share one Entry Time. Analyst: also judge on packages (sum by Entry Time) and on equity-curve gates. |
| 23 | N/A | No same-bar round trips. |
| 24 | N/A | ETFs only; no single stocks. |
| 25 | N/A | No hard-coded calendar. |
| 26-28 | N/A | No volume or range inputs. |
| 29 | NOTE | Market orders only: `strict` == `build`; gate 4 evidence comes only from delay1m. |
| 30-31 | N/A | Daily. |
| 32 | N/A | ETFs. |
| 33 | OK | Weekly rule = first processed bar of each ISO (year, week) (50-56), no holiday list, no t+1 look-ahead. A week with no bar (none 2010-2022) is just skipped; the next week evaluates normally. `last_week` is set only after the bar qualifies (56), so if Monday is closed, Tuesday is the week's first processed bar. |
| 34 | N/A | No leveraged ETFs. Same-bar fill order irrelevant (sells and buys never share a bar). |
| 35 | NOTE | Packages: only one package (the 3 sleeves), so grouping by Entry Time is correct here. |
| 36 | OK | Pending notional uses `o.qty > 0` (77). Exits and buys cannot share a bar (state is ON xor OFF), but the filter is right anyway. |

## Spec rule by rule

| Spec rule | Code | Status |
|---|---|---|
| Processed bar: all 4 symbols have a bar, last 280 bars share dates | 39-47 (n=`check`=280) | OK (but see #6 freeze) |
| Evaluate on first processed bar of each ISO week | 50-56 | OK |
| v_t = sample stdev of last 21 TLT simple returns x sqrt(252) | 27-29 (`statistics.stdev`, n-1) | OK |
| Q_t = v_t / median(v_(t-251..t)), 273 closes | 23-34: 273 closes -> 272 returns -> exactly 252 vols, last = v_t | OK. Independent recomputation on 200 random dates: max abs diff 4.4e-16. |
| State starts OFF | 18 | OK |
| OFF and Q >= 1.50 -> ON; ON and Q <= 1.20 -> OFF | 59-62 | OK (inclusive both sides, `elif` so no double flip) |
| ON: market-sell all three sleeves next open; held sleeves checked every weekly bar | 65-70 | OK |
| OFF: each flat sleeve with no pending order buys floor(min(0.31 PV, 0.97 (cash - P)) / close_t) | 72-82 | OK (per-sleeve; P = pending BUY notional at current close, includes buys placed earlier in the same loop) |
| Test start in OFF buys at first processed bar | 2017-01-03 (first bar) evaluated, OFF, 3 buys placed | OK |
| Max 3 positions, gross <= 100% | 3 sleeves only; gap check in #18 | OK |
| TLT signal only, never traded | `sleeves` excludes TLT (12) | OK |
| No extra rules | none found | OK |

## Trade trace (2017 H1 run)

1. 2017-01-03 (Tue, first bar of the test, first processed bar of ISO 2017-W01): Q = 0.874 -> state stays OFF; book flat, no pending.
2. SPY: budget = min(0.31 x 100,000, 0.97 x (100,000 - 0)) = 31,000; close 193.4877 -> qty = 160. QQQ 276 and IWM 258 follow with P including the SPY buy notional (cash cap not binding).
3. Orders placed with `placed = 2017-01-03 15:00`; `process_orders` fills them at the 2017-01-04 open: SPY 193.814 x 1.0005 = 193.911 (row Entry Price 193.911, Entry Time 2017-01-04 15:00 CT label).
4. Weekly evaluations every Monday (Tuesday after MLK day, 2017-01-17): Q stayed between 0.73 and 1.05, never >= 1.50 -> no exit; held sleeves rechecked each week, sell guard not triggered.
5. End of test: engine closes at 2017-06-30 close x (1 - 0.0005) = 209.5294; P&L = (209.5294 - 193.911) x 160 = 2,498.94, matching the row (fees 0).
6. No ON episode in 2017 H1, so the exit path was traced on synthetic data instead: Q 1.65 >= 1.50 on a Monday -> three `ctx.close` sells (qty = -held) -> filled next open -> rows booked; later Q 1.01 <= 1.20 -> state OFF -> three new buys sized from the all-cash book -> filled next open. Works as specified.

## Notes for the runner / analyst / skeptic (not failures)

- **Unseen period warmup:** data starts 2010-01-04, so bar index 280 (first `on_bar`) is **2011-02-11**. The strategy is in cash 2010-11-01..2011-02-10 while the engine's SPY benchmark and CAGR count from 2010-11-01. This penalises the strategy in the default vs-SPY gate (conservative, follows from spec warmup 280). Gate 7 uses day 0 = first fill, so it is unaffected. Gate 7(e): no state is evaluated in 2010; the "state at the last processed bar of 2010" is the initial OFF.
- #22/#35: one package = 3 sleeve rows with the same Entry Time. #29: strict = build.
- Mostly invested: the end-of-test rows are open-position marks; "without best trade" may remove a mark-to-market rather than a closed trade.

## Required fix

- **Line 46-47 (#6, new #37):** do not `return` silently on a date mismatch. When all four symbols have a bar at t (line 39 passed) and `len(ref) == n`, but any symbol's last-280 dates differ from SPY's, raise, e.g.
  `raise RuntimeError(f"{s} dates misaligned with SPY in last {n} bars at {t.date()}")`.
  Verified that 2010-2022 dates are identical for all four symbols, so this changes no build/unseen trade; it only turns a silent ~280-day exit freeze in holdout/paper into a loud error. (The `return` on line 39-40 for a symbol missing at t can stay: such a gap is then caught by the guard on the following bars.)

Round 1 verdict: FAIL

---

# Round 2 re-review

Change since round 1: lines 45-51. After a symbol's last-280 dates differ from SPY's, the code raises `RuntimeError` **only if a sleeve is
held or an order is pending**; otherwise it still `return`s silently. Lines 39-40 (symbol missing at t -> return) unchanged.
Scripts in /tmp/claude-1000/s/752982250201/scratchpad/r0104r2/ (check.py, exdiv.py). No data after 2022-12-31 read; no performance numbers looked at.

## Checks run

| Check | Result |
|---|---|
| Real data alignment, SPY/QQQ/IWM/TLT 2010-01-04..2022-12-30 | All four date lists identical (3272 bars): 0 mismatches. |
| No false raise: build, unseen, slip2, strict (= build, market orders only), delay1m (2017-02-01) | No error in any. First `on_bar`: 2017-01-03 / 2011-02-11 / 2017-01-03 / 2017-01-03 / 2017-02-01. |
| Trades identical to round 1 (round-1 code rebuilt by replacing the new block with `return`) | Identical trade rows and identical equity curves in all 5 windows. |
| Synthetic: drop TLT bar 2017-03-15 while invested | `on_bar` 03-15 returns at line 39 (TLT missing), 03-16 raises `TLT dates misaligned with SPY in last 280 bars at 2017-03-16`. Round-1 code on same data: no error (silent freeze). |
| Synthetic: drop IWM bar 2017-03-15 while invested | Raises at 2017-03-16. |
| Synthetic: extra TLT bar on Sat 2017-03-18 while invested | Raises at 2017-03-20. |
| Missing symbol bar while held (line 39-40 return) | Acceptable: costs at most one bar; the next bar's 280-date check catches it and raises. |
| **Synthetic: drop TLT bar 2019-08-22 while FLAT (state ON, no pending)** | **No error. Every bar for the next ~280 trading days fails the check and returns silently, so the strategy cannot re-enter for ~13 months even if Q falls to <= 1.20.** |
| Rules vs spec | Unchanged apart from lines 45-51 (Q, hysteresis, weekly latch after the guard, sizing, #36 filter all as in round 1). |

## Known-bugs items not covered in round 1 (#37-#40 and duplicates)

| # | Status | Reason (lines) |
|---|---|---|
| 37 (0094, strict alignment check) | OK while held | Raise while held/pending (48-50); synthetic drop confirmed. |
| 37 (0095, "processed bar" filter + 0101 note) | **PROBLEM** | The entry says to raise whenever the filter rejects a bar after warmup, and the 0101 note says the same thing: a silent skip while flat leaves the book in cash for N bars. Here, line 51 `return`s silently when flat, so one bad bar during a stress-state cash spell (or in the first bars of a holdout or paper run, when the book starts flat) blocks all entries for ~280 bars with no error. Confirmed with the 2019-08-22 synthetic run. `last_week` is set after the guard (60), which is OK. |
| 37 (0092, residual buffer) | OK | Buffer is `0.97 x (cash - P)` but capped by `0.31 x PV`. On a flat book the 0.97 term never binds (see #21 round 1), and 3 x 31% = 93% is checked against gaps in #18. |
| 38 (0092, period latch before per-symbol checks) | OK | Latch is set (60) only after the guard and `_q` succeed. |
| 37 (0099, initial-position block swallows first evaluation) | OK | There is no separate initial-buy block. The first processed bar runs the normal weekly evaluation: build/delay1m/unseen start OFF and evaluate on the first bar. |
| 37 (0104) | See the 0095 row | Held case fixed; flat case still silent. |
| 38 (0096, group by Exit Time) | NOTE | Not a rebalancing book. Each package's 3 rows share both Entry Time and Exit Time, and end-of-test rows are marks. |
| 38 (0105, short books) | N/A | Long only. |
| 39 (0097, warmup longer than pre-start data) | NOTE | Unseen first processed bar is 2011-02-11, so the book is in forced cash 2010-11-01..2011-02-10 while the benchmark counts. Analyst: add a secondary vs-SPY comparison from the first fill (gate 7 already uses day 0 = first fill). |
| 39 (0102, adjusted vs unadjusted closes) | NOTE | TLT pays monthly and lab/data is adjusted. I ran a test that subtracts a 0.2-0.3% ex-div drop on the first trading day of each month: 5 of 621 weekly state decisions 2011-2022 change (2015-04-20, 2016-11-21/28, 2021-03-15/22). Forward-tester: compute Q on dividend-adjusted TLT closes, not raw quotes. |
| 40 (0098, after-hours events) | N/A | The spec's named episodes are multi-week regimes, not single-bar tail events. |

## Required fix

- **Lines 48-51:** make the raise unconditional. Drop the `held_now`/`pending` condition and the silent `return`, so that any 280-date mismatch
  after warmup, when all four symbols have a bar at t, raises `RuntimeError(f"{s} dates misaligned with SPY in last {n} bars at {t.date()}")`.
  This matches the round-1 required fix and known_bugs #37 (0095/0101). Real 2010-2022 data has 0 mismatches, so build/unseen/slip2/strict/delay1m
  trades cannot change. Re-test: drop one TLT bar while flat and confirm it raises on the next bar.

## Trade trace

Unchanged from round 1 (trades identical in all five windows): 2017-01-03 signal (Q 0.874, OFF) -> SPY 160 sh placed -> filled 2017-01-04 open
193.814 x 1.0005 = 193.911 -> held through weekly checks (Q 0.73-1.05) -> end-of-test close 209.5294 -> P&L 2,498.94.

Round 2 verdict: FAIL

## Changes (round 3)

- strategy.py: removed the `held_now`/`pending` condition and the silent `return` in the date-alignment check; any mismatch after warmup now always raises RuntimeError.

---

# Round 3 re-review (final round)

Change since round 2 (re-read strategy.py, 83 lines): lines 45-48. On any 280-date mismatch of TLT/QQQ/IWM vs SPY, the code now raises
`RuntimeError(f"{s} dates misaligned with SPY in last {n} bars at {t.date()}")` with no held/pending condition and no silent `return`.
Lines 39-40 (symbol missing at t -> return) and lines 42-44 (warmup: fewer than 280 SPY bars -> return) unchanged. No other line changed.
Scripts: /tmp/claude-1000/s/752982250201/scratchpad/r0104r3/ (check3.py, tr.py). No data after 2022-12-31 read; no performance numbers used.

## Checks run

| Check | Result |
|---|---|
| Edit landed | Yes: line 48 raises unconditionally inside the mismatch branch. |
| No false raise on real data: build, unseen, slip2, strict (= build, market orders only), delay1m | No error in any of the 5. First `on_bar`: 2017-01-03 / 2011-02-11 (after warmup) / 2017-01-03 / 2017-01-03 / 2017-02-01. |
| Trades identical to round 2 (round-2 code rebuilt by putting back the held/pending condition) | Identical trade rows and identical equity curves in all 5 windows (also identical to round 1). |
| Synthetic: drop TLT bar 2017-03-15 while invested | Raises at 2017-03-16. |
| Synthetic: drop IWM bar 2017-03-15 while invested | Raises at 2017-03-16. |
| Synthetic: extra TLT bar on Sat 2017-03-18 while invested | Raises at 2017-03-20. |
| **Synthetic: drop TLT bar 2019-08-22 while FLAT (state ON, no pending)** | **Now raises at 2019-08-23.** The rebuilt round-2 code on the same data still gives no error, which confirms the test detects the fix. |
| Rest of strategy vs spec | Unchanged: Q (273 closes -> 252 vols, sample stdev), hysteresis 1.50/1.20 with `elif`, weekly latch after the guard and `_q`, per-sleeve sizing min(0.31 PV, 0.97 (cash - P)), #36 `o.qty > 0` filter, TLT never traded. |

## Known-bugs status changes since round 2

| # | Status | Reason (lines) |
|---|---|---|
| 6 | OK | Held sleeves checked every weekly bar (65-71). A date mismatch can no longer freeze exits silently: it raises (45-48). |
| 37 (0094/0095/0101/0104, alignment / processed-bar filter) | OK | After warmup, when all four symbols have a bar at t, any mismatch raises whether the book is held, pending or flat (45-48). The only silent skips left are warmup (43-44) and a symbol missing at t (39-40). The missing-symbol case costs at most one bar, and the next bar's 280-date check catches it. |
| All other items | Unchanged from rounds 1-2 | Same status and notes as before (#22/#35 packages, #29 strict = build, #39 unseen warmup to 2011-02-11 and adjusted-TLT note for the forward-tester). |

## Trade trace (re-confirmed on round-3 code, 2017 H1)

1. 2017-01-03 (first processed bar, ISO 2017-W01): Q = 0.874, state OFF, book flat with nothing pending.
2. SPY budget = min(0.31 x 100,000, 0.97 x (100,000 - 0)) = 31,000; close 193.4877 -> 160 sh. QQQ 276 and IWM 258 sized with P including earlier pending buys.
3. Filled at the 2017-01-04 open: SPY 193.814 x 1.0005 = 193.911 (row Entry Price 193.911, Entry Time 2017-01-04 15:00 CT).
4. Weekly checks: Q stayed between 0.73 and 1.05 and never reached 1.50, so no exit.
5. End-of-test mark at 2017-06-30 close x 0.9995 = 209.5294; P&L = (209.5294 - 193.911) x 160 = 2,498.94, the same row as rounds 1-2.

No new bug class found; known_bugs.md not changed.

VERDICT: PASS
