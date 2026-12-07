# 0093 — Code review (round 1)

Files: `spec.md`, `strategy.py` (50 lines), `lab/known_bugs.md` #1-36 plus the items added during this review (#37 alignment guard, #38, second #37 adjusted vs unadjusted), FILL RULES in `tools/local_engine.py`.
Data checks used `lab/data/1Day` through 2022-12-31 only. The only engine run was 2017-01-01..2017-06-30, and its summary output was discarded.

## Known bugs checklist

| # | Status | Reason (lines) |
|---|---|---|
| 1 | OK | All data comes from `ctx.history`/`ctx.closes`/`bars` (L20-29, 44-48). There are no file reads and no globals. |
| 2 | OK | Both orders use `fill="next_open"` (L13, 39, 50). The spec (sections 3 and 5) says next open both ways. |
| 3 | OK | Daily bars only. No clock-time rules. |
| 4 | OK | `warmup_bars=105` (L12). `len(spy_dates) < 105` returns (L21-22), and `len(xs/ief) < 100` skips (L30). |
| 5 | OK | Ratios and the mean are recomputed every bar from the last 100 closes ending at t (L27-34). Nothing is cached. |
| 6 | OK (see #37) | Held ETFs are checked for exit on every processed bar (L36-39). Early returns (L18-25) only happen on non-processed bars, as the spec requires. From 2010 to 2022, SPY/HYG/LQD/IEF dates match exactly (0 missing, 0 extra), so no held position goes unchecked. See risk note 3 for the holdout. |
| 7 | OK | Each sleeve is one symbol. Entry needs `position==0 and not pending(x)` (L40). The second same-bar buy subtracts the first buy's notional (L44-45). |
| 8 | OK | The exit is placed only if `not ctx.pending(x)` (L38). `ctx.close` cancels other orders for the symbol. |
| 9 | N/A | No stop or target orders. |
| 10 | OK | `floor(min(0.47*PV, 0.97*(cash-P)) / close)` (L46-48), with a `qty > 0` guard (L49). Gross is at most 94% at the signal close. |
| 11 | N/A | Long only. `position > 0` and `== 0` branches. No shorts are possible. |
| 12 | N/A | ETFs only. |
| 13 | OK | A missing symbol in `bars` returns (L18). All four symbols have data from 2010-01-04. |
| 14 | OK | Relative rule only (ratio vs its own 100-day mean). No absolute price levels. |
| 15 | OK | Daily data with the daily gauntlet periods (spec section 6 matches `gauntlet.json`). |
| 16 | OK | No prints. |
| 17 | N/A | This is for the runner. Check the `Params` line in each stats.json. |
| 18 | OK | Cash cap B = 0.97 × (cash − pending buys) (L47). See the gap check below. |
| 19 | N/A | No partial sells or adds. Each row is one full round trip. |
| 20 | N/A | No MOC orders. Note for the analyst: any position open at a test's end is closed at the last close as its own row. This is a mark-to-market, not a signal exit (the 2017 H1 trace's LQD row is one). |
| 21 | OK | The gap check is below. The worst next-open gap after an entry signal from 2010 to 2022 is +0.65%, against the ~3.0% that 0.97 allows. |
| 22 | N/A | Not hedged. The two sleeves are independent single-leg trades. |
| 23 | N/A | No same-bar round trips. |
| 24 | OK | Scanned HYG/LQD/IEF from 2010 to 2022 for close-to-close moves over 3% and open gaps over 2%. Every hit is a real market event: 2010-05-10 (euro rescue), 2011-08-08/09 (US downgrade), 2011-11-28, Mar-Apr 2020 COVID and Fed facility (04-09), 2022-06-13, 2022-11-10 (CPI). No moves over 7.4% (LQD 2020-03-23 Fed announcement). No isolated spike-and-revert artifacts. OHLC is consistent on every bar. |
| 25 | N/A | No hard-coded calendars. |
| 26 | N/A | No volume rules. |
| 27 | N/A | No dollar volume. Adjusted closes are intended here (total-return ratio). See ex-dividend below. |
| 28 | N/A | No range-based indicators (close only). |
| 29 | NOTE | Market orders only, so `strict` will equal `build`. Gate 4 "strict" passes automatically and is not evidence. Only `delay1m` tests anything. |
| 30 | N/A | Daily. |
| 31 | N/A | Daily. |
| 32 | N/A | ETFs. |
| 33 | N/A | No calendar rules. |
| 34 | N/A | No leveraged ETFs. Same-bar fills go in `symbols` order (HYG before LQD). This is harmless here because exit proceeds are never counted toward buys. |
| 35 | N/A | Single-leg rows. Two sleeves entering on the same bar (e.g. 2017-01-04) are separate, independent trades and are correctly separate rows. |
| 36 | OK | L44-45 keeps only `o.qty > 0` from other symbols, so the symbol's own or the other sleeve's pending exit sell is excluded. Synthetic test (mock ctx): HYG exit placed and LQD entry signal on the same bar, cash 55k, PV 100k, LQD close 110. The LQD buy was 427 shares, which equals `floor(min(47000, 0.97*55000)/110)`, so the pending sell was not subtracted. Both-buys case with cash 80k: LQD got 291, which equals `floor(0.97*(80000-427*110)/110)`, so the pending buy was subtracted. Misaligned-date case: no orders. From 2010 to 2022 there is no bar where one sleeve exits while the other enters, but the code handles it correctly. |
| 37 (alignment) | **PROBLEM** | L18-25 silently `return` before the exit check (L36-39) whenever any of the 105 dates disagree or a symbol is missing from `bars`. One missing HYG/LQD/IEF/SPY bar would freeze a HELD sleeve with no exit logic for up to 105 bars (#6). There are 0 mismatches from 2010 to 2022, so build and unseen are unaffected, but holdout and paper are unguarded. **Fix:** at L18-19 and L24-25, instead of `return`, `raise RuntimeError(f"0093: {s} dates misaligned with SPY at {t}")` (at minimum when `ctx.position('HYG') or ctx.position('LQD')` is non-zero, or on any pending order). This does not change any 2010-2022 result, so it is not a rule change and needs no new idea id. |
| 38 | N/A | Not a rebalancing or scaled book. Each row is one round trip. |
| 37 (adjusted vs unadjusted, duplicate number) | NOTE | The ratio uses adjusted closes. Live HYG/LQD quotes drop ~0.3-0.5% on each monthly ex-date (IEF ~0.2%). Over a 100-bar mean that is ~3 ex-dates, roughly 1% of ratio drift, which is about the size of the 1% band. A paper/live signal on raw quotes would differ from the backtest. **Forward-tester:** compute ratios on dividend-adjusted closes (e.g. re-pull adjusted history each day) or add distributions back. |

## Spec rules vs code

| Spec rule | Code | Status |
|---|---|---|
| Processed bar: all 4 symbols present and the last 105 dates equal SPY's | L18-25 compares `Bar.t` lists of length 105 for HYG/LQD/IEF vs SPY | OK |
| ratio = close(X)/close(IEF), M = mean of the last 100 ratios ending at t, per sleeve | L27-34. The windows are date-aligned because 100 < 105 and the dates are already verified equal | OK |
| Flat and no pending order: enter when ratio ≥ 1.01 × M | L40-42 `>= (1 + 0.01) * m` | OK |
| Held and no pending sell: exit when ratio ≤ 0.99 × M | L36-39 `<= (1 - 0.01) * m`, `ctx.close` (sell all). `not pending(x)` is equivalent because a held sleeve can never have a pending buy | OK |
| 1% hysteresis band: no action inside (0.99M, 1.01M) | Held: only `<= 0.99M` exits. Flat: only `>= 1.01M` enters. Confirmed on real data: HYG held on 2017-04-17 at ratio/M 0.9959, exited on the 04-18 signal at 0.9898 | OK |
| Next processed bar open fill | `at="next_open"`. Orders from bar t fill at t+1's open before on_bar(t+1) runs | OK |
| qty = floor(min(0.47·PV, 0.97·(cash − P)) / close_t), P = other pending BUYs at signal close | L44-48. Pending buys can only come from the same bar (earlier ones have already filled at this open), so `bars[o.symbol].c` is that order's signal close | OK |
| Max 2 positions, gross ≤ 100%, no leverage, no extra stop, proceeds stay in cash | One sleeve per ETF. 2 × 47% = 94% plus the gap. No other orders | OK |
| SPY and IEF never traded | Only HYG/LQD are passed to buy/close (L28) | OK |

No missing, different or extra rules. The only failing item is the #37 fail-loud guard, which is a safety requirement, not a rule difference.

## Cash, gap and 0.97 buffer (exposure only)

When the book is flat, A (47% PV) binds, so two same-bar entries are about 94% gross. Overshooting 100% would need a gap above about 6%. B binds only when one sleeve is held and the other enters. Cash then goes negative only if next open × 1.0005 > close / 0.97, i.e. a gap of about +3.0%.

I replicated the signal state machine from 2010 to 2022 (signals only, no P&L). The largest next-open gap after any entry signal was +0.65% (HYG, signal 2022-08-10). In unseen the largest was +0.26% (2010-11-01). Entries cannot signal inside the March 2020 crash (ratio far below M). The large up-gaps (2020-03-13, 03-20/23, 04-09) came while the sleeves were flat with no signal, and while flat A binds anyway. There is no negative-cash path in build, unseen or delay1m.

## HYG/LQD adjustment and ex-dividend check (through 2022)

`data.py` scales o/h/l by the same factor as c (adjclose/close). That keeps each ex-date open continuous with the prior adjusted close. HYG and LQD pay monthly, so an unadjusted series would show a ~0.3-0.5% drop on the first trading day of each month. Measured 2010-2022 mean return on that day vs other days:

- HYG: +0.049% vs +0.017% (gap +0.059% vs +0.016%)
- LQD: +0.011% vs +0.015%
- IEF: -0.013% vs +0.012%

There is no ex-dividend drop, so the adjustment works. Note for the skeptic: carry enters the ratio as a smooth upward drift (HYG − IEF yield ≈ 3%/yr ≈ +0.6% over 100 bars of ratio-vs-mean lead in a flat market). The entry band is partly fed by carry, not only by spread trend. This is the intended mechanism, not a bug.

## Trade trace (2017-01-01..2017-06-30 run)

1. Signal bar 2017-01-03: both sleeves have ratio ≥ 1.01·M on the first in-window bar (warmup is satisfied, flat, no pending).
2. HYG sizing: A = 0.47 × 100,000 = 47,000. B = 0.97 × 100,000. qty = floor(47,000 / 51.5009) = **912**.
3. LQD sizing on the same bar: P = 912 × 51.5009 = 46,969. B = 0.97 × 53,031 = 51,440. A = 47,000 binds. qty = floor(47,000 / 82.4199) = **570**. Both match trades.csv.
4. Fill bar 2017-01-04 open: HYG 51.5543 × 1.0005 = **51.5801**, LQD 82.5956 × 1.0005 = **82.6369**. Both match.
5. HYG holds through 2017-04-17 (ratio/M 0.9959, inside the band). Exit signal 2017-04-18 (ratio/M 0.9898 ≤ 0.99). Sells at the 2017-04-19 open 52.535 × 0.9995 = **52.5087**.
6. Recorded P&L = (52.5087 − 51.5801) × 912 = 846.9. trades.csv shows 846.93 (4-decimal rounding of the inputs). Fees are 0.
7. HYG re-entry signal 2017-05-10, filled 2017-05-11 (900 shares). LQD is still held at the end and is closed by the engine at the 2017-06-30 close 85.8365 × 0.9995 = 85.7936 (an end-of-test mark, see #20 note).

## Notes for the runner, analyst and skeptic (not code problems)

1. #29: `strict` equals `build` for this market-only strategy. Only `delay1m` tests gate 4.
2. Each row is one full single-sleeve round trip. Rows on a test's last bar are end-of-test marks. Gate 6C(c) ("invested-time-weighted, positive in ≥4 of 6 years") is not computable from stats.json and must be built from trades/equity by the analyst.
3. Holdout and paper: see #37. The required fail-loud guard covers this. I did not check 2023+ data as instructed. The forward-tester must also compute the signal on adjusted closes (second #37).
4. Signal frequency (from the signal replication, no P&L): about 16 entries in unseen and about 20 in build, which is about 3-4 per year. The spec's stated "Expected: 15-40 trades a year" is much higher than what these exact rules produce, and gate 1 needs ≥ 30 trades. The code implements the spec faithfully. This is a spec expectation issue for the orchestrator. Changing the rules would be a new idea id.

## Required fix (round 2)

- L18-19 and L23-25: replace the silent `return` on a missing symbol or date mismatch after warmup with a `raise RuntimeError(...)`, at least while a sleeve is held or an order is pending (known_bugs #37). Everything else can stay unchanged.

Round 1 verdict: FAIL

## Changes (round 2, coder)

- strategy.py L17-30: the silent returns for a missing symbol or date mismatch now raise `RuntimeError(f"0093: {s} dates misaligned with SPY at {t}")` when HYG/LQD is held or any order is pending. When flat with nothing pending the bar is still skipped silently. The warmup skip (`len(spy_dates) < 105`) is unchanged. No rule change.

# 0093 — Code review (round 2)

I re-read strategy.py (58 lines, mtime 16:07). The edit is in the file: L17-33 hold the new guard. The trading block moved from round-1 L27-50 to L35-58 with identical content. All round-1 line references below are shifted +8 from L27 onward.
Tests used `lab/data/1Day` through 2022-12-31 only, called the engine in memory, wrote nothing to `results/`, and printed no performance numbers.

## Fix check (#37)

| Check | Result |
|---|---|
| Guard logic | L19-20 `active` = HYG/LQD position != 0 or any pending order. L21-29 `bad` = the first symbol missing from `bars`, else the first of HYG/LQD/IEF whose last-105 `Bar.t` list differs from SPY's. L30-33: raise if bad and active, otherwise silent return. The warmup skip at L24-25 is silent. A missing symbol is detected before the warmup test. That is safe because no position can exist during warmup. |
| Missing HYG bar while HYG is held (2017-02-15) | Raises `RuntimeError` at 2017-02-15 |
| Missing IEF bar while held (2017-03-01) | Raises |
| Missing SPY bar while held (2017-03-01; the engine still calls on_bar because HYG/LQD/IEF have bars) | Raises |
| Flat, entry order pending, HYG bar missing on the fill day (2017-01-04) | Raises (unfilled order is still pending) |
| Flat, nothing pending, IEF bar missing (2018-05-31) | No raise. The bar is skipped silently for the 105-bar window, which is the spec's "processed bar" rule. Entries can't happen while skipping, so the book can't become active inside the window. |
| Bar missing only inside warmup (IEF 2010-03-01, run 2010-06-01..2010-12-31, where the engine's warmup ends ~06-03) | No raise |
| Real windows: build, unseen, slip2, delay1m (2017-02-01 start), 2010-06-01..12-31 (start at the warmup edge) | No raise in any window |
| Trading logic unchanged | trades lists are identical, element by element, to a reference copy with the raise replaced by the round-1 silent `return`, in all 5 windows above |

Cosmetic only: when SPY itself is missing, the message reads "SPY dates misaligned with SPY". The message is still clear enough. No change required.

## Known bugs checklist (round 2, current line numbers)

| # | Status | Reason (lines) |
|---|---|---|
| 1 | OK | Only ctx/bars data is used (L19-58) |
| 2 | OK | `next_open` both ways (L13, 47, 58) |
| 3 | OK | Daily, no clock rules |
| 4 | OK | warmup 105 (L12). Silent warmup skip (L24-25). `< window` guard (L38). |
| 5 | OK | Ratios and mean are recomputed every bar (L35-42) |
| 6 | OK | Held sleeves are checked every processed bar (L44-47). A non-processed bar while held now raises (L30-32). |
| 7 | OK | `position==0 and not pending(x)` (L48). The other sleeve's same-bar buy is subtracted (L52-53). |
| 8 | OK | `not ctx.pending(x)` before exit (L46) |
| 9 | N/A | No stops or targets |
| 10 | OK | floor(min(A,B)/close), qty>0 (L54-57) |
| 11 | N/A | Long only |
| 12 | N/A | ETFs |
| 13 | OK | A missing symbol is detected (L21) and raises if active |
| 14 | OK | Relative rule only |
| 15 | OK | Daily gauntlet periods |
| 16 | OK | No prints |
| 17 | N/A | Runner checks Params |
| 18 | OK | Cash cap (L55). No negative-cash path 2010-2022 (round 1 gap check: worst entry gap +0.65%). |
| 19 | N/A | No partial sells/adds |
| 20 | N/A | No MOC. End-of-test rows are marks (round 1 note). |
| 21 | OK | See #18 |
| 22 | N/A | Not hedged |
| 23 | N/A | No same-bar round trips |
| 24 | OK | Round 1 scan 2010-2022: only real market events |
| 25 | N/A | No calendars |
| 26 | N/A | No volume |
| 27 | N/A | No dollar volume |
| 28 | N/A | Close only |
| 29 | NOTE | Market orders only, so `strict` equals `build`. Only `delay1m` tests gate 4. |
| 30 | N/A | Daily |
| 31 | N/A | Daily |
| 32 | N/A | ETFs |
| 33 | N/A | No calendar rules |
| 34 | N/A | No leveraged ETFs. Fill order is harmless (exit proceeds are not counted toward buys). |
| 35 | N/A | Single-leg rows |
| 36 | OK | `o.qty > 0 and o.symbol != x` (L52-53). Round 1 synthetic test passed and the logic is unchanged. |
| 37 (alignment, 0094) | OK | Fixed. Fail-loud when held or pending (tests above). 0 mismatches 2010-2022. |
| 37 (processed-bar filter, 0095) | OK | The exit sweep can no longer be skipped silently while held. Flat skips follow the spec's rule. There is no period latch. |
| 37 (residual buffer, 0092) | OK (minor) | B = 0.97 × (cash − P) (L55) is what the spec says. Only 2 buys are possible and A = 47% PV caps each one, so the residual effect is bounded at 94% + gap when flat. When one sleeve is held, a single buy is bounded by B. No over-commit 2010-2022. |
| 37 (initial-position block, 0099) | N/A | No initial position. Each first processed bar evaluates normally. |
| 38 (rebalancing grouping) | N/A | Not a rebalancing book |
| 38 (period latch) | N/A | No latch |
| 39 | NOTE | Adjusted closes. Forward-tester must compute ratios on adjusted closes (round 1 note). |
| 40 | NOTE | Spec tail (March 2020) is in regular-session daily bars. Round 1: entries could not signal in the crash, so the sleeves were flat or exited by trend. Skeptic should check which 2020 bars were held, from trades.csv. |

## Spec rules vs code

Unchanged from round 1: all rules OK at the shifted lines (ratio/mean L35-42, entry L48-58, exit L44-47, processed-bar filter L17-33). No missing, different or extra rules. The raise is a fail-loud guard and not a trading rule. On 2010-2022 data it changes no trade (identical trades lists).

## Trade trace

Re-confirmed on the 2017-01-01..2017-06-30 run (same as round 1). HYG signal 2017-01-03 (ratio ≥ 1.01·M, flat). qty = floor(47,000/51.5009) = 912. Filled 2017-01-04 open. Held through the band. Exit signal 2017-04-18 (ratio/M 0.9898). Sold 2017-04-19 open, P&L = (52.5087 − 51.5801) × 912 = 846.93. LQD 570 sh, 2017-01-04 → end-of-test mark 2017-06-30. HYG re-entry 2017-05-11 (900 sh). The rows (entry, symbol, exit, qty) match round 1 exactly.

## Notes carried forward

Round 1 notes still apply: `strict` = `build`; gate 6C(c) needs the analyst to build it; adjusted-close signals in paper trading (#39); the spec's "15-40 trades a year" is far above the ~3-4 entries/yr these rules produce, and gate 1 needs ≥ 30 trades (orchestrator issue, not a code issue).

VERDICT: PASS
