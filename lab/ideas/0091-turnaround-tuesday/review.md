# 0091 Turnaround Tuesday: code review

Reviewed: `strategy.py` (41 lines) against `spec.md`, `lab/known_bugs.md` #1-32, and the FILL RULES in `tools/local_engine.py`.
Data checks used bars up to 2022-12-30 only. I looked at no performance numbers.

## Known-bugs checklist

| # | Status | Reason (line numbers refer to strategy.py) |
|---|---|---|
| 1 | OK | Only uses `ctx.history`, `ctx.positions`, `ctx.pending`, `ctx.portfolio_value` and `bars` (L17-41). No files or globals. |
| 2 | OK | `at="close"` on entry (L41) and exit (L19). The spec says MOC both ways (sec. 3, 5). |
| 3 | OK | Daily bars are labelled 15:00 CT on their NY date, so `t.date()` (L13) is the trading day. All 4 ETFs checked: every bar through 2022 is labelled 15:00. |
| 4 | OK | Needs 2 bars. L26 and L35 check `len(...) < 2`. warmup_bars=3 (L8) is enough. Note: the engine compares warmup against SPY's cursor in the full file (from 2010-01-04), not the test start, so it only matters at the start of the data. That is harmless here. |
| 5 | OK | `r` is recomputed each bar from `h[-1]`/`h[-2]` (L37). Nothing is cached. |
| 6 | OK | Every held symbol gets an exit every bar it has a bar (L17-20). This runs before the Monday-only return (L23). |
| 7 | OK | MOC buys fill immediately (engine `place` L156-160), so there are no pending buys. One position per ETF, and only 4 symbols = max_pos 4. |
| 8 | OK | L18 skips the close if `ctx.pending(sym)`. `ctx.close` cancels other orders. The strategy places no stops or targets. |
| 9 | N/A | No stop or target. |
| 10 | OK | L39 `int(0.98*pv/4 // c)` = spec's floor(0.98*pv/4/close_t). `qty > 0` is checked (L40). Total is at most 98% plus slippage. Trace: 0.98*100000/4/116.9893 = 209.4 -> 209. |
| 11 | N/A | Long only. |
| 12 | N/A | ETFs only. |
| 13 | OK | L18 and L32 check `sym in bars`. L23 checks SPY. All 4 ETFs have identical calendars from 2010-01-04 to 2022-12-30 (no date differs from SPY). |
| 14 | OK | Rule is relative (a % return). |
| 15 | OK | Daily data, daily gauntlet periods (build 2017-2022, unseen Nov 2010-2016). |
| 16 | OK | No prints. |
| 17 | OK | Engine-generated. Runner must confirm Params in stats.json. |
| 18 | OK | Entry and exit are both MOC at the same close the size is computed from. There is no overnight gap between sizing and fill. Exposure is about 98% at most, and the book is flat at each Monday close (all exits happen on the next bar). |
| 19 | N/A | No partial sells or adds. |
| 20 | NOTE (OK) | If a test ends on a qualifying Monday, the MOC entry becomes a zero-length round trip. The spec acknowledges this (sec. 3). Analyst: drop only rows on the test's final bar where Entry Time == Exit Time. |
| 21 | OK | No gap exposure (see #18). |
| 22 | NOTE (OK) | Not hedged, but up to 4 correlated rows share one Monday (seen 2018-12-17 and 2018-12-24: 4 rows each). The spec's gate 7 cluster check handles this. Analyst: also run "without best trade" on one-per-Monday packages, or at least report it. |
| 23 | N/A | Rows span two bars. This is not a same-bar strategy. |
| 24 | OK | Scanned SPY/QQQ/IWM/DIA 2010-2022 for \|daily return\| > 15%: none. |
| 25 | N/A | No hard-coded calendar. Holidays are detected from the bar dates. |
| 26 | N/A | No volume rules. |
| 27 | N/A | No dollar volume. |
| 28 | N/A | No range-based indicators. |
| 29 | NOTE (OK) | Market orders only, so `strict` = `build` and proves nothing. The spec says so (gate 4). Only delay1m is evidence. |
| 30 | N/A | Daily bars. |
| 31 | N/A (note) | Daily bars. Skeptic: on half-day Mondays (e.g. 2018-12-24, close at 12:00 CT) the MOC is still the real close, but the "computable at ~2:50 pm CT" justification becomes "~11:50 am CT". |
| 32 | N/A | ETFs. |

## Spec vs code, rule by rule

| Spec rule | Code | Status |
|---|---|---|
| Monday bar t, previous SPY bar = the Friday exactly 3 calendar days earlier | L23 `weekday()!=0`, L25-27 `spy[-2].t.date() != today-3` | OK |
| ETF has a bar on both days | L32 `sym not in bars`, L35 `h[-2].t.date() != friday` | OK |
| r = close_t/close_(t-1) - 1 <= -0.0075, ETF flat | L37-38. L32 skips held/pending. | OK |
| Entry MOC at bar t | L41 `at="close"` | OK |
| Exit MOC on the next bar: Tuesday-1-day branch, "otherwise exit at next bar's close anyway"; hold always 1 bar | L17-20: unconditional `close(at="close")` on the next bar the ETF has | OK. Both spec branches do the same thing (MOC on the next bar), so one unconditional exit is a faithful implementation, not a missing rule. Verified: 2018-12-24 (Monday, Tuesday was a holiday) entries exit 2018-12-26. Minor difference: the code uses the ETF's next bar, the spec says "next SPY bar". The calendars are identical through 2022, so there is no effect. |
| qty = floor(0.98*pv/4/close_t), max 4 positions | L39-40. 4 symbols, one each. | OK. `portfolio_value` falls by about 1 slippage after each same-bar buy, so later ETFs on the same Monday get about 0.05% fewer shares. This is negligible and conservative. |
| Mondays after holidays skipped | L26-27 | OK. 22 such Mondays in 2010-2022 (Easter Mondays after Good Friday; Mondays after Christmas/July 4 Friday closures, e.g. 2010-12-27, 2014-07-07). Confirmed with no entries 2017-04-17 and 2011-04-25. Monday holidays create no Monday bar, so the following Tuesday (weekday 1) never triggers. |
| Held ETF checked every bar (#6) | L17 | OK |
| No stop or target | none placed | OK |
| Extra rules? | L32 `sym not in exiting` lets an ETF re-enter on the bar it exits. This can't happen, because an exit on a Monday would need an entry on the previous bar, and that bar is never a qualifying Monday. It changes nothing. | OK |

Gate 6(b) needs a standalone baseline script (mean Tuesday return after Friday-Monday pairs). That belongs to the analyst, not strategy.py.

## Trade trace (engine run 2017-01-01..2017-06-30, trade rows only)

1. Signal bar: Mon 2017-01-30 15:00 CT. The previous SPY bar is Fri 2017-01-27 (3 days earlier). QQQ close 117.9079 -> 116.9893, r = -0.779% <= -0.75%.
2. Order: `ctx.buy("QQQ", 209, at="close")`. 209 = int(0.98 * 100000/4 // 116.9893).
3. Fill: same bar's close 116.9893 * 1.0005 = 117.0478 (row Entry Price 117.0478, Entry Time 2017-01-30T15:00).
4. Exit: Tue 2017-01-31. L19 `ctx.close("QQQ", at="close")` fills at 116.755 * 0.9995 = 116.6966 (row Exit Price 116.6966).
5. P&L: (116.6966 - 117.0478) * 209 = -73.39, Fees 0. This matches the row exactly.
6. The other rows in the window (IWM 01-30, IWM 02-06, IWM 04-03) match an independent scan of all qualifying Mondays exactly. All entries are Mondays and all exits are the next day.

## Notes for downstream agents
- Analyst: drop only the final-bar Entry==Exit artefact (#20). Rows otherwise always span 2 bars. Use one-per-Monday clustering (#22 / gate 7).
- Skeptic: `strict` is identical to `build` (#29). Half-day Mondays shift the MOC computability time (#31 note).

VERDICT: PASS
