# Review — 0084 intraday momentum, last half-hour

Reviewed: spec.md, strategy.py (85 lines), lab/known_bugs.md #1-28 (and new #29), FILL RULES and `Engine.run/place/fill/process_orders`
in tools/local_engine.py. Data checked: lab/data/30Min SPY/QQQ/IWM/DIA labels and volumes 2016-2022 only. Smoke test was
2017-01-01..2017-06-30 with fill logging. No performance numbers were looked at.

## Data facts that matter for this idea
- The 30Min files include **extended hours**: labels run 03:00-18:30 CT. Regular session = bars labelled 08:30 … 14:30 (14:30 closes
  15:00 CT = 16:00 ET); on early-close dates 08:30 … 11:30. The 14:00/14:30 labels also exist on early-close dates (after-hours bars).
- The closing-auction print falls in the bar labelled 15:00 CT (12:00 CT on early closes); volume spikes there. So the 14:30 bar's
  close is the last trade before 16:00 ET, not the official close. The spec defines both C0 and the exit as "close of the 14:30 bar",
  and the code does exactly that. **Skeptic:** treat the MOC exit price as an approximation of the auction price (unbiased, a few cents).
- Early closes in the data, found from the afternoon volume collapse in 2016-2022: 2016-11-25, 2017-07-03, 2017-11-24, 2018-07-03, 2018-11-23,
  2018-12-24, 2019-07-03, 2019-11-29, 2019-12-24, 2020-11-27, 2020-12-24, 2021-11-26, 2022-11-25. This is **exactly** the list
  `is_early_close` produces. Holdout 2023-2026 NYSE early closes (Jul 3 2023/24/25, day after Thanksgiving, Dec 24 2024/25/26) also
  fit the rule. No hard-coded list can run out.
- No non-early-close day has a 14:00 bar without a 14:30 bar (all 4 symbols, 2016-2022). The largest 14:00-close → 14:30-open move is 0.07%
  (DIA 2020-03-06).

## known_bugs.md checklist

| # | Status | Reason (lines) |
|---|---|---|
| 1 | OK | All data comes through `ctx.history`/`bars`. `is_early_close` (9-17) is pure date arithmetic. |
| 2 | OK | Entry uses default next_open (81, 84). The exit uses `at="close"` (50), which the spec allows (MOC of the 14:30 bar, fixed by the clock). |
| 3 | OK | 08:30 = first regular bar (closes 09:00 CT = 10:00 ET). 14:00 = 15:00-15:30 ET, the paper's second-to-last half hour. 14:30 = last regular bar. Labels confirmed in data. See note A on the spec title. |
| 4 | OK | warmup_bars=400 (23). C0 None → skip (66-67). Missing 08:30 bar → skip (73-74). history(sym,40) at 14:00 reaches today's 08:30 (≤23 bars today incl. pre-market). |
| 5 | OK | Everything is recomputed per bar. Nothing is cached except entry_date. |
| 6 | OK | Every held symbol is checked on every bar (45-51): exit at 14:30, plus a safety close on any later date. If a symbol has no bar it is skipped until it has one (46). In 2017 H1 the safety close fired 0 times; all 142 exits came from the 14:30 bar. |
| 7 | OK | `used = positions + pending` (59) and is incremented per order (82, 85). |
| 8 | OK | No exit is placed while one is pending (49). MOC fills immediately, so no exit order is ever left pending. There are no stops or targets. |
| 9 | N/A | No stop or target. |
| 10 | OK | `int(0.23*PV // close14:00)` (77) gives whole shares; qty ≤ 0 is skipped (78). See the 92% cap below. |
| 11 | N/A | Entries only when flat (63), so there are no reversals. The engine supports shorts from flat (`sell` → negative qty; `fill` 170-171 opens a short; `record` signs P&L correctly; verified in trace 2). |
| 12 | N/A | Index ETFs only. |
| 13 | OK | Missing symbol handled (46, 63). |
| 14 | OK | Only relative returns. |
| 15 | OK | Intraday data, and the spec uses the intraday periods (build 2019-2022, unseen 2016-03..2018). |
| 16 | OK | No prints. |
| 17 | N/A (runner) | backtest-runner must confirm that the Params line in each stats.json shows the dates and slippage. |
| 18 | OK | The book is flat at every 14:00 signal because everything closes at the prior 14:30 MOC. Gross ≤ 4×23% of PV at sizing; the drift to the fill is ≤0.07% + 5 bps slippage → worst case ≈92.1%. Measured max gross/equity after any fill in 2017 H1: 91.87%. No leverage. |
| 19 | N/A | No scaling in or out. |
| 20 | N/A | The entry is next_open, not MOC. Positions always close at 14:30, before the test's last (after-hours) bar. |
| 21 | OK | The gap was measured (see above): ≤0.07% in 2016-2022. |
| 22 | N/A | Single leg per signal. |
| 23 | **APPLIES (flag, not a bug)** | Same-bar round trip: enter at the 14:30 open, exit at the 14:30 close. **Every** row has Entry Time == Exit Time (142/142 in 2017 H1). **Analyst: do NOT drop rows with Entry Time == Exit Time.** Holding time is always 0. |
| 24 | N/A | ETFs, Alpaca intraday. |
| 25 | OK | Early-close calendar is rule-based, not a list. Checked against 2016-2022 data and the 2023-2026 NYSE calendar (above). |
| 26-28 | N/A | No volume or range indicators. |
| 29 (new) | OK | Extended-hours bars are handled. `prev_close` selects by label (14:30, or 11:30 on early-close dates, line 35), so it skips the after-hours 14:30 bar on early-close dates. Entries skip early-close dates (57), so no after-hours 14:00/14:30 trades. |

