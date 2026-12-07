# 0099 — code review (round 1)

Reviewed: `strategy.py` (76 lines) against `spec.md`, `lab/known_bugs.md` #1-36, and the FILL RULES in `tools/local_engine.py`.
Data checks used only 2010-2022 bars (nothing from 2023 on). No performance numbers were looked at except the single
2017 H1 trace row below.

## Adjudication of the questions asked

| # | Question | Finding | Status |
|---|---|---|---|
| A | First processed bar buys SPY without a signal check (l.32-37) | The spec says both "Evaluate on the first processed bar of each ISO week" and "At the first processed bar of the test: buy SPY with 0.97 x cash". The code runs only the second and then `return`s. Because `last_week` is already set (l.29), the bar after it is never "first of week", so the **whole first ISO week is not evaluated**. This happens in a real test: the unseen test's first processed bar is Mon 2010-11-01 (ISO 2010-W44), and there ratio/M = 0.964 < 0.98, so the spec's rule says switch to GLD. The code holds SPY until the next check on 2010-11-08. Build (2017-01-03, ratio/M 1.154) and delay1m (2017-02-01, 1.093) are not affected. Read literally, the spec contradicts itself on bar 1: buying SPY with 0.97 x cash AND switching to GLD gives about 194% gross. So the coder picked one reading, and that reading changes the unseen result. | **PROBLEM** |
| B | Week check is skipped while an order is pending (l.28-29 then l.48) | `last_week` is updated before the pending guard, so if an order were pending on the week's first bar, that week's check would be lost instead of moved to a later bar. In practice this can't happen: a processed bar needs both SPY and GLD bars at `t`, and `process_orders` runs before `on_bar`, so every next_open order placed earlier has filled by then. Instrumented 2017 H1 and synthetic runs found `ctx.pending()` empty on every `on_bar`. Optional hardening: move l.29 below the pending guard. | OK (unreachable) |
| C | A zero-qty buy still flips the state (l.74-76) | If `qty == 0`, the old ETF is sold, the state flips and the book stays flat until the next switch. The #6 mismatch check doesn't catch this because nothing is held. This needs cash + proceeds < 1 share (about $100-$400), which can't happen at $100k (equity would have to fall more than 99%). The same applies to l.35 (initial qty 0 leaves state SPY and no position). Optional: `raise` if qty == 0. | OK (unreachable) |
| D | Ratio mean over 150 ratios, aligned by the 155-date check (l.23-24, 52-58) | The last 155 SPY and GLD dates are confirmed equal, so the last 150 closes of each line up date by date. The ratio is computed per date, the mean covers 150 ratios ending at t (t included), r = ratio_t, and the comparisons `<` and `>` against (1 -/+ 0.02) x M match the spec. The SPY and GLD files have identical date sets for 2010-01-04..2022-12-30 (3272 bars each, no one-sided dates), so the 155-bar freeze never triggers in build/unseen. If a date ever diverged, processing would stop for 155 bars with the position held. The spec requires that behaviour, so it is not a code bug; forward-tester note. | OK |
| E | Switch sizing: proceeds estimate and gap risk vs the 0.97 buffers (l.69-75, l.34) | The formula is exactly the spec's: `floor(0.97*(cash + 0.97*qty_old*close_old)/close_new)`. With residual cash C (as a fraction of equity), cash after the fills = C + (1-C)(1+g_old)(1-s) - 0.97(C+0.97(1-C))(1+g_new)(1+s). That goes negative only with about a 3% combined adverse gap (old ETF gaps down plus new ETF gaps up), or about a 3% up-gap on the initial SPY buy. I reimplemented the signal independently for every buy-fill day in unseen, build and delay1m (2010-11-02..2022-12-20) at 5 and 10 bps, with C in {0, 3, 6, 10}%. Lowest cash after a fill: **+2.2% of equity** (unseen), +2.7% (build), +2.9% (delay1m). Largest adverse gap on a switch-fill day: about 1.5% (SPY to GLD, filled 2022-01-25). Initial-buy SPY gaps: 2010-11-02, 2017-01-04 (+0.17%) and 2017-02-02, all small. Same-bar fill order is SPY then GLD (#34): on GLD to SPY switches cash goes negative briefly inside the bar (synthetic run: -$82k) and is positive once the GLD sell fills. That is harmless because the engine doesn't check cash (#18). Structural risk: a fill on a Brexit-type day (2016-06-24: SPY -3.4% / GLD +5.4%) would leave about 2.7% negative cash until the next switch. That didn't happen in 2010-2022. | OK (note for skeptic) |

## known_bugs.md checklist

| # | Status | Reason (lines) |
|---|---|---|
| 1 | OK | Only `ctx.history/closes`, `bars`, `ctx.cash/position/pending`; no file or global data (l.21-71). |
| 2 | OK | All orders use `p["fill"]="next_open"` (l.12, 36, 44, 73, 75); the spec says next open both ways. |
| 3 | OK | Daily bars use the 15:00 CT label; the ISO week comes from `t` (l.27); no clock-time rule. |
| 4 | OK | `len(...) < 155` (l.24) and `< n` (l.54) checked; `warmup_bars=155`; the unseen start has SPY index 209. |
| 5 | OK | The ratio window is rebuilt from `ctx.closes` on every evaluation, ending at t (l.53-58); nothing cached. |
| 6 | OK | The mismatch check runs on every processed bar (l.40-47); a position always matches the state, and the weekly rule is the spec's exit. Caveat: the 155-bar freeze if dates diverge (spec-mandated, see D). |
| 7 | OK | One position; the buy is sized from cash plus the estimated proceeds of its own same-bar sell; no other orders can be pending (B). |
| 8 | OK | One `ctx.close` per held symbol, guarded by `not ctx.pending()` (l.41); `close` cancels existing orders. |
| 9 | N/A | No stops or targets. |
| 10 | OK | Spec-defined cash-based sizing, whole shares, `qty > 0` (l.34-35, 71-75); exposure checked in E. |
| 11 | N/A | Long only. |
| 12 | N/A | ETFs only. |
| 13 | OK | Missing `SPY`/`GLD` in `bars` returns early (l.21-22); both have data from 2010-01-04. |
| 14 | OK | Rules are relative (ratio vs its own mean); no absolute price levels. |
| 15 | OK | Daily, Yahoo 2010+, standard daily gauntlet periods. |
| 16 | OK | No prints. |
| 17 | OK | Engine-generated; not affected by the strategy. |
| 18 | OK | See E: cash stays at least +2.2% after every fill in the tests that will run; only negative briefly inside a GLD to SPY bar (fill order). |
| 19 | N/A / note | No partial sells or adds; each holding is one row. Note for analyst: the FIRST row is the unconditional initial SPY buy (not a signal trade), and the LAST row is the end-of-test mark-to-market. Both can be among the largest rows, so judge "without best trade" with that in mind. |
| 20 | N/A | No MOC orders. |
| 21 | OK | Gaps on actual buy-fill days checked (E): max about 1.5% combined adverse vs about 3% capacity. |
| 22 | N/A / note | A switch is two legs, but they are separate holdings (old one closes, new one opens): one row per holding, not a hedged package. |
| 23 | N/A | No same-bar round trips. |
| 24 | OK | ETFs; largest SPY/GLD open gaps 2010-2022 are about 10% (2020) and about 5.5%, real moves; no artifacts above 25%. |
| 25 | N/A | No hard-coded calendar. |
| 26 | N/A | No volume rules. |
| 27 | N/A | No dollar volume. |
| 28 | N/A | No range-based indicators. |
| 29 | Note | Market orders only, so **`strict` = `build`**. Gate 4 "strict" is automatic and is not evidence; only delay1m tests anything. |
| 30 | N/A | Daily. |
| 31 | N/A | Daily. |
| 32 | N/A | ETFs. |
| 33 | OK | "First processed bar of the ISO week" is known at that bar's close (no t+1 needed, no holiday list). A week with no processed bar is simply skipped, which matches the spec. |
| 34 | OK | Unlevered ETFs; proceeds are haircut 3% and the buy is cut 3%; fill order SPY then GLD only affects intra-bar cash (E). |
| 35 | N/A | One package at a time. |
| 36 | OK | `ctx.pending()` is used only as an "any order open" guard (l.41, 48), never for sizing or slot counts. |

## Spec rule-by-rule

| Spec rule | Code | Status |
|---|---|---|
| Processed bar = both bars present and last 155 dates match | l.21-25 | OK |
| Evaluate on the first processed bar of each ISO week | l.27-29, 48; **skipped for the test's first week** (l.37 `return`) | **PROBLEM (A)** |
| Ratio, M over 150 ratios ending at t | l.52-58 | OK |
| State starts SPY; hysteresis 0.98 / 1.02 | l.33, 60-64 | OK |
| Switch: market sell old + market buy new at next open, spec qty formula | l.68-76 | OK |
| First processed bar: buy SPY with 0.97 x cash | l.32-37 | OK in itself; conflicts with the evaluation rule (A) |
| Max 1 position, gross <= 100% | l.39-47, E | OK (not breached in 2010-2022) |
| Held ETF checked every bar (#6) | l.39-47 | OK |
| Extra rules not in spec | none found | OK |

## Trade trace (engine run 2017-01-01..2017-06-30, summary output sent to /dev/null)

1. Signal bar Tue 2017-01-03 (first processed bar of the test, ISO 2017-W01): state None, so state = SPY; qty = floor(0.97 x 100000 / 193.4877) = 501; `buy SPY 501 next_open` (l.34-36).
2. Fill bar Wed 2017-01-04: SPY open 193.8141 x (1 + 5 bps) = 193.9110; cash 100000 - 501 x 193.911 = 2850.59 (fully invested about 97%, cash positive).
3. 2017-01-04..06-30: `ctx.pending()` was empty on every `on_bar`; no weekly check met ratio < 0.98 x M, so no switch (my independent reimplementation agrees: the first switch signal comes after June).
4. Exit: end of test 2017-06-30; the engine closes 501 at the last close 209.6342 x (1 - 5 bps) = 209.5294.
5. Recorded row: Entry 2017-01-04, Exit 2017-06-30, Buy 501 @ 193.911 to 209.5294, P&L = (209.5294 - 193.911) x 501 = 7824.81, matching trades row. Order ids 1,2.
6. Switch path (synthetic data, engine `DATA_LOADER`): SPY to GLD signal on a Monday, sell 970 SPY and buy floor(0.97 x (2951.5 + 0.97 x 970 x 92.5)/50) = 1745 GLD, both filled at the next open. Cash after both fills +3883.74. The reverse switch fills SPY before GLD (intra-bar cash -81959, then +5247 after the GLD sell).

## Required fix

- **l.32-37 (A):** the first processed bar must also run the weekly evaluation, because it is the first processed bar of its ISO week. Suggested code: set `self.state = "SPY"`, compute the ratio and M (l.52-58) in the same bar, and if `r < 0.98*M` set `self.state = "GLD"` and buy GLD with `floor(0.97*cash/close_GLD)` instead of SPY. Otherwise buy SPY as now. Exactly one buy, so gross stays at or below 100%. Alternatively, before any run, the idea-agent may resolve the contradiction in spec.md by stating explicitly that "the first processed bar buys SPY unconditionally; the first evaluation is the next ISO week". This is a pre-registration clarification made without seeing any results, so it must be recorded in the spec and journal. Either way, code and spec must agree on the 2010-11-01 case.

Optional hardening (not required for PASS): move `self.last_week = week` (l.29) below the pending guard; `raise` if a computed qty is 0 (l.35, l.74).

Round 1 verdict: FAIL

## Changes (round 2, coder)

- First processed bar: state = SPY, the weekly ratio check runs in the same bar (new helper `_signal`); if it says switch, the single buy is GLD with floor(0.97*cash/close_GLD), else SPY. One buy only.
- `last_week` is now updated only after the pending guard, so a pending order cannot consume a week.
- RuntimeError if the initial or switch share count is 0 (the buys are no longer silently skipped).
- After warmup, if a position is held and the date-alignment check rejects a bar, raise RuntimeError instead of returning.
- Switch logic and sizing formulas are unchanged. No shell, so no smoke test was run.

# Code review (round 2)

Reviewed: `strategy.py` (89 lines), `spec.md`, `lab/known_bugs.md` (all items, including the "Added by reviewer" entries through
the 0105 short-book note), and the engine FILL RULES. I used only 2010-2022 bars and looked at no performance numbers. The
only P&L values shown are the trace rows below, from short windows.
The scripts are in the scratchpad (instrumented engine: logs every `place`/`fill`, and asserts `ctx.pending()` is empty at every `on_bar`).

## Round 1 items re-checked

| Item | Finding | Status |
|---|---|---|
| A: first bar runs the weekly check | l.35-45: state = SPY, `_signal` runs in the same bar, and exactly one buy of `floor(0.97*cash/close)` goes to GLD or SPY. `last_week` is set on that bar (l.37), so the rest of that ISO week is not re-evaluated. Instrumented runs: **unseen 2010-11-01** (Mon, ISO 2010-W44, ratio/M 0.9644 < 0.98) places `buy GLD 735 next_open`, tag `initial GLD`; no SPY order. **Build 2017-01-03** (ratio/M 1.1538) places `buy SPY 501`. **delay1m 2017-02-01** (Wed, ISO W05, first processed bar of that week inside the test; ratio/M 1.0933) places `buy SPY 496`. One order each. | OK (fixed) |
| B: pending order consumes the week | `last_week` is now set at l.58, after the pending guard. Still unreachable in practice: the assert found `ctx.pending()` empty at every `on_bar` in 2010-2022. | OK |
| C: zero-qty buy | l.42-43 and l.70-71 raise. Note: at l.70 the `ctx.close(old)` order is already placed before the raise. That doesn't matter because the run aborts. | OK |
| Switch sizing unchanged | l.64-73 match the round-1 code and the spec formula exactly. Checked by hand on 2010-12-20: cash 2607.93, proceeds 0.97×735×135.11, gives floor(0.97×98932.6/94.5799) = 1014 SPY, which matches the order. | OK |
| Look-ahead | `_signal` uses only `ctx.closes(sym,150)`, which ends at t (engine cursor). All orders are `next_open`. | OK |
| Signal vs independent reimplementation | I recomputed the full state machine from the raw files (first processed bar of each ISO week, hysteresis, initial-bar check) for unseen, build and delay1m at 5 and 10 bps. The engine's buy list (date, symbol) **matches exactly** in all 6 runs (10, 16 and 16 buys). No RuntimeError in any real window. | OK |
| Cash (#18/#21/#34) | End-of-day cash after fills was never negative in any of the 6 runs (minimum about +$2.6k). It goes negative only inside a GLD->SPY switch bar, because of fill order (SPY fills first), which is the known harmless case. | OK |

## New finding

| # | Finding | Status |
|---|---|---|
| F | **The fail-loud guard can be bypassed when one symbol's file stops (stale or truncated tail).** l.21-22 `if "SPY" not in bars or "GLD" not in bars: return` runs BEFORE the new alignment raise (l.24-27), and it is silent even when a position is held. A single missing bar inside the data is caught on the next bar: synthetic tests with GLD 2018-06-13 dropped, SPY 2018-06-13 dropped, GLD 2010-11-03 dropped, or an extra GLD bar on Sat 2018-06-16 all raise `date alignment check failed ... while a position is held` one bar later. **But if one file just ends early** (for example, `data.py update` refreshes SPY but GLD's download fails or is stale), every later bar takes the l.21 `return`. Synthetic run with the GLD file ending 2018-06-13 and SPY held: **no error, no weekly check and no exit logic until 2018-12-31** (6.5 months). Truncating the SPY file instead does the same (the engine keeps iterating on GLD's dates). That breaks #6 silently, in exactly the holdout/paper setting #37 warns about. The real 2010-2022 files have identical date sets (3272 = 3272), so a raise here never fires falsely in build or unseen. | **PROBLEM** |

## known_bugs.md checklist (round 2 changes only; every other item is as in the round-1 table above)

| # | Status | Reason (lines) |
|---|---|---|
| 1, 2, 4, 5 | OK | Only `ctx`/`bars` are used. All orders are next_open. 155-bar and 150-bar length checks at l.24 and l.80. Window rebuilt on every call (l.79-84). |
| 6 | **PROBLEM** | See F: l.21-22 can skip every bar with a position held and no error. |
| 7, 8, 10 | OK | One buy per signal bar. The mismatch close is guarded by `not ctx.pending()` (l.49). qty > 0 is enforced (l.42, l.70). |
| 18, 21, 34 | OK | See the cash row above. |
| 29 | Note | Market orders only, so `strict` = `build` (gate 4 strict is automatic). |
| 36 | OK | `pending()` is used only as an "any order open" guard (l.49, l.56). |
| 37 (0095/0101/0104 entries) | **PROBLEM** | The date mismatch now raises while held (l.26-27). A missing symbol at t (l.21) is still a silent skip (F). |
| 37 (0099 entry: initial block swallows first evaluation) | OK | Fixed. Checked for all three gauntlet start dates (above). |
| 39 (0097 warm-up) | OK | warmup 155. The first processed bar is the test start in unseen (2010-11-01, SPY index 209), build (2017-01-03) and delay1m (2017-02-01). No forced-cash span. |
| 19, 22 | Note for analyst | Unchanged from round 1. One row per holding. The FIRST row is now the initial position (GLD in unseen, SPY in build), and the LAST row is end-of-test mark-to-market. |

## Spec rule-by-rule (round 2)

| Spec rule | Code | Status |
|---|---|---|
| Processed bar = both bars present and the last 155 dates match | l.21-28 | OK as a filter. Fail-loud is incomplete (F). |
| Evaluate on the first processed bar of each ISO week, including the test's first bar | l.30-45, 56-58 | OK |
| Ratio_t and M over 150 ratios ending at t; hysteresis 0.98/1.02 | l.75-89 | OK (independent match) |
| State starts SPY; first bar buys with 0.97 × cash (GLD if the first check switches) | l.35-45 | OK. This is the single-buy reading of the spec suggested in round 1. The spec text should note it (forward-tester/journal; no rule change). |
| Switch: sell old and buy new at next open, spec qty formula | l.64-73 | OK |
| Max 1 position, gross ≤ 100%, held ETF checked every bar | l.47-54 | OK, except the F bypass |
| Extra rules not in spec | Raises on qty 0 and on misalignment while held | OK (fail-loud only) |

## Trade trace (instrumented engine, unseen start window 2010-11-01..2010-12-31, plus 2017 H1)

1. Signal bar Mon 2010-11-01, the test's first processed bar (ISO W44). State None becomes SPY. `_signal`: ratio/M = 0.9644 < 0.98, so the state becomes GLD. qty = floor(0.97×100000/131.92) = 735, giving `buy GLD 735 next_open` (l.38-44).
2. Fill Tue 2010-11-02 at GLD open 132.44 × 1.0005 = 132.5062. Cash 2607.93.
3. Weekly checks hold GLD until Mon 2010-12-20 (ratio > 1.02×M; matches the independent reimplementation). The code then places `close GLD -735` and `buy SPY 1014` (sizing checked above).
4. Fill Tue 2010-12-21: SPY first, 94.8759 × 1.0005 = 94.9233 (intra-bar cash -93644), then GLD 135.17 × 0.9995 = 135.1024. Cash after both fills: +5655.94.
5. Recorded GLD row: entry 2010-11-02 @ 132.5062, exit 2010-12-21 @ 135.1024, 735 shares, P&L = 2.5962 × 735 = 1908.20. This matches the engine row (ids 1,2). The SPY row (ids 3,4) is the end-of-window close on 2010-12-31.
6. 2017 H1 (unchanged from round 1): `buy SPY 501` on 2017-01-03, filled 2017-01-04 @ 193.911, closed at the end of the window @ 209.5294, P&L 7824.81 (ids 1,2).

## Required fix

- **l.21-22 (F):** do not return silently when a symbol is missing while a position is held. For example:
  ```python
  if "SPY" not in bars or "GLD" not in bars:
      if ctx.positions():
          raise RuntimeError(f"0099: SPY or GLD has no bar at {t} while a position is held")
      return
  ```
  On real data this never fires (the SPY and GLD date sets are identical for 2010-2022). It makes the stale-file case fail loudly, as the l.26-27 guard already does for mismatches. Nothing else needs to change.

Round 2 verdict: FAIL

# Code review (round 3, final)

Reviewed: `strategy.py` (92 lines) again, plus `spec.md` and `lab/known_bugs.md` including both #41 entries. Data used: only 2010-2022 bars,
with the files cut at 2022-12-31 inside the test script. No performance numbers were looked at; I compared only trade lists and equity curves
for equality.
To build the round-2 reference, I copied the current file and reverted only l.21-24 to the old silent `return`
(scratchpad `r0099r3/old/strategy.py`). The `diff` against it shows nothing else changed.

## Round 2 item re-checked

| Item | Finding | Status |
|---|---|---|
| F / #41 (missing symbol bypasses the fail-loud guard) | l.21-24: `if "SPY" not in bars or "GLD" not in bars:` now raises `RuntimeError` when `ctx.positions()` is non-empty, else returns. The edit landed exactly as asked. | OK (fixed) |
| Synthetic: GLD file cut at 2017-06-13, SPY held | Raises `0099: SPY or GLD has no bar at 2017-06-14 ... while a position is held` on the first missing bar. The round-2 code ran silently to 2017-12-29. | OK |
| Synthetic: SPY file cut at 2017-06-13, SPY held | Same raise on 2017-06-14 (the engine keeps iterating on GLD's dates). Round-2 code: silent. | OK |
| Synthetic: GLD or SPY file cut at 2010-11-15, GLD held (unseen start) | Raises on 2010-11-16 in both cases. | OK |
| Synthetic: GLD ends before the test start (flat, nothing held) | No raise, no orders, no trades. That is the intended "flat, return" path. | OK |
| No false raise on real windows | build, unseen (2010-11-01..2016-12-31), slip2, strict, delay1m (2017-02-01): no RuntimeError in any of them. | OK |
| Trades identical to round 2 | For all 5 windows, `eng.trades` **and** the full equity curve are identical to the round-2 reference (rows: 16, 10, 16, 16, 16). | OK |
| Rest unchanged | Only l.21-24 differ from the round-2 logic. Signal, sizing, initial-bar check and week latch are as passed in round 2 (independent reimplementation match, cash checks). | OK |

## known_bugs.md checklist (round 3 changes only; every other item is as in rounds 1-2)

| # | Status | Reason (lines) |
|---|---|---|
| 6 | OK | The silent skip with a position held is closed: l.22-23 (missing symbol) and l.28-29 (misalignment) both raise while held. |
| 37 (alignment-guard entries) | OK | Both skip paths fail loud while held (l.22-23, l.28-29). |
| 41 (missing symbol bypass, 0099 entry) | OK | Fixed. The truncation test for each signal symbol raises on the first missing bar. |
| 41 (silent "when flat" before the first entry, 0100 entry) | OK / note | Synthetic test: dropping one GLD or SPY bar on 2016-12-15 (before the build start) gives no raise and moves the first buy from 2017-01-04 to 2017-08-01. The spec requires this freeze ("last 155 bars share dates"). It cannot happen in any gauntlet window because the SPY and GLD date sets for 2010-2022 are identical (3272 = 3272), and the trades match the round-2 reference. The round-2 fix asked for the held-only form, so the 0095 rule ("an unconditional fix was asked for") does not apply. **Forward-tester: before day 1 of paper trading, assert that the last 155 SPY and GLD dates match. If the strategy is flat on any day after day 1, treat it as a data error and halt.** |
| 1-5, 7-36, 38-40 | OK / N/A / note | No change since round 2 (see the round-1 and round-2 tables). Note #29 still applies: `strict` = `build`. |

## Spec rule-by-rule (round 3)

Unchanged from round 2, except: "Processed bar = both bars present and the last 155 dates match" (l.21-30) is now **OK**, and it fails loud
on both skip paths while a position is held. No missing, different or extra trading rules; the raises are fail-loud only.

## Trade trace

The round-2 trace is still valid. The trades and equity curves are byte-identical to round 2 for all five windows, so the unseen-start trace
(buy GLD 735 on Mon 2010-11-01, filled 2010-11-02 @ 132.5062, switched on 2010-12-20 to SPY 1014, GLD row P&L 1908.20, ids 1,2) and the
2017 H1 trace (SPY 501 @ 193.911 to 209.5294, ids 1,2) carry over unchanged.

## Notes for later agents

- Analyst: the first row is the initial position (GLD in unseen, SPY in build), and the last row is the end-of-test mark-to-market (#19/#22).
- Gauntlet: `strict` = `build` (market orders only, #29); only delay1m tests start sensitivity.
- Forward-tester: the pre-day-1 alignment assert above. A RuntimeError from l.23 or l.29 in paper trading means stale or misaligned data;
  fix the data before doing anything else.

VERDICT: PASS
