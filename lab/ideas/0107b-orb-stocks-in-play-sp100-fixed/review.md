# 0107b code review, round 3 (fix for round-2 P1: halt-carry exit cancelled on a last bar)

Reviewed: `strategy.py` (225 lines, mtime 01:27), spec.md (unchanged since 01:13, before round 2), `lab/known_bugs.md` 1-46,
engine FILL RULES and the order code (`Ctx.close/cancel/pending`, `place`, `trigger`, `process_orders`, gauntlet gate l.487-490).
No gauntlet run, no data after 2022-12-31, no performance numbers read.
Evidence:
- Round-2 synthetic scripts re-run unchanged: /tmp/claude-1000/s/752982250201/scratchpad/r0107b2/synth_halt.py, synth_vanish.py.
- New edge cases: /tmp/claude-1000/s/752982250201/scratchpad/r0107b3/synth_more.py (logs AAA position, pending market/stop
  orders and the mark after every on_bar).
- `python tools/test_engine_models.py`: 12/12 OK.
- 2017-01-01..2017-06-30 run: trades.csv is **byte-identical** to the round-1 run
  (/tmp/claude-1000/s/752982250201/scratchpad/r0107b/out_2017-01-01/trades.csv). Counters: IncompleteDays 64,
  SkippedNoOpenBar 125, ClearsAfterGap 0, HeldNoBarBars 0, HaltCarryExits 0, LevTrimmed 2, all the same as round 1.

**Short version:** the P1 fix is applied exactly as specified in round 2. Every halt path now exits once, at the symbol's next
bar open. The mark is dropped as soon as the position is flat. No PROBLEM remains. Verdict: PASS.

## P1 fix: what changed vs. round 2

No copy of the round-2 file was kept. I rebuilt the diff from the round-2 line references. Every line the round-2 review cites
maps to the current file at exactly -1 (for example: stop 180->179, cancel 183->182, carried 189->188, skip 196->195,
equity 212->211, shares 221->220). The only exception is the halt block, which stays at 6 lines (172-177 -> 171-176). That
matches one deleted line (`halt_exit_now = set()`, old l.160) and a halt block rewritten at the same length. No other edits.
The 2017-H1 trades being byte-identical confirms that the normal path did not change.