## Spec rule by rule

| Spec rule | Code | Status |
|---|---|---|
| Symbols SPY, QQQ, IWM, DIA; 30Min; warmup 400 | 21-23 | OK |
| Early-close date definition (weekday Jul 3, weekday Dec 24, day after 4th Thursday of Nov) | 9-17 (4th Thursday = first Thursday + 21 days, correct) | OK |
| No trading on early-close dates | 57 | OK |
| C0 = latest bar before today labelled 14:30 (11:30 on early-close dates); None = skip | 29-38, 66-67 | OK (literal: if the previous day lacks that bar it falls back to an earlier day. This never happens in 2016-2022 data on normal days) |
| Entry only on 14:00 bar, symbol has it and today's 08:30 bar, no position, no pending | 57, 63, 68-74 | OK |
| r1 = c(08:30)/C0 − 1, r13 = c(14:00)/o(14:00) − 1, S = r1 + r13 | 76 | OK |
| S > 0.004 buy next open; S < −0.004 short next open | 80-85 | OK (strict inequalities as in the spec) |
| Exit at the 14:30 bar's close (MOC); safety close on any later-dated bar | 45-51 | OK |
| qty = floor(0.23·PV / close14:00), longs and shorts; max 4 positions; max gross 92% | 24, 59-61, 77 | OK. The 92% cap is enforced structurally (4 slots × 23% of PV when the book is flat). Worst-case overshoot at fill is ≈0.1% from open drift and slippage, measured max 91.87%. An explicit cap would change the spec's own qty formula, so I do not require one. |
| No stop / target | — | OK |
| Next-open entry fills before the 14:30 on_bar | engine `run`: `process_orders` before `S.on_bar`; `placed < bar.t` | OK. In 2017 H1 all 142 entries filled at 14:30 open (placed 14:00) and all 142 exits filled at the same 14:30 bar's close. |
| No extra rules | — | OK |

Note A (spec wording, not a code bug): the spec title and docstring line 2 say "the 13:30-14:00 bar". The binding rule (section 3)
says the bar labelled 14:00, which covers 14:00-14:30 CT = 15:00-15:30 ET, the paper's second-to-last half hour. The code follows section 3.
The title is just misleading.

## Trace (2017 H1 smoke run, slippage 5 bps)
1. **Long, SPY 2017-01-03.** C0 = 2016-12-30 14:30 close 192.89. Today's 08:30 close is 194.14 → r1 = +0.648%. The 14:00 bar is o 193.58 / c 193.60 → r13 = +0.010%. S = +0.658% > 0.4%.
2. On the 14:00 bar: qty = floor(0.23 × ~100,000 / 193.60) = 118. `buy` next_open is placed at 14:00.
3. On the 14:30 bar, `process_orders` runs first and fills at the 14:30 open 193.60 × 1.0005 = 193.6968.
4. `on_bar` at 14:30 sees the position and calls `close(at="close")`. It fills at the 14:30 close 194.30 × 0.9995 = 194.2029.
5. The recorded row is Buy 118 @ 193.6968 → 194.2029, P&L = 0.5061 × 118 = +59.71. Entry Time = Exit Time = 2017-01-03 14:30 (bug #23 case).
6. **Short, SPY 2017-01-12.** C0 = 195.92, 08:30 close 195.02 → r1 = −0.459%. The 14:00 bar is 195.50 → 195.34, so r13 = −0.082% and S = −0.541%. Sell 117 next_open.
7. It fills at the 14:30 open 195.35 × 0.9995 = 195.2523 and is covered at the 14:30 close 195.49 × 1.0005 = 195.5877. P&L = (195.5877 − 195.2523) × −117 = −39.24. The sign is correct for a short against a rising price.

2017 H1 rows: 142 (92 Buy, 50 Sell). 0 multi-day rows, all entries at 14:30. This is consistent with the 268 rows the caller reported for full 2017 and the spec's
expected 60-150 per symbol-year range.

## Notes for downstream agents
- Analyst: bug #23 applies. Every row is a same-bar round trip; do not drop Entry Time == Exit Time rows. Report long and short rows
  separately (gate 8). Gate 7 = mean direction-adjusted Exit/Entry return. trades.csv Entry/Exit prices already include slippage.
- Skeptic: the exit price is the last pre-16:00 ET trade, not the closing auction (#29). Short borrow cost is ignored (spec risk).

## Fixes required
None.

VERDICT: PASS
