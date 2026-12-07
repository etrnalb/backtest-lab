# 0037 — Code review (strategy.py vs spec.md, known_bugs.md, engine FILL RULES)

Smoke run: 2017-01-01..2017-06-30 only, written to the scratchpad (not results/). Only behaviour was checked: timing, prices, quantities, order ids.
No performance figures are recorded here.

## Known-bugs checklist

| # | Item | Status | Reason (line numbers refer to strategy.py) |
|---|---|---|---|
| 1 | Only ctx for data | OK | Only `bars`, `ctx.*`, and `datetime` calendar arithmetic are used (L8-11, L23-43). |
| 2 | Next-open fills | OK | `ctx.buy` / `ctx.close` use the default `next_open` (L36, L42). The spec says next open. |
| 3 | Bar labels / CT | OK | Uses only `t.date()` (L26). Daily label 15:00 CT has the correct date. |
| 4 | Indicator history | N/A | There are no indicators. warmup_bars=5 matches the spec (L17). |
| 5 | Window recompute | N/A | There are no windowed indicators. F is recomputed every bar (L27). |
| 6 | Live exit logic | OK | Every held symbol is checked every bar where SPY has a bar, whether or not the symbol has its own bar (L33-36). |
| 7 | Pending buys vs slots | OK | Four slots, one per symbol. `ctx.pending(sym)` skips (L31). The F flag blocks a second buy for the same F (L39, L43). |
| 8 | No double exit | OK | `ctx.pending(sym)` → continue (L31-32), so no second close while the sell is pending. |
| 9 | Stop/target OCO | N/A | There are no stops or targets. |
| 10 | Sizing / total ≤ 100% | PROBLEM | See #18. Sizing is ≤ 98% at the signal close, but the total can exceed 100% at the fill. |
| 11 | Reversal explicit | N/A | Long only. `ctx.close` sells exactly the position. |
| 12 | Survivorship | N/A | These are ETFs, not single stocks. |
| 13 | Missing symbols | OK | `sym in bars` is required for entry (L38). SPY absence is handled (L24). All four symbols have data from 2010. |
| 14 | Absolute price levels | N/A | There are no price thresholds. |
| 15 | Data period | OK | Daily strategy, so the daily gauntlet periods apply. |
| 16 | No prints | OK | There are none. |
| 17 | Params line | OK | Smoke stats.json Params = `2017-01-01..2017-06-30|slip 5bps|strict False|1Day|SPY,QQQ,DIA,IWM`. |
| 18 | Engine never checks cash | **PROBLEM** | L40 sizes from Thursday's close with a 2% buffer. All four buys fill together at Friday's open with cash = equity, because the book is always flat at entry. Any average overnight gap above about 1.9% (after slippage) makes cash negative, which is silent free leverage. Checked on the saved data in the build period: the 2020-03-12 signal gives about **103.8% exposure** (about 103.9% at slip2), and the 2020-06-11 signal gives about **100.8%**. A cash cap computed at the close would not help, because cash already equals equity. |
| 19 | Scaled positions | N/A | There are no partial sells or adds. Each trades.csv row is one round trip. |

## Spec rule by rule

| Spec rule | Code | Status |
|---|---|---|
| F = third Friday, calendar, holidays not removed | L8-11: `1 + (4-wd)%7 + 14`. Checked by hand for the months in the smoke run (Jan 20, Apr 21 2017) | OK |
| Entry: own bar at t, no position, no pending, F-8 ≤ d ≤ F-7, no buy already placed for this F | L31, L33/L38-39. The flag is set only when an order is actually placed (qty>0, L41-43), which matches "no buy order already placed" | OK |
| Next open | default `next_open` | OK |
| Exit: held and d ≥ F_entry − 1 day (calendar), sell next open | L35-36. F_entry is the stored F (L43). The F-8..F-7 window always falls in F's month, so F_entry is correct | OK |
| No SPY bar → do nothing | L24-25 | OK |
| qty = floor(0.98·PV/4/close_t), PV read once per bar | L28, L40: `((0.98*equity)/4)//c` (left-to-right precedence). Matches the spec exactly | OK as written, but see #18 |
| Max 4, one per symbol, no ranking, no stop/target | Per-symbol loop, no stops | OK |
| Tunable params: 0 | `params = dict()` | OK |

Coder's stated choices: the per-symbol order flag and F_entry set only when qty>0 is OK. The calendar exit d ≥ F_entry−1 with a skip while pending is OK. The exit not requiring the symbol's own bar is OK (it fills at that symbol's next bar per FILL RULES). The 2% buffer with no extra cash cap is the PROBLEM above.

## Holiday Fridays (checked on saved SPY bars, calendar dates only)

- Third Friday is a holiday (Good Friday 2014-04-18, 2019-04-19, 2022-04-15): the exit signal comes on Thursday F-1, and the sell fills **Monday** open (2014-04-21, 2019-04-22, 2022-04-18). This is mechanical, as the spec says. In the holdout (not examined), 2025-04-18 and Juneteenth 2026-06-19 behave the same way.
- F−7 Friday is a holiday (Good Friday 2017-04-14, 2020-04-10): the entry signal comes on Thursday F-8, and the buy fills **Monday** open. Confirmed in the smoke run: the 2017 April buys filled 2017-04-17 and exited 2017-04-21 (F) open. No F-flag or duplicate-order problems.
- A Thursday F-8 or F-1 with no bar is covered by the window or the `>=` (the Friday bar acts instead). Example: Juneteenth Thursday 2025-06-19, F-1, holdout only. The exit signal comes Fri 6/20 and fills Mon 6/23. This is mechanical and matches the spec.

## Trade trace (SPY, January 2017)

1. F = third_friday(2017-01-12) = 2017-01-20. The window is 01-12..01-13. The signal bar is Thu 2017-01-12, close 194.5959.
2. Flat, so PV = 100,000. qty = floor(0.98·100000/4/194.5959) = 125. `ctx.buy` is order id 1, with f_entry[SPY] = 2017-01-20.
3. The order fills Fri 2017-01-13 at the open, 194.7676 × 1.0005 = **194.865** (trades.csv Entry Price 194.865, qty 125).
4. On Fri 01-13 through Wed 01-18, d < 01-19, so the position is held.
5. On Thu 2017-01-19, d ≥ F_entry − 1, so `ctx.close` places order id 5.
6. The sell fills Fri 2017-01-20 (F) at the open, 194.7418 × 0.9995 = **194.6444** (trades.csv Exit Price 194.6444, Order Ids "1,5").
7. Recorded P&L = (194.6444 − 194.865) × 125 ≈ −27.6, which matches the engine's formula (slippage is included in the prices, fees are $0).

## Fix required

- **Line 40 / spec §3 sizing (#18):** the sizing is a spec rule, so this needs a spec decision by the orchestrator/idea-agent, not a silent coder change. Here are options that keep exposure ≤ 100%:
  (a) Add a trim rule. On the bar after an entry fill, if `ctx.cash < 0`, sell `ceil(-cash / close)` shares spread across the new positions at the next open. This leaves one day of leverage, which should be disclosed.
  (b) Make the buffer large enough for the worst observed entry gap. That needs about 6% (0.94); 2% is not enough.
  (c) Add an engine-level cash check (reject or shrink buys that would make cash negative at the fill). This would benefit every idea.
  Under pre-registration, the orchestrator decides whether the amended spec keeps id 0037 or becomes 0037b. No gauntlet results exist yet. The smoke run's console summary line printed automatically, but it was not used.

VERDICT: FAIL
