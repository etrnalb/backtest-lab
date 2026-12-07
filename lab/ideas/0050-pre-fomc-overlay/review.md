# 0050 pre-fomc-overlay: code review

Reviewed: `strategy.py` (59 lines) against `spec.md`, `lab/known_bugs.md` (items 1-24), and the FILL RULES in `tools/local_engine.py`.
Smoke test: `local_engine.py run ... --start 2017-01-01 --end 2017-06-30 > /dev/null` exited 0. I did not look at any performance
output or at any 2023+ data. The trace below is worked out by hand from raw bars and the engine's fill code.

## Known-bugs checklist

| # | Item | Status | Reason (lines) |
|---|---|---|---|
| 1 | Data only via ctx | OK | `FOMC_DATES` (L9-24) is a calendar published months in advance, not price data. No file reads and no price lists. |
| 2 | `at="close"` only if spec says MOC | OK | Spec 3 and 5 say market-on-close. L54 and L59 use `at="close"`. |
| 3 | Bar time labels | OK | Daily bars are labelled 15:00 CT of their own date. `t.date()` (L47) is the session date, so "next weekday" is computed from the correct day. |
| 4 | Indicator history / warmup | N/A | No indicators. `warmup_bars = 0` (L38) as the spec says. |
| 5 | Window indicators recomputed | N/A | No indicators. `announcement_next` is a pure function of the date and is recomputed every bar. |
| 6 | Live exit logic for every position | OK | Each bar computes the target (L47), and any held symbol that is not the target is closed (L53-54). Only two symbols exist. |
| 7 | Pending buys vs slots | OK | MOC orders fill inside `place()`, so nothing is ever pending. At most one holding, because the sell runs before the buy (L53-59). |
| 8 | Double exits / cancel stops | OK | No resting orders. `ctx.close` cancels anyway. |
| 9 | Stop/target OCO | N/A | No stop or target (spec 3). |
| 10 | Sizing | OK | Sized from `ctx.cash` after the MOC sell has filled (L57), exactly as spec 3 says. That cash equals equity at that moment. Whole shares, `qty > 0` check (L58). No leverage beyond SSO itself. |
| 11 | Explicit reversal | N/A | Long only. |
| 12 | Survivorship (single stocks) | N/A | ETFs only. |
| 13 | Missing-symbol bars | OK | L43 guard. SPY and SSO both start 2010-01-04, and no pre-2023 date has one symbol without the other (checked). |
| 14 | Absolute price thresholds | OK | None. SSO is split-adjusted (about $9 in 2017), which is fine for returns. |
| 15 | Data/gauntlet periods | OK | Daily strategy, daily gauntlet. |
| 16 | No prints | OK | None. |
| 17 | Params line in stats.json | N/A (runner) | Backtest-runner must confirm it. |
| 18 | Cash never checked / free leverage | OK | The sizing price is the same close as the fill. Worst case at 10 bps: the buy costs 0.998 x 1.001 = 0.999 of cash, so cash stays positive. Hand trace at 5 bps leaves +$155 of cash after the SSO buy. |
| 19 | Scaled positions | N/A | No partial sells or adds. Every row is a full round trip. See the analyst notes about SPY "core" rows. |
| 20 | MOC buy on the last bar | N/A for all non-final tests | The last bars of build/slip2/strict/delay1m (2022-12-30) and of unseen (2016-12-30) are not pre-announcement days. Expect no Entry Time == Exit Time rows. |
| 21 | % buffer is not a cash cap | OK | No overnight gap: sizing and fill use the same close. |
| 22 | Multi-leg rows | Note only | Each switch writes a SPY row (core hold) and, one day later, an SSO row. That is two rows per event, not one row per signal. See the analyst notes. |
| 23 | Same-bar round trips | N/A | The shortest holds are one close-to-close day (SSO). |
| 24 | Spin-off / adjustment jumps | OK | Scanned SPY and SSO for 2010-2022. No day has \|SSO ret\| > 25%, and no day has \|SSO ret - 2 x SPY ret\| > 3%, so there are no split or adjustment artifacts. |

## Spec, rule by rule

