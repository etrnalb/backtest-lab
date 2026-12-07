# 0094 review: gold-dollar double confirmation (round 1)

Reviewed: spec.md, strategy.py (50 lines), lab/known_bugs.md #1-36, FILL RULES in tools/local_engine.py.
Data: lab/data/1Day/UUP.csv, GLD.csv and SPY.csv are all saved. Through 2022-12-31 each has 3272 bars, from 2010-01-04 to
2022-12-30, with identical date sets, no duplicates, sorted, and no bad OHLC or zero-volume bars. No 2023+ data or performance
numbers were looked at.

## Known-bugs checklist

| # | Status | Reason (lines) |
|---|---|---|
| 1 | OK | Only `ctx.history` and `bars` are used (L21, L29-32). No file or global data. |
| 2 | OK | `fill="next_open"` (L11) is used for entry (L50) and exit (L42). The spec says next open both ways. |
| 3 | OK | Daily bars only, labelled 15:00 CT. No clock rule. |
| 4 | OK | `len(h) < n+5` returns (L22), so a full 105-bar window is required. The means use exactly 100 closes ending at t (L29-31). Engine warmup 105 on the SPY cursor (L10). |
| 5 | OK | sG and sU are recomputed every bar from `ctx.history` (L21, L29-31). No cache. |
| 6 | **PROBLEM** | Latent. While held, any bar where a symbol is missing (L18) or the 105-bar dates differ (L25) returns before the exit check (L39-43). One missing GLD/UUP bar therefore freezes exit logic for about 105 bars (~5 months). Synthetic test: UUP missing 1 bar, entry at bar 105, exit signal at bar 160 ignored, position held to end of data. There are 0 mismatches in 2010-2022, so build and unseen are unaffected, but holdout and paper are not checked. |
| 7 | OK | One symbol, one position. Entry only when flat and with no pending order (L36, L46). |
| 8 | OK | `ctx.pending("GLD")` blocks any second order (L36). `ctx.close` cancels and sells all (L42). |
| 9 | N/A | No stop or target. |
| 10 | OK | `floor(min(0.95*equity, 0.97*cash)/close)` matches the spec (L48). `qty > 0` check at L49. |
| 11 | N/A | Long only. |
| 12 | N/A | ETFs only. |
| 13 | OK | A missing symbol returns (L18). See #6 for the consequence while held. GLD, UUP and SPY all have full 2010+ history. |
| 14 | OK | Rules are relative (close vs its own mean). Adjusted UUP distributions scale the close and the mean consistently. |
| 15 | OK | Daily, with 2010+ periods. |
| 16 | OK | No prints. |
| 17 | N/A | Runner checks stats.json Params. |
| 18 | OK | Entry happens only when flat, so cash = equity and 0.95 equity is the binding cap. See #21. |
| 19 | N/A | No partial sells or adds. |
| 20 | N/A | No MOC orders. |
| 21 | OK | The 5% buffer is for gaps only (flat book). The largest GLD next-open gap on the 34 entry-signal days in 2010-2022 is +2.02% (signal 2020-12-31), so the worst case is 0.95 x 1.0202 x 1.0005 = 96.97%, or 97.9% at 10 bps. Note for the skeptic: the largest GLD up-gap on any day is +5.4% (2016-06-24, Brexit). An entry that night would have been about 100.2% invested, but none fired. |
| 22 | N/A | Single leg. |
| 23 | N/A | |
| 24 | OK | Scan of GLD and UUP 2010-2022: no \|return\| > 25%. The largest GLD moves are -8.8% (2013-04-15) and a +5.4% gap (2016-06-24), both real. UUP's largest move is 2020-03-19 (open +5.3% vs prior close, close +2.4%), which was the real March-2020 dollar squeeze, and only UUP closes feed the signal. UUP has 14 consecutive bars with identical o/c, which come from the price tick size: h/l/v differ, so they are not stale. |
| 25 | N/A | No hard-coded calendar. |
| 26-28 | N/A | No volume or range rules. |
| 29 | Note | Market orders only, so `strict` equals `build` and is not evidence. Only delay1m tests anything. |
| 30-31 | N/A | Daily. |
| 32 | N/A | ETFs. |
| 33 | N/A | No calendar rule. |
| 34 | N/A | Not leveraged. One traded symbol. |
| 35 | N/A | |
| 36 | OK | `ctx.pending` is used only as a "do nothing" blocker (L36), not for sizing or slots. A pending exit and a new entry can't coexist in one symbol / one position. |

