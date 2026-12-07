# Review 0065 - large-lead-small

## Known bugs checklist
| # | Status | Reason |
|---|---|---|
| 1 | OK | Only `ctx`/`bars` used (L21-44); no files or globals. |
| 2 | OK | `at="close"` on L41/L44; spec 3 and 5 say market-on-close. |
| 3 | OK | Daily bars; ISO week from `t` (3:00 pm CT label, correct date) on L25. |
| 4 | OK | L34 `len(c) == n` (n = 7); otherwise cash per spec. warmup_bars = 0 per spec. |
| 5 | OK | Window recomputed each signal bar (L33); c[-2]/c[0] = close(t-1)/close(t-6), so the signal is lagged one bar as spec 5 requires. |
| 6 | OK | Exit is checked on every signal bar (L42). Between signal bars there is no action, which is what spec 3 says. |
| 7 | OK | One symbol and MOC fills right away, so nothing is ever pending. |
| 8 | OK | `ctx.close` only when held; MOC fills right away, so no exit is left pending. |
| 9 | N/A | No stops or targets. |
| 10 | OK | Sized by `ctx.cash` as the spec says; the book is flat at entry, so cash = equity. Whole shares, `qty > 0` check (L40). |
| 11 | N/A | Long only. |
| 12 | N/A | ETFs only. |
| 13 | OK | Missing symbol leads to a return with no state change (L21-22). UWM started in 2007 and SPY earlier. |
| 14 | OK | Only relative returns are used. |
| 15 | OK | Daily strategy on the daily gauntlet (2010+). |
| 16 | OK | No prints. |
| 17 | N/A (runner) | Runner must confirm the Params line in stats.json. |
| 18 | OK | MOC buy at the same close used for sizing. The 0.2% buffer is larger than slippage (5-10 bps), so it cannot go over 100%. |
| 19 | N/A | No partial sells or adds; resizing is blocked by L37. |
| 20 | OK (note) | Possible only if a test's last bar is a signal bar. Build/unseen/delay1m end Fri 2022-12-30 and Fri 2016-12-30, which are not first-of-week bars, so it cannot happen there. |
| 21 | OK | MOC entries have no overnight gap between sizing and fill. |
| 22 | N/A | Single leg. |
| 23 | N/A | Holds span bars. |
| 24 | N/A | No single stocks. |
| 25 | N/A | No hard-coded calendar. |

## Spec vs code
| Rule | Status |
|---|---|
| Symbols order SPY, UWM; 1Day; warmup 0 | OK (L9-11) |
| Complete bars only, no state change otherwise | OK (L21-22 runs before `prev_week` is updated) |
| Signal bar = first complete bar, or ISO (year, week) changes | OK (L25-29; `prev_week=None` makes the first bar a signal bar) |
| closes(SPY,7), <7 means cash, m = c[-2]/c[0]-1, m>0 means UWM (m=0 means cash) | OK (L32-34, strict `>`) |
| Buy floor(0.998*cash/close) MOC, skip 0, only if not held | OK (L37-41) |
| Sell all if cash wanted and held | OK (L42-44) |
| No resizing, no stop/target/ranking, max 1 position | OK |
No missing or extra rules.

## Trade trace (by hand from lab/data/1Day, 2017 H1 smoke run rc=0, stdout discarded)
`run` writes no trades.csv, so the trade below was traced from the bar data. I did not write a scratch script.
1. 2017-01-03 (first complete bar, W01): m = 192.0187(12-30)/193.6079(12-22) - 1 = -0.82%, so cash and no order.
2. 2017-01-09 Mon (W02 signal): c[0] = 12-29 192.7231, c[-2] = 01-06 195.18, m = +1.27%, so buy UWM.
3. qty = floor(0.998*100000/26.4772) = 3769. MOC fill on the 01-09 close: 26.4772*1.0005 = 26.4904, cost $99,842 (under cash).
4. 01-10 to 01-13: no signal bars, no action.
5. 2017-01-17 Tue (W03, after the MLK holiday, so the first bar of the week): c[0] = 01-06 195.18, c[-2] = 01-13 195.0425, m = -0.07%, so sell all.
6. MOC fill on the 01-17 close: 26.2891*0.9995 = 26.2760. Row P&L = 3769*(26.2760-26.4904) = about -$808, fees 0.

## Analyst notes
- One row per round trip; Entry Time == Exit Time rows should not occur (#20 does not apply to these test end dates; flag any that appear).
- The final row of a test may be the engine's end-of-test close at the last price (a mark-to-market, not a signal exit).
- There are only market orders, so `strict` should match `build` exactly. Gate 4 is then informative only through `delay1m`.
- Gate 6 uses CAGR >= BenchCAGR + 1.0pp (stricter than the default). Gate 7 is MaxDDPct >= -0.45 in build and unseen.
- Multiple testing: 68 ideas.

VERDICT: PASS
