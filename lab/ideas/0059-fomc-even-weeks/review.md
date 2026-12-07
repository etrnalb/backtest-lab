# Review — 0059 FOMC even weeks (SSO 2x)

Reviewed: spec.md, strategy.py (72 lines), lab/known_bugs.md (#1–#24), FILL RULES and the Engine/Ctx code in tools/local_engine.py.
Smoke test: `run --start 2017-01-01 --end 2017-06-30` with stdout sent to /dev/null, exit 0. No performance numbers were viewed and nothing from 2023+ was run.
`run` writes no trades.csv, so I did the trace by hand from `lab/data/1Day/SSO.csv` plus the strategy's own `is_even()`, called as a pure function (the engine was not used for this).

## Date list (spec 3)
- strategy.py lines 9–23 match spec 3 **exactly**: 2010–2022, 8 dates a year, and 7 in 2020. I checked this with a mechanical diff of the two lists (no differences). Line 24 parses and sorts them.
- **Unverified at the source.** I had no web access, so I could not check the list against the Fed's published calendar. From memory, every date is the second day of a scheduled meeting. The cancelled 2020-03-17/18 meeting and the unscheduled meetings (2020-03-03, 2020-03-15) are correctly left out. Someone with web access should spot-check the list before the holdout.
- No look-ahead from the calendar: the schedules are published about a year ahead. Leaving out March 2020 only changes the "day before" rule for d = 2020-03-17, which is decided at the 2020-03-16 close. That is after the cancellation on 2020-03-15, so the information was public in real time.

## Known bugs checklist
| # | Item | Status | Reason (lines) |
|---|---|---|---|
| 1 | Only ctx for data | OK | Prices come only from `bars[sym].c` (68). The FOMC list (9–24) is a calendar published in advance, not market data. |
| 2 | Fill timing | OK | `at="close"` (58, 70, 72); spec 5 says market-on-close, and the signal is calendar-only, so it is known before the close. |
| 3 | Bar labels / time zone | OK | `t.date()` of a daily bar is its NY trading date (engine labels bars 15:00 CT of that date). `next_weekday` (35–39) works on dates only. |
| 4 | Indicator history / warmup | N/A | There are no price indicators. warmup_bars = 0 (57), as the spec says. |
| 5 | Window indicators cached | N/A | No indicators. `is_even` is recomputed on every bar (65). |
| 6 | Live exit logic | OK | Every bar with both symbols checks `not even and held` → close (71–72). The only skipped bars are ones where SPY or SSO has no bar, which is the spec rule. |
| 7 | Pending buys vs slots | OK | MOC orders fill at once inside `place()`, so nothing is ever pending. Single symbol, max 1 position. |
| 8 | Double exit | OK | Exit only when held. `ctx.close` cancels and fills immediately, and no stops or targets exist. |
| 9 | Stop/target oco | N/A | No stop or target (spec 3). |
| 10 | Sizing | OK | floor(0.998 × cash / close), as the spec says (68). The book is flat at entry, so cash = equity. qty > 0 is checked (69). |
| 11 | Reversal | N/A | Long only. |
| 12 | Survivorship | N/A | ETFs only. |
| 13 | Missing bars / late ETF | OK | Guarded at line 63. SSO has data from 2010-01-04 on. |
| 14 | Absolute price thresholds | N/A | None. |
| 15 | Data / periods | OK | Daily set; build 2017–2022, unseen Nov 2010–2016, both covered by the date list. |
| 16 | No prints | OK | None. |
| 17 | Params line | OK | Engine writes it. The runner must check it in stats.json. |
| 18 | Cash never checked | OK | The fill happens at the same close used for sizing, so there is no gap risk. The worst case is 0.998 × 1.001 (slip2) = 0.999 of cash, so exposure stays ≤ 100%. |
| 19 | Scaled positions | N/A | There are no adds or trims: each row is one full round trip. |
| 20 | MOC buy on last bar | OK (analyst flag) | Possible in principle. At both the build and unseen ends (late Dec, k ≈ 12–13 after the mid-Dec meeting) the position is most likely already held, so the last row is an end-of-test mark-to-market close, not a zero-length trade. Analyst: drop any row with Entry Time == Exit Time, and treat the final row as mark-to-market. |
| 21 | % buffer vs gap | OK | No gap is involved: the fill is at the sizing close itself. The buffer only needs to cover slippage (≤ 0.1%). |
| 22 | Multi-leg rows | N/A | One leg. |
| 23 | Same-bar round trips | N/A | Trades are held across nights (entry close to a later close). The only Entry == Exit rows are the #20 artefact. |
| 24 | Spin-off artefacts | N/A | Not a single-stock idea. SSO's splits are adjusted in the data. |

## Spec rule by rule
| Spec rule | Code | Status |
|---|---|---|
| Symbols SPY, SSO; SPY never traded; 1Day; warmup 0 | 55–58 | OK |
| Act only when both SPY and SSO have a bar | 63–64 | OK |
| d = first weekday after date t (holidays count) | 35–39, 65 | OK |
| even(d): day before an announcement (n = first date ≥ d, exactly one weekday in (d, n]) | 44–46 (`bisect_left` = first ≥ d) | OK |
| else p = last date ≤ d; none → false; k = weekdays in (p, d]; k ∈ set | 47–51 (`bisect_right − 1` = last ≤ d); set on line 27 matches the spec exactly | OK |
| Weekday counting (Mon–Fri, holidays count) | 30–32 | OK |
| even and not held → buy floor(0.998 × cash / close_t), skip if 0, MOC | 67–70 | OK |
| not even and held → sell all, MOC | 71–72 | OK |
| Otherwise nothing, no resizing; first call follows the same rules | 67–72 (no other branch, no state) | OK |
| No stop/target/ranking; max 1 position | — | OK (nothing extra) |

Checked with `is_even` for Jan–Mar 2017: even windows are Jan 25–Feb 6, Feb 14–20, Feb 28–Mar 6 and Mar 14 onward, which is exactly k ∈ {0–3, 9–13, 19–23, …} plus the day before the meeting. Edge cases: 2010-01-04 gives False (no earlier date, not the day before a meeting). 2010-01-26 (day before) and 2010-01-27 (k = 0) give True. In 2020, Mar 13 and Mar 16 are even (k = 32, 33), from Mar 17 on (k ≥ 34) it is cash, and Apr 28 (day before Apr 29) is even. All match the spec.

## Trade trace (2017-02-13 → 2017-02-21)
1. Fri 2017-02-10 bar: d = Mon 02-13. p = 02-01, k = 8, so not even. Flat; nothing happens.
2. Mon 2017-02-13 bar (15:00 CT): d = 02-14, k = 9, so even. Not held → qty = floor(0.998 × cash / 9.7704), buy at close.
3. Fill at the same bar's close plus 5 bps: 9.7704 × 1.0005 = 9.7753. Entry Time 2017-02-13T15:00-06:00.
4. Feb 14–17 bars: d = 02-15 … 02-20, k = 10–13 (02-20 is Presidents' Day and counts as a weekday), so even and held: no action.
5. 02-20 has no bar, so on_bar is not called.
6. Tue 2017-02-21 bar: d = 02-22, k = 15, so not even and held → `ctx.close` at close: 10.079 × 0.9995 = 10.0740.
7. Recorded row: Buy, entry 9.7753, exit 10.0740, P&L = qty × 0.2987, Fees 0 (slippage is built into the prices, commission $0).

## Notes for the analyst / runner / skeptic
- **strict = build.** The strategy places no limit orders, so `strict_fills` has no effect and the strict run should equal build exactly. Gate 4 in practice is tested by delay1m only.
- **Holiday spillover (it is in the spec, not a bug).** Because holidays count as weekdays, when d is a holiday the decision covers the session after it. Example: the position decided for 02-20 is actually held through the 02-21 session (k = 14, an odd week). A small amount of odd-week exposure is built into the design.
- **#20 / final row.** Drop rows with Entry Time == Exit Time, if any. The last row of each test is an engine mark-to-market close. Without-best-trade gate: check whether the best row is that final row.
- **Holdout precondition (critical).** The list ends 2022-12-14. With no later dates, k keeps growing after that, so from about 2023-01-31 (k > 33) the strategy sits **silently in cash forever**, with no error. Before any `--final`, the 2023+ dates must be appended (spec 3 allows this) and the file re-reviewed. Suggested fail-loud guard for that revision: raise if `d > FOMC[-1] + 60 days`. See known_bugs #25.
- Cost risk (spec 7): about 30 round trips a year at 5 bps per fill (10 bps in slip2). Time invested should be about 50%.
- The date list is unverified at the source (no web access). It is identical to the spec and to my recollection of the Fed calendar.

No PROBLEM found.

VERDICT: PASS