## Spec rule by rule

| Spec rule | Code | Status |
|---|---|---|
| Processed bar: all 3 present and last 105 dates identical | L18, L21-26 | OK as written. See #6: a fail-loud guard is needed. |
| sG and sU = mean of last 100 closes ending at t | L29-31 (`[-n:]` of the 105-bar history, so it ends at t) | OK |
| Enter when flat, no pending, close(GLD) > sG AND close(UUP) < sU | L36, L39, L46 (strict inequalities) | OK |
| Exit when held, no pending sell: GLD < 0.99 sG OR UUP > 1.01 sU | L41: `cg < (1-0.01)*sg or cu > (1+0.01)*su` | OK. Synthetic check: holds while GLD sits between 0.99 sG and sG, exits on the bar it falls below 0.99 sG. |
| Evaluate every processed bar, next-open fills | L13-50, `at="next_open"` | OK |
| qty = floor(min(0.95 PV, 0.97 cash)/close) | L48 | OK |
| One position, no stop or target, signal while holding ignored | L39-43 return | OK |
| Extra rules | none | OK |

## Trade trace (2017-01-01..2017-06-30 run, 5 bps)
1. Signal bar 2017-03-15: GLD close 116.25 > sG 115.326, and UUP 21.6954 < sU 21.7553. Book flat, no pending order.
2. Order: buy 817 = floor(min(95,000, 97,000)/116.25), with equity = cash = 100,000.
3. Fill on 2017-03-16 at the open, 117.27 x 1.0005 = 117.3286, for a notional of 95,857 (95.9% invested, cash positive).
4. From then to 2017-06-30, no bar had GLD < 0.99 sG or UUP > 1.01 sU (the signal replay confirms this), so no exit order.
5. The test ended. The engine closed at the last close: 117.961 after slippage, with Exit Time 2017-06-30.
6. Recorded P&L = (117.961 - 117.3286) x 817 = 516.6, which matches the row (516.63, fees 0). The exit-order path (signal → next-open sell) was confirmed on synthetic data: the exit order was placed on bar 160 and filled at the bar 161 open.

