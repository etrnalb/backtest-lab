# 0088 code review: intra-region country-ETF reversal (round 1 below, round 2 at the end)

Reviewed: spec.md, strategy.py, lab/known_bugs.md #1-32, FILL RULES in tools/local_engine.py.
Data checks used only bars up to 2022-12-30. The only engine run was 2017-01-01..2017-06-30, used for the trade trace and exposure. I did not look at any performance numbers.

## Key question: the signal-bar definition (spec section 3) and the calendar rule

As written, the spec defines the signal bar as "the next SPY bar has a different ISO week". Read literally, that needs bar t+1, which is look-ahead (#1). The coder used a calendar rule instead (strategy.py lines 22-30 and 44-52). A bar is a signal bar if it is a Friday, or a Thursday whose Friday is an NYSE holiday. The holidays covered are Good Friday (from the Easter formula, lines 8-19), Jan 1, Jul 4 and Dec 25, plus the Friday holidays observed for Jul 4 or Dec 25 falling on a Saturday. The NYSE holiday calendar is published in advance, so knowing on Thursday that Friday is closed is not look-ahead.

**Check against real SPY data, 2010-01-04..2022-12-30:** there are 678 ISO weeks with SPY bars. The intended set (last SPY bar of each ISO week) has 678 dates. The code's signal set has 678 dates. The two sets are identical: no missing weeks, no extra weeks, and no week with two signals. Of these, 656 are Fridays and 22 are Thursdays (Good Fridays, 2010-12-23, 2014-07-03, 2015-07-02, 2015-12-24, 2015-12-31, 2020-07-02, 2020-12-24, 2020-12-31, 2021-12-23). The rule correctly leaves out Dec 31 when Jan 1 is a Saturday (NYSE stays open on those days).

**The rule breaks in the holdout (2023-2026).** It does not include **Juneteenth**, an NYSE holiday since 2022. On **Friday 2026-06-19** the market is closed, but `friday_closed` returns False. So Thursday 2026-06-18 is not treated as a signal bar, and ISO week 2026-W25 gets **no rebalance**: all 8 legs are held for 2 weeks with no error. It would happen again on Fri 2027-06-18 (observed holiday). Any unscheduled Friday closure (a national day of mourning, a weather closure) would also be missed silently. This is the same failure as #25: a hard-coded calendar that is incomplete for a test that will run.

**Verdict on the deviation:** using a calendar is acceptable, and is actually required to avoid the look-ahead in #1. The rule needs two changes, though: add Juneteenth, and fail loudly when a week ends with no signal. Also record a spec amendment before any test runs. It is a clarification, not a rule change, so the idea keeps the same id 0088. Suggested text for spec section 3: "Signal bar = last scheduled NYSE trading day of the ISO week (Friday, or Thursday when Friday is an NYSE holiday), determined from the published NYSE holiday calendar. This is identical to 'last SPY bar of the ISO week' for all 678 weeks 2010-2022. The strategy raises an error if a week passes without a signal."

## Findings: known_bugs.md

| # | Status | Reason (lines) |
|---|---|---|
| 1 | OK (2010-2022) / see #25 | All data comes from `ctx.history`. The calendar uses only `t.date()` (L44-52), so no bar after t is read. |
| 2 | OK | Every order uses `at="next_open"` (L39, L89, L100, L102), as the spec requires. |
| 3 | OK | Daily bars only. Weekday is taken from the bar date, and the 15:00 CT label doesn't change the date. |
| 4 | OK | `len(h)==n` and `len(spy_dates)<n` checks (L65, L75). warmup_bars=10 is at least the 6 bars needed. |
| 5 | OK | r5 is recomputed on every signal bar from a fresh `history` (L74-76). Nothing is cached. |
| 6 | OK | Every held symbol is checked on every signal bar (L86-89). If a region has no target, its legs are closed, as the spec says. Early returns at L56/L59/L65 happen only for non-signal bars or at warm-up. |
| 7 | OK (minor note) | No pending orders exist at a signal bar, because all 12 ETFs have a bar on every SPY date 2010-2022 (0 missing), so next-open orders always fill the next day. Robustness note: if an ETF ever lacked the fill-day bar, an unfilled entry would not appear in `positions()`, and a second entry could be stacked on top. Optional fix: `ctx.cancel(sym)` before placing an entry. |
| 8 | OK | Only market orders. `ctx.close` cancels any pending orders for the symbol. |
| 9 | N/A | No stops or targets. |
| 10 | OK | qty = floor(0.98*pv/8/close) (L96) matches the spec, with a `qty<=0` guard. |
| 11 | OK | Flips are explicit: `close` is placed before the opposite `buy`/`sell` (L86-102). Both are rank-0 market orders that fill in the order they were placed. Trace confirmed: EWI short->long, EWJ short->long and EWY long->short on 2017-01-17 at the same open, each booked as a separate row. |
| 12 | N/A | ETFs only. Note: the region membership was chosen today (already listed in spec section 7). |
| 13 | OK | `sym not in bars` is handled (L72). All 12 ETFs have data from 2010-01-04. |
| 14 | OK | Only returns are used. |
| 15 | OK | Daily data, daily gauntlet periods. |
| 16 | OK | No print statements. |
| 17 | N/A | Engine side. The runner checks it. |
| 18 | OK | This is a dollar-neutral book: short sale proceeds add cash, and longs are about 49% of equity. In the 2017 H1 run, the lowest cash/equity was 0.992, so cash never goes negative and there is no free leverage. Gross exposure drifts above 98% because kept legs are never resized (as the spec says). The highest gross in 2017 H1 was 101.4%. Risk-sizer: plan for gross of about 100-110% on margin. |
| 19 | N/A | No adds or trims. Each leg is one position. |
| 20 | N/A | No MOC orders. Orders placed on the final bar are discarded by the engine, and open legs are marked to market at the last close. |
| 21 | OK | The largest positive next-open gap on a signal day across the 12 ETFs in the test windows was +7.40% (FXI, 2020-07-02 -> 07-06), followed by EWI and FXI at +6.8%. Only 3.6% of leg-gaps exceed +2%. In the worst case a new leg becomes about 13.2% of equity instead of 12.25%. The 2% buffer does not hold against gaps, but in a neutral book this only raises gross; it never pushes cash negative. Acceptable. |
| 22 | NOTE for analyst | There is one row per leg, and flips also create rows. Gate 1 (Trades = rows) and gate 7 (leg-level) are defined on rows in the spec, so that's consistent. But gate 5 "without best trade" removes a single leg, and the hedge legs of the same week stay in. Also report it per weekly package (sum of P&L-Fees by Entry Time). |
| 23 | N/A | No same-bar round trips. |
| 24 | OK | Scan of the 12 ETFs, 2010-2022: no |daily return| > 25%. Largest: FXI +21.2% on 2022-03-16 (a real move after China's State Council pledged to support markets). All other moves >10% are real market events: Brexit 2016-06-24, Aug 2011, the 2020-03 COVID days, EWI +11.7% on 2010-05-10 (EU rescue package, before the unseen start). |
| 25 | **PROBLEM** | The hard-coded holiday rule (L22-30) leaves out Juneteenth. In the holdout, Fri 2026-06-19 is closed, so 2026-W25 has no signal and the miss is silent. There is also no guard for unscheduled Friday closures. |
| 26 | N/A | No volume used. |
| 27 | N/A | No dollar volume used. |
| 28 | N/A | Close-only signal. The 2010-05-06 high/low ranges (EWD 23.5%, EWA 18.1%, EWG 15.6%) are irrelevant and fall before the unseen start. |
| 29 | NOTE | Market orders only, so `strict` = `build`. Only delay1m counts as evidence for gate 4. The spec already says this. |
| 30 | N/A | Daily data. |
| 31 | N/A | Daily data. |
| 32 | N/A / OK | ETFs, no predecessor history. All 12 have exactly SPY's 3272 dates in 2010-2022, with no extra or missing dates. |

## Spec rule-by-rule

| Spec rule | Code | Status |
|---|---|---|
| Symbols and order: SPY, Europe alphabetical, Asia alphabetical | L34-36 | OK |
| Act only on SPY bars | L56 | OK |
| Signal bar = last SPY bar of the ISO week | L44-52 calendar rule | OK for 2010-2022. **PROBLEM** in holdout (Juneteenth). Spec amendment needed (see above). |
| The final bar of a test is not a signal bar | Code treats it as a signal bar, but the engine discards those orders | OK (no effect) |
| Eligible = bar today plus 6 bars with dates equal to SPY's | L72-75 (`sym in bars`, date list equality) | OK |
| r5 = close_t/close_(t-5) - 1 | L76 | OK. Verified for 2017-01-06 against the raw data. |
| Region needs 6 eligible ETFs | L77 | OK |
| 2 lowest long, 2 highest short, ties go to the earlier symbol | L79-83 | OK (in the theoretical case of 3 or more exact ties, one symbol could be on both sides; practically impossible with float returns) |
| Close non-targets including flips, open new legs, keep held legs without resizing | L86-102 | OK |
| Sizing floor(0.98*pv/8/close_t) | L96 | OK |
| Max 8 positions, no stop or target | max 8 in the 2017 H1 run | OK |

## Trade trace (EWD long, 2017)

1. Signal bar Fri 2017-01-06 (t-5 = 2016-12-29). Europe r5 from the raw data: EWN +1.33%, EWD +1.67%, EWG +1.97%, EWU +2.07%, EWL +2.90%, EWI +3.11%. LONG = EWN and EWD, SHORT = EWI and EWL, which matches the rows.
2. EWD close on 01-06 = 21.1982. qty = floor(0.98*100000/8/21.1982) = 577, which matches the row.
3. Fill on Mon 2017-01-09 open: 20.8708 * 1.0005 = 20.8812, which matches Entry Price.
4. Next signal Fri 2017-01-13: EWD has the highest r5 (+1.30%), so it becomes a SHORT target. The long is not a target on the same side, so `close` is placed, followed by a new short.
5. Mon 2017-01-16 was an NYSE holiday, so the fill comes on Tue 2017-01-17 at the open: 21.4091 * 0.9995 = 21.3984, which matches Exit Price.
6. Recorded P&L = (21.3984 - 20.8812) * 577 = 298.4, which matches the row. Fees are 0 because commission is $0 and slippage is already in the prices.

## Required fixes (back to coder)

1. **L22-30 `friday_closed`:** add Juneteenth for years 2022 and later. Return True when `(d.month, d.day) == (6, 19)`, or when `(6, 18)` and the next day is a Saturday.
2. **Fail-loud guard (#25):** in `on_bar`, on each SPY bar, record its ISO week. When a SPY bar arrives in a new ISO week, and the previous week had SPY bars seen by `on_bar` but no signal fired, `raise RuntimeError`. This uses only past bars and catches any future unlisted Friday closure.
3. **spec.md:** before any test runs, add the amendment text above to section 3, dated and marked "pre-test clarification, same id".

Once these are done, a re-review only needs to confirm the three changes and re-run the 2010-2022 calendar check, which should still give 678 of 678 weeks.

Round 1 verdict: FAIL (superseded by round 2 below)

## Changes (coder, round 2)
- `friday_closed`: added Juneteenth (Fri Jun 19, or Fri Jun 18 when the 19th is a Saturday; year >= 2022). Sunday case is observed Monday, so Friday stays open.
- `on_bar`: fail-loud guard raises RuntimeError when a SPY ISO week ends with no signal bar (past bars only).
- `on_bar`: `ctx.cancel(sym)` before an entry when the symbol is flat and has a pending order (flips are not cancelled, so their close order survives).
- Not run (no shell); spec.md amendment is handled separately.

---

# Round 2 re-review

Reviewed: amended spec.md (section 3 signal-bar definition, fail-loud guard, amendment note in section 7), strategy.py (118 lines),
lab/known_bugs.md #1-35, FILL RULES and `Ctx`/`Engine` code in tools/local_engine.py. No 2023+ price data and no performance
numbers were looked at. Only engine run: 2017-01-01..2017-06-30 (rows inspected for the trace, stats not printed).

## The three round-1 fixes

**1. Juneteenth (`friday_closed`, L22-34).** L28: Fri Jun 19, year >= 2022. L30-33: Fri Jun 18 when Jun 19 is a Saturday, year >= 2022
(so 2010-06-18 and 2021-06-18 stay open, which is correct; NYSE first closed for Juneteenth in 2022). A Sunday Jun 19 is observed
Monday, so Friday stays open (L34). Correct.

**Independent NYSE calendar check, 2010-2030.** I wrote a separate holiday generator (all 10 NYSE holidays with the observed-day
rules, Saturday Jan 1 not observed, Juneteenth from 2022, plus the known unscheduled closures 2012-10-29/30, 2018-12-05, 2025-01-09)
and compared "last trading day of each ISO week" with `Strategy.is_signal_bar` for every trading day 2010-01-04..2030-12-30:
1095 of 1095 weeks identical, no missing and no extra signals (the one "missing" week was 2030-12-31, a Tuesday whose ISO week runs into
2031, so it is an artefact of where my loop stops). No week through 2030 has its last trading day before Thursday, so the code's
Fri/Thu-only rule (L54-58) is complete for the spec's "Thursday, or earlier".

Fridays on which NYSE is closed, 2023-2030. The code makes the Thursday before each one a signal bar (all verified True):

| Closed Friday | Holiday | Signal bar |
|---|---|---|
| 2023-04-07 | Good Friday | Thu 2023-04-06 |
| 2024-03-29 | Good Friday | Thu 2024-03-28 |
| 2025-04-18 | Good Friday | Thu 2025-04-17 |
| 2025-07-04 | Independence Day | Thu 2025-07-03 |
| 2026-04-03 | Good Friday | Thu 2026-04-02 |
| 2026-06-19 | Juneteenth | Thu 2026-06-18 (round-1 miss, now fixed) |
| 2026-07-03 | Independence Day (Sat, observed Fri) | Thu 2026-07-02 |
| 2026-12-25 | Christmas | Thu 2026-12-24 |
| 2027-01-01 | New Year's Day | Thu 2026-12-31 |
| 2027-03-26 | Good Friday | Thu 2027-03-25 |
| 2027-06-18 | Juneteenth (Sat, observed Fri) | Thu 2027-06-17 |
| 2027-12-24 | Christmas (Sat, observed Fri) | Thu 2027-12-23 |
| 2028-04-14 | Good Friday | Thu 2028-04-13 |
| 2029-03-30 | Good Friday | Thu 2029-03-29 |
| 2030-04-19 | Good Friday | Thu 2030-04-18 |

Fri 2027-12-31 stays open (Jan 1 2028 is a Saturday and is not observed). The code does not match it, which is correct. The 2025-01-09
day of mourning was a Thursday, and Friday 01-10 was open, so it has no effect.

**Real SPY data re-check, 2010-01-04..2022-12-30:** 678 weeks, 678 signal dates, identical sets (unchanged from round 1).

**2. Fail-loud guard (L64-72).** The guard checks the ISO week of each SPY bar. On the first SPY bar of a new week it raises if the
previous week never reached a signal bar. `cur_week_signalled` is set at L72, before the `last_signal_week` and warm-up returns,
so an early return can never trigger a false raise. It reads only t and earlier.
- Test start / delay1m start: the first week seen can be partial, but it always runs to its last trading day, which is the signal
  bar. So the first week can't false-fire. The engine creates a fresh `Strategy()` for each test (`Engine.__init__` L136,
  `run_one` L325), so no state carries over between gauntlet tests. on_bar is only called in-window and after warm-up (L260-263).
- Test end: if the final week is partial, no bar of a new week arrives, so the guard can't fire.
- Harness test: I fed real SPY bars to `on_bar` (with a stub ctx) for the full 2010-11-01..2022-12-30 range, and for 40-bar windows
  starting at every one of the 3063 bars (this covers every possible start and end, including 1st-of-month delay1m starts).
  0 false fires.
- Negative tests: removing Fri 2017-03-10 raised for ISO week (2017,10). Removing Thu 2017-04-13 (Good Friday week) raised for (2017,15).
  The guard works.
- Note: a missing SPY bar on a Friday in the data, or an unscheduled Friday closure in the holdout, will stop the run with an error.
  That is what the spec intends (#25/#33).

**3. Cancel before entry (L113-114).** This only runs when `q == 0` (flat) and `ctx.pending(sym)` is non-empty. `Ctx.cancel(sym)`
removes only that symbol's orders (L102-103). Flips have `q != 0`, so their `close` order placed at L103 survives. For flat symbols no
order was placed earlier in this bar, so only stale orders can be cancelled. Flips still work in the engine: `process_orders` sorts by
kind with a stable sort, so the close fills before the opposite-side entry. The 2017 H1 rows confirm it: EWD long closed and EWD
short opened on 2017-01-17; EWI, EWJ and EWY flipped on the same open.
Cosmetic: the `qty <= 0: continue` (L111) runs before the cancel, so a stale order could survive if qty were 0. This is impossible
here (a qty of 0 would need a price above ~12% of equity).

**Nothing else changed.** Universe, symbol order, params, eligibility (L84-91), ranking and ties (L93-97), exits (L100-103),
sizing (L110) and order types are the same as in round 1. The 2017 H1 trace reproduces round 1 exactly (row values below).
Cosmetic only: the docstring (L3) and the comment at L51 still say "last SPY bar of each ISO week". The behaviour follows the amended
spec, so this is not a PROBLEM.

## Findings: known_bugs.md (round 2)

| # | Status | Reason (lines) |
|---|---|---|
| 1 | OK | Calendar uses `t.date()` only (L50-58). Guard uses past bars only (L64-69). Data via `ctx.history` (L78, L88). |
| 2 | OK | All orders `next_open` (L43, L103, L116, L118). |
| 3 | OK | Daily bars. Weekday comes from the bar date. |
| 4 | OK | `len` checks L79, L89. warmup 10 >= 6. |
| 5 | OK | r5 recomputed on every signal bar (L88-90). |
| 6 | OK | Every held leg is re-checked on every signal bar (L100-103). If a region has no target, its legs are closed. |
| 7 | OK | Stale-entry stacking is now prevented by L113-114 (round-1 note resolved). |
| 8 | OK | Market orders only. `close` cancels pending orders for that symbol. |
| 9 | N/A | No stops or targets. |
| 10 | OK | qty = floor(0.98*pv/8/close) (L110). |
| 11 | OK | Flips are close-then-open (L103 then L116/118). Fill order verified (see fix 3). |
| 12 | N/A | ETFs. Region membership chosen today (spec section 7). |
| 13 | OK | `sym not in bars` (L86). All 12 ETFs have SPY's dates 2010-2022. |
| 14 | OK | Returns only. |
| 15 | OK | Daily periods. |
| 16 | OK | No prints. |
| 17 | N/A | Engine side. |
| 18 | OK | Dollar-neutral. Round 1 found lowest cash/equity 0.992 in 2017 H1. Gross drifts to ~100-110% (risk-sizer). |
| 19 | N/A | No adds or trims. |
| 20 | N/A | No MOC. The engine discards orders on the final bar and closes positions at the last close. Drop only final-bar rows if any appear. |
| 21 | OK | Unchanged from round 1 (max signal-day gap +7.4%; only raises gross in a neutral book). |
| 22 | NOTE for analyst | One row per leg. Gate 5 per row as the spec says, and also report it per weekly package. |
| 23 | N/A | No same-bar round trips. |
| 24 | OK | Unchanged from round 1 (no |ret| > 25%; FXI +21.2% 2022-03-16 is real). |
| 25 | OK (fixed) | Calendar complete through 2030 (independent check above), plus fail-loud guard L64-67. |
| 26 | N/A | No volume. |
| 27 | N/A | No volume. |
| 28 | N/A | Close-only. |
| 29 | NOTE | Market orders only, so `strict` = `build`. Only delay1m counts as evidence for gate 4. |
| 30 | N/A | Daily. |
| 31 | N/A | Daily. |
| 32 | N/A | ETFs. |
| 33 | OK | 678/678 weeks vs real SPY 2010-2022. 1095/1095 weeks vs an independent NYSE calendar 2010-2030. Juneteenth included. Guard present and tested (false and true fires). |
| 34 | OK / N/A | No leveraged ETFs. The engine fills per symbol in `symbols` order. That doesn't matter here: cash stays positive (neutral book, short proceeds), and within one symbol the flip order is preserved. |
| 35 | NOTE for analyst | Only one package enters per signal week, so grouping new legs by Entry Time is valid. But kept legs keep their original Entry Time, so a "weekly package" holds only that week's new or changed legs. State this when reporting the package-level gate 5. |

## Spec rule-by-rule (round 2)

| Spec rule | Code | Status |
|---|---|---|
| Act only on SPY bars | L62 | OK |
| Signal bar = last scheduled NYSE day of the ISO week (published calendar, Juneteenth from 2022, observed rules, Sat Jan 1 not observed) | L8-34, L50-58 | OK (verified 2010-2030) |
| Fail loudly (RuntimeError) if a SPY week ends with no signal | L64-69 | OK (tested) |
| Final bar of the test is not a signal bar | Orders placed there are discarded by the engine (L264-267) | OK (no effect) |
| Eligibility: bar today, 6 bars with SPY's dates; fewer than 6 means no region target | L86-92 | OK |
| r5, 2 lowest long / 2 highest short, ties to the earlier symbol | L90, L93-97 | OK |
| Close non-targets incl. flips; open new legs; keep held legs | L100-118 | OK |
| Sizing floor(0.98*pv/8/close_t) | L110 | OK |
| Max 8 positions, no stop or target | structure | OK |

## Trade trace (2017 H1 run, re-done on round-2 code)

1. Signal bar Fri 2017-01-06 (r5 window 2016-12-29..2017-01-06). Europe LONG = EWN, EWD; SHORT = EWI, EWL.
2. EWD qty = floor(0.98*100000/8/21.1982) = 577. Buy next_open placed.
3. Fill Mon 2017-01-09 open 20.8708 * 1.0005 = 20.8812 (row Entry Price 20.8812, qty 577).
4. Signal Fri 2017-01-13: EWD has the highest r5, so it is a SHORT target. L103 closes the long. L113 is skipped (q != 0, so no cancel). L118 sells short.
5. Mon 2017-01-16 is an NYSE holiday. Both fill at Tue 2017-01-17 open, close first: exit 21.4091 * 0.9995 = 21.3984.
6. Row: EWD Buy, 2017-01-09 -> 2017-01-17, 20.8812 -> 21.3984, 577, P&L 298.40, Fees 0. A new EWD Sell row opens 2017-01-17 at 21.3984 (574 shares).
   Identical to round 1.

## Notes for downstream agents
- Analyst: #22/#35 package grouping (above). #29: strict = build.
- Skeptic: an unscheduled Friday NYSE closure in the holdout will stop the run with a RuntimeError, by design. If that happens, it is
  a calendar fix (new pre-test-style clarification), not a strategy failure.
- Risk-sizer: gross drifts above 98% (kept legs are never resized). Plan for 100-110% gross on margin. Borrow fees are not modelled.

VERDICT: PASS
