# 0037b — Code review (strategy.py vs spec.md, known_bugs.md, engine FILL RULES)

Scope: the only code change from 0037 is L40, which went from 0.98 to 0.94 (confirmed by diff). Everything else matches 0037's
review line for line. The smoke run covered 2017-01-01..2017-06-30 only. It was written to the scratchpad through `run_one`,
with stdout sent to /dev/null. Only behaviour was checked: no performance figures were viewed or recorded.
The gap check used saved prices for signal days up to 2022-12-31 only. The 2023+ vault was not opened.

## Known-bugs checklist

| # | Item | Status | Reason (strategy.py lines) |
|---|---|---|---|
| 1 | Only ctx for data | OK | Uses only `bars`, `ctx.*`, and calendar arithmetic (L8-11, L23-43). |
| 2 | Next-open fills | OK | `ctx.buy`/`ctx.close` use the default next_open (L36, L42). The spec says next open. |
| 3 | Bar labels / CT | OK | Uses only `t.date()` (L26). The daily label is 15:00 CT on the same date. |
| 4 | Indicator history | N/A | There are no indicators. warmup_bars=5 per the spec (L17). |
| 5 | Window recompute | N/A | There are no window indicators. F is recomputed every bar (L27). |
| 6 | Live exit logic | OK | Every held symbol is checked on every bar that has an SPY bar (L33-36). |
| 7 | Pending buys vs slots | OK | One slot per symbol. A pending order means skip (L31). The F flag stops a second buy (L39, L43). |
| 8 | No double exit | OK | Pending means continue (L31-32). |
| 9 | Stop/target OCO | N/A | There are no stops or targets. |
| 10 | Sizing / total <= 100% | OK | See #18/#21. Worst entry fill exposure is 99.64%. |
| 11 | Reversal explicit | N/A | Long only. `ctx.close` sells exactly the position. |
| 12 | Survivorship | N/A | ETFs only. |
| 13 | Missing symbols | OK | `sym in bars` is required to enter (L38). A missing SPY bar is handled (L24). |
| 14 | Absolute price levels | N/A | None. |
| 15 | Data period | OK | Daily, so the daily gauntlet applies. |
| 16 | No prints | OK | None. |
| 17 | Params line | OK | Smoke run: `2017-01-01..2017-06-30\|slip 5bps\|strict False\|1Day\|SPY,QQQ,DIA,IWM`. |
| 18 | Engine never checks cash | OK (thin margin) | The book is always flat at entry: exits fill at F's open, or the next session's open, about 3 weeks before the next window. So cash = equity and all four buys fill together. I simulated every entry signal from 2010 to 2022 (155 events) at equity 1e5 and 1e7 with slippage of 5 and 10 bps. The worst case is the **2020-03-12 signal**: mean gap +5.90%, max single gap +6.38% (one symbol), exposure **99.64%** (1e7, 10 bps) and 99.15% (1e5, 5 bps). Next worst is 2020-06-11 at 96.8%. Cash never goes negative, and between fills cash stays constant, so exposure stays <= 100%. |
| 19 | Scaled positions | N/A | No partial sells or adds. One row per round trip. |
| 20 (MOC last bar) | N/A | There are no `at="close"` orders. |
| 20 (multi-leg) | N/A | Four independent long positions, no hedge. Note for the analyst: the four rows per event are highly correlated, so there are 12 independent events a year, not 48. |
| 21 | Buffer vs gap | OK (thin margin) | A 6% buffer covers the largest observed mean entry gap (5.90%) with about 0.36 pp to spare at slip2. This is not a guarantee for unseen data. The holdout (2023+) was not checked, by rule. A mean gap above about 6.3% on a signal Thursday would overshoot again. Disclose this in sizing.md. |

## Spec rule by rule

| Spec rule | Code | Status |
|---|---|---|
| F = third Friday, calendar | L8-11 | OK |
| Entry: own bar, flat, not pending, F-8 <= d <= F-7, one buy per F | L31, L33, L38-39, flag set only on an actual order (L41-43) | OK |
| Exit: held and d >= F_entry - 1, next open | L35-36, F_entry stored at L43 | OK |
| No SPY bar means do nothing | L24-25 | OK |
| qty = floor(0.94*PV/4/close_t), PV read once per bar | L28, L40 (`(0.94*equity)/4 // c`, evaluated left to right) | OK |
| Max 4, one per symbol, no ranking, no stop/target | Loop over 4 symbols, no stops | OK |
| Tunable params 0 | `params = dict()` | OK |

There are no missing or extra rules. Holiday handling is unchanged from 0037 and correct (see ../0037-opex-week-index/review.md).

## Trade trace (SPY, January 2017, smoke run)

1. Thu 2017-01-12: F = 2017-01-20, and the window is 01-12..01-13, so this is the signal bar. Close 194.5959. Book is flat, PV = 100,000.
2. qty = floor(0.94*100000/4/194.5959) = floor(120.77) = **120**. `ctx.buy` gives order id 1, and f_entry[SPY] = 2017-01-20.
3. The order fills Fri 2017-01-13 at the open: 194.7676 x 1.0005 = **194.865** (trades.csv: Entry 194.865, Qty 120).
4. From 01-13 through 01-18, d < F_entry - 1, so the position is held.
5. Thu 2017-01-19: d >= 01-19, so `ctx.close` places order id 5.
6. The order fills Fri 2017-01-20 open: 194.7418 x 0.9995 = **194.6444** (trades.csv: Exit 194.6444, Order Ids "1,5").
7. P&L = (194.6444 - 194.865) x 120 = -26.47, which matches trades.csv (fees $0). The smoke run has 24 rows (4 symbols x 6 months), as expected.

## Notes for downstream (not blocking)

- The #18/#21 margin is thin: 99.64% worst case in 2010-2022. Risk-sizer should state that a larger buffer, or a cash check at the fill, is needed for live use.
- Analyst: judge per event (sum of the 4 rows by Entry Time) as well as per row, because the 4 rows are correlated.

VERDICT: PASS
