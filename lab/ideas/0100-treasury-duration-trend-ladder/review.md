# 0100 — Code review (round 1)

Files read: spec.md, strategy.py (56 lines), lab/known_bugs.md (#1-38; #37-38 were added while this review was in progress), FILL RULES + Engine/Ctx in tools/local_engine.py.
Data checked: lab/data/1Day/{SPY,TLT,IEF,SHY}.csv through 2022-12-30 only (no 2023+ looked at). No performance numbers were viewed.

## Spec rules vs code

| Spec rule | Code | Status |
|---|---|---|
| Processed bar: SPY/TLT/IEF/SHY all present, last 155 bars share dates | L14-21 (presence, len 155, date equality vs SPY) | OK |
| sT, sI = mean of last 150 closes ending at t | L33 `hists[sym][-n:]`, n=150; `ctx.history` includes bar t (engine L123-126) | OK |
| Holding TLT: stay unless close < 0.99·sT | L35 `c >= band_lo*avg` when `holding` | OK (equality stays, as spec "unless <") |
| Not holding TLT (incl. just dropped): TLT only if close > 1.01·sT | L35 `c > band_hi*avg`; `cur=="TLT"` is False for non-TLT holders | OK |
| Then IEF with same hysteresis (stay >= 0.99·sI if held, else enter > 1.01·sI) | L41 `trend("IEF", cur=="IEF")`; when TLT is dropped, cur is TLT so IEF uses the entry band, as spec says | OK |
| Else SHY; test order TLT, IEF, SHY | L39-44 | OK |
| SHY held and nothing qualifies -> no change | want="SHY"==cur -> L45 return | OK |
| Switch only if D differs and no order pending | L24 `ctx.pending()` (all orders, both sides, #36), L45 | OK |
| Sell held, buy D, both next open | L53, L56 `at="next_open"` | OK |
| qty = floor(0.97·(cash + 0.97·qty_old·close_old)/close_D) | L52, L54 (`int(x // c)` = floor for positive values) | OK |
| Start of test: 0.97·cash | cur=None -> proceeds=0 -> L54 | OK |
| One position; held ETF checked every bar | L28 reads positions from engine each bar; max positions observed = 1 | OK |
| Window 150, band 1%, warmup 155 | L7-8 | OK |

Note on L37: `p` is rebound after `trend` is defined; the closure reads `p` at call time (L39+), so `band_lo/band_hi` exist. Works, slightly fragile style; not a defect.

Independent check: I recomputed the signal state machine from raw closes (no engine) from 2017-01-01 and from 2010-11-01. The switch dates match exactly the engine's fill sequence (fills one bar later): 14 holdings in build (including the first buy) and 38 in unseen. **Heads-up for the orchestrator/analyst:** the spec's "~10-25 switches a year" expectation is far off. The code implements the rule faithfully; the low count comes from the rule itself (the 1% band on a 150-day mean), not from a bug. Gate 1's ">= 30 trades" is pre-registered and must not be changed.

## known_bugs.md checklist

| # | Status | Reason |
|---|---|---|
| 1 | OK | Only `ctx.history`/`bars`/`ctx.position`/`ctx.cash`; no file or global data. |
| 2 | OK | All orders `next_open` (L8, L53, L56); spec §5 says next open. |
| 3 | OK | Daily bars only; no clock-time rules. |
| 4 | OK | L17 requires 155 bars >= 150 window; warmup_bars=155 (L7). |
| 5 | OK | Means recomputed every bar from fresh `history` (L16, L33); nothing cached. |
| 6 | OK | Held ETF re-read from engine every processed bar (L28); every holding always faces the signal. |
| 7 | OK | Single slot; any pending order blocks new orders (L24). |
| 8 | OK | No stops/targets; L24 prevents a second exit while one is pending. |
| 9 | N/A | No stop/target pairs. |
| 10 | OK | Whole shares, qty>0 check (L55); allocation ~97% (see #18/#21/#34). |
| 11 | N/A | Long only. |
| 12 | N/A | ETFs only. |
| 13 | OK | L14 skips bars missing any symbol; all four have identical 3,272-bar calendars 2010-01-04..2022-12-30 (0 missing/extra). |
| 14 | OK | Only relative rules (close vs own mean). |
| 15 | OK | Daily; spec uses daily periods (build 2017-2022, unseen 2010-11..2016). |
| 16 | OK | No prints. |
| 17 | OK | Engine writes Params; runner to verify per test. |
| 18 | OK | Buy sized from cash + 0.97-haircut sale estimate, x0.97. End-of-bar cash never negative in build, unseen, slip2, delay1m (min end-of-bar cash about $2.2k-3.0k, on the first fill day); max gross/equity 0.9779 (unseen 2010-11-02). See gap analysis below. |
| 19 | N/A | No partial sells/adds: each holding is one buy and one full sell = one trades.csv row. |
| 20 | N/A | No MOC orders. The final row of each test is the engine's end-of-test close at the last close (a mark-to-market, not a signal exit); analyst should note it for gate 5. |
| 21 | OK | First buy is 0.97·cash. Largest next-open/close gaps 2010-2022: TLT +7.39% (2020-03-09), IEF +2.37%, SHY +0.43%. First fills: build/slip2 2017-01-04 SHY, delay1m 2017-02-02 SHY, unseen 2010-11-02 TLT. All were well inside a 3% buffer. A first-day TLT buy right before a 2020-03-09-type gap would exceed it, but no test starts there. |
| 22 | OK (note) | One position at a time, so one row per holding, not per leg. Rows include SHY "parking" periods, which count as trades and enter PF with near-zero P&L. The analyst should say so. |
| 23 | N/A | No same-bar round trips. |
| 24 | OK | Bond ETFs: no daily |return| > 7.6% through 2022. Moves above 4% are all on real dates (2011-08-11, 2016-11-09, 2020-03 crash week). OHLC is consistent; TLT 2020-03-17/18 ranges of 8-10% are real (illiquid Treasury market). Nothing looks like an adjustment artifact. |
| 25 | N/A | No hard-coded calendar. |
| 26 | N/A | No volume. |
| 27 | N/A | No dollar volume. Adjusted closes include yield; that is intended (spec §7). |
| 28 | N/A | No range indicators. |
| 29 | NOTE | Market orders only, so `strict` == `build` and gate 4 "strict" tells you nothing; only delay1m tests anything. |
| 30 | N/A | Daily. |
| 31 | N/A | Daily. |
| 32 | N/A | ETFs. |
| 33 | N/A | No calendar rule; signal is evaluated every processed bar. |
| 34 | OK | Same-bar orders fill in `symbols` order (SPY, TLT, IEF, SHY). A switch into a ticker listed earlier than the one held (SHY->TLT, SHY->IEF, IEF->TLT) buys before it sells, so cash goes negative inside the bar (7 fills in build, 20 in unseen). The sell lands on the same open, so the end-of-bar result is the same as sell-then-buy. No interest is charged and nothing is rejected (#18), so this does not change P&L. Unlevered ETFs, so no leverage scaling is needed. |
| 35 | N/A | One package at a time. |
| 36 | OK | `ctx.pending()` is used only as a blocker, never for sizing or slot counts, so the side filter is not needed. Orders are next_open on a shared calendar, so they always clear on the next bar. An exit and a new signal on the same bar is impossible by construction: one combined switch order set is placed. |
| 37 | **PROBLEM** | L14-15 and L19-21 return silently, before the held ETF is checked. One missing bar of SPY, TLT, IEF or SHY freezes the held position: about 155 processed bars with no exit logic (#6). The 2010-2022 calendars match exactly (0 mismatches over 3,272 bars), so build and unseen are clean. The failure would appear only in holdout or paper. Fix below. |
| 38 | N/A | No rebalancing or scaling. One row per holding. |

### Gap risk on switches (sell old + buy new at the same open)
With cash ~0 before the switch, end-of-bar cash goes negative only if gap(new)/gap(old) > 1/(0.97·0.97) x (1-s)/(1+s), about 1.063 at 5 bps and 1.061 at 10 bps.
Worst gap ratio for each switch pair, 2010-2022:

| Switch | Worst ratio | Date |
|---|---|---|
| SHY->TLT | 1.0697 | 2020-03-09 |
| IEF->TLT | 1.049 | |
| TLT->SHY | 1.028 | |
| TLT->IEF | 1.021 | |
| SHY->IEF | 1.020 | |
| IEF->SHY | 1.012 | |

Only SHY->TLT on 2020-03-09 would breach the threshold, and only by about 0.6% of equity. No switch fills on any day in March 2020 in any test, so the actual runs never breach. **Skeptic/forward-tester note:** a SHY->TLT switch on a crisis gap day can be about 100.6% invested for one bar. The size is immaterial, but it is not zero.

## Trade trace (build start, 2017 H1, from a scratch run; no stats viewed)
1. 2017-01-03 (first processed bar in window, cur=None): TLT is not > 1.01·sT and IEF is not > 1.01·sI, so D=SHY. qty = floor(0.97·100000/68.3856) = 1418. Buy placed with next_open.
2. 2017-01-04 fill: SHY open 68.3612 x 1.0005 = 68.3954. Cash 100000 − 1418·68.3954 = 3014.3.
3. 2017-04-18 signal: TLT close 94.3764 > 1.01·sT, so D=TLT ≠ SHY. Sell 1418 SHY. Proceeds estimate 0.97·1418·68.7774 = 94600. Buy qty = floor(0.97·(3014.3+94600)/94.3764) = 1003.
4. 2017-04-19 fills, in symbol order: TLT buy first at 93.9224·1.0005 = 93.9694 (cash briefly −91.2k), then SHY sell at 68.7531·0.9995 = 68.7187. End-of-bar cash is positive.
5. SHY row: (68.7187 − 68.3954)·1418 = 458.5, matching trades.csv.
6. TLT held to 2017-06-30. The test ended and the engine closed it at the last close 95.0931·0.9995 = 95.0456. That row is the end-of-test mark (#20 note), not a signal exit.

## Fixes required
1. **L14-15 and L19-21 (#37):** keep the warmup skip (`len(h) < 155` -> return). After warmup, fail loudly on any calendar mismatch instead of skipping. Missing symbol in `bars`: `raise RuntimeError(f"0100: {s} missing at {t}")`. Date mismatch in the 155-bar window: `raise RuntimeError(f"0100: 155-bar dates differ at {t}")`. At minimum, raise whenever a position is held (`ctx.positions()` non-empty). This keeps the spec's processed-bar definition unchanged. It never triggers on 2010-2022 data, so build and unseen results are unaffected. It turns a silent freeze in holdout or paper into an error a human will see.

Everything else passes. After this fix the next round should only need to confirm the guard: a synthetic test that deletes one IEF bar while TLT is held must raise, not hold silently.

## Notes for downstream agents
- Analyst: IEF buy-and-hold (BHI) for gate 6C is not produced by the engine (benchmark = SPY). Compute it from lab/data over the same dates.
- Analyst: trades are whole holdings, including SHY parking periods. The last row of each test is an end-of-test mark.
- Skeptic: #29 (strict == build). The 2020-03-09 SHY->TLT gap edge case did not occur in any test. No data artifacts in TLT/IEF/SHY through 2022.

Round 1 verdict: FAIL

## Changes (round 2, coder)
- strategy.py: moved the held/cur lookup to the top of on_bar. Added `exposed` (ETF held or order pending) and a `skip()` helper. A missing symbol in `bars` or a 155-bar date mismatch now raises `RuntimeError(f"0100: dates misaligned at {t}")` when exposed, and returns silently only when flat with nothing pending. The `len < 155` warmup skip is unchanged. No rule change.

# 0100 — Code review (round 2)

Files read: spec.md, strategy.py (64 lines), lab/known_bugs.md (all entries, including the duplicate-numbered #37/#38/#39 under "Added by reviewer", and #39-40), engine Ctx/run (tools/local_engine.py L95-135, L233-262).
All runs used data cut at 2022-12-31 (bars after that were dropped in memory before running). No 2023+ data and no performance numbers were viewed. Scratch scripts: /tmp/claude-1000/s/752982250201/scratchpad/rv.py, ind.py, tail.py.

## What changed (L13-33)
- L15-16: `held`/`cur` are read from the engine before any return (#6).
- L19: `exposed = bool(held) or bool(ctx.pending())`.
- L21-24: `skip()` raises `RuntimeError` when exposed and returns silently when flat with nothing pending.
- L26-27: a symbol missing from `bars` calls `skip()`. L32-33: a 155-bar date mismatch calls `skip()`. L29-30: the warmup `len < 155` return stays silent.
- L35-64 (pending blocker, hysteresis, sizing, orders) are the same as round 1's L24-56.

## Guard verification
| Check | Result |
|---|---|
| Real windows: build, unseen, slip2, strict, delay1m (start 2017-02-01), and a run from 2010-01-01 (engine warmup) | No raise in any of them. The trade rows (entry date, symbol, exit date, qty) are identical to a copy of strategy.py with the `raise` replaced by `return`. That means the trading logic is unchanged, and the guard never fires on 2010-2022 data. |
| Test start, flat (first bar in each window) | No raise. First fills: build/slip2/strict 2017-01-04 SHY, delay1m 2017-02-02 SHY, unseen 2010-11-02 TLT. |
| Engine warmup | The engine gates `on_bar` on the SPY cursor >= 155. The first processed bar is in mid-Aug 2010 (first fill 2010-08-17), well before the unseen start of 2010-11-01. The L29-30 return is never reached in practice (#39 warmup: N/A, no forced cash). |
| SHY held and nothing qualifies | `exposed` is True, the dates align, want == cur, so it returns at L53-54 with no raise. This is covered by the build/unseen runs: SHY parking holdings run for months. |
| Synthetic A: delete IEF 2017-06-01 while TLT is held | NEW raises `0100: dates misaligned at 2017-06-01`. The silent variant keeps TLT 2017-04-19 -> 2018-01-22 with no error. |
| Synthetic B: delete SPY 2018-03-01 (SHY held) | Raises. Without SPY at t, the engine still calls on_bar because the SPY cursor >= warmup, and L26 catches it. |
| Synthetic C: delete TLT 2012-06-01 (unseen, TLT held) | Raises. |
| Synthetic D: delete TLT on 2017-04-19, the fill bar of a pending SHY->TLT switch | Raises. `exposed` catches it through both the held SHY and the pending order. |
| Synthetic E: delete IEF 2016-11-15 (before the build start, flat at start) | No raise, as designed. The first buy slips from 2017-01-04 to 2017-06-30 (TLT), about 6 months of silent cash. See note 1. |

Independent recompute (raw closes, no engine) of the hysteresis state machine: 14 switch signals in build and 25 in unseen. Each one matches the engine's rows exactly, with the fill one bar later. **Correction to round 1:** unseen has 25 holdings, not 38. Unseen has 13 buy-before-sell switches (#34), not 20. Build is unchanged (14 holdings, 7 buy-before-sell switches). These counts do not change any conclusion.

## known_bugs.md checklist (round 2)
Items 1-36 and round 1's #38 (Exit-Time grouping) are unchanged from round 1. Lines L35-64 are the same logic, and the trade rows are identical. Round 1's line numbers moved by +8 (for example, the pending blocker is now L36, the held lookup L15, orders L61/L64).

| # | Status | Reason |
|---|---|---|
| 1-36 | as round 1 (OK/N/A/NOTE) | Logic unchanged. Verified by identical trade rows on all five windows. |
| 37 (0094: alignment check freezes held position) | **OK** | L15-33: after warmup, any missing symbol or 155-bar date mismatch raises while held or while an order is pending. Synthetic A-D all raise. 2010-2022 has 0 mismatches, so no false raise. |
| 37 (0095: processed-bar filter / period marker) | OK | No period marker. The held position is read before any return (L15). |
| 37 (0101: per-symbol continue) | N/A | No ranking loop. |
| 37 (0092: residual cash buffer) | N/A | One buy per bar. The buffer is on the total (L62). |
| 37 (0099: initial-position block swallows first evaluation) | OK | No separate initial block. The first processed bar buys D from the full rule (L47-64). |
| 37 (0104: silent return on N-bar date mismatch) | OK | Same as the 0094 item. |
| 38 (0096: group by Exit Time) | N/A | One position. Each row is one holding. |
| 38 (0092: once-per-period latch) | N/A | Evaluates every bar. No latch. |
| 38 (0105: short books) | N/A | Long only. |
| 39 (0102: adjusted vs unadjusted signal) | OK (note) | The signal is close vs the 150-day mean of ADJUSTED closes with a 1% band. TLT pays monthly. Over 150 bars, the adjusted mean sits about 0.3-0.6% further from an unadjusted mean (roughly half a period's yield), which is half the band. The forward-tester must compute sT/sI on dividend-adjusted closes, or the live switches will differ. |
| 39 (0097: warmup longer than pre-start data) | N/A | warmup 155 -> first processed bar Aug 2010, before 2010-11-01. |
| 40 (event date vs bar) | OK (note) | Spec section 7 names the 2013 taper, March 2020 and 2022. Holdings on those bars: 2013-05-22 and 2013-06-24 SHY (taper dodged by the rule's state, not measured on TLT). 2020-03-09 and 2020-03-18 TLT (the March 2020 whipsaw WAS held and is measured in build/slip2/delay1m). 2022-06-14 and 2022-10-24 SHY. Skeptic: the 2013 taper tantrum was not experienced in TLT/IEF, so unseen says nothing about a held-TLT taper. |

## Trade trace (2017 H1 run, rows only)
Unchanged from round 1 and reconfirmed. Signal 2017-01-03 (flat, D=SHY), buy 1418 SHY filled at the 2017-01-04 open. Signal 2017-04-18 (TLT > 1.01·sT), sell 1418 SHY and buy 1003 TLT, both filled at the 2017-04-19 open. The SHY row closes 2017-04-19. TLT is held to 2017-06-30, where the engine's end-of-test close books it (mark-to-market, #20).

## Notes (not defects)
1. **Silent at start when flat (forward-tester).** The guard is silent when flat, which is what the round 1 fix asked for at minimum. The strategy is flat only before its first fill, so the only exposure is a date mismatch inside the 155 bars before a run starts: the strategy then sits in cash for up to 155 bars with no error (synthetic E: about 6 months). Every gauntlet start's pre-window is in 2010-2022 data, which has 0 mismatches (holdout's pre-window is 2022 H2, also clean). Paper trading, though, starts on freshly updated data. Forward-tester: before day 1, assert that SPY/TLT/IEF/SHY share their last 155 dates, or log that the first order was placed.
2. **Holdout crash behaviour (orchestrator).** If a mismatch occurs in 2023+ data while a position is held, the holdout run will stop with `0100: dates misaligned at <t>`. That is the intended loud failure. The engine writes results/holdout/stats.json only after a run completes, so a crash does not use up the one-time exam. Fix the data (`data.py`) and rerun. Do not edit strategy.py.
3. Round 1 notes for the analyst and skeptic still apply (BHI computed from lab/data, SHY parking rows, end-of-test mark, strict == build, 2020-03-09 SHY->TLT gap edge case).

VERDICT: PASS
