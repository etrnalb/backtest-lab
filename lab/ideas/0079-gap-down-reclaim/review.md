# 0079 gap-down reclaim: code review

Reviewed: spec.md, strategy.py (80 lines), lab/known_bugs.md #1-28, FILL RULES in tools/local_engine.py.
Data checks were run on lab/data/30Min (SPY/QQQ/IWM/DIA) for 2016-2022 only, and no 2023+ bars were looked at. The smoke run
was 2017-01-01..2017-06-30, written to the scratchpad. I only read the trade rows, not the performance numbers.

## Known bugs checklist

| # | Status | Reason (lines) |
|---|---|---|
| 1 | OK | Only `ctx.history`, `ctx.positions/pending/cash/portfolio_value` and `bars` are used (33, 48-80). There are no file reads or globals. |
| 2 | OK | The entry is a default next-open buy (77). The exit uses `at="close"` on the 14:30 bar (53), which spec 3/5 names as market-on-close. |
| 3 | OK | Entry fires on label (8,30) and exit on (14,30) (45, 52, 57). The data confirms START labels: 2017-02-17T14:30Z = 08:30 CT has 3.0M volume against 0.27M on the 08:00 pre-market bar. DST is handled by zoneinfo, so CDT entries also show at 09:00-05:00. |
| 4 | OK | No indicator is used. C0 lookup returns None when nothing is found (40, 70). warmup_bars = 400 (25). |
| 5 | OK | C0 is recomputed every 08:30 bar from history up to now, and only for bars dated before today (33-39). |
| 6 | OK | Every held symbol is checked on every bar (48-54). The 14:30 exit runs, with a safety exit on any later-dated bar. `setdefault` (51) covers positions that have no recorded date. |
| 7 | OK | Pending buys are counted in `n_open` (60), and per-symbol pending is checked (66). With 4 symbols and max 4 the cap never binds anyway. |
| 8 | OK | The exit is skipped while `ctx.pending(sym)` is set (49). Exits fill immediately at close, so they never sit pending. |
| 9 | N/A | No stop or target. |
| 10 | OK | `floor(0.23 * pv / close)` (74). pv is read once per bar (61). Whole shares, qty > 0 (76). The maximum is 4 x 23% = 92%. |
| 11 | N/A | Long only. |
| 12 | N/A | Index ETFs only. |
| 13 | OK | `sym not in bars` skips (49, 66). All 4 ETFs have data from 2016. |
| 14 | OK | Only relative rules are used: the gap ratio and close > open. |
| 15 | OK | Intraday periods are build 2019-2022 and unseen 2016-03..2018. These match the intraday set in gauntlet.json. |
| 16 | OK | No prints. |
| 17 | OK | This is an engine output. The runner must confirm `Params` in each stats.json. |
| 18 | OK | There is a cash cap (62, 75, 78), but it never binds. See "Coder additions" below. |
| 19 | N/A | No partial sells or adds. |
| 20 | N/A | The entry is a next-open buy, not an MOC buy. The 2017 H1 rows show 0 with Entry Time == Exit Time. |
| 21 | OK | The book is flat at 08:30 because every position is closed at the previous 14:30. Fills come at the very next regular bar's open. The largest 09:00-open / 08:30-close move in 2016-2022 was +0.22% (IWM, 2020-07-06). Worst-case exposure is 92% x 1.0022 = 92.2%. |
| 22 | NOTE | This is not a hedge. However, the 4 ETFs often trigger on the same day (2017-03-27: all 4 legs). See the analyst notes. |
| 23 | NOTE | The entry fills at the 09:00 open and the exit at the 14:30 close. These are different bars, so Entry Time != Exit Time on every row. Any row with Entry == Exit would be an artefact. |
| 24 | N/A | ETFs on Alpaca intraday data, not single stocks on Yahoo. |
| 25 | OK | The early-close calendar is a rule (10-19), not a list, so it has no end date. I checked it against the real NYSE half-days for 2016-2026. All 13 in 2016-2022 match exactly: 2016-11-25, 2017-07-03, 2017-11-24, 2018-07-03, 2018-11-23, 2018-12-24, 2019-07-03, 2019-11-29, 2019-12-24, 2020-11-27, 2020-12-24, 2021-11-26, 2022-11-25. The rule also matches the known half-days for 2023-2026. In 2020, 2021 and 2026 the matching weekday date is a full holiday with no bars, so it is harmless. |
| 26 | N/A | No volume rules. |
| 27 | N/A | No dollar volume. |
| 28 | N/A | No range indicators. |

## Spec, rule by rule

