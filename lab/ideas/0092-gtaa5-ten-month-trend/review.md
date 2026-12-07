# Review — 0092 GTAA-5 ten-month trend (round 1)

Files: `spec.md`, `strategy.py` (62 lines), `lab/known_bugs.md` #1-36, FILL RULES in `tools/local_engine.py`.
Data checks were run on SPY/EFA/IEF/DBC/VNQ from 2010-01-04 to 2022-12-31 only. The only backtest run was 2017-01-01..2017-06-30, used for the trace. No performance numbers were looked at.

## Summary
Signal timing, SMA210, the 215-date alignment, the month-first-bar rule and the side filter (#36) are correct.
There are two problems:
- **P1, cash cap.** The 0.97 buffer is applied to the cash that is left after each buy. When several buys go out on one bar, the buffer shrinks to almost nothing, and gross exposure can go above 100% after a gap as small as about 1%.
- **P2, missed exits.** The month is marked as done for all sleeves at once (line 23), before any sleeve is checked. A sleeve that has no bar, or whose dates don't line up, is skipped with no error and no retry. A held sleeve can then sit with no exit check for a month, or for up to about 10 months if one date is missing. In the 2010-2022 data this never happens (all 5 files have exactly SPY's 3,272 dates), but it would hit the holdout and paper trading silently. The lab has required fixes for this kind of bug before (#25, #33, #36).

## Known bugs checklist

| # | Item | Status | Reason (lines) |
|---|---|---|---|
| 1 | Data only from ctx | OK | All data comes from `ctx.history`, `bars` and `ctx.pending` (L25, 34, 41, 47). No file reads or globals. |
| 2 | Next-open fills | OK | `fill="next_open"` (L12), used at L57 and L62. Spec §5 says next open. |
| 3 | Bar labels / CT | OK | Daily bars are labelled 15:00 CT. The month key uses `t.year, t.month` of the label date (L20). |
| 4 | Enough history | OK | `len(hist) < 215` means skip (L43). The SMA uses the last 210 of those bars (L45-46). warmup_bars = 215 (L11). |
| 5 | Window recomputed, no future bars | OK | The SMA is recomputed on every rebalance bar from bars up to and including t. No caching. |
| 6 | Every held position has a live exit | **PROBLEM (P2)** | L21-23 mark the month done on SPY's first bar. L39-40 and L43-44 then `continue` for a sleeve with no bar or misaligned dates. Nothing retries it later in the month and nothing raises. A held sleeve gets no exit check for that month. If one date is missing anywhere in its last 215 bars, the alignment test fails for about 215 bars, so roughly 10 months with no exit logic. |
| 7 | Count pending buys before opening | OK | P comes from `ctx.pending()` with `o.qty > 0` (L31-36) and is increased in the loop (L58). With 5 sleeves and 5 slots, slots can't overflow. |
| 8 | No second exit while one is pending | OK | The sell condition has `not any(o.qty < 0 ...)` (L61), and buys require `not orders` (L52). |
| 9 | Stop/target OCO | N/A | Market orders only. |
| 10 | Sizing ≤ 100% | **PROBLEM (P1)** | See P1. The cap is applied to the residual each time, so total buys on one bar can reach about 100% of cash. |
| 11 | Explicit reversals | N/A | Long only. The sell is exactly `held[sym]` (L62), so a position can't flip. |
| 12 | Survivorship (single stocks) | N/A | ETFs only. |
| 13 | Missing symbols / late launches | OK (handling) | All 5 ETFs start 2010-01-04 and have 0 dates missing vs SPY through 2022. L39 handles a missing symbol without crashing, but it skips the exit (P2). |
| 14 | Adjusted prices, absolute thresholds | OK | The rule is relative (close vs SMA of the same adjusted series). |
| 15 | Matching gauntlet periods | OK | Daily data from 2010, daily gauntlet. |
| 16 | No prints | OK | None. |
| 17 | Params line valid | OK | Engine-generated; check it in results. |
| 18 | Engine never checks cash | **PROBLEM (P1)** | Same root cause as #10. See P1. |
| 19 | Partial sells / adds | OK / N/A | No trims or adds. Each sleeve is a full round trip, so one row = one trade. Analyst: the rows closed at the end of a test are mark-to-market (spec §7). |
| 20 | MOC buy on the last bar | N/A | Next open, not MOC. A buy placed on a test's last bar is dropped by `run()`. The last bars of build and unseen (2022-12-30, 2016-12-30) are not the first bar of a month. |
| 21 | % buffer vs overnight gap | OK for 2010-2022 data, after P1 is fixed | Largest next-open gap after a first-of-month bar, 2010-2022: EFA +2.64% (2022-10-03), DBC +2.14% (2012-07-02), SPY +1.58% (2022-10-03), VNQ +1.66% (2020-07-01), IEF +0.89%. A 3% buffer on TOTAL cash covers 2.64% plus 10 bps slippage, but the margin is only about 0.3%. Skeptic: a month-first gap above about 2.9% in the holdout or in paper trading would push cash negative when B binds. |
| 22 | Multi-leg rows | N/A | Sleeves are independent single-symbol trades. Several sleeves sharing an Entry Time are not a package. Don't group rows. |
| 23 | Same-bar round trips | N/A | None. |
| 24 | Spin-off / fake jumps | OK | Scan of all 5 ETFs (abs(ret) > 8%, abs(gap) > 6%, range > 12%, bad OHLC, zero volume, repeated bars, h == l): only real events. These are March 2020, Brexit (EFA 2016-06-24), Aug 2011 (VNQ) and EFA 2010-05-10. DBC has nothing beyond Mar 2020 (-7.8%, -6.0%). No artifacts. |
| 25 | Hard-coded calendars | N/A | The month boundary comes from the data. |
| 26 | Instrument conversion / volume | N/A | Volume is not used. |
| 27 | Adjusted dollar volume | N/A | Not used. |
| 28 | Flash-crash ranges | N/A | Close-only signal. VNQ 2010-05-06 has a 14.2% range but its close is unaffected. |
| 29 | `strict` = build for market orders | NOTE | Market orders only, so `strict` will reproduce `build`. Gate 4 evidence comes from delay1m only. Spec §6.4 already says so. |
| 30 | Intraday extended hours | N/A | Daily. |
| 31 | Intraday auction bar | N/A | Daily. |
| 32 | Ticker history from another company | N/A | ETFs. |
| 33 | Calendar rule needing t+1 | OK | "First bar of the month" is known at its own close (L20-23), with no holiday list and no look-ahead. Signal dates in the trace: 2017-01-03, 02-01, 03-01, 05-01, 06-01, all real first trading days. |
| 34 | Fill order / gap allowance | OK | No leverage. B ignores sell proceeds, so the per-symbol fill order (SPY, EFA, IEF, DBC, VNQ) doesn't matter. |
| 35 | Grouping by Entry Time | NOTE | Independent sleeves often share an Entry Time (4 rows on 2017-01-04). Analyst: do not group by Entry Time. Each row is one sleeve trade. |
| 36 | `ctx.pending` side filter | OK | `o.qty > 0` (L33) and `o.qty < 0` (L61). Synthetic test: EFA has a stale pending sell of 500 and SPY, IEF, DBC and VNQ signal. SPY is sized 190 shares at $100 (= 0.19 × 100k), so it is not shrunk by the sell. |

## Spec vs code, rule by rule

| Spec rule | Code | Status |
|---|---|---|
| Symbols SPY, EFA, IEF, DBC, VNQ; daily; warmup 215 | L9-11 | OK |
| Rebalance = first processed bar of a calendar month | L20-23 latch per month on SPY's first bar | **PROBLEM (P2)**: spec defines "processed bar" per sleeve (SPY bar AND sleeve bar AND 215 aligned dates). A sleeve not processable on SPY's first bar should be checked on its first processable bar of that month. The code skips the sleeve for the whole month. |
| SMA210 = mean of last 210 closes ending at t | L45-46. `hist[-1]` is t because the dates match SPY's (L43) | OK |
| 215-date alignment with SPY | L43 compares the full date lists | OK (0 mismatches in 2010-2022) |
| close > SMA, flat, no pending order → buy | L50-57 | OK |
| close <= SMA, held, no pending sell → sell all | L59-62 | OK. `<=` goes to the else branch |
| qty = floor(min(0.19 PV, 0.97 (cash − P)) / close_t) | L53-55 | OK as written, but the spec's own hard constraint "Gross exposure must never exceed 100%" is broken (P1) |
| P = notional of other pending BUY orders at the signal-bar close | L31-36, L58 | OK. A pending buy can only still exist if its symbol has had no bar since the order was placed, so `history(sym,1)[-1].c` is that order's signal-bar close |
| No resizing, no stops, max 5, proceeds stay in cash | yes | OK |
| Unseen start 2010-11-01 | The engine's first `on_bar` is 2010-11-09 (the engine needs SPY index ≥ 215). Because `_last_month` is None, that is the first processed bar of November, which matches the spec's definition | NOTE (analyst): the first unseen rebalance is mid-month, on 2010-11-09. Build and delay1m start on a real month-first bar |
| Dead code | L26-27 (`len < 215` return) can't happen behind the engine's warmup gate. If it ever did, the month would already be marked done (L23) | Covered by the P2 fix |

## Problems and fixes

**P1 — the cash buffer is applied to the residual, so it shrinks to almost nothing (L54, L58).** `b = 0.97 * (cash - P)` with P going up by the full notional of each new buy. Every later buy gets 97% of what is left, so the cumulative cap tends to 100% of cash, not 97%.
Synthetic test: cash $30,000, PV $100,000, all 5 sleeves signal. The code sends SPY 190 @100, EFA 213 @50, IEF 3 @100, DBC 2 @20, for **$29,990 notional against a cap of 0.97 × 30,000 = $29,100** (99.97% of cash). A realistic case is cash at 30% of PV with two sleeves signalling: about 98.9% of cash is committed, so a 1.1% gap gives negative cash. Gaps on month-first fills reached +2.64% (EFA) in 2010-2022.
Fix: put the buffer on the total, not the residual. In L54 use `b = p["cash_buffer"] * ctx.cash - pending_buy_notional`, which is the same as grossing P up by 1/0.97. Leave L58 as is. Then the sum of all buys on a bar is at most 0.97 × cash.
The spec §3 formula is `B = 0.97 × (cash − P)` taken literally, so the idea-agent/orchestrator should change it to `B = 0.97 × cash − P` before any run. No results exist yet, so this is a correction made before testing, not a change after seeing results, but log it in the journal note.

**P2 — a sleeve that misses the rebalance bar is skipped silently (L21-23, L39-40, L43-44).**
Fix: mark each sleeve done separately, and fail loudly:
- Replace the global `_last_month` with a per-sleeve dict, e.g. `self._done = {}`. On each SPY bar, run the sleeve logic for every `sym` with `self._done.get(sym) != month`. Set `self._done[sym] = month` only after that sleeve was actually checked (it has a bar and its 215 dates line up).
- Fail loudly: if a sleeve is still not checked 5 SPY bars into a month, or right away if a HELD sleeve fails the date-alignment check, `raise RuntimeError(f"{sym} not evaluable on {t}")`. In 2010-2022 this never fires (0 date mismatches), so build and unseen results don't change. It only stops a silent frozen position in the holdout or in paper trading.
- Remove the L23-before-L26 ordering problem in the same change. Mark a sleeve done only after its checks pass.

## Trace (2017-01-01..2017-06-30 run, VNQ)
1. Signal bar 2017-01-03 15:00 CT (first SPY bar of January, so the month latch is set). VNQ close 56.7673 > SMA210 56.4032. Flat, no pending order.
2. Order: A = 0.19 × 100,000 = 19,000; B = 0.97 × (100,000 − P), where P is the SPY and EFA buys already placed in the loop. qty = floor(19,000 / 56.7673) = **334**, `ctx.buy(..., at="next_open")`.
3. Fill 2017-01-04 at the open 56.8428 × 1.0005 slippage = **56.8712**. Same bar: SPY 98, EFA 434, DBC 1436. IEF is below its SMA (82.775 vs 86.1893), so no IEF buy. Cash stays positive.
4. Exit signal 2017-02-01 (first bar of February): VNQ close <= SMA210, held, no pending sell, so sell 334 at next open.
5. Exit fill 2017-02-02 at the open 55.8281 × 0.9995 = **55.8002**.
6. Recorded row: VNQ, Entry 2017-01-04, Exit 2017-02-02, 334 shares, P&L = (55.8002 − 56.8712) × 334 = **−357.73** (engine rounds). This matches.
7. VNQ re-entered after the 2017-03-01 signal: 331 shares filled 2017-03-02 at 58.2225, sized from the PV at that time. DBC exit signal 2017-05-01, filled 05-02. IEF entry signal 2017-06-01, filled 06-02. Everything still open was closed on 2017-06-30 at the last close (mark-to-market rows).

## Notes for analyst / skeptic
- #29: `strict` is the same as `build`. Only delay1m tests anything.
- #35/#22: don't group rows by Entry Time. Each row is one independent sleeve.
- The end-of-test rows are mark-to-market. The "without best trade" gate may remove one of these (spec §7).
- Unseen starts trading on 2010-11-09, not 2010-11-01 (engine warmup).
- Residual gap risk (#21): after the P1 fix, the buffer margin is about 0.3% over the worst 2010-2022 month-first gap.

Round 1 verdict: FAIL

## Changes (round 2, coder)
- P1: cash cap is now `b = cash_buffer * ctx.cash - pending_buy_notional` (L58 unchanged).
- P2: removed the `_last_month` latch. Per-sleeve `self._done` (reset each month) is set only after the sleeve has a bar and its 215 dates match SPY. An unchecked sleeve that is not held is retried on later SPY bars of the month. A HELD sleeve that fails the check raises `RuntimeError` with symbol and date. After the loop, if `_nbars >= 5` and any sleeve is still unchecked, it raises `RuntimeError`. The warmup return now happens before anything is marked.
- No signal rules changed.

---

# Review — round 2 (re-review of strategy.py, 76 lines, against the amended spec.md)

Spec amendment checked: §3 now says `B = 0.97 × ctx.cash − P`. It is marked as a pre-test amendment, and no gauntlet result exists in `results/`.
Checks were run on 2010-2022 data only. I compared trade keys (symbol, entry date, exit date, quantity) and cash-cap binding. I looked at no P&L, PF, CAGR or drawdown numbers.

## Round 1 problems
| # | Status | Evidence |
|---|---|---|
| P1 cash cap on residual | **FIXED** | L62: `b = cash_buffer * ctx.cash - pending_buy_notional`, and L66 adds each buy's notional to P. This matches amended spec §3. Synthetic tests with a fake ctx, prices SPY 100 / EFA 50 / IEF 100 / DBC 20 / VNQ 80, all 5 above SMA210: (1) cash 30k, PV 100k: SPY 190 + EFA 202 = **$29,100 = 0.97 × cash** (round 1 sent $29,990). (2) cash = PV = 100k: all five at 19% = $94,960 ≤ $97,000. (3) EFA held with a stale pending SELL −500 and cash 50k: SPY is still 190 (#36 side filter OK), total $48,500 = cap. (4) An earlier pending DBC BUY of 300 ($6,000) is counted in P: new $23,100 + $6,000 = $29,100 = cap, and DBC is not bought twice. (5) cash 1k: $970 = cap, and `qty > 0` stops buys once B ≤ 0. |
| P2 month latch | **FIXED** | L26-29: `_month`, `_nbars` and `_done` reset when the month changes. Warmup return (L22-23) comes before anything is marked. L52: `_done[sym]` is set only after the bar, length and 215-date checks pass (L48). L49-50 raise right away if a HELD sleeve fails those checks. L73-76 raise if any sleeve is still unchecked at ≥5 SPY bars into the month. L31-32 skip work once all 5 are done, so there are no intramonth re-checks (spec: monthly only). |

## Verification on real data (2010-2022, gauntlet windows)
- **No false raise.** build (2017-01-03 first on_bar), unseen (first on_bar **2010-11-09**, mid-month), slip2, strict and delay1m (first on_bar 2017-02-01) all ran to their last bar (2022-12-30 / 2016-12-30) with no exception.
- **Every month evaluated on its first processed bar.** In build 72/72 months, unseen 74/74, slip2 72/72 and delay1m 71/71, all 5 sleeves were done on bar 1 of the month. The retry path never ran.
- **Trade list vs round 1.** I compared against a scratch reconstruction of the round-1 logic (global latch, `0.97 × (cash − P)`). It reproduces the round-1 trace exactly (VNQ 334 sh, 2017-01-04 → 2017-02-02).
  - build, slip2, strict, delay1m: **identical** (31/31/31/30 rows, 0 differences in symbol, entry, exit or qty). Every cash-capped buy there (build/slip2 2020-01-02 DBC and 2020-12-01 VNQ; delay1m 2020-12-01 VNQ) is the only buy on its bar, so P = 0 and both formulas give the same answer.
  - unseen: 28 rows, same symbols, entry and exit dates. **6 quantities differ**:
    - **Direct cap effect:** VNQ 2014-03-04→2015-07-02 drops from 347 to **332** shares. On the signal bar (2014-03-03) DBC (954 sh) was bought first. Round 1 then committed ~100% of $36,685 cash, while round 2 caps the total at 0.97 × cash.
    - **Knock-on effects** from the different cash and PV path after that fill:
      - DBC 2014-05-02→08-04: 931 → 959 (cash-capped in both rounds; more cash left because VNQ was smaller)
      - VNQ 2015-08-04→09-02: 444 → 443
      - EFA 2016-05-03→07-05: 501 → 500
      - EFA 2016-08-02→12-02: 517 → 516
      - DBC 2016-05-03→12-30: 1774 → 1772 (A = 0.19 × PV binding)
  - Cash never went below zero after any fill in either round, in any of the windows.
- **Synthetic missing bars** (real data, one bar removed, 2017 H1 run). Every case raises, and none passes silently:
  - A. EFA (held) missing on 2017-03-01 → `EFA held but not evaluable on 2017-03-01`
  - B. EFA (held) missing mid-month 2017-02-15 → raises on the next rebalance bar, 2017-03-01 (held branch)
  - C. IEF (flat) missing 2017-01-17 → `IEF not evaluable on 2017-02-07` (5th bar)
  - D. SPY missing 2017-02-15 → raises 2017-03-01 (EFA held, dates misaligned)
  - E. EFA missing 2016-10-12, inside the pre-start window → raises 2017-01-09 (5th bar, EFA flat)
  - F. Control with no bar removed → no raise.
- **Signal rules unchanged.** SMA210 over `hist[-210:]` ending at t (L53-54). Buy when `c > sma`, flat and no pending order (L58-60). Sell all when `c <= sma`, held and no pending sell (L67-70). 19% sleeve (L61). Next-open fills (L12). The code differs from round 1 only in the cap formula and the latch/guard structure.

## Known bugs checklist (round 2; unchanged items as in round 1)
| # | Status | Reason (lines) |
|---|---|---|
| 1 | OK | Only ctx/bars are used (L21, 37-41, 46, 56). |
| 2 | OK | next_open (L12, 65, 70). |
| 3 | OK | Month key comes from the 15:00 CT label date (L20). |
| 4 | OK | 215 bars are required (L22, L48). warmup_bars 215. |
| 5 | OK | Recomputed on every evaluation, no caching. |
| 6 | **OK (fixed)** | Each sleeve is evaluated every month. A held sleeve that can't be evaluated raises (L49-50). Anything unchecked by bar 5 raises (L73-76). |
| 7 | OK | P comes from pending buys and is increased in the loop (L36-41, 66). 5 sleeves, 5 slots. |
| 8 | OK | Side-filtered pending-sell check (L69). Buys need no pending order (L60). |
| 9 | N/A | Market orders only. |
| 10 | **OK (fixed)** | Total new buys ≤ 0.97 × cash − existing pending buys (synthetic tests 1-5). |
| 11 | N/A | Long only. Sell qty = held qty (L70). |
| 12 | N/A | ETFs. |
| 13 | OK | A missing symbol is no longer silent: retry, then raise. |
| 14 | OK | Relative rule. |
| 15 | OK | Daily gauntlet. |
| 16 | OK | No prints. |
| 17 | OK | Params line is engine-generated. Runner: confirm in stats.json. |
| 18 | **OK (fixed)** | Same as #10. No negative cash in any 2010-2022 window. |
| 19 | OK/N/A | Full round trips only. The end-of-test rows are mark-to-market (analyst). |
| 20 | N/A | Not MOC. |
| 21 | OK, with a note | The 3% buffer is now on total cash. The worst month-first next-open gap 2010-2022 is EFA +2.64%. Adding 10 bps slippage leaves about 0.3% margin. Skeptic/forward-tester: a gap above about 2.9% on a cash-bound fill day would make cash slightly negative. |
| 22 | N/A | Independent sleeves. |
| 23 | N/A | |
| 24 | OK | Round-1 scan: no artifacts. |
| 25 | N/A | |
| 26-28 | N/A | |
| 29 | NOTE | `strict` = `build` (market orders only). Confirmed: identical trade keys. Only delay1m is evidence for gate 4. |
| 30-32 | N/A | |
| 33 | OK | Month boundary comes from the data with no look-ahead. 0 retries in 2010-2022. |
| 34 | OK | B ignores sell proceeds, so fill order doesn't matter. |
| 35 / 38 (Exit Time) | NOTE | Analyst: one row = one sleeve trade. Don't group rows by Entry Time. |
| 36 | OK | `o.qty > 0` (L38) and `o.qty < 0` (L69). Synthetic test 3. |
| 37 (alignment freeze) | **OK (fixed)** | Misalignment raises instead of skipping (synthetic tests A-E). |
| 37 (residual buffer) | **OK (fixed)** | L62. |
| 38 (latch before checks) | **OK (fixed)** | Per-sleeve `_done` (L52). |
| 37 (initial-position block) | N/A | No initial position. |
| 39 (adjusted vs unadjusted) | NOTE | Close vs SMA210 of adjusted closes. Forward-tester: compute the signal on adjusted closes. IEF's monthly dividend (~0.2%) can flip a borderline month in raw quotes. |
| 40 (after-hours events) | N/A | The spec names no tail event bar. |
| 39 (warm-up vs start) | NOTE | Unseen: forced cash 2010-11-01..11-08 (5 bars), first rebalance 2010-11-09. Analyst: add a secondary benchmark comparison from the first fill. |
| 38 (short books) | N/A | Long only. |

## Spec vs code (round 2)
All rules match: symbols, warmup, rebalance definition (per sleeve: first processable bar of the month), SMA210, 215-date alignment, the buy and sell conditions, the amended sizing `floor(min(0.19·PV, 0.97·cash − P)/close_t)`, P from pending BUYs only, no resizing, stops or parking, next-open fills. There are no extra rules. The two raises are fail-loud guards and do not change any decision on clean data.

Operational note for the forward-tester: any missing or extra bar in any of the 5 files after `data.py update` will halt the run with a RuntimeError, within 5 bars or at once if that sleeve is held. This is intended. Fix the data and re-run; do not remove the guard.

## Trace (unchanged from round 1; re-confirmed on the round-2 code, 2017-01-01..2017-06-30)
1. Signal 2017-01-03 15:00 CT, bar 1 of January: VNQ close 56.7673 > SMA210 56.4032. VNQ is flat with no pending order, so `_done["VNQ"]` is set.
2. A = 0.19 × 100,000 = 19,000. B = 0.97 × 100,000 − P(SPY, EFA, DBC buys placed earlier in the loop), which is larger than A. qty = floor(19,000 / 56.7673) = 334, next_open.
3. Fill 2017-01-04 open 56.8428 × 1.0005 = 56.8712.
4. Exit signal 2017-02-01, bar 1 of February: close ≤ SMA210, held, no pending sell, so sell 334.
5. Fill 2017-02-02 open 55.8281 × 0.9995 = 55.8002.
6. Row: VNQ 2017-01-04 → 2017-02-02, 334 shares, P&L (55.8002 − 56.8712) × 334 = −357.73. This matches trades output exactly.

VERDICT: PASS