| Item | Status | Lines |
|---|---|---|
| `halt_exit_now` removed everywhere | OK. grep finds no use of it. | - |
| Halt-carry exit is placed only if no market order is pending for the symbol (no double exit, #8) | OK | 171-176 |
| The mark stays until the position is flat; `halt_marks &= set(held)` runs at the top of every on_bar sweep | OK | 159 |
| The day-end cancel excludes marked symbols, so the exit placed on a last bar survives overnight (#46) | OK | 182-183 |
| The carried-position guard excludes marked symbols | OK | 188-190 |
| The marked branch `continue`s before l.178/179, so it never closes at the close and never reads the reset `stop_px` (the round-2 KeyError) | OK | 176 |
| Entry candidates skip held symbols, so no entry stop can sit on top of a pending carry exit | OK, see NOTE N1 | 198-199 |

## Synthetic cases (AAA halted from 12:40 to the close on the entry day 2019-01-31, long 792 shares)

| Case | Result |
|---|---|
| normal: back at next 08:30 | Exit placed at 02-01 08:30 and filled at the 08:35 open of 101.5. Ids 1,3 (stop 2 cancelled by `ctx.close`). HaltCarryExits 1. |
| gap: next 08:30 opens at 95 | The resting stop fills at the 08:30 open of 95.00. No carry exit, HaltCarryExits 0. The mark is dropped (flat), and AAA is a fresh candidate the same morning. |
| last_only: back only on 02-01 14:55 (round-2 P1) | Exit placed at 14:55, kept overnight, filled at the 02-04 08:30 open. HaltCarryExits 1, no raise. **Fixed.** |
| only_open_then_next: back only at 02-01 08:30, then missing until 02-04 (round-2 "related gap") | The single market order placed at 02-01 08:30 survives the 02-01 day-end cancel and fills at the 02-04 08:30 open. No "carried" raise. Max pending market orders 1, HaltCarryExits 1. **Fixed.** |
| last_then_late: back on the 14:55 bar, then no bar until 09:20 the next session | Filled at the 09:20 open. Marked until 09:15, then dropped. SkippedNoOpenBar is counted for that 08:30. |
| two_day_halt: missing for all of 02-01 | Exit placed at 02-04 08:30, filled 08:35. No entry for AAA that morning (still held). |
| vanish: no bars after the halt | RuntimeError "held AAA has no bars for more than 5 sessions" at 02-07 08:30. |

In every case: at most 1 pending market order and at most 1 stop for AAA, `halt_marks` is empty at the end, the mark is never
set while flat, and no order is left pending.

**The mark cannot get stuck.** It is dropped only by l.159 (intersection with live positions). That runs on every on_bar,
whether or not the symbol has a bar, before the sweep. Once a position is marked, it can only be flat by:
- the market exit filling,
- the resting stop filling, or
- the engine's end-of-test close.
Each of these drops the mark on the next on_bar. If the symbol never trades again, the >5-session guard (l.164-166) raises.
The mark cannot outlive its position, and the position cannot sit forever.

## NOTES (not problems)

- **N1:** spec Erratum 2 does not say how a held halt-carry symbol is treated in the 08:30 ranking. The code drops it before
  the top-5 cut (l.198-199), so the 6th-ranked name moves up. The alternative is that it keeps its slot and is not replaced,
  like a doji. A rule is required either way (one position per symbol). It applies only on mornings after a halt carry (none
  in 2017-H1; a handful of symbol-days in 2016-2022 per known_bugs #45). It was in the round-2 code too. Orchestrator: add one
  sentence to Erratum 2 before the build run so that it is spec'd and not improvised (#45). No result exists yet, so this is
  not a post-result change.
- A same-morning re-entry after a carry exit is possible when the exit or stop fills at the 08:30 open (gap case,
  only_open_then_next). The symbol is flat at the signal, so this follows the spec.
- The round-2 notes still apply: brief >4x gross on the morning after a carry (trimmed by `max_leverage`); circuit-breaker
  days and cross-sectional data holes (#45).

## known_bugs.md (round 3)

| # | Status | Reason (lines) |
|---|---|---|
| 1 | OK | Prices only from ctx (14-21 read the universe list and file existence only). |
| 2 | OK | `at="close"` only for the last-bar exit (178). The halt-carry exit is next-open (174). |
| 3 | OK | 08:30 / 14:55 / 11:55 CT labels (24-32). |
| 4 | OK | `_stats` returns None under 14 sessions (120-122). |
| 5 | OK | Stats come from banked previous sessions only (97-109, 117-132). Bootstrap uses `d < today` (83). |
| 6 | OK | The exit sweep runs every bar (156-183). P1 is fixed, so every held position has a stop, a close exit or a pending carry exit. |
| 7 | OK / N/A | Per-order 0.8E cap by design (220). |
| 8 | OK | One protective stop (179). One carry market exit (173). `ctx.close` cancels the stop. Synthetic max pending: 1 market + 1 stop. |
| 9 | N/A | No target. |
| 10 | OK | Sized from portfolio_value at 08:30 (211, 220). |
| 11 | N/A | No reversal. Held symbols are not candidates (198-199). |
| 12 | OK | Survivorship risk is stated in the spec. |
| 13 | OK | Missing 08:30 bars are skipped and counted (195-197). Incomplete days are counted (109). |
| 14 | OK | No absolute price thresholds. |
| 15-17 | OK | Intraday set, no prints, Params line. |
| 18 | OK | Leverage is intended. |
| 19 | N/A | No scaling. |
| 20 | OK | Flat every night except halt carries, which the engine finances. |
| 21 | OK / NOTE | Trims possible after a carry (2 in 2017 H1, unchanged). |
| 22 | N/A | Single leg. |
| 23 | NOTE | Same-bar rows are legitimate. |
| 24 | OK | As in round 1. |
| 25 | OK | Rule-based half days. |
| 26 | NOTE | Quad-witching RV. |
| 27 | N/A | No dollar volume. |
| 28 | NOTE | AMGN 2016-10-25. |
| 29 | OK | strict = build. |
| 30 / 31 | OK | Guards at 99-101, 114-115, 142-143. |
| 32 / 44 | OK | Gap clear (69-75, 87, 150). |
| 33 | N/A | No calendar substitution. |
| 34 | NOTE | Same-bar fills are processed in alphabetical order. |
| 35 | N/A | Not a package strategy. |
| 36 | OK | `ctx.pending` is filtered by side or kind (173, 179); the cancel uses symbols (182). |
| 37a-d | OK | No alignment window, latch or early return before the exit sweep. |
| 38a-c | N/A | As in round 1. |
| 39a-b | N/A / OK | As in round 1. |
| 40 | N/A | No named tail event. |
| 41a-b | OK | Held with no bar: the spec'd rule applies, and it raises after more than 5 sessions (164-166, vanish case). |
| 42 | OK | Erratum 3. |
| 43 | N/A | maintenance_margin is off. |
| 44 | OK | Gap clear. |
| 45 | NOTE | Data holes / circuit-breaker days; halt handling is spec'd except N1. |
| 46 | OK | Every order placed on a last bar was traced through the day-end cancel (182). Carry exits are exempt until the position is flat. The `last_only` and `only_open_then_next` cases pass. |

## Spec rule by rule
Erratum 2: every bullet is OK. The rules are: skip with the stop resting; a missing last bar leads to a market exit on the first
bar back, tagged `halt carry exit`; the counters; a raise after more than 5 sessions. The test cases above cover each one. All
other rules are unchanged since round 1, confirmed by the identical 2017-H1 trades.

## One-trade trace (halt path, synthetic `last_only`; the real-data trace DIS 2017-01-03 is in the round-1 archive and is unchanged)
1. Signal 2019-01-31 08:30: AAA o 100, h 101, c 100.9, v 9M (RV 4.5). Long; buy stop at 101.00. 792 shares (0.8E cap).
2. Fill at 08:35: the bar opens at 101.2, above the trigger, so the fill is at the open, 101.2 (0 bps slippage). The protective
   stop is placed on the 08:35 on_bar.
3. 12:40-14:55: no AAA bars. HeldNoBarBars increases. At 14:55 `is_last` marks AAA, and the day-end cancel keeps its stop.
4. 02-01: the only AAA bar is 14:55. The stop does not trigger. l.173 sees no pending market order, and `ctx.close` cancels the
   stop and places a market exit (id 3). The day-end cancel skips AAA because it is still marked.
5. 02-04 08:30: the engine fills id 3 at the open of 101.5. The on_bar sees AAA flat, so l.159 drops the mark.
6. Row: Buy 101.2 -> 101.5, 792 shares, P&L 237.60 = 0.30 x 792, fees 5.54 = 2 x 792 x 0.0035, ids "1,3". Matches.

No new bug class (#46 already covers P1), so known_bugs.md is unchanged.

---

# Archive: round-2 review (pre-fix code)

## 0107b code review, round 2 (Erratum 2: held symbol with no bar)

Reviewed: `strategy.py` (226 lines), spec.md Erratum 2 (l.169-174), `lab/known_bugs.md` 1-44, engine FILL RULES and the order
code (`place`, `process_orders`, `trigger`, `run`). Evidence used only data up to 2022-12-31. I did not run the gauntlet or read
any performance numbers.
- Instrumented smoke run 2020-03-02..2020-03-20. I read only counters, per-day/per-symbol breakdowns and the OXY rows.
- Synthetic engine runs (fake loader, 2 symbols): halt to the close, then (a) the symbol is back at the next 08:30,
  (b) the next 08:30 gaps through the stop, (c) the first bar back is a session's LAST bar, (d) the symbol vanishes while held.
- A scan of 2016-2022 5Min files for live symbols that miss their last regular bar.
- Scripts: /tmp/claude-1000/s/752982250201/scratchpad/r0107b2/ (smoke.py, synth_halt.py, synth_vanish.py, lastbar.py).

**Short version:** Erratum 2 is implemented correctly for the cases that occur in 2016-2022 data. The OXY trade is handled
correctly to the cent, and the counters are real. There is one PROBLEM: if the halted symbol's first bar back is the last
regular bar of a session, the code places its halt-carry exit and then cancels it 10 lines later. The run then crashes the next
morning (KeyError). This cannot happen in 2016-2022 data, but it is a spec deviation on a path the erratum exists to cover. It
would also crash the one-shot holdout or paper trading. Fix: about 5 lines (below). Verdict: FAIL.

## PROBLEM P1: the halt-carry exit is cancelled when it is placed on a last bar (l.172-177 with l.183-184)

The sequence, at the last bar of a later session, when that bar is the marked symbol's first bar back:
1. l.173 places `ctx.close(s)` (a next-open market order).
2. l.174 removes `s` from `halt_marks`.
3. l.183 cancels pending orders for every symbol not in `halt_marks`, so it cancels that exit as well.

The position is left with no stop and no exit. The next morning, l.181 reads `self.stop_px[s]`, which `_roll_day` has reset, and
raises KeyError. If the symbol has no 08:30 bar, l.191 raises "carried" instead.

A related gap: `halt_exit_now` only lasts for one bar. Suppose the exit is placed at 08:30 and the symbol then has no bar until the
next session's 08:30. Then l.189 also raises. The cause is the same: the mark is dropped before the position is flat.

Synthetic case (c) reproduces it: `RAISED KeyError 'AAA'`, pending orders `[]`, position 792. It fails loudly, not silently. Still,
spec Erratum 2 says the position "is closed with a market order on the first bar the symbol has afterwards". The code drops that
order.

Reachability in 2016-2022: zero cases. Every non-MON symbol that misses its last bar has an 08:30 bar the next session, and MON
never becomes eligible. It is still reachable in 2023+ data (holdout, run once) and in paper trading.

**Fix (coder):** keep the mark until the position is flat (l.159 already drops it then), and do not place a second exit (#8):
```python
            if s in self.halt_marks:
                if not any(o.kind == "market" for o in ctx.pending(s)):
                    ctx.close(s, tag="halt carry exit")          # market order, fills at the symbol's next bar open
                    self.halt_carry_exits += 1
                continue
```
- Delete `halt_exit_now` (l.160, 175, and its use in l.189). l.189 already excludes `halt_marks`.
- l.183 then keeps the pending exit overnight, and the engine fills it at the next session's first bar open.
- Re-run synthetic case (c). Expected result: exit at the next 08:30 open, HaltCarryExits = 1, no raise.

## Check 1: Erratum 2 as written, and the per-symbol end-of-day cancel

| Rule (spec l.170-173) | Status | Lines / evidence |
|---|---|---|
| Held symbol with no bar is not an error; skip it, and the resting stop stays | OK | 162-170. The `continue` comes before any order call, so no duplicate stop is placed. |
| Resting stop fills at the next bar that trades through it; a gap fills at that bar's open | OK (engine) | Engine `Order` has no expiry. `process_orders` takes every order with `placed < bar.t`, on any later day. `trigger` returns max/min(open, stop). Case (b): the stop filled at the next day's 08:30 open of 95.00, not at the stop price. |
| Last bar missing: market exit on the symbol's first bar afterwards, tag `halt carry exit` | OK except P1 | 168-169, 172-177. Case (a): placed at 08:30, filled at the 08:35 open, ids 1,3 (stop id 2 cancelled by `ctx.close`). "On the first bar" = placed on it and filled at the next open; there is no look-ahead. |
| End-of-day cancel per symbol, excluding marked symbols | OK (only P1) | 183-184. The halted stop rests overnight (case (b) shows it firing). There is no stuck or duplicated stop: on return, `ctx.close` cancels it (l.173), or l.159 drops the mark once the stop has filled. Leftover entries of flat symbols are still cancelled (unchanged behaviour). |
| Counters HeldNoBarBars, HaltCarryExits in stats.json | OK | 64-67, 164, 176 |
| More than 5 sessions with no bar while held: raise | OK | 165-167. Case (d) raises on the 6th date with no bars (the halt day + 5 sessions). `no_bar_days` is popped (l.171) on the next held bar, so stale dates never accumulate. |
| New day starts flat except halt-carry positions | OK | 189-191 (with P1's caveat) |

NOTES (not problems):
- On the morning after a halt carry, the book can hold 5 new orders plus the exiting position. Gross can briefly exceed 4x; the
  engine's `max_leverage` trims it (#21/#34). Equity at 08:30 values the carried position at its stale last price.
- Spec l.170 says OXY bars were missing "from 10:40 to the close". The data shows 10:40-11:10 CT (7 bars), with trading resuming
  at 11:15 CT. Cosmetic.

## Check 2: OXY 2020-03-10, from the raw file (CDT; 13:30Z = 08:30 CT)

1. 08:30 bar: o 14.28, h 14.37, l 13.17, c 13.39, v 4.05M. The close is below the open, so a sell stop at 13.17. Size 4,495 (1% risk binds).
2. Fill on the 08:35 bar (l 12.58): min(13.39, 13.17) x 0.9995 = **13.1634**. Matches.
3. The on_bar at 08:35 places a buy stop at 13.17 + 0.1 x ATR = **13.3728**. It is active from 08:40.
4. 08:40-10:35 CT: every high is <= 12.70. No fill. (The 13.77 high is in the fill bar, where the stop is not active; see spec §7.)
5. 10:40-11:10 CT: no OXY bars. HeldNoBarBars rises by 7 and the stop rests (the instrumented run shows it pending on every missing bar).
6. 11:15-11:35 CT: highs are 12.89, 12.77, 12.61, 12.48, 13.12. All are below the stop, so there is no fill. This is correct.
7. 11:40 CT bar: o 13.08, h 13.42 >= 13.3728, so the fill is max(13.08, 13.3728) x 1.0005 = **13.3795**. Matches.
8. P&L = (13.163415 - 13.379471) x 4,495 = **-971.18**. Fees = 2 x 4,495 x 0.0035 = **31.46**. Both match the row.

The orchestrator's "missing ~10:40-11:35" is really 10:40-11:10. The stop was not hit until 11:40, so the handling is correct
and the halt did not change the exit price. The one other held-no-bar case in the run was DUK 2020-03-12 08:50 (one bar). The
stop rested and nothing else happened.

## Check 3: IncompleteDays 381 and SkippedNoOpenBar 91 are REAL, not inflated

- **IncompleteDays 381** = 4 x 95 + 1. Neither the bootstrap (`_bootstrap` never increments the counter) nor dead tickers (no
  `acc` entry, so not counted) contribute. Per day:
  - 2020-03-09: 95. Every live symbol has 74-76 of 78 bars.
  - 2020-03-12: 95.
  - 2020-03-16: 95.
  - 2020-03-18: 95.
  - 2020-03-10: 1 (OXY's halt).
  - The four 95-days are the market-wide Level-1 **circuit-breaker halts** (15 minutes, so 2-4 five-minute bars are missing for every stock).
- **SkippedNoOpenBar 91** = 75 + 16:
  - 75 = 5 dead tickers x 15 sessions (CELG, which ended in Nov 2019, plus EMC, MON, PCLN, TWX).
  - 16 = live names with no 08:30 bar on 2020-03-16 (the halt came at the open: ALL, BK, BLK, CAT, CVS, CVX, F, FDX, GOOG, KMI, LLY, MET, NEE, RTN, SPG, USB).
- Counter definitions: IncompleteDays is accurate, so no change. SkippedNoOpenBar is still mostly dead tickers, as in round 1.
  An optional, clearer count would be "symbols with bars that day but no 08:30 bar", counted at `_roll_day`. Not required.

**NOTE for the skeptic/analyst (a spec consequence, not a code bug):** the "complete sessions only" rule (spec §3) drops every
circuit-breaker day from ATR14, AvgVol14 and the RV baseline. In March 2020 the four most volatile sessions are missing from ATR.
That makes stops tighter and sizes larger than a true 14-day ATR would, at the worst time. Separately, the scan found
**cross-sectional Alpaca data holes** that look like halts:
- 2021-10-25: about 55 symbols (AIG ... XOM, an alphabetical block) have ONLY the 08:30 bar. They can be ranked, but their
  entries can never fill (no later bars).
- 2022-01-26: 17 symbols (SLB, SO, SPG, T ... XOM) lack 14:00-14:55 CT, although the stocks traded. A position held in one of
  them becomes a halt carry and exits at the next day's open instead of the 14:55 close. Erratum 2 covers this by design.
- A real halt into the close: JNJ 2019-10-29 (bars stop at 14:30 CT).
None of these is a code defect. The orchestrator should know the build period contains them. Added to known_bugs.md as #45.

## Check 4: look-ahead / unguarded paths

- No new look-ahead. The new branches use only `s in bars` at t, the current clock (`is_last`) and past dates (`no_bar_days`).
- Unguarded paths:
  - P1 above.
  - A held symbol whose file ends within the last 5 sessions of a test is closed by the engine "end" rule at its stale last
    price, with no raise. This is negligible: 2016-2022 has no such case among live names.
  - No KeyError on `stop_px` other than P1. A fill is always seen on a bar where the symbol is present, so its stop is placed then.

## known_bugs.md (round 2; unchanged items keep the round-1 reasoning below, line numbers updated)

| # | Status | Reason (lines) |
|---|---|---|
| 1 | OK | Prices only from ctx. Import reads only the universe list and file existence (14-21). |
| 2 | OK | `at="close"` only for the last-bar exit (179). The halt-carry exit is next-open (173). |
| 3 | OK | 08:30 / 14:55 / 11:55 labels (24-32); OXY trace checked on raw UTC rows. |
| 4 | OK | `_stats` None under 14 sessions (121-122). |
| 5 | OK | Stats from banked previous sessions only (97-109, 117-132); bootstrap `d < today` (83). |
| 6 | PROBLEM | Exit logic runs every bar (156-184), but in P1 the halt-carry exit is cancelled and the position is left with no exit. |
| 7 | OK / N/A | Per-order 0.8E cap by design (221). |
| 8 | OK (fix must keep it) | The protective stop is only placed if none is pending (180). The P1 fix must not place a second market exit. |
| 9 | N/A | No target. |
| 10 | OK | Sizing from portfolio_value at 08:30 (212, 221). |
| 11 | N/A | No reversal. |
| 12 | OK | Survivorship risk is in the spec. |
| 13 | OK | Missing 08:30 bar is skipped and counted (196-198); incomplete day counted (109). |
| 14 | OK | No absolute price thresholds. |
| 15-17 | OK | Intraday set, no prints, Params line. |
| 18 | OK | Leverage is intended. |
| 19 | N/A | No scaling. |
| 20 | OK | Flat every night except halt carries, which accrue financing correctly in the engine. |
| 21 | OK / NOTE | Trims are possible on the morning after a halt carry (see notes). |
| 22 | N/A | Single leg. |
| 23 | NOTE | Same-bar rows are legitimate. |
| 24 | OK | As in round 1. |
| 25 | OK | Rule-based half days. |
| 26 | NOTE | Quad-witching RV. |
| 27 | N/A | No dollar volume. |
| 28 | NOTE | AMGN 2016-10-25. |
| 29 | OK | strict = build. |
| 30 / 31 | OK | Guards at 100-101, 114-115, 142-143. |
| 32 / 44 | OK | Gap clear (69-75, 87, 150). |
| 33 | N/A | No calendar substitution. |
| 34 | NOTE | Same-bar fill order is alphabetical. |
| 35 | N/A | Not a package strategy. |
| 36 | OK | `ctx.pending` is used side-filtered (180) and per-symbol for the cancel (183). |
| 37a-d | OK | No alignment window, latch or early return before the exit sweep. |
| 38a-c | N/A | As in round 1. |
| 39a-b | N/A / OK | As in round 1. |
| 40 | N/A | No named tail event. |
| 41a-b | OK | A held symbol with no bar is now handled by the spec'd rule and raises after more than 5 sessions (165-167, case (d)). Flat symbols are skipped and counted. |
| 42 | OK | Erratum 3. |
| 43 | N/A | maintenance_margin is off. |
| 44 | OK | Gap clear. |
| 45 (new) | NOTE | Cross-sectional data holes / circuit-breaker days (see Check 3). |

## Spec rule by rule (changes since round 1 only)
The Erratum 2 rules are OK except P1 (table in Check 1). All other rules are unchanged from round 1 and re-verified by the
OXY trace: entry trigger, fill-bar stop inactivity, 0.10 ATR stop from the trigger, 1% sizing.

## One-trade trace
See Check 2 (OXY 2020-03-10, through the halt; every number matches trades row ids 61,68).

## Housekeeping
The round-1 review is kept below. Its verdict line is reworded because `local_engine.py gauntlet` checks
`"VERDICT: PASS" in review.md` as a SUBSTRING anywhere in the file, not on the last line. An archived PASS would otherwise
unlock the gauntlet after a FAIL. Orchestrator: consider changing the engine gate to check the last non-empty line.

---

# Archive: round-1 review (pre-Erratum-2 code)

## 0107b code review (round 1): ORB on Stocks in Play, S&P 100, mechanical fixes to 0107

Reviewed: `strategy.py` (201 lines), `spec.md`, `lab/known_bugs.md` (items 1-44; the repeated numbers 37-41 are labelled
a/b/c/d in file order, as in the 0107 review), the FILL RULES / OPTIONAL MODELS header and the margin-call and `report()` edits in
`tools/local_engine.py`, and `tools/test_engine_models.py` (12/12 pass).
Evidence, all from data up to 2022-12-31. No gauntlet run and no performance numbers were read (only trade rows and mechanics).
- `diff` of 0107 and 0107b (`strategy.py`, `spec.md`, `freq_check.py`).
- Instrumented `run_one` for 2017-01-01..2017-06-30: order counts, placed notional, gross/equity, fill tags.
- Per-symbol, per-day scan of regular-session bars for all 100 symbols, 2016-2022.
- Synthetic tests: DOW gap clear (bootstrap path and live-roll path, plus a no-clear control) and a dropped bar while held.
- Scripts are in /tmp/claude-1000/s/752982250201/scratchpad/r0107b/.

**Short version:** each erratum is implemented exactly as written, and nothing else changed from 0107. The one-trade trace
matches to the cent. Every guard I tested fires. The engine edits are correct. Verdict: PASS. The NOTES below are for the
analyst and skeptic; none of them changes results.

## Errata: implemented exactly, nothing else changed

The `diff` against 0107 shows only these code changes:

| Erratum | Status | Lines |
|---|---|---|
| 1 Per-order cap `floor(min(0.01E/(0.10 ATR), 0.8E/trigger))`; the running 4x pending cap is removed | OK. `int()` of a positive float is floor. `equity` is read once at 08:30 (l.187). No pending-order accounting is left. | 40, 187, 194-196 |
| 2 `maintenance_margin` removed | OK. The engine dict matches spec §3 exactly. stats.json has no MarginCalls key (confirmed). | 41-42 |
| 3 The price > $5 and ATR > $0.50 filters are dropped | OK. The remaining test is `avg_vol < 1e6 or atr <= 0 or avg_fv <= 0`. The two `<= 0` checks only guard against division by zero and are not filters. A zero ATR over 14 sessions cannot happen for these names. | 181 |
| 4 Gap clear after > 10 calendar days, in the bootstrap and in the daily roll | OK. `_touch` runs for every pre-start day in the bootstrap (l.82) and on each symbol's first bar of each live day (l.145). That is after `_roll_day` has banked yesterday and before the 08:30 ranking. | 64-70, 82, 145 |
| 6 `report()` with the three counters | OK. The keys appear in stats.json: `IncompleteDays`, `SkippedNoOpenBar`, `ClearsAfterGap`. NOTE: spec §3 writes them in snake_case; the keys are CamelCase totals. Only the names differ. | 60-62 |
| 5 strict = build (#29) | Spec text only; nothing to code. | - |

Cosmetic, no fix needed:
- The docstring at l.2 still says "0107".
- Spec l.31 has a leftover sentence fragment.
- Spec §3 says the gap clear "handles PCLN". PCLN has no gap: its file simply ends on 2018-02-26.
- The freq_check change matches: the gap clear was added and the $5/ATR filters were removed.

## Findings: known_bugs.md

| # | Status | Reason (lines) |
|---|---|---|
| 1 | OK | Prices come only from `ctx` bars. Import-time file access (l.14-21) reads the universe list and checks file existence. It reads no prices. |
| 2 | OK | `at="close"` is used only for the last-bar exit (l.158), as spec §3/§5 authorise. Entries are stop orders, so they fill from the next bar. |
| 3 | OK | 08:30 is the opening-range bar. The last label is 14:55, or 11:55 on half days (l.24-32). Verified on raw bars. |
| 4 | OK | `_stats` returns None with fewer than 14 complete sessions (l.116). `warmup_bars=0` is correct because the bootstrap rebuilds about 40 sessions from the 60-day lookback. |
| 5 | OK | Stats come only from banked previous sessions. Today's bars go into `acc` and are banked only at the next day's roll (l.98-100). The bootstrap uses `d < today` (l.78). |
| 6 | OK | Exits and stops are swept for every held symbol on every bar, before any return (l.152-163). A held symbol with no bar raises (l.156). Synthetic test: dropping DIS 2017-01-03 08:40 while held raises `held DIS has no bar`. |
| 7 | OK / N/A | Pending entries are no longer counted, by design (erratum 1). The per-order 0.8E cap times at most 5 orders gives at most 4.0E at trigger prices. Measured in 2017 H1: maximum placed notional 3.9993E per day and 0.79999E per order. |
| 8 | OK | A protective stop is placed only if no opposite-side stop is pending (l.159). `ctx.close` cancels it (l.158). Leftover entries are cancelled on the last bar (l.162). |
| 9 | N/A | No target. |
| 10 | OK | Sized from `portfolio_value` at 08:30 (the book is flat, so this equals cash), in whole shares. Leverage is allowed by the spec. |
| 11 | N/A | One entry per symbol per day. No reversal is possible. |
| 12 | OK | Survivorship risk is stated in spec §2 and §7. |
| 13 | OK | A symbol missing at 08:30 is skipped and counted (l.173-175). A day with missing bars is excluded and counted (l.104). |
| 14 | OK | Erratum 3 removed all absolute price and ATR thresholds. The volume filter is in shares; split adjustment only loosens it in early years, and the spec accepts this. |
| 15 | OK | Intraday gauntlet set. |
| 16 | OK | No prints. |
| 17 | OK | The Params line shows dates, slippage and strict (seen in the 2017 H1 stats). |
| 18 | OK | Leverage is intended. `max_leverage` 4.0 is the backstop. |
| 19 | N/A | No scaling in or out. |
| 20 | N/A | The book is flat at every last regular bar. |
| 21 | OK | A gap through the trigger and slippage can push a fill a little above 0.8E. The engine trims it: 2 trims in 2017 H1 (MDLZ 1927 to 1860, MDT 807 to 805) and 1 in the Jan 2019 smoke run. |
| 22 | N/A | Single-leg trades. |
| 23 | NOTE | Entry Time == Exit Time can now only happen when an entry fills on the last bar and exits at that bar's close. 0 of 472 rows in 2017 H1. Such rows are legitimate and must not be dropped. |
| 24 | OK / NOTE | Same scan as 0107. All > 25% jumps are real except MON 2021-03-16 (ticker reuse; MON never passes the volume filter). |
| 25 | OK | `early_close_days` is rule-based, not a list. Sessions come from the data. |
| 26 | NOTE | The quad-witching RV spikes (30-46x) are expiry volume, not news. The spec lists this in §7. |
| 27 | N/A | No dollar volume. |
| 28 | NOTE | AMGN 2016-10-25 bad prints inflate its ATR from 2016-10-26 to 2016-11-14 (unseen period). The spec lists this. |
| 29 | OK | Spec §5/§6 now say strict = build and that strict is not evidence. |
| 30 / 31 | OK | `regular_hours_only` is set. First-label, last-label and after-last-bar guards are at l.95, 109, 137. The 14:55 close is an approximation of the MOC price. |
| 32 / 44 | OK | Gap clear (erratum 4). Scan of 2016-2022: the only session gaps > 10 calendar days are DOW (2017-08-31 to 2019-04-02, 579 days) and MON (2018-06-06 to 2021-03-16). Both are ticker reuse, so the clear causes no false resets. MON's 6-8 day gaps in 2021-2022 are below the threshold and are correctly not cleared. Synthetic tests: (i) with a 700-day lookback (bootstrap path) and (ii) a live run from 2017-08-01 (roll path), DOW on 2019-04-03 has `_stats` = None, 1 banked session and ClearsAfterGap = 1. In both, DOW is first eligible on 2019-04-23. Control with the clear disabled: stale Dow Chemical stats exist on 2019-04-03. **Correction to the 0107 review:** under the engine's 60-day lookback, Dow Chemical history could never have reached the build deque, because the lookback loads from 2018-11. The "15 days from 2019-04-03" figure came from a full-history scan. The clear is still correct and protects longer lookbacks and paper trading. In the gauntlet runs, ClearsAfterGap = 0 is the expected value. |
| 33 | N/A | No "next bar" calendar substitution. |
| 34 | NOTE | Fills on the same bar happen in alphabetical symbol order. With the 0.8E cap this only matters for the small trims under #21. |
| 35 | N/A | Not a package strategy. |
| 36 | OK | `ctx.pending` is used only for the side-filtered stop check (l.159). It no longer feeds sizing. |
| 37a-d | OK | No alignment window, latch or early return before the exit sweep. |
| 38a-c | N/A | No latch and no rebalancing book. Gross can drift above 4x after fills when prices move (shorts rallying), but no margin model is on, so this has no effect. The maximum gross/equity at any on_bar in 2017 H1 was 3.998 (2017-02-08 08:35). |
| 39a | N/A | Intraday. The bootstrap covers warmup. |
| 39b | OK | No adjusted-price thresholds remain. |
| 40 | N/A | No named tail event. |
| 41a-b | OK | A held symbol whose file ends raises (l.156). When flat, the symbol is skipped and counted (see question (a)). |
| 42 | OK | Fixed by erratum 3. |
| 43 | N/A | `maintenance_margin` is off. MarginCalls is absent from stats.json, as intended. |

## Spec rule by rule

| Rule | Status | Lines |
|---|---|---|
| Complete session = 78 / 42 bars; at least 14 prior complete sessions; gap clear > 10 days | OK | 27-28, 64-70, 83-89, 98-104, 116 |
| AvgVol14 >= 1M | OK | 127, 181 |
| ATR14 simple mean, TR from the previous close; used for stop and size only | OK. DIS 2017-01-03 recomputed independently: 1.0564 | 119-127 |
| RV >= 1.0, baseline excludes today | OK | 183-185 |
| Top 5 by RV, ties alphabetical (`(-rv, s)` sort); a doji is not replaced (the check comes after `[:5]`) | OK. The 2017-01-03 top 5 recomputed independently matches: MDT, USB, DD, DOW, DIS | 186-191 |
| Buy stop at the high / sell stop at the low of the 08:30 bar | OK | 192-199 |
| Entry lives until the last bar; at most one entry per day | OK | 162, 165 |
| Stop at trigger -/+ 0.10 ATR, placed on the first on_bar after the fill | OK | 159-160, 200 |
| Exit at the close of the last regular bar; stop cancelled | OK | 157-158 |
| Sizing with the 0.8E cap | OK | 196 |
| Engine attributes | OK, identical to spec | 41-42 |
| report() counters | OK (key names, see above) | 60-62 |

## Engine edits since the 0107 review

| Item | Status |
|---|---|
| E1 A margin call cancels ALL pending orders | Now documented in the header (l.33) and inline (l.373), with a unit test (`test_margin_call_cancels_all_pending`). OK. |
| E2 Positions with no bar are liquidated at `last_px` | l.374-377 sell every nonzero position at `last_px[s]`. `last_px` always exists for a held symbol, because a fill is always followed by the `last_px` update on the same bar. OK. NOTE: no unit test covers the no-bar case. Suggest a 2-symbol fake where one symbol skips the margin-call bar. Does not apply to 0107b (no margin model). |
| `report()` hook | l.407-409 copy `str(v)` into stats.json, with a unit test. Confirmed in a real run. OK. |
| Tests | `python tools/test_engine_models.py`: 12/12 OK. |

## The orchestrator's questions

**(a) SkippedNoOpenBar = 105 in Jan 2019 comes from dead tickers, not a bug.** Jan 2019 has 21 sessions, and 105 = 5 x 21
exactly. The five symbols have **no bars at all** that month:
- DOW: not listed until 2019-04-02.
- EMC: ends 2016-09-06.
- MON: ends 2018-06-06.
- PCLN: ends 2018-02-26.
- TWX: ends 2018-06-14.

No live symbol is missing its 08:30 bar in Jan 2019. Over all of 2016-2022, live symbols have:
- 08:30 missing while other bars exist: about 10 symbol-days in total (BLK 2, SPG 2, and 1 each for ABT, ALL, BK, CAT, CVS, CVX, EMR and others); every other such day is MON as a thin SPAC (287).
- Whole days missing inside their live span: AXP 1 and BIIB 1; all others are MON (794) and DOW (396, the gap).

Cross-checks:
- In 2017 H1 the counter is 125 = EMC x 125 sessions.
- IncompleteDays = 64 matches my scan exactly: PCLN 51 (thin before its rename), BLK 11, FDX 1, MCD 1.

Labels, the regular-hours filter and the lookback are fine. NOTE: the counter mixes dead tickers with real data gaps. Reading
it needs the per-symbol context above; splitting it per symbol in `report()` would help but is not required.

**(b) The cap arithmetic holds.**
- l.196 computes `int(min(0.01E/dist, 0.8E/trig))`, which is floor for positive values. E is fixed at 08:30.
- At trigger prices, the sum over at most 5 orders is <= 4.0E.
- 2017 H1, measured:
  - 4.79 orders per day (5 on 110 of 125 days), against about 1.48 in 0107;
  - maximum placed notional 3.9993E per day, 0.79999E per order;
  - maximum gross/equity at any on_bar 3.998.
- Fills above the trigger (a gap or slippage), or lower intraday equity after earlier stops, can exceed 4x by a hair. The
  engine's `max_leverage` trims those fills: 2 trims in 2017 H1, 1 in Jan 2019.
- No 1-25 share residuals remain. The smallest row in 2017 H1 is 189 shares.
- Fill tags: 472 entries; 399 protective stops plus 73 close exits = 472 exits. The 0.10 ATR stop is now the main exit, as the spec intends.

**(c) No look-ahead in `_touch` or `_bootstrap`.**
- `_touch(s, d)` uses only the date of a bar that already exists at t (the symbol's first bar today) and the date of its previous session.
- The clear runs after yesterday is banked and before the 08:30 ranking. It removes history; it never adds any.
- The bootstrap takes only `d < today` bars from `ctx.history` and calls `_touch` in date order.
- Today's bars enter `sessions` only at the next day's `_roll_day`.

## One-trade trace (2017-01-03 DIS, long; raw bars checked)

1. Signal bar 08:30 CT: o 97.77, h 98.83, l 97.68, c 98.80. The close is above the open, so the side is long.
   - RV = 965,262 / 14-session mean = 1.804, rank 5 of the top 5 (MDT 2.50, USB 2.04, DD 1.90, DOW 1.90, DIS 1.80).
   - ATR14 = 1.0564, recomputed independently.
2. Order at 08:30: buy stop at 98.83. Size = min(1,000/0.10564 = 9,466, 80,000/98.83 = 809.5), floored to **809** (the cap binds).
   stop_px = 98.83 - 0.10564 = 98.7244.
3. Fill on the 08:35 bar (o 98.80, h 98.84 >= 98.83): max(open, stop) = 98.83 x 1.0005 = **98.8794**. Matches trades.csv.
4. On_bar at 08:35 sees the position and places a sell stop of 809 at 98.7244, active from 08:40.
5. The 08:40 bar opens at 98.66, below the stop (a gap past it), so it fills at min(98.66, 98.7244) x 0.9995 = **98.6107**.
6. Recorded P&L: (98.610670 - 98.879415) x 809 = **-217.41**. Fees: 2 x 809 x 0.0035 = **5.66**. Both match the row.
7. Same day, MDT short: 1,451 = floor(80,000/55.13), filled at 55.1024 and stopped at 55.20 x 1.0005. USB, DD and DOW never
   touched their triggers in the 77 later bars, so they have no rows. That is correct.

## For the analyst and skeptic

- Do not count `strict`, because it equals `build` (#29).
- ClearsAfterGap = 0 is expected in every gauntlet test (see #32/#44).
- SkippedNoOpenBar is mostly dead tickers (about 5 per session in build).
- Risk per trade is often below 1R because the 0.8E cap binds on low-ATR names (DIS: 809 of 9,466 shares). Average R must be
  computed on actual risk (shares x 0.10 ATR), as spec §6 already says.
- AMGN bad print (#28), quad-witching RVs (#26), MON/DOW reuse (#32/#44, now handled).
- Margin calls are not modelled (spec §7).

No PROBLEM found. No new bug class, so known_bugs.md is unchanged.

Round-1 verdict: PASS (superseded by round 2 above; reworded so the engine's substring gate cannot read it)


Round-2 verdict: FAIL (P1; superseded by round 3 at the top of this file)

VERDICT: PASS
