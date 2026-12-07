# 0061 oil-shock-switch: code review

Files: `strategy.py` (50 lines), `spec.md`, `lab/known_bugs.md` (items 1-25), FILL RULES in `tools/local_engine.py`.
Smoke test: `local_engine.py run ... --start 2017-01-01 --end 2017-06-30 > /dev/null` finished with exit 0 and no errors.
I did not look at any performance output. `run` does not write trades.csv, so I checked the trace by hand from the saved
data in `lab/data/1Day`, using only pre-2017-03 rows.

## Known-bugs checklist

| # | Item | Status | Reason (lines) |
|---|---|---|---|
| 1 | Data only via ctx | OK | Only `ctx.closes`, `bars`, `ctx.positions`, `ctx.cash` are used (L21-50). No file reads and no globals. |
| 2 | close fills only if spec says MOC | OK | Spec 3/5 call for market-on-close. `at="close"` comes from params (L13, L47, L50). |
| 3 | Bar time labels | OK | Daily bars only. The ISO week comes from `t` (L25), and the 15:00 CT label does not change the date. |
| 4 | Enough history / warmup | OK | Checks `len(c) == n` (L34). `warmup_bars = 0` matches the spec. `ctx.history` includes bars from before the window, and USO data starts 2010-01-04, so the SPY fallback never fires in any gauntlet test (the earliest start is 2010-11-01). |
| 5 | Window not stale or future | OK | Recomputed on every signal bar (L33). The window ends at t, and m uses c[-2]/c[0], i.e. bars t-22..t-1, as the spec requires. |
| 6 | Every position has live exit logic | OK | Every held symbol is one of SSO/IEF/SPY and is checked against `wanted` on every signal bar (L41-47). All 4 symbols have identical bars before 2023 (3272 each), so no week is skipped. |
| 7 | Pending buys vs slots | OK | MOC orders fill immediately inside `place()`, so no orders are ever pending. Max 1 position. |
| 8 | Double exits | OK | One `ctx.close` per held symbol, filled immediately. No stops. |
| 9 | Stop/target OCO | N/A | No stops or targets. |
| 10 | Sizing, whole shares, <= 100% | OK | `floor(0.998 * cash / close)` after the sell (L48), and qty > 0 is checked (L49). The book is flat at that point, so cash = equity. |
| 11 | Explicit reversal | N/A | Long only. |
| 12 | Single-stock survivorship | N/A | ETFs only. |
| 13 | Symbol missing from bars | OK | L21 returns unless all 4 symbols are present. State is not changed, because `last_week` is set after the check (L25-27). |
| 14 | Absolute price thresholds | OK | Uses a ratio only (L35). |
| 15 | Matching gauntlet periods | OK | Daily set. All 4 symbols start 2010-01-04. |
| 16 | No prints | OK | None. |
| 17 | Params line | OK | Engine-generated. The runner must check it. |
| 18 | Engine never checks cash | OK | The fill is at the same close as the sizing price. The 0.2% buffer covers 5 bps (0.998 x 1.0005 = 0.9985) and 10 bps (0.999) of slippage, so cash never goes negative. |
| 19 | Scaled positions | N/A | No partial sells or adds. Each switch produces exactly one row. |
| 20 | MOC buy on last bar | OK (note) | This happens only if the last bar is a signal bar AND a switch. Build, unseen, slip2, strict and delay1m all end on Fri 2016-12-30 or Fri 2022-12-30, which are not signal bars, and the holdout ends on Thu 2026-12-31, which is not one either. No artefact is expected, but the analyst should still check. |
| 21 | % buffer vs overnight gap | N/A | No overnight exposure at entry. Sizing price = fill bar's close. |
| 22 | Multi-leg rows | N/A | One leg. |
| 23 | Same-bar round trips | N/A | Entry and exit are on different weeks. |
| 24 | Adjustment artifacts | OK | See the USO scan below. |
| 25 | Hard-coded calendars | N/A | None. ISO weeks come from the date. |

## Spec vs code, rule by rule

