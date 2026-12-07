# 0055 Buyback-window tilt: code review

Reviewed: `strategy.py` (51 lines) against `spec.md`, `lab/known_bugs.md` (items 1-24) and the FILL RULES in `tools/local_engine.py`.
Engine facts used: `at="close"` market orders fill immediately inside `place()` (cash and positions update before the next
line of `on_bar` runs). `ctx.portfolio_value` marks positions at the current close. A new `Strategy()` is created on each `run_one`.

## Known-bugs checklist

| # | Item | Status | Reason (lines) |
|---|---|---|---|
| 1 | Only ctx data | OK | Uses only `t`, `bars`, `ctx`. No file or global data (17-51). |
| 2 | Next-open default / MOC only if spec says so | OK | All orders use `at="close"`. Spec 3/5 say market-on-close, and the calendar signal is known in advance (27, 42, 50). |
| 3 | Bar timestamps | OK | Daily bar labelled 15:00 CT of its own day. `t.month/t.day` is that trading date (20). |
| 4 | Indicator history / warmup | N/A | No indicators. `warmup_bars = 0` per spec (11). |
| 5 | Window indicators recomputed | N/A | No indicators. State is recomputed every bar (34). |
| 6 | Every position has live exit logic | OK | The swing leg is checked every bar (48-51). SPY exits at each yearly reset (41-42) and at end of test, as the spec says. No symbol can be orphaned. |
| 7 | Pending buys before new slots | OK | MOC fills immediately, so there are never pending orders. Max 2 positions holds (SPY + one swing). |
| 8 | Double exits / cancel | OK | No stops, targets or pending orders. `ctx.close` also cancels (42, 50). |
| 9 | OCO | N/A | No stop or target. |
| 10 | Sizing from portfolio_value, whole shares | OK | Reset: `half * ctx.portfolio_value` (43-44). Switch: all cash (51). `math.floor`, qty 0 is skipped (25-27). Leverage only through SSO, which the spec says. |
| 11 | Explicit reversal | N/A | Long only. Every sell is a full `ctx.close`. |
| 12 | Survivorship | N/A | ETFs only. |
| 13 | Symbols missing from bars | OK | Returns early unless all 3 symbols have a bar (31-32), as spec 3 says. SSO (2006) and IEF (2002) cover all of 2010+. |
| 14 | Absolute price thresholds | N/A | None. |
| 15 | Matching gauntlet periods | OK | Daily, so the daily set is used. |
| 16 | No printing | OK | No print calls. |
| 17 | Params line | OK | Engine-generated. The runner must confirm it in stats.json. |
| 18 | Engine never checks cash | OK | Every buy is capped at `0.998 * ctx.cash` (25), and the MOC fill happens at the same close used for sizing. Worst case at 10 bps slippage: 0.998 x 1.001 = 0.999 of cash. Cash can't go negative. On a reset the sells fill before the buys (41-44), so cash already includes the proceeds. |
| 19 | Scaled positions | OK / note | No partial sells or adds. The swing buy happens only when the swing qty is 0, and a reset closes everything before it rebuys. Every row is a true round trip. |
| 20 | MOC buy on the last bar | OK / note | Possible only if a switch or reset date is the final bar. Gauntlet ends (late Dec) are never a switch date (Dec 10 is the last one), so no artefact is expected. Analyst should still check for Entry Time == Exit Time rows. |
| 21 | % buffer is not a cash cap | OK | Fills are MOC at the sizing price, with no overnight gap. The 0.2% buffer only has to cover slippage (5-10 bps). |
| 22 | Multi-leg rows | Note | Each reset books 2 legs (SPY + swing) with the same Entry Time. SPY rows are about 1 per year of market drift. See analyst notes. |
| 23 | Same-bar round trips | N/A | Not this design. |
| 24 | Spin-off artefacts | N/A | ETFs only. |

## Spec rule by rule

