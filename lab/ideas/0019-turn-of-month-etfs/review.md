# Review: 0019 turn-of-month ETFs

Reviewed: spec.md, strategy.py (75 lines), lab/known_bugs.md (1-18), FILL RULES + engine loop in tools/local_engine.py.
Engine facts I relied on: orders fill in `process_orders` BEFORE `on_bar` on the same bar, so `ctx.positions()` already
includes a buy filled at today's open. `ctx.history` ends at the current bar. `on_bar` only runs once SPY's cursor is at least `warmup_bars`.

## Known bugs checklist

| # | Status | Reason (lines) |
|---|---|---|
| 1 | OK | Uses only `ctx`, `bars`, and its own counters. No file reads or global prices (L20-75). |
| 2 | OK | `fill="next_open"` is used for every order (L13, L48, L71). No `at="close"`. |
| 3 | OK | Daily bars are labelled 15:00 CT, and `.date()` gives the NY trading date the spec asks for (L36, L61). |
| 4 | OK | `warmup_bars=1`, and L59 checks `len(hist) < 2`. No indicators. |
| 5 | N/A | No windowed indicators. The date check is recomputed every bar from `ctx.history` (L58-63). |
| 6 | OK | Every held symbol is checked every bar (L33-49). An orphan position with no state gets the safety exit (`ym is None`, L46). |
| 7 | OK | Pending market buys are priced into `available` (L52-54). The slot is per symbol, and L56 skips a symbol that is held or pending. |
| 8 | OK | L41 skips a symbol that already has a pending sell. `ctx.close` cancels other orders. |
| 9 | N/A | No stop or target. |
| 10 | OK | Each buy uses 25% of `ctx.portfolio_value`, priced off the current close, in whole shares, and only if qty > 0 (L67-70). Four slots of 25% each make at most 100%. |
| 11 | N/A | Long only. `ctx.close` flattens the position and never reverses it. |
| 12 | OK | All 4 symbols are ETFs. |
| 13 | OK | `sym not in bars` is guarded in the exit loop (L34) and the entry loop (L56). All 4 symbols already trade in 2010. |
| 14 | OK | No absolute price thresholds. |
| 15 | OK | Daily strategy, daily gauntlet periods (spec section 6). |
| 16 | OK | No prints. |
| 17 | N/A | Applies to gauntlet output. Runner must check. |
| 18 | OK (note) | Each buy is capped by `available` = cash + exit proceeds − pending buys, with a 1% buffer (L52-54, L67-68). Residual: if all four ETFs gap up more than ~0.95% at the entry open, cash goes slightly negative. The overshoot is about (gap − 0.95%) and lasts at most ~8 bars. That is the "small buffer" #18 prescribes. In the 2017 H1 smoke run, cash never went below +$783. |

## Spec vs code

| Rule | Status | Notes |
|---|---|---|
| Symbols SPY/QQQ/IWM/MDY, 1Day | OK | L9-10 |
| Entry: first bar in the month with day ≥ 27, buy next open | OK | L61-63: day ≥ 27 and (previous bar in another month or previous day < 27). Months with no trading bar on day 27 or later (e.g. Feb 2021, where the 27th and 28th fall on a weekend) give no signal. That matches the spec's literal wording; analyst should expect ~1 missing month in some years. |
| Signal while held or pending is ignored | OK | L56 |
| Exit: count bars dated in a later month than the signal; on the close of the 3rd, sell at next open | OK | L38-39, L44. The counter starts at 0 at the signal (L74) and only counts while held. A fill on day 1 of the new month counts as day 1, because fills come before on_bar. So the position is held through the close of day 3 and exits at the open of day 4, which matches the spec. The tuple compare `(y,m) > ym` handles Dec→Jan. |
| Safety exit when older than 12 bars | OK | L40, L46: `held_bars` counts the fill bar as 1, and the exit fires when the count is > 12. That is held for 13 bars, then exits at the next open. "Older than 12" allows that reading. It never fires in normal months (the longest normal hold is ~8 bars). |
| Sizing: 25% of portfolio_value at signal close, whole shares, capped by cash | OK | L67-69. `cash_buffer=0.01` (L13) is an implementation buffer for #18. It is not a strategy rule, and the spec's count of 2 tunable numbers is unaffected. |
| No stop, no target, no MOC | OK | None present. |
| Extra rules | None | The "forget finished trades" block (L25-29) is housekeeping only. |

## Trace (smoke run 2017-01-01..2017-06-30, trades rows only)

1. Fri 2017-01-27 is the first bar dated ≥ 27 (prev 01-26). Buy orders are placed for SPY 125, QQQ 209, IWM 205, MDY 90.
   SPY sizing: 25% of $100k / (close × 1.01).
2. Mon 01-30: buy fills at SPY open 196.0047 × 1.0005 slippage = 196.1027 (trades.csv entry price 196.1027).
3. On 01-30 and 01-31, same month: no count. Feb 1, 2, 3 are counted 1, 2, 3. On the 02-03 close the code calls `ctx.close` (tag "tom exit").
4. Mon 02-06: sell fills at open 196.6059 × 0.9995 = 196.5076 (matches trades.csv).
5. P&L = (196.5076 − 196.1027) × 125 = 50.61, which matches the recorded P&L.
6. Feb check: signal Mon 02-27, fill 02-28 (last day of Feb), exit at the 03-06 open after Mar 1/2/3. Mar check: fill 03-28, exit
   04-06 after Apr 3/4/5. The run produced 24 trades = 6 months × 4 symbols, with no duplicates or orphans.

## Notes for downstream (not blocking)
- Runner/analyst: report the minimum cash and maximum exposure over the gauntlet periods to confirm the #18 residual stays small.
- If the safety exit ever appears in trades.csv (tag "safety exit"), treat it as a sign of a data gap and look into it.

VERDICT: PASS