| Spec rule | Code | Status |
|---|---|---|
| symbols SPY, SSO; 1Day; warmup 0; benchmark SPY | L36-38; the engine default benchmark is SPY | OK |
| Date list, hard-coded exactly | L9-23. Compared programmatically with the spec list: 103 = 103, identical sets | OK |
| Evaluate only when both have a bar | L43-44 | OK |
| All orders MOC | L54, L59 | OK |
| E(t) = next weekday (Mon-Fri) is in list | L27-32 | OK |
| First call: E ? SSO : SPY | L47-59 (empty `held` goes straight to the buy) | OK |
| SPY held and E: sell SPY, buy SSO | L47-59 | OK |
| SSO held and not E: sell SSO, buy SPY | L47-59 | OK |
| At most one switch per bar; no stop/target | One target per bar, early return L49-50 | OK |
| qty = floor(0.998 * cash / today's close of bought symbol) after the sell | L57: `int(0.998 * ctx.cash // c)`. Operator precedence is `(0.998*cash)//c`. The sell has already filled because MOC fills immediately | OK |
| Max positions 1, no ranking | Structural | OK |
| Extra rules not in spec | None found | OK |

### FOMC date check
- The code matches the spec exactly (103 dates, set equality checked in Python).
- 8 per year for 2010-2019 and 2021-2022. 2020 has 7 because the cancelled March 17-18 meeting is excluded, as the spec says. The
  unscheduled 2020-03-03 and 2020-03-15 actions are correctly absent.
- Weekdays: 91 Wed, 8 Tue, 4 Thu. The Tuesdays are the one-day meetings of 2010-2011 and 2012-03-13. The Thursdays are
  2012-09-13, 2015-09-17, 2018-11-08 and 2020-11-05. All of these fit the real calendar.
- Every announcement date is a trading day in the local SPY/SSO data. For every date, the trading day before it is the
  calendar weekday before it, so no holiday breaks E(t). Entry days per period: unseen 50, build 47 (matches the spec's
  "47 events"), delay1m 46. The shortest gap between entry days is 41 days, so the SSO position always reverts the next day.
- **Not verified against federalreserve.gov (no web access).** Every date agrees with my own recollection of the Fed's
  historical calendar. I found no discrepancy, but this is memory, not the source. A human spot-check of a few dates is
  recommended, especially the Thursdays and 2012-09-13.

## Trade trace (2017 H1 conditions, 5 bps; prices from `lab/data/1Day`)
1. 2017-01-03 (first bar): next weekday 01-04 is not an FOMC date, so the target is SPY. qty = floor(99,800 / 193.4877) = 515, filled at the close
   193.4877 x 1.0005 = 193.5844. Cash is about $309.
2. 2017-01-31 bar: the next weekday 2017-02-01 is in the list, so E is true. `ctx.close("SPY", at="close")` fills 515 at 195.4548 x 0.9995 =
   195.3571. That books SPY row 1 (Entry 01-03, Exit 01-31). Cash is $100,912.90.
3. Same bar: qty SSO = floor(0.998 x 100,912.90 / 9.3525) = 10,768, filled at 9.3525 x 1.0005 = 9.3572. Cash is +$154.83, so there is no
   leverage beyond 2x.
4. 2017-02-01 bar (announcement day): next weekday 02-02 is not in the list, so E is false. SSO is sold at the close 9.3548 x 0.9995 = 9.3501.
   SSO row: Entry 01-31, Exit 02-01, qty 10,768, P&L = (9.3501 - 9.3572) x 10,768 = about -$76, Fees 0 (slippage is inside the prices).
5. Same bar: buy SPY 514 at 195.5322 x 1.0005. Cash is about $283. A new SPY core row opens.
6. This one-event worked example is not a performance number. Running it through the engine was blocked by the permission
   system, so the trace above is my hand calculation using the engine's `fill()` arithmetic. The silent smoke run exited 0.

## Analyst notes (read before computing gates)
- **Two kinds of rows.** SSO rows (about 47 in build, 50 in unseen) are the overlay, one close-to-close day each. SPY rows are
  multi-week "core" holds between meetings, plus one end-of-test mark-to-market SPY row closed at the last close. Gate 1
  "Trades >= 30" and the all-row PF mix SPY beta with the overlay. Gates 7 and 8 (SSO rows only) are the real test of the idea.
- **Gate 5 (without best trade)** will almost certainly drop a SPY core row (a 6-week hold of $100k of SPY), not an overlay
  day. That is the spec's pre-registered definition, so apply it as written. Also report "without best SSO row" as an
  informational extra.
- **Gate 8 row return** = (P&L - Fees) / (Entry Price x Quantity). Fees are 0, and slippage is already inside Entry/Exit Price,
  so the mean includes the 2 x 5 bps cost.
- **No #20 artifacts expected:** no test ends on a pre-announcement bar. If any row has Entry Time == Exit Time, something is wrong.
  Flag it, don't drop it silently.
- **strict** has no limit orders, so it should be identical to build (gate 4 passes trivially). **delay1m** starts 2017-02-01,
  an announcement day, so the 2017-02-01 event is skipped (46 events).
- The spec's window is the prior close to the announcement-day close. That includes the 1:00 pm CT announcement and the
  reaction. Lucca-Moench measured the drift before the announcement (2 pm to 2 pm ET). Any edge or loss here partly comes from
  the announcement reaction itself, not the pure pre-FOMC drift. This matters for interpretation, not for code correctness.
- Benchmark comparison is valid: SPY is the core, so excess CAGR is about 1 x SPY over the ~47 overlay days, minus 4 fills per event.

## Notes for the orchestrator
- **Holdout:** the date list stops at 2022. Before any `--final` run, the 2023+ scheduled dates must be appended (spec 3
  allows this with no other change). Otherwise the holdout is plain buy-and-hold SPY. That append also needs a reviewer check.

## Findings summary
No PROBLEM items. No new bug class found, so `known_bugs.md` is unchanged.

VERDICT: PASS