| Spec rule | Code | Status |
|---|---|---|
| Symbols SPY, SSO, IEF, USO; daily; warmup 0 | L10-12 | OK |
| Complete bars only, no state change otherwise | L21-22 come before the `last_week` update at L27 | OK |
| Signal bar = first complete bar, or ISO (year, week) differs from the previous complete bar's | L25-29. `last_week=None` makes the first bar a signal bar. A new instance is created per run. | OK |
| c = closes(USO, 23); m = c[-2]/c[0]-1; IEF if m > 0 else SSO; SPY if len < 23 | L32-38 (lookback 21 + 2 = 23, threshold 0.0, strict `>`, so m = 0 gives SSO) | OK |
| If wanted is held, do nothing (no resizing) | L41-43 | OK |
| Otherwise sell all held, then qty = floor(0.998*cash/close_t), measured after the sell; skip if 0 | L46-50. `ctx.cash` reflects the MOC sell immediately (engine `place` -> `fill`). | OK |
| MOC orders, max 1 position, no stop/target/ranking | L13, L47, L50 | OK |
| Extra rules not in spec | none | OK |

## USO split-adjustment scan (pre-2023 only)

- USO had a 1-for-8 reverse split effective 2020-04-29. The saved adjusted series is continuous across the split: 04-27 17.52,
  04-28 17.04, 04-29 18.00 (+5.6%, the real oil rebound day), 04-30 19.12. Volume is continuous too (19.5M, then 23.4M; pre-split volume is
  scaled). There is no 8x step. **No adjustment error.**
- Days before 2023 with |close-to-close| > 15%: USO 2020-03-09 (-25.3%, OPEC+ price war), 2020-03-18 (-17.5%), 2020-04-02
  (+16.7%) and 04-03 (+15.5%) (Trump/OPEC cut talk), 2020-04-21 (-25.1%, the day after negative WTI). All are real oil-crash moves.
  SSO: 2020-03-09/12/13/16/24, all real COVID moves (2x SPY). IEF and SPY: none.
- The same 3272 bars (2010-01-04 .. 2022-12-30) exist for all 4 symbols.

## Trade trace (build start, by hand from saved data; fill = close x (1 +/- 5 bps), Fees = 0)

1. 2017-01-03 (Tue, first complete bar = signal bar): USO c[0] = 2016-11-30 87.44, c[-2] = 2016-12-30 93.76, so m = +7.2% and wanted = IEF.
2. Nothing is held. qty = floor(0.998 x 100000 / 82.775) = 1205 IEF. Fill at close 82.775 x 1.0005 = 82.816 (cost about 99,794; cash about 206).
3. 2017-01-09 (Mon, new ISO week): m = 93.44/90.32 - 1 = +3.5%, so wanted = IEF, which is already held. No action.
4. 2017-01-17 (Tue, Monday was the MLK holiday): m = 91.28/93.84 - 1 = -2.7%, so wanted = SSO.
5. `ctx.close("IEF", at="close")` fills at 83.684 x 0.9995 = 83.642. The engine records one row: Entry 2017-01-03, Exit 2017-01-17,
   1205 sh, P&L about (83.642 - 82.816) x 1205 = +995, Fees 0 (slippage is inside the prices).
6. Then cash is about 100,994, and SSO qty = floor(0.998 x 100994 / 9.2492) = 10897 is bought at 9.2492 x 1.0005.
7. 2017-01-23: m = -1.0%, so SSO is held and there is no action. Its exit comes at the next week where m > 0.

## Notes for the analyst / skeptic

- **One row = one switch leg.** P&L is net of slippage because slippage is in the prices, and Fees = 0. The expected count is about 10-16 switches/yr.
- **End-of-test row:** the position open on the last bar is closed by the engine at the last close. That row is a mark-to-market,
  and it can be the "best trade" that gate 5 drops. Report it separately.
- **Bug #20 check:** drop or flag only rows with Entry Time == Exit Time on the final bar. None are expected (see the table above).
- **SPY fallback:** it should never appear in trades.csv. If an SPY row shows up, the history/data assumption is broken. Stop and report it.
- **Economic caveat (not a code bug):** from April 2020 USO changed its holdings from front-month to spread across several months, and its
  returns diverge from spot WTI, so the signal measured something different after that. The 2020-03/04 oil crash means
  m < 0, so the strategy held 2x SSO through the COVID crash. Gate 7 (MaxDD >= -45%) is the binding risk, as the spec says.
- The data scan found no artifacts in any of the 4 series before 2023.

VERDICT: PASS
