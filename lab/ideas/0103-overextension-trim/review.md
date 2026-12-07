# Review — 0103 overextension trim (round 1)

Files reviewed: `spec.md`, `strategy.py` (92 lines), `lab/known_bugs.md` (#1-37; #37 was added while this review was in progress and applies here), FILL RULES in `tools/local_engine.py`.
Checks run: data alignment and gap scan of SPY/QQQ/IWM/DIA 2010-01-04..2022-12-31 (raw bars only), an instrumented engine run 2017-01-01..2017-06-30 (summary sent to /dev/null, no performance numbers read), and synthetic cases for #36 and #37.

## Known-bugs checklist

| # | Status | Reason (lines) |
|---|---|---|
| 1 | OK | Only `ctx.history`/`ctx.closes`/`bars` are used (33, 41, 52-56). No files or globals. |
| 2 | OK | All orders `at="next_open"` (params 13; 73, 83, 91). Spec §5 says next open for every leg. |
| 3 | OK | Daily bars. The signal uses the close of bar t and fills at the next open. |
| 4 | OK | `warmup_bars=205` (12). `len(...) < 205` guards for SPY (34) and the sleeve (43). E uses 200 of the 205 closes. |
| 5 | OK | E is recomputed on every evaluation from a window ending at t (53-54). Nothing is cached. |
| 6 | OK in 2010-2022 data, see #37 | Every sleeve, held or not, is evaluated on its first processed bar of each ISO week (38-50). Trim and restore are the sleeve's only risk logic. |
| 7 | OK | Pending BUY notional is subtracted from cash in both buy paths (64, 87). The 4 sleeves are fixed, so the slot count cannot overflow. |
| 8 | OK | `waiting` (58) blocks a new order while any order on that symbol is pending (62, 76). No stops/OCO. |
| 9 | N/A | No stops or targets. |
| 10 | OK | Sized from `ctx.portfolio_value` and the close. Whole shares, `qty > 0` guards (72, 90). 4 x 24% = 96% gross at start. |
| 11 | N/A | Long only. Trims sell at most `shares//2` (82). |
| 12 | OK | Index ETFs, no single stocks. |
| 13 | OK | All four have bars from 2010-01-04. A missing symbol is skipped (39-40). |
| 14 | OK | Relative rule only (E vs its own 200-day mean). |
| 15 | OK | Daily strategy. The spec uses the daily build and unseen periods. |
| 16 | OK | No prints. |
| 17 | OK (runner to confirm) | `run_one` writes the dates and slippage into Params. The runner must check stats.json. |
| 18 | OK, residual risk noted | Cash cap `0.97 x (cash - P)` on both buy paths (64, 87), as the spec requires. Residual risk: a restore whose cash cap binds (qty = cash-limited) and that fills on a >3% up-gap pushes cash below 0. Restores happen after declines, and the largest up-gaps in 2010-2022 are exactly rebound days (2020-03-13: SPY +6.04%, DIA +6.38%. 2020-03-24: SPY +5.14%). I could not check whether the cap binds on such a day without running longer periods. **Runner: report the minimum cash / maximum exposure for build and unseen. Any negative cash invalidates the run.** |
| 19 | APPLIES, flag to analyst | Partial sells are booked as rows at the running average cost. Restores make no row and re-blend the cost basis (trace below: IWM avg 120.1819). Entry Time stays at the first fill. Trades = trims + 4 end-of-test rows per run. PF is inflated. Holding time, MAE/MFE and win rate are meaningless. The spec already says this (§6). Judge on equity-curve gates 6 and 7. |
| 20 | N/A | No MOC orders. |
| 21 | OK | Book is flat at start, so the buffer is just 100% - 96% = ~4.1% blended gap. Actual first-fill gaps: build 2017-01-04 SPY +0.17 / QQQ +0.11 / IWM +0.39 / DIA +0.17%. unseen 2010-11-02 +0.75 / +0.82 / +1.22 / +0.62%. delay1m 2017-02-02 -0.00 / -0.18 / +0.11 / -0.24%. All well inside the buffer. Holdout first fill not checked (2023+ off-limits). |
| 22 | N/A / note | One leg per sleeve, no hedge packages. The 4 end-of-test rows all share the last Exit Time. |
| 23 | N/A | No same-bar round trips. |
| 24 | OK | No |daily return| > 25% in any of the 4 ETFs 2010-2022. |
| 25 | N/A | No hard-coded calendar. |
| 26 | N/A | No volume. |
| 27 | N/A | No volume. |
| 28 | N/A | No range indicators. |
| 29 | APPLIES, tell analyst/skeptic | Only market orders, so `strict` = `build` by construction (the spec says "strict = build"). Gate 4 is tested only by delay1m. |
| 30 | N/A | Daily. |
| 31 | N/A | Daily. |
| 32 | N/A | ETFs. |
| 33 | OK | "First processed bar of the ISO week" uses only bar t's date (46-50). No holiday list, no t+1. ISO year is used, so year boundaries are correct (e.g. 2018-12-31 = 2019-W01). |
| 34 | OK | Not leveraged. Same-open fills run in SPY, QQQ, IWM, DIA order. The caps never count same-open sell proceeds, so the order does not matter. |
| 35 | Note for analyst | Sleeves are independent and several can trim on the same open (2017-02-14: QQQ and DIA). Don't group rows by Entry Time. Gate 5 drops the single best TRIM row, never an end-of-test row. |
| 36 | OK | `_pending_buy_notional` filters `o.qty > 0` (23). Synthetic case: a pending SPY sell of -500 alone gives P = 0.0, so it does not shrink a same-bar restore of another sleeve. |
| 37 | **PROBLEM** | Line 43-44 silently `continue`s whenever the sleeve's last 205 dates differ from SPY's. Line 31-32 also skips everything on a bar where SPY is missing, which then mismatches every sleeve for 205 bars. One missing bar therefore freezes a held sleeve (no trim, no restore) for ~205 bars (~41 weekly evaluations). Synthetic: deleting the single IWM bar of 2016-12-15 meant IWM was never processed in 2017 H1 (state None, never bought). The 2010-2022 data is perfectly aligned (3272 identical dates for all 4), so build and unseen are unaffected and the bug would only bite in holdout or paper. |

## Spec vs code, rule by rule

| Spec rule | Code | Status |
|---|---|---|
| Processed bar = SPY and sleeve have a bar, last 205 dates identical | 31-44 | OK as a rule, but the skip is silent (#37) |
| Evaluate on the first processed bar of each ISO week, per sleeve | 46-50, `last_week` keyed by symbol | OK |
| E = close / mean(last 200 closes) - 1, today's close included | 52-54 (`closes[-200:]` ends at t, `close == hist[-1].c`) | OK. Independently recomputed E matched in the trace. |
| Start: qty = floor(min(0.24 PV, 0.97(cash - P)) / close), next open | 64-65, 73 | OK |
| Start with E >= 0.10: buy half, HALF | 66-68 | OK (see A1) |
| FULL, no pending, E >= 0.10: sell floor(shares/2), trimmed = sold, HALF | 80-84 | OK (see A3) |
| HALF, no pending, E <= 0.06: buy `trimmed`, capped by floor(0.97(cash - P)/close) and by sleeve <= 0.24 PV, FULL | 86-92 (`room = 0.24 PV - shares x close`) | OK (see A2) |
| E < 0 while HALF: restored anyway | covered by `e <= 0.06` (86) | OK. E < 0 is a subset of E <= 0.06. |
| No stops, max 4 positions, gross <= 100% | no stops, 4 fixed symbols, cash caps | OK (residual #18 note) |
| Fills next open | all legs | OK |

No missing or extra rules.

## Adjudication of the coder's ambiguities

- **A1 Trimmed on the initial half-buy = full - half (68).** OK. The spec does not say what `trimmed` is in this case. A restore must return the sleeve to FULL, and the 0.24 PV room cap bounds it anyway. Trace: IWM 99 bought, trimmed 100, later restored to 199.
- **A2 A restore sized to zero stays HALF and retries next week (90-92).** OK. The engine drops 0-qty orders, so "buy 0 and call it FULL" would leave a half sleeve labelled FULL whose next trim halves the half. The two readings differ only when the cash cap or the room cap is < 1 share. That is unreachable in practice: the sleeve's own trim proceeds sit in cash, and a half sleeve cannot reach 24% of PV without doubling relative to the book. A partial restore sets FULL, which is the literal spec.
- **A3 A 1-share trim is skipped and the sleeve stays FULL (81).** OK. floor(1/2) = 0 means no sell. Setting HALF with trimmed = 0 would create a dead state. This cannot happen at $100k (sleeves hold ~100-200+ shares).
- **A4 First-week evaluation.** OK. The start-of-test buy happens on the first processed bar and consumes that week (50 runs before 61-74). The spec's "if E >= 0.10 at that first bar, buy half" is the first week's evaluation. Trace: IWM E = +13.53% on 2017-01-03, so it was bought half.
- **A5 Same-open sell proceeds are not counted in the cash cap.** OK. This is the spec's literal formula `0.97 x (cash - P)` and it is conservative.
- **A6 P is priced at the symbol's signal-bar close (24-26), BUY orders only.** OK (#36).
- **A7 Any pending order blocks the sleeve, and the week is consumed even when blocked (50 before 58/76).** OK. This matches the spec's "no pending order". With daily next-open fills, an order always fills before the next `on_bar` (`placed < bar.t`), so the block is unreachable.

## Trace (IWM, 2017 H1, instrumented run)

1. **Signal, 2017-01-03 (first processed bar, Tue).** Close 120.0717, E = +13.53% >= 0.10. P = SPY 124 x 193.49 + QQQ 214 x 112.04 = ~47,969. The cap is min(24,000, 0.97 x 52,031), so full = floor(24,000 / 120.0717) = 199. Buy 99, set HALF, trimmed = 100.
2. **Fill, 2017-01-04.** Next open 120.5412 (gap +0.39%) plus 5 bps slippage. Position 99.
3. **Weekly checks.** HALF with E > 0.06 every Monday until the restore. Nothing happens.
4. **Restore signal, 2017-04-17 (Mon).** Close 120.213, E = +5.62% <= 0.06. qty = min(trimmed 100, cash cap floor(0.97 x 41,131 / 120.213) = 331, room floor((0.24 x 103,885 - 99 x 120.213) / 120.213) = 108) = 100. Set FULL.
5. **Fill, 2017-04-18.** Open 119.7066 plus slippage. Position 199, blended average cost 120.1819. No trades.csv row (#19).
6. **End of test, 2017-06-30.** The engine sells 199 at the last close 125.2156, recorded as 125.153 after slippage.
7. **Row.** Entry Time 2017-01-04 (first fill, not the restore), 199 shares, P&L = (125.153 - 120.1819) x 199 = 989.25. Checked by hand.
8. **Trim row cross-check.** QQQ trimmed 107 of 214 on 2017-02-13 (E +11.14%). Filled 2017-02-14 at 120.1104, recorded 120.0503 vs average 112.2185, so P&L 838.01 = 7.8318 x 107. QQQ stays HALF with trimmed 107.

## Required fix

- **Lines 31-32 and 43-44 (#37):** after warmup, a date mismatch must raise instead of silently skipping. Put the guard before any `continue`, for example:
  ```python
  if "SPY" not in bars:
      if any(s in bars for s in self.symbols):
          raise RuntimeError(f"{t}: SPY bar missing while a sleeve has one")
      return
  ...
  if sym not in bars:
      if self.state.get(sym) is not None:
          raise RuntimeError(f"{t}: {sym} bar missing while SPY has one")
      continue
  ...
  if [b.t for b in hist] != spy_dates:
      raise RuntimeError(f"{t}: {sym} dates differ from SPY in the last 205 bars")
  ```
  At minimum, raise whenever the sleeve has a state or a position. The 2010-2022 data has 0 mismatches, so this changes no build or unseen result. It only makes holdout and paper fail loudly instead of freezing a sleeve for ~41 weeks.

## Notes for downstream agents

- **Runner:** report the minimum cash / maximum exposure in build and unseen (#18 residual: restores on 5-6% rebound gaps).
- **Analyst:** #19 applies (rows = trims + end-of-test rows, PF inflated, holding time and MAE meaningless). Gate 5 drops the best trim row only. Count trim events for gate 7 from rows whose Exit Time is not the final bar. #29: strict = build.
- **Skeptic:** the four sleeves trim on the same weeks (2017-02-14 QQQ and DIA). It is one bet.

Round 1 verdict: FAIL

## Changes (round 2, coder)

Only `strategy.py` `on_bar` guard (old lines 31-44) changed. No rule, sizing, order or state logic touched.
- SPY 205-bar history check now comes first; `< 205` still returns silently (warmup).
- After warmup, SPY bar missing while any sleeve has a bar: `RuntimeError` with date and symbol. No bars at all: silent return.
- Sleeve bar missing while SPY has one and the sleeve has a state: `RuntimeError` (date, symbol). Stateless sleeve: `continue`.
- Sleeve history < 205 with no state: silent `continue` (warmup). With a state, it falls to the date check.
- Last-205 date mismatch vs SPY: `RuntimeError` (date, symbol) instead of `continue`.
- Not smoke-run (no shell). 2010-2022 dates are identical for all four ETFs, so results are unchanged.

---

# Review — 0103 overextension trim (round 2)

Files reviewed: `strategy.py` (100 lines, round 2), `spec.md` (unchanged), `lab/known_bugs.md` (all items, including the duplicate-numbered #37/#38/#39 entries and #40), FILL RULES in `tools/local_engine.py`.
Checks run (no performance numbers read; harness scripts in a private scratch dir):
- (a) The new code on every daily gauntlet window except holdout: build, unseen, slip2, strict, delay1m (start 2017-02-01), plus 2017 H1.
- (b) A "round-1 semantics" copy of the same file, with the 3 raises replaced by the old silent `return`/`continue`, compared trade-for-trade (hash of the full trades list).
- (c) 8 synthetic missing/extra-bar cases.
- (d) Instrumented restore sizing over build, unseen and delay1m.
- (e) A mock low-cash case for the residual-buffer item.

## Round 1 fix (#37 alignment, 0094/0095/0101/0104 entries): fixed

| Check | Result |
|---|---|
| False raise on real data | None. All 6 windows run to the end. The first `on_bar` call and every sleeve's first state are on the test's first bar: build/slip2/strict 2017-01-03, unseen 2010-11-01, delay1m 2017-02-01. All 4 sleeves are bought on that bar, so the stateless-sleeve paths (lines 44-46, 49-50) are never needed in 2010-2022. |
| Trades unchanged vs round 1 | Identical trade lists on all 6 windows (no rows shown). The 2017 H1 trace below matches round 1 to the cent. |
| Held sleeve missing a bar (IWM 2017-03-15; QQQ HALF 2017-05-10) | Raises on that bar (line 45). Round-1 semantics: silent, positions frozen. |
| SPY missing 2017-03-15 | Raises on that bar (line 38). |
| Sleeve missing on its first processed bar (DIA 2017-01-03, stateless) | Skipped silently that bar. Raises the next bar (line 52: date mismatch). Round-1 semantics: DIA never bought. |
| Missing bar in the pre-test window (IWM or SPY on 2016-12-15) | Raises at the first processed bar 2017-01-03 (line 52). |
| Extra bar on a non-trading day (IWM or SPY, Sat 2017-03-18) | Raises on that bar (line 38 or 45). |
| Latch order (#38, 0092 entry) | `last_week` is set (58) only after all three guards pass, so a sleeve that can't be checked never uses up its week silently. |

## Known-bugs checklist (round 2, all items)

| # | Status | Reason (lines) |
|---|---|---|
| 1-5 | OK | Unchanged from round 1. Data comes only from ctx/bars (31, 47, 60-62). All orders are next open (13, 81, 91, 99). warmup 205 with length guards (32, 49). E is recomputed from a window ending at t (61-62). |
| 6 | OK | Every held sleeve is evaluated each ISO week. A missing or misaligned bar now raises (38, 45, 52) instead of freezing the sleeve. |
| 7 | OK | Pending BUY notional is subtracted in both buy paths (72, 95). The 4 sleeves are fixed. |
| 8 | OK | `waiting` (66) blocks a new order while one is pending. |
| 9 | N/A | No stops or targets. |
| 10 | OK | Sized from PV and the close, whole shares, `qty > 0` guards (80, 98). |
| 11 | N/A | Long only. A trim sells at most `shares//2`. |
| 12-14 | OK | Index ETFs, all with data from 2010-01-04. A missing bar now raises rather than being skipped. The rule is relative. |
| 15 | OK | Daily periods. |
| 16 | OK | No prints. |
| 17 | Runner | Check the Params line in stats.json. |
| 18 | OK in 2010-2022 | Measured minimum cash/PV after any fill (end-of-test closes excluded): build 5.53% (2018-10-09), unseen 3.90% (2011-06-07), slip2 5.47%, strict 5.53%, delay1m 5.21%. Never negative. The latent case is under #37 (0092) below. |
| 19 | APPLIES, analyst | Same as round 1. Rows are trims plus end-of-test rows, PF is inflated, holding time and MAE are meaningless. Judge on equity-curve gates 6 and 7. |
| 20 | N/A | No MOC orders. |
| 21 | OK | First-fill gaps are as listed in round 1, well inside the 4% flat-book buffer. |
| 22 | N/A | One leg per sleeve. |
| 23 | N/A | No same-bar round trips. |
| 24 | OK | No moves above 25%. |
| 25-28 | N/A | No calendar, volume or range indicators. |
| 29 | APPLIES | strict = build by construction. Only delay1m tests gate 4. |
| 30-32 | N/A | Daily ETFs. |
| 33 | OK | The ISO week is taken from bar t's own date (54-55). |
| 34 | OK | Not leveraged. |
| 35 | Note for analyst | Independent sleeves trim on the same open. |
| 36 | OK | `o.qty > 0` filter (23). |
| 37 (0094/0095/0101/0104, alignment) | OK | Fixed. See the table above. |
| **37 (0092, buffer on the residual)** | **PROBLEM** | Lines 72 and 95: `avail = 0.97 * (ctx.cash - P)`. Each later buy on the same bar gets 97% of what is left, so k cash-limited buys commit about (1 - 0.03^k) of cash. Several restores do go out on one bar in real data: 2011-06-06 (4 sleeves), 2012-05-14, 2013-06-24, 2014-04-07, 2018-02-05, 2021-10-04. In 2010-2022 the 24%-of-PV room cap always binds before the cash cap (13 room-capped restores in build and 13 in unseen, 0 cash-capped). The closest case is 2011-06-06 DIA: cash cap 184 shares vs room cap 140. So the bug is latent and did not affect any build or unseen trade. It becomes reachable when FULL sleeves have drifted above 24% and two HALF sleeves restore on the same bar. Mock case (SPY/QQQ FULL at 30% of PV each, IWM/DIA HALF, cash 11,984): the two restores commit 98.84% of cash, so a +2% gap on the fill makes cash -104. That is silent free leverage (#18), and it could only show up in holdout or paper. |
| 37 (0099, initial block eats the first period) | OK | The initial buy is the first week's evaluation. It buys half when E >= 0.10 (74-76), so it can't disagree with the signal. |
| 38 (0096, group by Exit Time) | APPLIES, analyst | Every row keeps Entry Time = the first fill (trace: all 2017-01-04). Group trims by Exit Time. End-of-test rows are mark-to-market. |
| 38 (0092, latch) | OK | `last_week` is set after the guards (58). |
| 38 (0105, short books) | N/A | Long only. |
| 39 (0102, adjusted vs unadjusted quotes) | Note for forward-tester | Quarterly ETF dividends (~0.3-0.6%) are small next to the 10%/6% E thresholds, but they can move E across a threshold near the boundary. Compute E on adjusted closes in paper trading. |
| 39 (0097, warmup longer than history) | OK | With warmup 205 the first processed bar is the test's first bar in every window (unseen 2010-11-01). No forced-cash span. |
| 40 (after-hours tail events) | N/A | The spec names no specific tail event. |

## Spec vs code (round 2)

Rules are unchanged from round 1. Only the guard block (31-52) differs, and it makes the spec's "processed bar" definition fail loudly instead of skipping. The trade lists are identical to round-1 semantics on all windows. No missing or extra rules.
The PROBLEM above is in the spec's own wording ("0.97 × (cash − P)" in §3). The code implements it literally, but known_bugs #37 (0092) requires the buffer on the total.

## Trace (IWM, 2017-01-01..2017-06-30, re-run on round-2 code)

1. **Signal, 2017-01-03.** Close 120.0717, E = +13.527%, so the sleeve is bought half: 99 shares ordered, HALF, trimmed = 100. Same bar: SPY 124, QQQ 214, DIA 145 initial buys.
2. **Fill, 2017-01-04.** Open 120.5412 plus 5 bps.
3. **Weekly checks.** HALF with E > 0.06 until April. No orders.
4. **Restore signal, 2017-04-17.** Close 120.213, E = +5.621%. Caps: trimmed 100, cash 331, room 108, so buy 100. State FULL.
5. **Fill, 2017-04-18.** Open 119.7066 plus slippage. Position 199, average 120.1819. No row (#19).
6. **End of test, 2017-06-30.** Closed at 125.153 after slippage. Row: Entry 2017-01-04, 199 shares, P&L 989.25 = (125.153 - 120.1819) x 199.
7. **Cross-check.** QQQ trim of 107 on 2017-02-13, filled 2017-02-14 at 120.0503 vs average 112.2185, P&L 838.01. Identical to round 1.

## Required fix

- **Lines 72 and 95:** put the buffer on the total, not the residual:
  ```python
  avail = p["cash_use"] * ctx.cash - self._pending_buy_notional(ctx)
  ```
  Verified: this variant gives **identical trade lists** on build, unseen, slip2 and delay1m, so no tested result changes. It only closes the latent holdout/paper path.
- **Spec erratum (orchestrator / idea-agent):** §3 writes the cap as `0.97 × (ctx.cash − P)` in two places. It should be `0.97 × ctx.cash − P` (known_bugs #37, 0092 entry). This is a stricter cash cap, made before any test has run, and it changes no 2010-2022 trade. The orchestrator decides whether it needs a new id. Without the erratum, the code fix would differ from the literal spec.
- Keep the round-2 guards as they are.

## Notes for downstream agents
- Runner: minimum cash/PV across the gauntlet is listed under #18 above. Any negative cash invalidates the run.
- Analyst: #19, #29 and #38 (0096: group by Exit Time) apply. Gate 5 drops the best trim, never an end-of-test row.
- Forward-tester: compute E on adjusted closes (#39, 0102). The strategy raises on any missing or extra bar, so a data gap after `data.py update` stops the run. That is the intended behaviour: fix the data, don't remove the guard.

Round 2 verdict: FAIL

## Changes (round 3, coder)
- Initial-buy and restore caps now `avail = 0.97 * ctx.cash - P` (P = pending BUY notional, qty > 0). Both skip with `continue` when `avail <= 0`. Sleeve (0.24) and room caps are unchanged. No other edits.

---

# Review — 0103 overextension trim (round 3, final)

Files reviewed: `strategy.py` (106 lines, round 3, re-read), amended `spec.md` (lines 16 and 19: cap `0.97 × ctx.cash − P`, pre-test erratum noted on line 16), `lab/known_bugs.md` (all items, including both #41 entries), FILL RULES in `tools/local_engine.py`.
Checks run (harness in a private scratch dir; every symbol's data cut at 2022-12-31 by a loader filter, asserted after each run; no performance numbers read):
- (a) Round-3 code vs a round-2 reconstruction (round-3 source with the two cap lines put back to `0.97 * (ctx.cash - P)`, no `avail <= 0` skip), trade-for-trade hash on build, unseen, slip2, strict and delay1m.
- (b) An instrumented copy that logs every initial-buy and restore cap evaluation (it gives the same trade hash as the plain code).
- (c) Synthetic same-bar restores (mock ctx), the initial-buy `avail <= 0` skip, and truncating the SPY, IWM and QQQ files mid-test.
- (d) Re-ran the 2017 H1 trace.

## Round 2 fix (#37 0092 / #41 0103 note, buffer on the residual): fixed

| Check | Result |
|---|---|
| Edit landed | Lines 73 and 99: `avail = p["cash_use"] * ctx.cash - self._pending_buy_notional(ctx)`, followed by `if avail <= 0: continue` (74-75, 100-101). This matches spec lines 16 and 19 literally. P still filters `o.qty > 0` and prices at the signal-bar close (19-27, #36). Restore qty (103) = min(trimmed, floor(avail/close), floor(room/close)). Sleeve cap 0.24 × PV (76) and room cap (102) are unchanged. |
| Trades unchanged | Identical trade lists, round 3 vs round 2, on all 5 windows (build, unseen, slip2, strict, delay1m). Minimum cash/PV after any non-end fill is also unchanged: build 5.53%, unseen 3.90%, slip2 5.47%, strict 5.53%, delay1m 5.21%. Never negative. |
| Synthetic A (the round-2 mock: SPY/QQQ FULL at 30% of PV, IWM/DIA HALF at E +3%, cash 11,984) | Orders IWM +97 (room-capped) and DIA +15 (cash-capped). Committed 11,536 = **96.26% of cash** (cap 97%). Round 2 committed 98.84%. Cash after fills stays positive with a +3% gap plus 5 bps. |
| Synthetic E (FULL sleeves drifted to 33.5%, cash 4,984, both restores cash-limited) | IWM +46 = **95.06% of cash**. DIA: avail is 96 (> 0) but under one share, so qty 0, no order, and it stays HALF to be re-checked next week. Never above 0.97 × cash. |
| Alignment guards | Unchanged. There are 3 `raise`s (38, 45, 52), in the same order and before the `last_week` latch (58). Truncating the SPY, IWM or QQQ file at 2017-03-15 raises on 2017-03-16 in every case (#41, 0099). |

## Coder's question: initial buy with `avail <= 0` leaves the state unset

- **Behaviour (synthetic C):** a pending buy of 10,000 against 10,000 cash on the first bar means no initial orders, `state` stays `{}`, and the week latch is used up. The next ISO week (pending cleared) buys all 4 sleeves and sets FULL. Committed 96.0% of cash.
- **Acceptable:** yes. With `avail <= 0` the spec formula gives qty 0 and the spec says nothing about a retry. Re-evaluating on the next weekly bar is the conservative reading. The alternative (round 2) set a state with 0 shares, which left a sleeve that could never trim or restore.
- **Cannot trigger in tested windows:** the initial path runs only on the first processed bar of each window (build/slip2/strict 2017-01-03, unseen 2010-11-01, delay1m 2017-02-01), 4 evaluations each. On those bars the book starts all cash, so avail >= 0.97 × cash − 0.72 × PV > 0. The minimum logged avail was about $37k. There were 0 `avail <= 0` skips on any initial or restore evaluation in any window.
- **Side effect:** a sleeve without a state uses the stateless "missing bar -> continue" branch (44-46, 49-50). A missing bar is still caught one bar later by the date-mismatch raise (52), as in round 2. This is unreachable in tested windows.

## Known-bugs checklist (round 3)

| # | Status | Reason (lines) |
|---|---|---|
| 1-5 | OK | Unchanged. Data comes only from ctx/bars (31, 47, 60-62). All orders next open (13, 84, 94, 105). Warmup 205 with guards (32, 49). E recomputed each evaluation (61-62). |
| 6 | OK | Every sleeve is evaluated each ISO week. Missing or misaligned bars raise (38, 45, 52). |
| 7 | OK | `0.97 × cash − P` in both buy paths (73, 99), with P = pending BUY notional. 4 fixed sleeves. |
| 8 | OK | `waiting` (66) blocks a new order while any order on the symbol is pending (70, 87). |
| 9 | N/A | No stops or targets. |
| 10 | OK | PV- and close-based sizing, whole shares, `qty > 0` guards (83, 104). |
| 11 | N/A | Long only. Trim <= `shares//2` (93). |
| 12-14 | OK | Index ETFs, data from 2010-01-04, relative rule. |
| 15-16 | OK | Daily. No prints. |
| 17 | Runner | Check the Params line in stats.json. |
| 18 | OK | Minimum cash/PV is listed above. The latent same-bar over-commit is closed (synthetics A and E stay <= 97%). |
| 19 | APPLIES, analyst | Rows are trims plus end-of-test rows. PF is inflated. Judge on gates 6 and 7. |
| 20 | N/A | No MOC. |
| 21 | OK | 4% flat-book buffer at start (4 × 24% = 96%), and cash is 3% of the total from now on. |
| 22-23 | N/A | One leg per sleeve. No same-bar round trips. |
| 24 | OK | No moves above 25%. |
| 25-28 | N/A | No calendars, volume or range indicators. |
| 29 | APPLIES | strict = build (identical trades confirmed again). Only delay1m tests gate 4. |
| 30-32 | N/A | Daily ETFs. |
| 33 | OK | ISO week from bar t's own date (54-55). |
| 34 | OK | Not leveraged. |
| 35 | Analyst | Sleeves trim on the same open (2017-02-13 QQQ and DIA). |
| 36 | OK | `o.qty > 0` (23). |
| 37 (0094/0095/0101/0104, alignment) | OK | Unconditional raise after warmup on any mismatch (52). Missing-bar raises at 38 and 45. |
| 37 (0092, buffer on the residual) | OK | Fixed, see above. |
| 37 (0099, initial block eats the first period) | OK | The initial buy is the first week's evaluation and buys half when E >= 0.10 (77-79). |
| 38 (0096, group by Exit Time) | APPLIES, analyst | Every row's Entry Time is the first fill. |
| 38 (0092, latch) | OK | `last_week` is set after the guards (58). |
| 38 (0105, short books) | N/A | Long only. |
| 39 (0102, adjusted quotes) | Forward-tester | Compute E on adjusted closes. |
| 39 (0097, warmup > history) | OK | The first processed bar is each test's first bar. No forced-cash span. |
| 40 | N/A | No named tail event. |
| 41 (0100, silent-when-flat guard) | OK | The date-mismatch raise is unconditional (52). A pre-start missing bar raises at the first processed bar (round-2 synthetic). The stateless skips (44-46, 49-50) are reachable only before a sleeve's first buy, and a mismatch is caught the next bar. |
| 41 (0099, file ends early) | OK | Truncating SPY, IWM or QQQ raises the next bar (38 or 45). |

## Spec vs code (round 3)

Lines 16 and 19 (cap `0.97 × ctx.cash − P`) now match the code at 73 and 99 exactly. Every other rule is unchanged from the round-1/2 rule-by-rule check (weekly first processed bar, E definition, initial half buy when stretched, trim floor(shares/2) storing `trimmed`, restore `trimmed` with cash and 0.24 × PV room caps, E < 0 covered by `<= 0.06`, no stops, next open). The `avail <= 0` skip on the initial buy is an interpretation of an unspecified case and is accepted above. No missing or extra rules.

## Trace (IWM, 2017-01-01..2017-06-30, re-run on round-3 code)

1. **Signal, 2017-01-03.** Close 120.0717, E +13.53%, so the sleeve buys half: 99 shares, HALF, trimmed 100. Same bar: SPY 124, QQQ 214, DIA 145 (cash 100,000; avail 97,000 − P per sleeve).
2. **Fill, 2017-01-04.** Next open plus 5 bps.
3. **2017-02-13.** QQQ −107 and DIA −72 trims. IWM is still HALF with E > 0.06, so no order.
4. **Restore signal, 2017-04-17.** Close 120.213, E +5.62%, cash 41,131. Caps: trimmed 100, cash cap 331, room 108, so +100, FULL.
5. **Fill, 2017-04-18.** Position 199, average 120.1819. No row (#19).
6. **End of test, 2017-06-30.** Row: Entry 2017-01-04, 199 shares, exit 125.153, P&L 989.25 = (125.153 − 120.1819) × 199.
7. **Cross-check.** QQQ trim row: 107 shares, 112.2185 → 120.0503, P&L 838.01. Identical to rounds 1 and 2.

## Notes for downstream agents

- **Runner:** minimum cash/PV per window is listed above. Any negative cash invalidates a run.
- **Analyst:** #19, #29 and #38 (0096) apply. Gate 5 drops the best trim row, never an end-of-test row. Count trim events for gate 7 from rows whose Exit Time is not the final bar.
- **Risk-sizer / forward-tester:** an initial sleeve with avail > 0 but under one share gets a state with 0 shares (76-83). It then never trims (needs `shares > 1`, 92) and never restores, and does this silently. Unreachable at $100k. In paper trading, require 0.24 × PV >= 2 × the highest sleeve price (about $5k+ at current SPY prices). Assert date alignment before day 1 (#41). Compute E on adjusted closes (#39). The strategy raises on any data gap: fix the data, don't remove the guard.

VERDICT: PASS
