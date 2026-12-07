# Review — 0044 pre-holiday drift

Reviewed: spec.md, strategy.py (100 lines), lab/known_bugs.md (1–22), FILL RULES in tools/local_engine.py.
Smoke run 2017-01-01..2017-06-30 only (engine `run` output sent to /dev/null; trades written to a scratch folder;
no performance figures looked at or recorded).

## Known-bugs checklist

| # | Item | Status | Reason (lines) |
|---|---|---|---|
| 1 | Data only via ctx | OK | Schedule built from hardcoded calendar rules + Good Friday list (L10-67); no file/price reads. |
| 2 | MOC only if spec says so | OK | Spec 5 says market-on-close for entry and exit; `at="close"` at L87, L100. |
| 3 | Bar labels / clock | OK | Daily bars stamped midnight NY -> labelled that date 15:00 CT; `t.date()` (L79) is the session date. Early-close days (e.g. 2017-07-03) fill at the real early close; signal is calendar-only so no look-ahead. |
| 4 | Indicator history / warmup | N/A | No indicators; warmup_bars = 5 as spec (L73). |
| 5 | Window indicators | N/A | None. |
| 6 | Live exit logic for every position | OK | Every bar: `held and today >= exit_date` closes every held symbol with a bar (L84-88); a symbol with no bar is retried on later bars since date stays >= E. |
| 7 | Pending buys vs slots | OK | MOC fills immediately (engine `place`), no pending orders; entry only when `ctx.positions()` is empty (L91); 4 symbols = max 4. |
| 8 | Double exits | OK | `ctx.close(at="close")` fills immediately and cancels others; no pending orders exist. |
| 9 | OCO | N/A | No stops/targets. |
| 10 | Sizing | OK | floor(0.23 * portfolio_value / close), value read once (L94, L98); qty > 0 check (L99); 4 x 23% = 92%. |
| 11 | Reversals | N/A | Long only. |
| 12 | Survivorship | N/A | ETFs only. |
| 13 | Missing symbols | OK | `if sym not in bars: continue` (L96); SPY required for entry (L91). All four ETFs have identical session sets 2010-2022 (checked). |
| 14 | Absolute price thresholds | N/A | None. |
| 15 | Data period | OK | Daily, gauntlet daily periods. |
| 16 | No prints | OK | None. |
| 17 | Params line | OK | Engine-generated; nothing in strategy affects it. |
| 18 | Cash cap / free leverage | OK | Buys fill at the same close used for sizing, book is always flat at entry (L91), so no gap risk: max exposure after entry in smoke run 91.75% (5 bps); 10 bps adds ~0.05 pp. |
| 19 | Scaled positions | N/A | One buy, one full close per symbol. |
| 20 | MOC buy on last bar | OK for gauntlet | build/strict/slip2/delay1m end on 2022-12-30 and unseen on 2016-12-30, both an E (exit day), never a B. Seen in the smoke window only (B = 2017-06-30 = last bar -> 4 rows with Entry Time = Exit Time); artifact of my window, not the strategy. Holdout: data end may land on a B -> analyst drops such rows. |
| 21 | % buffer vs gap | OK | No overnight gap between sizing and fill (MOC both). |
| 22 | Multi-leg rows | NOTE | One row per ETF per event (~36 rows/yr). Spec gates 5 and 7 are defined per row deliberately, so apply them as written; analyst should also report package P&L by Entry Time for context. |

## Spec vs code

| Spec rule | Status | Lines |
|---|---|---|
| Symbols SPY, QQQ, IWM, MDY; 1Day; warmup 5; benchmark SPY (engine default) | OK | L71-73 |
| New Year: Jan 1; Sun -> Jan 2; Sat -> none | OK | L35-39 |
| MLK, Presidents, Memorial, Labor, Thanksgiving | OK | L40-44 (`nth_weekday` and `last_monday_of_may` checked) |
| Good Friday list 2009-2027 | OK | L10-13, matches spec exactly |
| Juneteenth 2022+ with Sat/Sun shift | OK | L45-46 (2022 -> 2022-06-20) |
| July 4 / Dec 25 Sat -> Fri, Sun -> Mon | OK | L26-29, L47-48 |
| Unscheduled closures excluded | OK | Not added |
| E = latest non-H weekday before h; B = same before E | OK | L52-67 |
| Exit first at close once date >= E; missing bar -> next bar's close | OK | L83-88 |
| Entry only on exact B, SPY bar, nothing held, nothing sold this bar; remember E | OK | L91-93 |
| Sizing 0.23 * equity / close, floor, value read once | OK | L94-100 |
| No ranking/stop/target | OK | none present |

No missing, different or extra rules.

## Calendar check (2010-2022, against saved SPY sessions; used for review only, not by the strategy)
- Every H date in 2010-2022 is a non-trading day; every weekday non-trading day is in H except the three
  unscheduled closures 2012-10-29, 2012-10-30 (Sandy) and 2018-12-05 (Bush funeral), which the spec excludes on purpose.
- None of those three is a B or E or adjacent to a holiday: every scheduled B and E 2010-2022 is a real session for all
  four ETFs, and each B is the session immediately before its E. So the exclusion changes no trade.
- No future bars: the schedule is computed at import from calendar rules only.

## Trade trace (smoke run, 2017 H1, SPY leg of the MLK-day event)
1. h = 2017-01-16 (3rd Monday of Jan) -> E = Fri 2017-01-13, B = Thu 2017-01-12.
2. Bar 2017-01-12 15:00 CT: flat, date is a B, SPY bar present -> exit_date = 2017-01-13.
3. Value 100,000; SPY close 194.5959 -> qty = floor(23,000 / 194.5959) = 118; MOC buy fills at this close
   + 5 bps = 194.6932 (trades.csv Entry Price 194.6932, qty 118). QQQ/IWM/MDY bought the same way.
4. Bar 2017-01-13 15:00 CT: held and date >= E -> `ctx.close(at="close")` for all four.
5. SPY close 195.0425 - 5 bps = 194.945 = recorded Exit Price; Exit Time 2017-01-13 15:00 CT.
6. P&L row = (194.945 - 194.6932) x 118, fees 0; sold flag blocks re-entry on the same bar; next entry 2017-02-16 (B before Presidents Day).

## Notes for analyst
- Drop rows with Entry Time == Exit Time if any appear (only possible at a data end that is a B, e.g. holdout).
- Rows are per ETF leg (bug 22); spec gates are per row by design, but also show package P&L per Entry Time.

VERDICT: PASS
