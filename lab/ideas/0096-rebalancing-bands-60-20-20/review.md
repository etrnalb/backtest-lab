# 0096 code review (round 1)

Reviewed: `strategy.py` (61 lines) against `spec.md`, `lab/known_bugs.md` #1-36, and the FILL RULES / `Engine` in `tools/local_engine.py`.
Checks were done with instrumented engine runs (fills, cash, exposure, signal dates only) over build 2017-2022, unseen 2010-11..2016,
slip2 and delay1m. No performance numbers were looked at, and no 2023+ data was used.

## Verdict summary
One PROBLEM: line 53 uses `max(ctx.cash, 0.0)` where the spec says `ctx.cash`. That changes the cash cap. It never triggered in
2010-2022 (cash at the end of every bar was >= +2.35% of equity), but it is a different rule, and it only loosens the
leverage guard. Everything else matches the spec.

**Fix (line 53):** `cap = p["buffer"] * (ctx.cash + p["buffer"] * sell_notional)`. On line 55, clamp the scale:
`scale = max(0.0, min(1.0, cap / buy_notional)) if buy_notional > 0 else 1.0`. Do NOT change anything else: band, weights,
buffer and the event logic are pre-registered (see the note on event counts below).

## Known-bugs checklist

| # | Status | Reason (lines) |
|---|---|---|
| 1 | OK | Uses only `bars` (current bar) and `ctx.position/pending/cash/portfolio_value`. No file or global data (14-61). |
| 2 | OK | All orders `at="next_open"` (params line 12; used at 33, 57, 61). Spec §5: next open, all legs. |
| 3 | OK | Daily bars, no clock-time rules. |
| 4 | OK | No indicators. warmup_bars=5 as in spec (11). The engine warmup counts SPY's file index, so the first test bar is processed (confirmed: signals on 2010-11-01, 2017-01-03, 2017-02-01). |
| 5 | N/A | No windowed indicators. Weights are recomputed every bar from current shares and closes (37, 40). |
| 6 | OK | All three holdings are checked against the band on every processed bar without pending orders (37-41). SPY/TLT/GLD calendars are identical 2010-2022 (0 missing days), so no symbol is ever skipped. |
| 7 | N/A / OK | No slots. New orders are blocked while any of the three has a pending order (21). |
| 8 | OK | Line 21 blocks any new order while one is pending. No stops or targets exist. |
| 9 | N/A | No stop/target. |
| 10 | OK | Initial size = floor(0.97 x w x portfolio_value / close) (29-33). Whole shares, `qty > 0` filter. Max gross exposure measured at bar end: build 97.54%, unseen 98.11%, slip2 97.59%, delay1m 97.92%. |
| 11 | N/A | Long only. Sells are capped at shares - target, with target >= 0 (46-48), so a position can never flip. |
| 12 | N/A | ETFs only. |
| 13 | OK | Line 18 returns if any symbol is missing (none missing 2010-2022). |
| 14 | OK | No absolute price thresholds. Weights are ratios. |
| 15 | OK | Daily strategy with daily periods (build 2017-2022, unseen 2010-11..2016). |
| 16 | OK | No prints. |
| 17 | N/A here | Runner checks the `Params` line. |
| 18 | PROBLEM (minor, latent) | The cap structure matches the spec, BUT line 53 floors cash at 0 (`max(ctx.cash, 0.0)`). If cash were ever negative, the spec subtracts it and the code ignores it, which allows more buying than the spec. Measured end-of-bar cash min: build +3005 (3.00%), unseen +2349 (2.35%), slip2 2.95%, delay1m 2.83%, so it never bound in 2010-2022. Fix as above. |
| 19 | NOTE for analyst | Scaled book. Rows = rebalance trims plus the 3 end-of-test closes. Buys make no row. Entry Time, MAE/MFE and entry fees stay tied to the first fill (e.g. every build row has Entry Time 2017-01-04). PF/Trades are inflated and holding-time/MAE stats are meaningless. Judge on equity-curve gates as spec §6 says. |
| 20 | N/A | No MOC orders. |
| 21 | OK | The book is flat only on the first bar. Initial fills had positive cash after all three legs: 2017-01-04 +3005, 2010-11-02 +2349, 2017-02-02 +2820. Rebalances use cash plus 0.97-haircut sells x 0.97. No end-of-bar negative cash on any bar of any test. |
| 22 | NOTE for analyst | Multi-leg: one row per sold leg. A "rebalance package" = all rows sharing the same **Exit Time**, NOT Entry Time (see #38). Gate 5: drop the best package and keep the final end-of-test rows (spec §6.5). |
| 23 | N/A | No same-bar round trips. |
| 24 | N/A | ETFs. |
| 25 | N/A | No calendar. |
| 26 | N/A | No volume. |
| 27 | N/A | No volume. |
| 28 | N/A | No ranges. |
| 29 | NOTE | Market orders only, so `strict` == `build` and gate 4 "strict" is automatic and tells nothing. Only delay1m tests anything. |
| 30 | N/A | Daily. |
| 31 | N/A | Daily. |
| 32 | N/A | ETFs. |
| 33 | N/A | No calendar rule. |
| 34 | OK (ordering adjudicated below) | No leverage. 3% buffer on 1x ETFs. Sells are haircut. The engine fills in `symbols` order (SPY, TLT, GLD), so buys can fill before sells within a bar. That has no effect (see adjudication). |
| 35 | NOTE | Packages are not independent signals. Group by Exit Time (see #22/#38). |
| 36 | OK | Pending orders never feed sizing. Line 21 skips the bar if ANY order is pending, which is stricter than the spec's `o.qty > 0` filter and equivalent to it here: with no pending orders at all, pending buys = 0. Synthetic case (exit and new signal on the same bar) cannot arise because all orders come from one decision. |
| 37 | OK | Line 18 is a one-bar check (all three have a bar TODAY), not an N-bar window. A missing bar skips only that bar, and any pending order for the missing symbol stays queued and fills at its next bar (line 21 then waits). 0 mismatches 2010-2022. Worst case in holdout/paper is a 1-bar delay of the band check, so no fail-loud guard is needed. |

## Spec rule by rule

| Spec rule | Code | Status |
|---|---|---|
| Processed bar = all three have a bar | 18 | OK |
| First processed bar: floor(0.97 x w x PV / close), next open | 27-34 | OK |
| After that: only on bars with no pending orders in any of the three | 21 | OK |
| W_i on closes, holdings only (cash excluded) | 37, 40 | OK |
| Trigger max\|W_i - w_i\| >= 0.04 | 40 (`< band - 1e-12` -> return) | OK (epsilon adjudicated below) |
| V, target = floor(w_i V / close_i); sells of the excess | 37, 46-48, 56-57 | OK |
| Buys of the shortfall, total notional <= 0.97 x (ctx.cash + 0.97 x sell notional), pro rata | 51-55, 58-61 | **PROBLEM: `max(ctx.cash, 0.0)` at 53** |
| All orders next open | 12 | OK |
| No other trades, gross never > 100% | - | OK (max 98.11% at bar end) |
| Extra: `V <= 0` return (38-39) | guard | OK. Unreachable after the initial buy (targets stay > 0, so holdings never go to zero). It only prevents division by zero. |

## Adjudication of the coder's notes

1. **Buys filling before sells at the next open (intra-bar overdraw).** This happens, because `process_orders` runs per symbol in
   `symbols` order. The largest transient negative cash between fills within one bar was: build -1562 (2019-08-15), unseen
   -2810 (2011-08-09, about 2.8% of equity), slip2 -1627, delay1m -2310 (2020-03-06). It has **no effect on results**. The
   engine charges no interest and rejects nothing, and the equity curve, `portfolio_value` and the next signal only see the state
   after all fills of the bar. End-of-bar cash was never negative on any bar of any test. It does not break the spec's intent
   ("gross never > 100%" holds on every recorded bar) or #18/#21. #34 already records it as harmless. **Forward-tester note:** in
   a real cash account, send the sells first (or use a margin account) so the broker does not reject the buys.
2. **1e-12 band epsilon (line 40).** This is floating-point tolerance only. The closest any processed bar came to the band:
   0.039932 (2018-06-20, no trigger) and 0.040169 (2016-02-08, trigger). That is at least 6.8e-5 away from 0.04, far more than
   1e-12. No decision is affected. OK.
3. **`started` flag.** It is set on the Strategy instance. `run_one` builds a new `Engine` (and so a new Strategy instance, and the
   module is re-executed) for every test, so the flag resets per test, including delay1m (first bar 2017-02-01). It is set only
   on a bar where all three symbols have bars and nothing is pending, which matches "first processed bar of a test". OK.
4. **Empty-rebalance retry.** If the band triggers but no orders are placed, the next bar re-evaluates. That is literally what the
   spec says ("on every processed bar t"). It is also unreachable: the absolute deviations sum to zero, so max >= 0.04 means some
   asset is >= 2 pts overweight. That is >= ~$2,000 of a ~$100k book, which is at least several shares, so a sell is always
   placed. OK.

## Trade trace (build, first rebalance)
1. 2017-01-03 (first processed bar): PV 100,000. Initial buys SPY 300, TLT 215, GLD 175 (next_open).
2. 2017-01-04 open fills (prices include 5 bps slippage): SPY 193.81, TLT 90.08, GLD 111.06. Cash after the three legs is +3005.09.
3. 2018-07-09 close: SPY 300 x 245.437, TLT 215 x 95.285, GLD 175 x 119.15, so V = 114,968.65. Weights 0.6404 / 0.1782 / 0.1814 and max drift 0.04045 >= 0.04, so REBALANCE.
4. Targets floor(wV/close) = SPY 281, TLT 241, GLD 192, so: sell SPY 19, buy TLT 26, buy GLD 17. Cap = 0.97 x (3005.09 + 0.97 x 4663.3) = 7302.6, buy notional 4503 < cap, so scale = 1. (Hand-checked; matches the engine orders.)
5. 2018-07-10 open fills: SPY -19 @ 245.89 (cash 7674.62), TLT +26 @ 95.21 (5197.80), GLD +17 @ 118.89 (3175.66).
6. The SPY sell books one row at the running average cost (Entry Time 2017-01-04, Exit 2018-07-10, qty 19). The TLT/GLD buys make no row and re-average the cost. Confirmed in the 2017-H1 run: the end-of-test rows are (exit - avg) x qty, e.g. SPY (209.5294 - 193.911) x 300 = 4685.51, fees 0 (slippage is in the price).

## Facts for analyst / skeptic (mechanical, not performance)
- Rebalance events: build 11, unseen 7, slip2 11, delay1m 7 (event dates depend on the path, so delay1m differs from build).
  Spec gate 7 requires >= 8 in build AND unseen. This is reported as a fact only. The band is pre-registered, and changing it
  in the fix round would create a new idea id (0096b), not a fix.
- Group rows into rebalance packages by Exit Time. The 3 end-of-test rows (Exit = last bar) are mark-to-market, not a package of the strategy.
- `strict` == `build` (#29).

Round 1 verdict: FAIL

## Changes (round 2, coder)
- Line 53: `max(ctx.cash, 0.0)` -> `ctx.cash`.
- Line 55: `scale = max(0.0, min(1.0, cap / buy_notional)) if buy_notional > 0 else 1.0`.
- Nothing else changed. Not re-run (no shell).

# 0096 code review (round 2)

Scope: the coder says only lines 53 and 55 changed. Checked against `spec.md`, `lab/known_bugs.md` #1-40 and the engine FILL RULES.
No performance numbers were looked at and no 2023+ data was used. Every run ends 2022-12-31, and the script checked that the last
curve bar is in 2022 or earlier.

## What changed
- The file is still 61 lines, and every line reference in the round-1 tables still points at the same code.
- I rebuilt the round-1 file by putting `max(ctx.cash, 0.0)` back at line 53 and `min(1.0, cap / buy_notional)` back at line 55.
  `diff` against the current file shows only lines 53 and 55. Line 53 now reads
  `cap = p["buffer"] * (ctx.cash + p["buffer"] * sell_notional)`, which is the spec formula word for word.
  Line 55 now reads `scale = max(0.0, min(1.0, cap / buy_notional)) if buy_notional > 0 else 1.0`.

## Results the same where cash stayed positive (instrumented engine, old vs new)
For each window I compared every placed order (date, symbol, qty, tag), every trades row, and the equity curve.

| Test | Orders | Same orders | Same trades rows | Same equity curve | Rebalance events | Min cash/equity seen in on_bar |
|---|---|---|---|---|---|---|
| build | 36 | yes | yes | yes | 11 | +2.46% |
| unseen | 24 | yes | yes | yes | 7 | +1.89% |
| slip2 | 36 | yes | yes | yes | 11 | +2.41% |
| strict | 36 | yes | yes | yes | 11 | +2.46% |
| delay1m | 24 | yes | yes | yes | 7 | +2.08% |

Cash was positive on every bar, so `max(cash, 0)` never did anything and the fix has no effect on 2010-2022. The event counts
match round 1. The round-1 "2.35%" was dollar cash over the $100k starting capital. The column above divides by current equity
instead, so the numbers differ slightly. Both show cash stayed positive.

## Synthetic negative-cash case (scratch harness, holdings 700/150/150 at $100 so SPY is 70% and the band triggers)
Expected: sell 100 SPY (sell notional 10,000). Shortfall: buy 50 TLT + 50 GLD (buy notional 10,000).

| ctx.cash | cap = 0.97(cash + 0.97 x 10,000) | Orders sent |
|---|---|---|
| +3,000 | 12,319 | SPY -100, TLT +50, GLD +50 (scale 1) |
| 0 | 9,409 | SPY -100, TLT +47, GLD +47 |
| -2,000 | 7,469 | SPY -100, TLT +37, GLD +37 (the old code would have used cash = 0 and bought 47/47) |
| -9,409 | 282 | SPY -100, TLT +1, GLD +1 (200 <= 282) |
| -9,500 | 194 | SPY -100 only |
| -50,000 | -39,091 | SPY -100 only (scale clamped to 0, no negative or flipped buy) |

Negative cash now lowers the buy cap as the spec requires. When the cap is at or below 0, buys scale to 0 and the sells are
still sent. The total buy notional stays at or below the cap in every case.

## Known-bugs checklist (round 2)
- #1-17, #19-37: no change from round 1, and the code outside lines 53/55 is the same, so the round-1 statuses still apply.
- #18: **OK now.** Line 53 uses the spec cap with raw `ctx.cash`. Line 55 clamps scale to [0, 1].
- #21, #34, #36: OK as in round 1. Buys are capped by cash plus haircut sells. Fill order within a bar is harmless here.
  Line 21 skips any bar with a pending order.
- #38: NOTE for the analyst (from round 1). Group rows into packages by Exit Time. The 3 end-of-test rows are mark-to-market,
  not a package.
- #39: N/A for the code, NOTE for the forward-tester. Band weights here use adjusted closes. Live quotes are unadjusted, and
  dividends (TLT monthly, SPY quarterly) arrive as cash, so live weights drift a little from the backtest's (about 0.5 pt a year
  on TLT's weight at a ~2-3% yield). Compute live weights from total-return (adjusted) prices so they match the backtest.
- #40: N/A. The spec names no single-bar tail event. "2022: TLT and SPY fell together" is a multi-month period, and the book
  is always invested, so it holds every bar.

## Spec rule by rule
Same as round 1 except: "Buys of the shortfall, total notional <= 0.97 x (ctx.cash + 0.97 x sell notional), pro rata" (lines 51-55, 58-61)
is now **OK**. No missing, changed or extra rules.

## Trade trace
Orders, trades rows and the equity curve are identical to round 1 on build, so the round-1 trace (first rebalance signal 2018-07-09:
sell 19 SPY, buy 26 TLT, buy 17 GLD, filled 2018-07-10 open, SPY row booked at running average cost) is still exact. In that trace
the cap was 7,302.6 and the buy notional 4,503, so scale is 1 under both the old and new formula.

## Facts for analyst / skeptic (unchanged)
Rebalance events: build 11, unseen 7 (spec gate 7 needs >= 8 in each). Reported only as a mechanical fact. The band is
pre-registered. `strict` == `build` (#29).

VERDICT: PASS
