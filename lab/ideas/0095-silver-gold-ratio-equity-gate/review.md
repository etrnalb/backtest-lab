# 0095 code review (round 1)

Files reviewed: `spec.md`, `strategy.py` (66 lines), `lab/known_bugs.md` #1-36, FILL RULES in `tools/local_engine.py`.
The only engine run was 2017-01-01..2017-06-30, with the summary line discarded. The data scans use 2010-01-04..2022-12-30 only.

## Known-bugs checklist

| # | Status | Reason (lines) |
|---|---|---|
| 1 | OK | Only `ctx.history` / `bars` are used (L23, L42, L53-55, L64). No file reads or globals. |
| 2 | OK | Every order uses `at="next_open"` (L12 `fill`, L35, L56, L59, L66). The spec says next open both ways. |
| 3 | OK | Daily bars only. The ISO week comes from the 15:00 CT label's date (L38). |
| 4 | OK | `warmup_bars=105` (L11). L24 requires 105 bars per symbol before the 100-bar mean is used. |
| 5 | OK | The ratio window is rebuilt on every check from bars ending at t (L42-43). Nothing is cached. |
| 6 | **PROBLEM** | The spec says "Held ETF checked every bar (#6)". The held-ETF sweep (L30-35) runs only after the alignment returns at L21-28, so it runs only on processed bars. One missing bar in any of the 4 symbols makes L27 return for the next 105 bars (~5 months). During that time there is no sweep and no weekly signal, and no error is raised. The scan found no missing dates in 2010-2022, so build and unseen are unaffected. The holdout and paper trading are not covered. |
| 7 | OK | Max one position. The switch runs only when nothing is pending (L41), and the first-bar buy only when the book is flat with nothing pending (L63). |
| 8 | OK | L34 checks `ctx.pending(sym)` before closing. `ctx.close` (L56) cancels that symbol's other orders. |
| 9 | N/A | No stops or targets. |
| 10 | OK | Whole shares, `qty > 0` (L58, L65). Sizing follows the spec (cash plus haircut proceeds), not `portfolio_value`. Gross stays below 100% (see #18). |
| 11 | N/A | Long only. |
| 12 | N/A | ETFs only. |
| 13 | OK | L21 handles a symbol missing from `bars`. All 4 have data from 2010-01-04. |
| 14 | OK | Relative rule (ratio vs its own mean). SLV and GLD pay no dividends, so adjustment does not move the ratio. |
| 15 | OK | Daily data with the daily gauntlet periods. |
| 16 | OK | No prints. |
| 17 | N/A here | For the runner to check in stats.json. |
| 18 | OK | Replay of the rules on 2010-11..2022 (unseen, build and delay1m starts, 5 bps): the lowest cash at any fill open is 2.3% of equity and the highest gross is 97.7%. The book settles near 94% invested. A switch only overdraws if the old ETF's open gap minus the new ETF's open gap is worse than about -6%. |
| 19 | OK / note | There are no partial sells, so each row is one full SPY or IEF holding. **Analyst:** the last row of each test is the end-of-test mark-to-market. "Without best trade" may remove a mark, not a switch. |
| 20 | N/A | No MOC. The end-of-test close has Entry Time != Exit Time. |
| 21 | OK | First flat-book fills: the 3% buffer covers the next-open gaps on 2010-11-02, 2017-01-04 and 2017-02-02 (the #18 replay includes these fills). |
| 22 | N/A | One leg at a time. |
| 23 | N/A | No same-bar round trips. |
| 24 | OK | Scan for >8% close moves, >6% gaps and >8% ratio jumps (SPY, IEF, SLV, GLD, 2010-2022). Every hit is a real market event: SLV 2011-05-02/05/11 (margin hikes), 2011-09-22/23/26/27 (metals crash), SLV and GLD 2013-04-15 (gold crash), SLV 2013-06-20, SPY and SLV 2020-03 (COVID), SLV 2020-07/08 (silver spike and the 08-11 drop), SLV 2021-02-01/02 (silver squeeze), SLV 2022-10-03. No splits or spin-off artifacts. No missing or duplicate dates. All 4 series have 3272 identical dates. **Skeptic:** these real ratio crashes (2011-05-05 -9.3%, 2011-09-23 -9.2%, 2020-03-16 -11.3%, 2020-08-11 -8.7%) dominate the 100-day mean for months. |
| 25 | N/A | No hard-coded calendar. |
| 26-28 | N/A | No volume or range rules. |
| 29 | OK / note | Market orders only, so `strict` = `build`. Gate 4 "strict" is not evidence; only delay1m tests anything. The spec already says this. |
| 30-31 | N/A | Daily. |
| 32 | N/A | ETFs. |
| 33 | OK | "First processed bar of the ISO week" needs no bar t+1 and no holiday list (L38-40). It cannot miss a week because of holidays. |
| 34 | OK | When switching IEF->SPY, the SPY buy fills before the IEF sell (symbol order). Cash dips only within the fill loop. This is harmless (#18 numbers are after both fills). No leverage. |
| 35 | N/A | One package at a time. |
| 36 | OK | L53 filters `o.qty > 0`. In practice `waiting` is always 0 because L41 requires no pending orders at all. So an exit and a new signal can never share a bar, and the 0090 case cannot happen. |

## Rule-by-rule vs spec

| Spec rule | Code | Status |
|---|---|---|
| Processed bar: all 4 have a bar and the last 105 dates are identical | L21-28 | OK |
| R = SLV/GLD close, M = mean of the last 100 R ending at t | L42-43 | OK |
| Check on the first processed bar of each ISO week | L38-41 | OK (with the note below) |
| State starts SPY; SPY->IEF if R < 0.98M; IEF->SPY if R > 1.02M | L15, L45-48 | OK |
| Switch: sell old and buy new at next open; qty = floor(0.97 x (cash + 0.97 x qty_old x close_old) / close_new) minus pending buys (o.qty > 0) | L50-59 | OK. Pending buys are subtracted inside the floor rather than after it. Identical in practice because `waiting` = 0. |
| First bar of the test: buy SPY with 0.97 x cash | L62-66 | OK |
| Max 1 position, gross <= 100%, no leveraged ETFs | L41, L63; #18 replay | OK |
| Held ETF checked every bar (#6) | L30-35, but only after the L21-28 returns | **PROBLEM** (see #6) |
| Extra: "any flat book" re-buy (L62-63) | Reachable only on the first bar. A switch always leaves the new buy pending, and a buy with qty 0 is unreachable at these prices. | OK (not an extra rule in practice) |

## Adjudication of the five questions

1. **The week is marked seen even when its first bar is skipped (L38-41).** `last_week` is set before the guard `position(state) > 0 and not pending()`. Non-processed bars return before L38, so they do not consume the week. That part is correct. The guard is false in only two cases.
   - **The first test bar.** The book is flat, so the week is consumed and SPY is bought unconditionally. The spec's explicit "at the first bar of the test buy SPY" rule covers this. I accept that reading. I also checked that it does not matter in any pre-holdout test: R/M on the first bar is 1.1499 (2010-11-01), 0.9874 (2017-01-03) and 1.0229 (2017-02-01, delay1m). None is below 0.98, so the spec's check would not have switched either.
   - **Pending orders left from an unfilled earlier order.** This only happens when a traded ETF misses a bar. Then the week would be lost silently.

   **Verdict:** OK for the spec. The silent-skip path is fixed together with #6 (fix 2 below).
2. **The first bar buys SPY without a signal.** This is what the spec says. OK (see 1).
3. **The held-ETF check runs only on processed bars.** **PROBLEM.** It differs from the spec's "every bar". Worse, one misaligned date anywhere freezes the whole strategy for 105 bars with no error. The scan shows 0 occurrences in 2010-2022, but the holdout and paper trading are unchecked. This is the same "bites only in holdout or paper" class as #25, #33 and #36, which the lab requires to fail loudly.
4. **Switch sizing.** OK. It matches the spec formula. The lowest cash at a fill is 2.3% of equity and the highest gross is 97.7% (2010-2022). It needs a gap of about -6% between the two ETFs to overdraw.
5. **SLV/GLD artifacts through 2022.** OK. There are no artifacts and no missing dates. All large moves are real events (listed under #24 for the skeptic).

## Required fixes (coder)

1. **Lines 30-35:** move the held-ETF sweep above the alignment returns (above L21). It should run on every bar, using only `ctx.positions()` and `ctx.pending(sym)`, before any `return`. A sweep needs only a position and a pending check, not aligned history.
2. **Lines 21-28 and 38-41:** fail loudly instead of freezing silently. Raise a `RuntimeError` in either case:
   - (a) SPY has a bar at t but L21 or L27 rejects it. This means a missing or misaligned date in one of the 4 symbols. Include `t` and the symbol in the message.
   - (b) `new_week` is true but the check cannot run (`ctx.position(self.state) == 0` or `ctx.pending()` is non-empty), except on the very first bar, where the book is flat and nothing is pending.

   Alternatively, set `self.last_week = week` only when the check actually ran, and raise if a week ends without a check. With 2010-2022 data, neither guard ever fires (no misaligned dates; every new week after the first has the state ETF held and nothing pending), so build and unseen behave the same.

## Trace (2017-01-01..2017-06-30 run, orders logged)

1. **2017-01-03 (Tue), first processed bar of W01:** the book is flat. L64: qty = floor(0.97 x 100000 / 193.4877) = 501. Order `buy SPY` 501 at next open.
2. **2017-01-04:** fills at open 193.8141 x 1.0005 = **193.911** (trades.csv Entry Price 193.911).
3. **Weekly checks (Mondays) through 2017-04-24:** R/M stays at or above 0.98 (04-24: 0.9831), so no switch.
4. **2017-05-01 (Mon), first bar of W18:** R = 0.13362, M = 0.14196, R/M = 0.9413 < 0.98, so go to IEF. Cash 2850.59; avail = 2850.59 + 0.97 x 501 x 205.925 = 102,923.0. IEF qty = floor(0.97 x 102,923.0 / 84.409) = 1182. Orders: close SPY -501 and buy IEF 1182 at next open. `state` = IEF.
5. **2017-05-02:** SPY sells at 206.063 x 0.9995 = **205.96**. Row: SPY 501, P&L (205.96 - 193.911) x 501 = 6036.53, which matches. IEF buys at 84.3693 x 1.0005 = **84.4115**, which matches.
6. **2017-06-30:** the run ends and the engine closes IEF at the last close (the end-of-test row described under #19).

The fills follow the documented next-open and slippage rules. No look-ahead: the signal on 05-01 uses closes through 05-01 and fills on 05-02.

## Notes for downstream agents
- **Analyst:** the last row of each test is the end-of-test mark (#19). `strict` = `build` (#29).
- **Skeptic:** the four real ratio crashes listed under #24 drive the 100-day mean. Check whether results depend on 2011-05/09 and 2020-03/08.

Round 1 verdict: FAIL

## Changes (coder, round 2)
- Held-ETF sweep moved to the top of `on_bar`, before the alignment checks, so it runs on every bar.
- Alignment filter now sets `ok` instead of returning early. If it fails, SPY has a bar, and anything is held or pending, it raises `RuntimeError` with the date. Flat with nothing pending still skips silently.
- New `self.started` flag, set when the first buy is placed. A new ISO week whose check cannot run (state ETF not held, or orders pending) raises `RuntimeError` once `started` is true. The first flat bar is exempt.
- No rule change.

# 0095 code review (round 2)

Files: `strategy.py` (76 lines), `spec.md`, `lab/known_bugs.md` #1-41, engine FILL RULES and `Engine.run` (orders due at t are
processed for every symbol with a bar at t BEFORE `on_bar(t)`). Checks were run in memory through `tools/local_engine.py`'s
`Engine` (no results/ written, no performance numbers read): the five pre-holdout windows, a round-1 control-flow reconstruction
for trade equality, and synthetic missing-bar runs on 2017 H1. Scripts are in the session scratchpad.

## Round 1 problems: status

| Item | Status | Evidence |
|---|---|---|
| #6 held-ETF sweep on every bar | OK | L23-25 run first on every `on_bar` call, before any return. The sweep never fires in 2010-2022 (0 orders tagged "not state ETF" in all five windows). |
| #37 silent freeze while exposed | OK | L35-40: raises when SPY has a bar and something is held or pending. Synthetic results below. |
| Week consumed silently (Guard 2) | OK | L43-49: after `started`, a new ISO week whose check can't run raises. No false raise: a switch is only placed on a week's first processed bar, and both legs fill at the next bar's open, before that bar's `on_bar`. 2010-2022 has no single-bar ISO weeks, and 0 buys had their fill bar in the next ISO week in any window. If a fill were delayed by a missing bar, Guard 1 raises first. |
| #37 / #41 silent skip while FLAT | **PROBLEM** | L37 `if "SPY" in bars and (ctx.positions() or ctx.pending())`: while the book is flat (only before the first buy, since the strategy is always invested after that), a misaligned date anywhere in the 105 bars before the start makes the strategy sit in cash with no error. Synthetic: dropping SLV 2016-12-20 moved the first buy from 2017-01-03 to 2017-05-23. Dropping SLV 2017-01-03 moved it to 2017-06-05. The round 1 fix 2(a) asked for an unconditional raise when SPY has a bar and the filter rejects it. The flat exemption is unnecessary: `on_bar` only runs once SPY has 106 bars, and all four series start 2010-01-04. |

## Verification

| Check | Result |
|---|---|
| build, unseen, slip2, strict, delay1m (start 2017-02-01) | No raise. First orders are on the first bar of each window (2017-01-03, 2010-11-01, 2017-02-01). |
| Trades vs round 1 | Identical trade lists in all five windows (round-2 file vs a reconstruction of the round-1 control flow: early returns, sweep below alignment, no guards). The trading logic is unchanged. |
| Data 2010-2022 | SPY/IEF/SLV/GLD date sets are identical (3272 dates), so the guards cannot fire there. The holdout pre-window (2022 H2) is also clean. |
| Unconditional-raise variant (fix below) on build, unseen and delay1m starts | No raise. Safe to apply. |
| Synthetic: drop SLV or GLD 2017-03-15 (SPY held) | Raises at 2017-03-15. |
| Drop SPY 2017-03-15 (held) | Raises at 2017-03-16, one bar late, because L37 requires SPY in `bars`. The sweep still ran on 03-15. |
| Drop IEF 2017-05-10 (IEF held) | Raises at 2017-05-10. |
| Drop IEF 2017-05-02 (IEF buy pending, switch fill day) | Raises at 2017-05-02. |
| Drop SPY 2017-05-02 (SPY sell pending) | Raises at 2017-05-03. |
| Drop SLV 2017-01-03 / 2016-12-20 (flat at start) | **No raise.** Silent cash until 2017-06-05 / 2017-05-23. |

The known-bugs table from round 1 still holds. #6, #37 (all three entries) and #38 (latch) are now OK apart from the flat hole
above. #41 is the PROBLEM. No other line changed.

## Rule-by-rule vs spec
Unchanged from round 1 (all OK). The spec's "at the first bar of the test buy SPY" is silently moved to a later bar in the flat
case above, which is the same PROBLEM.

## Required fix (coder)
- **L37:** remove the exemption so the filter fails loudly on every rejected bar: replace
  `if "SPY" in bars and (ctx.positions() or ctx.pending()):` with an unconditional `raise` (keep the message, and add which of
  the 4 symbols is missing from `bars` or misaligned). Dropping the `"SPY" in bars` condition also makes a missing SPY bar raise on
  the same bar instead of the next one. I verified that this variant never raises on any pre-holdout window.
  No other change is needed. Trades must stay identical.

## Trace (2017-01-01..2017-06-30, round 2 file, unchanged from round 1)
1. 2017-01-03, first processed bar, flat: buy SPY 501 (floor(0.97 x 100000 / 193.49)), next open.
2. 2017-01-04: SPY fills at 193.911 (open x 1.0005). Weekly checks on Mondays keep R/M >= 0.98 through 04-24.
3. 2017-05-01, first bar of W18: R/M = 0.941 < 0.98. Close SPY -501, buy IEF 1182, state = IEF.
4. 2017-05-02: both fill at the open before `on_bar`. SPY row: 193.911 -> 205.96, P&L 6036.53. IEF in at 84.4115.
5. 2017-05-08, next week: IEF is held and nothing is pending, so the check runs and Guard 2 does not fire.
6. 2017-06-30: end-of-test close books IEF at 84.8142 (mark-to-market row, #19/#20).

Round 2 verdict: FAIL

# 0095 code review (round 3, final)

Files: `strategy.py` (76 lines, re-read), `spec.md`, `lab/known_bugs.md` #1-41 (both #41 entries), engine FILL RULES and `Engine.run`.
Checks ran in memory through `tools/local_engine.py`'s `Engine`, with a loader that drops every bar after 2022-12-31. No results/ were written
and no performance numbers were read. The script is `/tmp/claude-1000/s/752982250201/scratchpad/r0095r3/v.py`.

## The round 2 fix landed
- L29-31: if any of SPY/IEF/SLV/GLD is missing from `bars`, it raises (SPY included). No `"SPY" in bars` condition and no flat exemption.
- L32-35: if any symbol has fewer than 105 bars, it raises.
- L36-39: if any symbol's last 105 dates differ from SPY's, it raises.
- All three run on every `on_bar` call after warmup, whether or not the book is flat. The sweep (L23-25) still runs first.
- Guard 2 (L42-48) and the trading logic (L50-75) are unchanged from round 2.

## Round 2 problem: status
| Item | Status | Evidence |
|---|---|---|
| #41 (flat-book hole) / #37 | OK | The guard is unconditional. All synthetic pre-start gaps now raise on the first bar of the test (table below). |
| #41 (early "symbol missing" return bypass) | OK | No silent `return` remains. A file that ends early raises on its first missing date, including SPY (table below). |
| Everything else in known_bugs #1-41 | Unchanged from rounds 1 and 2 | No other line changed. #6, #18, #21, #24, #29, #33, #34, #36 and #38 stay OK. #39 is N/A because warmup is 105, so the first processed bar is each window's first bar. |

## Verification
| Check | Result |
|---|---|
| build, unseen, slip2, strict, delay1m | No raise. The first `on_bar` call and first order are on the first bar of each window: 2017-01-03, 2010-11-01 and 2017-02-01 (delay1m). |
| Trades vs round 2 | In all five windows, the trade list, equity curve and order log (date, symbol, qty) match the round-1/2 control-flow reconstruction exactly. Round 2 already showed that round 2 matches round 1. 0 "not state ETF" orders. |
| Drop SLV / GLD / SPY 2017-03-15 (SPY held) | Raises on 2017-03-15. SPY now raises on the same bar (round 2 raised one bar late). |
| Drop IEF 2017-05-10 (held) / IEF 2017-05-02 (buy pending) / SPY 2017-05-02 (sell pending) | Raises on the same bar each time. |
| Flat before start: drop SLV 2016-12-20, IEF 2016-11-15, SPY 2016-12-15 | Raises on 2017-01-03 with "dates misaligned". The round-1 logic was silently in cash until 2017-05-23 / 04-19 / 05-18. |
| Flat on the first bar: drop SLV or GLD 2017-01-03 | Raises on 2017-01-03 with "missing bar". The old logic stayed in cash until 2017-06-05. |
| Unseen pre-start: drop SLV 2010-08-10 | Raises on 2010-11-01. The old logic's first buy came on 2011-01-07. |
| File cut early: GLD / SPY from 2017-04-12, IEF from 2017-05-15 (IEF held) | Raises on the first missing date. |
| Extra weekend bar in SLV or SPY (2017-03-18) | Raises on 2017-03-18 and names the other symbols as missing. |

## Rule-by-rule vs spec
All OK. "Processed bar" (spec 3) is now enforced as a hard data precondition rather than a skip. On clean data the two are the same, because the data
has identical dates for all 4 symbols in 2010-2022 and the trades match exactly. "At the first bar of the test buy SPY" now always happens on the first bar or
fails loudly. No extra or missing rules.

## Trace (2017-01-01..2017-06-30, round 3 file)
1. 2017-01-03, first bar after warmup, all guards pass, book flat: buy SPY 501 = floor(0.97 x 100000 / 193.49), next open. `started` = True.
2. 2017-01-04: SPY fills at the open before `on_bar`, at 193.911 (open x 1.0005). Weekly checks keep R/M >= 0.98 through 04-24.
3. 2017-05-01, first bar of ISO W18: R/M = 0.941 < 0.98. Close SPY -501 and buy IEF 1182 (spec formula), state = IEF, return.
4. 2017-05-02: both legs fill at the open. SPY row: entry 193.911, exit 205.96 (open x 0.9995), qty 501, P&L 6036.53 = (205.96 - 193.911) x 501.
5. 2017-05-08: IEF held and nothing pending, so the check runs and Guard 2 stays quiet.
6. 2017-06-30: end-of-test close at 84.8142 books the IEF row, entry 84.4115, qty 1182 (mark-to-market row, #19/#20).

## Notes for downstream agents
- **Forward-tester (#41):** the strategy now raises on any date mismatch over the last 105 bars of SPY/IEF/SLV/GLD. After each `data.py update`, a
  `RuntimeError` means a data problem to fix, not a signal. Never catch it and continue.
- **Analyst / skeptic:** the round 1 notes still apply (last row = end-of-test mark, strict = build, ratio crashes in 2011 and 2020).

VERDICT: PASS
