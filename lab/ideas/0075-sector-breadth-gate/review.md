# 0075 sector-breadth-gate: code review

Files reviewed: `spec.md`, `strategy.py` (58 lines), `lab/known_bugs.md` #1-28, FILL RULES and `Ctx`/`Engine.run` in
`tools/local_engine.py`.

## Coder notes, answered

| Note | Finding |
|---|---|
| `last_week` updates on skipped (invalid-data) signal bars | Matches spec 3. A signal bar is defined only by "ISO week differs from the previous **complete** bar's week", not by validity. So an invalid signal bar uses up that week's signal, and the rest of the week has none. Incomplete bars return before `last_week` is touched (l.22-23), which matches "change no state". OK |
| Initial N>=5 rule applied at first valid signal | l.43-44: `state is None` until the first signal bar where all 9 sectors are valid, then ON if N>=5. Matches spec. OK |
| Does `ctx.history` see pre-test bars? | Yes. `Engine.run` sets `self.cursor[s]` for every bar from the start of the data, before the `in_window` check, and `Ctx.history` slices `data[symbol]` up to the cursor. All 11 symbols have bars from 2010-01-04 and none is missing a date that SPY has (checked through 2022: 4257 bars each, 0 missing). The earliest test (unseen, 2010-11-01) has about 210 prior bars, so the 101-bar window is valid from the first bar of every test. `warmup_bars = 0` is correct. OK |
| slip2 vs 0.998 buffer, negative cash | Sell and buy both fill at the same bar's close (MOC, no gap). Buy cost = qty * c * (1+slip) <= 0.998 * cash * 1.001 = 0.998998 * cash < cash. Cash is measured after the sell has filled, because `ctx.cash` is a live property. Measured min cash in 2017 H1: $304 (5 bps), $254 (10 bps). Synthetic switch test at 10 bps: cash after the SPY to IEF switch was $124. Cash never goes negative. OK |

## Known bugs checklist

| # | Status | Reason (lines) |
|---|---|---|
| 1 | OK | Uses only `ctx.history`, `ctx.cash`, `ctx.positions`, and `bars`. No file I/O or globals (l.19-58). |
| 2 | OK | `at="close"` on l.55 and l.58. The spec (3, 5) explicitly requires market-on-close, and the signal is lagged one bar, so it can be computed before the close. |
| 3 | OK | Daily bars are labelled 15:00 CT. ISO week from `t.isocalendar()` (l.25) uses the correct trading date. |
| 4 | OK | l.35-37: requires 101 bars or does nothing. Warmup is not needed because history includes pre-test bars (see above). |
| 5 | OK | l.38: `h[:-1]` drops the current bar. The last element is the current bar because the completeness check (l.22) guarantees every sector has a bar at `t`. Recomputed on every signal bar, with no caching. Verified independently from the raw CSVs for 2017-01-03: the window is 2016-08-10..2016-12-30 and N=7, which matches the engine. |
| 6 | OK | The only positions are SPY or IEF. Exit and switch logic runs on every weekly signal bar, as the spec requires (weekly check). A bar with invalid data does nothing, per spec. This never happens in these data. |
| 7 | OK | No pending orders: all fills are immediate MOC. Max 1 position (l.52-58). |
| 8 | OK | `ctx.close` at close fills immediately, so no second exit can be pending. No stops or limits. |
| 9 | N/A | No stop or target. |
| 10 | OK | The spec sizes from `ctx.cash` after the sell. The book is flat at that point, so cash = equity. Whole shares, skip if 0 (l.56-57). Allocation is at most 99.8%. |
| 11 | N/A | Long only. |
| 12 | N/A | ETFs only. |
| 13 | OK | All 11 ETFs have bars from 2010-01-04 with no gaps vs SPY. l.22 handles missing bars anyway. |
| 14 | OK | Relative rule (close vs its own mean). No price levels. |
| 15 | OK | Daily strategy, so the daily gauntlet periods apply. |
| 16 | OK | No prints. |
| 17 | OK | Engine-generated Params line. Nothing in the strategy affects it. |
| 18 | OK | MOC same-bar fills plus a 0.998 buffer, so cash stays at or above 0 (see notes). |
| 19 | N/A | No partial sells or adds. Each row is one full holding period. |
| 20 | OK / analyst note | A switch can only fill on the first complete bar of an ISO week. The last bars of build, slip2, strict and delay1m (2022-12-30) and of unseen (2016-12-30) are Fridays, and those weeks start on Tuesday, so no zero-length row is possible there. Holdout ends at the end of the data: if that is a week's first bar, a switch there would create one Entry==Exit row, and the analyst should drop it. |
| 21 | OK | No gap exposure: sizing and fill are on the same close. |
| 22 | N/A | Single leg. Note for analyst: rows alternate SPY / IEF. IEF rows are the strategy's defensive holdings and count as trades. |
| 23 | N/A | No same-bar round trips except the #20 case. |
| 24 | N/A | Sector ETFs, not single stocks. |
| 25 | N/A | No hard-coded calendar. |
| 26 | N/A | No volume use. |
| 27 | N/A | No dollar volume. |
| 28 | N/A | Uses closes only, no high/low ranges. |