## Required fix
- **L17-26 (#6):** when a bar is skipped because of a missing symbol or a date mismatch, do not return silently. After warmup, `raise RuntimeError(f"0094: GLD/UUP/SPY dates misaligned at {t}")` (at least when `ctx.position("GLD") != 0`), so a data gap in holdout or paper stops the run instead of freezing the exit for ~105 bars. Because 2010-2022 has 0 mismatches, this does not change any build or unseen result and is not a rule change (no new id needed).

## Notes for analyst and skeptic
- `strict` is the same as `build` (#29).
- The +5.4% GLD gap on 2016-06-24 is the only gap in 2010-2022 that would beat the 5% buffer, and no entry fired that night.
- Expect about 34 entry signals in 2010-2022, which spans both periods. The build-period count against the 30-trade gate is not assured (spec section 7).

Round 1 verdict: FAIL (line numbers in round 1 refer to the 50-line round-1 file)

## Changes (round 2, coder)
- strategy.py on_bar: added `exposed = position("GLD") != 0 or bool(pending("GLD"))` and a `skip()` helper. The three skip paths
  (a symbol missing from `bars`, fewer than 105 history bars, or differing dates across SPY/GLD/UUP) now call `skip()`. It raises
  `RuntimeError(f"0094: GLD/UUP/SPY dates misaligned at {t}")` when exposed and otherwise returns silently.
- No rule, parameter, sizing or order logic changed. 2010-2022 has 0 date mismatches, so results are unchanged.

# Round 2 re-review (code-reviewer)

Reviewed: strategy.py (57 lines), spec.md, lab/known_bugs.md #1-38 (including the three later entries numbered 37/38), FILL RULES and
the `Engine.run` loop in tools/local_engine.py. No 2023+ data was loaded; no performance numbers were looked at.

## What changed
L18 `exposed = ctx.position("GLD") != 0 or bool(ctx.pending("GLD"))` is computed before any alignment check. L20-22 `skip()` raises
`RuntimeError` when exposed, else returns None. All three silent returns (L25-26 symbol missing, L29-30 short history, L32-33 date
mismatch) now `return skip()`. Nothing below L33 changed (diff against round 1: only these lines).

## Findings

| # | Status | Reason (lines) |
|---|---|---|
| 6 / 37 (frozen exit on missing bar) | OK (fixed) | L18-33: any skip while GLD is held or has a pending order raises. Engine processes fills (`process_orders`) before `on_bar`, so `exposed` reflects this bar's fills: a buy that filled at today's open counts as held, a sell that filled counts as flat. Synthetic tests below. |
| 1-5, 7-36 | OK / N/A as in round 1 | Logic below L33 is byte-identical to round 1; round-1 table stands (shift line refs by +7). |
| 37b (adjusted vs unadjusted closes) | Note, not a PROBLEM | Rule is close vs its own 100-day mean with a 1% exit band. UUP pays an occasional (roughly yearly) distribution; in paper trading an unadjusted UUP close drops on ex-date while the backtest's adjusted series does not, which can nudge UUP vs sU by about the distribution size. Forward-tester: compute sG/sU from adjusted closes. |
| 37c (after-hours events) | N/A | No event-date rule. |
| 38 (package grouping) | N/A | One position, no rebalancing; each row is one trade. |
| False raise risk | OK | Strategy is only called once SPY cursor >= 105 (engine L262), and the engine never holds positions before the test window, so the book is flat at every test start (including delay1m, which starts 2017-02-01): the start-up and pre-105-history skips can only happen while flat and stay silent. |

## Verification
Real data 2010-2022 (new strategy vs a scratch copy with the old silent `return`, run via `Engine.run`, outputs not saved):

| Window | Raised? | Trades list identical to round 1 | Equity curve identical |
|---|---|---|---|
| build 2017-01-01..2022-12-31, 5 bps | no | yes | yes |
| unseen 2010-11-01..2016-12-31, 5 bps | no | yes | yes |
| slip2 (10 bps) | no | yes | yes |
| strict | no | yes | yes |
| delay1m (start 2017-02-01) | no | yes | yes |

So entries, exits and sizing are unchanged on all pre-2023 tests.

Synthetic data (400 business days; GLD flat, then up-trend, then crash; UUP falling; baseline = one trade, entry fill bar 152,
exit fill bar 306):

| Case | Result |
|---|---|
| UUP missing 1 bar while held (bar 200) | RAISE (was: held to end of data in round 1) |
| GLD missing 1 bar while held (bar 200) | RAISE |
| GLD missing on the entry-fill bar (buy still pending) | RAISE (pending counts as exposed) |
| UUP missing on the entry-fill bar (buy filled at GLD open, then held) | RAISE |
| GLD missing on the exit-fill bar (sell still pending) | RAISE |
| UUP missing on the exit-fill bar (sell filled first, book flat) | no raise, same trade as baseline (correct) |
| UUP missing while flat (bar 120) | no raise; entry deferred until the 105-bar window clears the gap (spec rule) |
| UUP missing in warmup history (bar 50) | no raise; entry delayed a few bars by the same rule |
| Test starting mid-uptrend (flat) | no raise; enters on first processed bar |

## Trade trace
Unchanged from round 1 (trades on build are identical row-for-row): signal 2017-03-15 (GLD 116.25 > sG 115.326, UUP 21.6954 < sU
21.7553, flat, no pending) → buy 817 = floor(min(95,000, 97,000)/116.25) → fill 2017-03-16 open 117.27 x 1.0005 = 117.3286 →
no exit condition through 2017-06-30 → end-of-test close 117.961 → P&L (117.961 - 117.3286) x 817 = 516.6, matching the row.
Exit path (signal bar → next-open sell) confirmed on synthetic data (signal bar 305, fill bar 306 open).

## Notes for backtest-runner, skeptic and forward-tester
- A RuntimeError "0094: GLD/UUP/SPY dates misaligned" in holdout or paper means a data gap while exposed: stop and fix the data,
  do not patch the strategy. Run `tools/data.py update` for all three symbols together before the holdout, or a GLD/UUP file
  that ends one day before SPY's will raise on the last bar if GLD is held.
- While flat, a single missing bar still silently blocks entries for up to 105 bars. That follows the spec and only costs
  opportunity, not a stuck position. Forward-tester: check that the three feeds are aligned every day.
- `strict` == `build` (market orders only, #29).

VERDICT: PASS