| Spec rule | Code | Status |
|---|---|---|
| Symbols SPY, QQQ, IWM, DIA in that order; 30Min; warmup 400; benchmark SPY | 23-25 (engine default benchmark SPY) | OK |
| Early-close definition | 10-19 (Nov 4th Thursday +1 via `thursdays[3]`; `range(1,31)` covers Nov 30) | OK |
| No entries on early-close dates | 57 | OK |
| C0 = the close of the latest bar in history(sym, 400) dated before today, labelled 14:30 on a normal day or 11:30 on an early-close day; None means skip | 31-40, 69-71 | OK |
| Entry only on the 08:30 bar, if the symbol has the bar, holds nothing and has no pending order | 57, 66 | OK |
| G = open / C0 - 1 <= -0.005 AND close > open, then buy at the next open | 72-77 | OK |
| Exit at the 14:30 bar's close; safety exit at the close of any later-dated bar | 52-53 | OK |
| qty = floor(0.23 * pv / signal close), pv read once per bar, max 4 positions | 61, 64, 74 | OK |
| No stop, target or shorts | none present | OK |
| Coder addition: cash cap `min(qty, floor(cash_left / (close*1.01)))` | 62, 75, 78 | OK (inert, see below) |

**Coder additions (1% cash cap; 23% sizing).** The 23% is exactly the spec's 0.23, so there is no deviation. The cash cap is
not in the spec, but known_bugs #18 requires it. It can never bind on a flat book: 4 x 0.23 x 1.01 = 0.929 of cash, which is
less than 1.0. The book is always flat at 08:30 because every regular day has a 14:30 bar (checked below). The exit loop also
runs before the entry loop on the same bar, so any stray position is closed at `at="close"` and its cash is credited before
sizing. The cap therefore changes no trade. It is a safeguard, not a rule change, so this is not a PROBLEM.

**Intraday bar labels and extended hours.** The Alpaca files include pre-market and after-hours bars, roughly 03:00-18:30 CT.
On a normal day the 15:00 after-hours bar is correctly ignored for C0, because only (14,30) counts. On every early-close date,
SPY/QQQ/IWM also carry after-hours bars labelled 12:00-15:30, including a 14:30 bar. Lines 38 and 52 handle this correctly:
- C0 uses 11:30 on those dates.
- No position can be open there: entries are blocked, and any carry-over is closed by the safety exit at the first bar of the day.

The 08:30 bar volume (SPY ~10-20M per 30 minutes) shows this is the consolidated (SIP) feed, not IEX-only.

**Alpaca gaps (2016-2022, the 1762 trading days that have an 08:30 bar; NYSE has 1762 sessions in that span, so no whole days are missing):**
- 08:30 bar missing: 0 for all four symbols.
- 09:00 bar missing: 0.
- 08:30 present but 09:00 missing: 0.
- 14:30 bar missing: IWM 1 (2018-07-03) and DIA 7. All 8 fall on early-close dates, where the 14:30 bar is not used.
- No regular day has a missing exit bar, and no C0 skips back two days.
- Full closures (2018-12-05) have no 08:30 bar. On 2018-12-06, C0 correctly comes from 2018-12-04 14:30.

## Trade trace (IWM, 2017-02-17)

1. Signal bar is IWM 08:30 CT (2017-02-17T14:30Z): o 122.64, c 122.97.
2. C0 is the IWM 2017-02-16 14:30 CT bar close, 123.30. The 15:00 after-hours bar (123.28) is correctly skipped.
3. G = 122.64 / 123.30 - 1 = -0.535%, which is <= -0.5%. The close 122.97 is above the open 122.64, so the strategy buys. On the same bar, SPY (G -0.33%), QQQ (-0.05%) and DIA (-0.43%) correctly do not trigger.
4. qty = floor(0.23 x ~100,000 / 122.97) = 187. The cash cap does not bind.
5. Fill at the 09:00 bar open, 122.97 x 1.0005 = 123.0315. trades.csv shows 123.0315.
6. Exit at the 14:30 bar close, 123.26 x 0.9995 = 123.1984. trades.csv shows 123.1984.
7. P&L = (123.1984 - 123.0315) x 187 = 31.21. trades.csv shows 31.21, with fees 0.

In the 2017 H1 smoke run (9 rows), every entry is at 09:00 and every exit at 14:30 on the same day, and no row has Entry == Exit.

## Notes for the analyst and skeptic (not defects)

- **TimeInvested is understated.** Its denominator counts all of the ~26-32 extended-hours bars per day, while a position
  spans 11 of them. "2% invested" is a fraction of bars. Measured in regular-session time it is about 2-2.5x that.
- **Same-day clusters.** On crash or gap days all 4 ETFs fire together (2017-03-27). Rows are not independent: "without best
  trade" removes one leg of a correlated cluster. The analyst should also report P&L summed by entry date and judge the
  gate on that as well.
- **The 14:30 close is not the official close.** It is the last trade before 15:00 CT, not the closing-auction print. The
  difference is small for these ETFs.
- The spec already says gate 6 will likely fail because exposure is small.

This code handles the extended-hours and early-close hazard correctly. It is a silent trap for other intraday ideas, so I
added it to lab/known_bugs.md as #29.

VERDICT: PASS