| Spec rule | Code | Status |
|---|---|---|
| symbols SPY, SSO, IEF; 1Day; warmup 0 | 9-11 | OK |
| Act only when all 3 have a bar; all orders MOC | 31-32; `at="close"` everywhere | OK |
| OPEN = [01-25,03-10), [04-25,06-10), [07-25,09-10), [10-25,12-10), start included, end excluded | 17-21: `(m,25) <= (month,day) < (m+2,10)` for m in 1,4,7,10 | OK |
| Core SPY + swing SSO (OPEN) / IEF (BLACKOUT) | 35 | OK |
| Reset on first call, then first OPEN bar in each later calendar year (at most 1 per year, none again in year 1) | 38-40: `last_reset_year` is set to the year of the first call, then reset when `is_open and t.year > last_reset_year`. The first call is the first bar with all 3 symbols, which matches "act only on bars where..." | OK |
| Reset: sell all, buy SPY 0.5*PV, then swing 0.5*PV | 41-45 (PV is re-read after each fill, which is the spec's literal `ctx.portfolio_value`) | OK |
| Mismatch: sell held swing, buy correct one with target = all cash; SPY untouched | 48-51 | OK (see note) |
| qty = floor(max(0, min(target, 0.998*cash))/close); qty 0 = no order | 23-27 | OK |
| Max 2 positions, no stop/target | structure | OK |
| Tunable numbers 3 | params: open_day, blackout_day, half (+ cash_cap = the fixed 0.998 of spec 3) | OK |

Note on lines 48-51: the code's trigger is "the correct swing is not held". The spec's trigger is "the held swing does not match
the state". The two differ only if no swing is held at all, which needs a reset swing buy of qty 0. With a $100k account that
can't happen, so behaviour is identical. Not a PROBLEM.

No extra rules. The class attribute `last_reset_year = None` is safe because the engine builds a fresh instance per run, and the
assignment on line 40 creates an instance attribute.

## Trace (H1 2017, 5 bps slippage, $100k; worked by hand from lab/data/1Day bars)

The smoke test `local_engine.py run ... --start 2017-01-01 --end 2017-06-30 > /dev/null` finished with exit 0 and no errors.
My scratch script to dump that run's trades.csv was blocked by the permission system. I did not work around it, so the trace
below is computed by hand from the saved bars and the engine's fill code.

1. 2017-01-03 15:00 CT, first call: 01-03 is BLACKOUT, so this is the reset bar. No positions. Buy SPY: floor(50000/193.4877) = 258 shares, MOC fill 193.5844 (close + 5 bps). Cash is 50,055.
2. Same bar: PV = 99,975. IEF target = min(0.5*PV, 0.998*cash = 49,955) gives 603 shares, fill 82.8164. Cash is 116.93.
3. 2017-01-24: BLACKOUT, IEF is held, so nothing happens.
4. 2017-01-25: OPEN. Year 2017 equals the reset year, so no reset (correct: no second reset in year 1). SSO is not held, so close IEF 603 at 82.5222 - 5 bps = 82.4809. Row: IEF, entry 2017-01-03, exit 2017-01-25, P&L = (82.4809 - 82.8164) x 603 = -202.28.
5. Same bar: buy SSO floor(0.998 x 49,852.9 / 9.5068) = 5233 shares, fill 9.5116. Cash is 78.98. SPY is untouched.
6. 2017-03-09: OPEN. 2017-03-10: BLACKOUT (end excluded). Close SSO at 10.1681 - 5 bps = 10.1630. Row: SSO, entry 2017-01-25, exit 2017-03-10. Then IEF is bought with all cash. The SPY lot from 01-03 stays open until the first OPEN bar of 2018 (about 2018-01-25) or the end of the test.

## Notes for the analyst

- **Row mix:** rows are true round trips (no scaling, #19 is clean). Expect about 8 swing rows a year (4 SSO, 4 IEF) plus 1 SPY row a year (reset-to-reset), plus 2 end-of-test rows (SPY, and usually IEF, because tests end in the Dec 10 to Jan 25 blackout).
- **SPY rows are buy-and-hold drift**, about one 12-month holding each. They inflate PF in rising years (spec 7 says so) and are the likely "best trade" rows. When you apply gate 5 (without best trade), also report PF on swing rows only, for context. The gate itself stays as pre-registered.
- **Packages (#22):** a reset books 2 legs with one Entry Time. Per-row win rate and PF mix a 1-year SPY hold with 1-2 month swing holds. Judge the idea mainly on equity-curve gates (CAGR vs BenchCAGR + 1.0%, MaxDDPct >= -0.45), which is where the timing thesis shows.
- **Gate 7:** filter `Symbols == "SSO"`. Return = (P&L - Fees)/(Entry Price x Quantity). Entry Price already includes slippage.
- **End-of-test rows** are mark-to-market closes at the last close, not signals. The SPY end row can be large.
- **#20 check:** drop or flag any row with Entry Time == Exit Time. None are expected, because no gauntlet end date is a switch date.
- **Spec 7:** report results with 2020 removed. March 10 to April 24, 2020 is a blackout, so the swing leg sat in IEF through most of the crash.
- **Cost drag:** each reset sells and rebuys SPY at the same close (2 x slippage on half the book, once a year). This is in the spec and is not a bug.
- **Leverage:** OPEN windows run about 1.5x equity exposure through SSO (2x daily reset, with path-dependent decay). This is declared in the spec.

VERDICT: PASS