## Spec rule by rule

| Spec rule | Code | Status |
|---|---|---|
| Symbols, order, 1Day, warmup 0 | l.9-12 | OK |
| Complete bars only; otherwise no state change | l.22-23 (returns before `last_week` update) | OK |
| MOC, signal lagged one bar | l.38 `h[:-1]`; l.55, 58 `at="close"` | OK |
| Signal bar = first complete bar of test, or ISO week change vs previous complete bar | l.25-30 | OK |
| 101 bars per sector, drop last, Above = last > mean of 100; any invalid -> nothing | l.34-40 | OK |
| Hysteresis ON>=6, OFF<=3, else keep; first valid: ON if N>=5 | l.43-48 | OK (also verified on synthetic data: N=5,4 kept ON; N=3 switched OFF on the Monday computed independently) |
| ON=SPY, OFF=IEF; held differs or nothing held -> sell, then buy floor(0.998*cash/close) after sell; skip qty 0 | l.50-58 | OK |
| Already held -> nothing; max 1; no stop or target, no resizing | l.52-53 | OK |
| Extra rules | none | OK |

The CM benchmark (spec 6) is a standalone script, outside this file. Not reviewed here.

## Trade trace (2017-01-01..2017-06-30, real data; plus synthetic switch)

1. Signal bar 2017-01-03 (Tue, first complete bar of test, `last_week` None). Window = sector closes 2016-08-10..2016-12-30 (current bar dropped). N = 7 (XLV and XLP below their mean). This is the first valid signal and 7 >= 5, so state = ON.
2. Nothing is held, so there is no sell. qty = floor(0.998 * 100000 / 193.4877) = 515 (SPY close 2017-01-03).
3. Fill on the same bar's close: at 10 bps, 193.4877 * 1.001 = 193.6812, which is the Entry Price in the row. Cash left is $254.19.
4. Later Mondays (2017-01-09, 01-17 Tue after MLK, ...): N = 8-9, ON, SPY already held, nothing happens.
5. No switch in H1. End of test: the engine closes 515 SPY at the 2017-06-30 close, 209.4246 after slippage. Row: `2017-01-03 SPY -> 2017-06-30, 515 sh, 193.6812 -> 209.4246, P&L 8107.84`, which equals (209.4246 - 193.6812) * 515.
6. Switch path (synthetic data, 10 bps): on 2016-01-11 (Mon) N = 3, so state goes ON -> OFF. SPY sells at that close and books a row with Exit = 2016-01-11. IEF qty is then sized from the post-sell cash and fills at the same close, and that becomes the IEF row's Entry. Cash after = $124.

## Notes for analyst / skeptic

- Rows alternate SPY and IEF. "Without best trade" may remove an SPY row or an IEF row. Both are real holdings.
- The final row of each test is the engine's end-of-test close, a mark-to-market and not a signal exit.
- The CM `f` definition (Entry date <= d < Exit date) matches the engine: SPY is held at the close on the entry date and not at the close on the exit date.

VERDICT: PASS
