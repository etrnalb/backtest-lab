# 0031 review: strategy.py checked against spec.md and known_bugs.md

Reviewed by: code-reviewer. Files: spec.md, strategy.py (85 lines), lab/known_bugs.md (items 1-19), tools/local_engine.py (FILL RULES and Ctx/Engine).

## Orchestrator ruling (recorded)
BK was renamed. BNY data is used in its place, in BK's slot in the file order. This was decided before any results existed.
Checked: `symbols` equals `["SPY"] + sp100.txt with BK replaced by BNY`. That is 102 entries (SPY plus 101 tickers), in the same order, with no duplicates.

## Data load (all 101 tickers + SPY)
All 102 files load through `local_engine.load_bars` from lab/data/1Day without downloading anything.
I compared each stock with SPY across the stock's own date span:
- No stock is missing a bar on any SPY day.
- No stock has a bar on a day SPY has none.
- Every series ends on 2026-12-04, the same day as SPY.
- No price is zero or below.

Late starts: ABBV 2013-01-02, META 2012-05-18, NOW 2012-06-29, UBER 2019-05-10, PLTR 2020-09-30, GEV 2024-03-27 (GEV falls in the holdout only).
Data note (not a code problem): AMD 2015-01-02 has a bad bar with volume 0 and o=h=l=c. It is in the unseen period. Its effect is minor: it gives r = 0 on that day and lowers V by about 2% for the next 50 bars.

## Findings: known_bugs.md
| # | Item | Status | Reason (lines) |
|---|---|---|---|
| 1 | Only ctx for data | OK | All data comes from `ctx.history`, `bars`, `ctx.cash`, `portfolio_value`, `positions` and `pending`. The symbol list is hardcoded (L13-19). There are no file reads. |
| 2 | Next-open fills | OK | `ctx.buy` and `ctx.close` use the default next_open (L57, L84). The spec says next open. |
| 3 | Time labels | N/A | Daily bars only. No clock-time rules. |
| 4 | Enough history / warmup | OK | L31-34 require 62 bars, and warmup_bars = 65 (L21). |
| 5 | Window has no future data and is recomputed | OK | `history` ends at the cursor for t (L32). The score is recomputed on every bar (L72). Nothing is cached. |
| 6 | Every position has live exit logic | OK | Every held symbol that has a bar ages each call (L52-59). The data audit found no stock with missing bars or an early data end, so no position can freeze. |
| 7 | Pending buys counted against slots | OK | L62-63. Smoke run: held positions plus pending buys never went above 10. |
| 8 | No second exit while one is pending | OK | `ctx.close` fills at the next open, and every stock has a bar every day, so no exit carries over. The age counter is deleted on exit (L58). |
| 9 | Stop/target OCO | N/A | The spec has no stops or targets. |
| 10 | Sizing / whole shares / at most 100% | OK | L77-84: whole shares, qty > 0 only, target = 0.98 × PV / 10. Smoke run: highest exposure was 98.5% of equity. |
| 11 | Reversal | N/A | Long only. |
| 12 | Survivorship | OK (flagged) | spec.md sections 1 and 7 and the strategy docstring state the risk. The skeptic should discount the results. |
| 13 | Late listings / missing bars | OK | L53 and L70 skip symbols that have no bar. L33 blocks signals until the stock has 62 of its own bars. |
| 14 | Adjusted prices / absolute levels | OK | Only relative rules (returns, volume ratio). |
| 15 | Matching gauntlet periods | OK | The spec uses the daily set. |
| 16 | No prints | OK | None. |
| 17 | Params line | N/A here | Set by the engine. The runner must check it in stats.json. |
| 18 | Cash cap / free leverage | OK | L77 caps spending at 0.98 × (cash + proceeds of this bar's exits valued at close), which matches spec section 3. It does not subtract carried-over pending buys, as the spec says. In this data such an order cannot occur, because every stock has a bar on every SPY day. The smoke run confirmed 0 pending orders at the start of every on_bar. Hardening only, not required: if gaps ever appear after a data update, subtract carried-over pending buys at the bar's close in L77. That would need a spec change (new id). |
| 19 | Scaled positions | N/A | No adds or trims. One buy and one full sell per position. |

## Findings: spec rule by rule
| Spec rule | Status | Lines |
|---|---|---|
| SPY has no bar → do nothing, counters do not advance | OK | L46-47 return before any aging. |
| Eligible: bar at t, ≥ 62 bars, not held, no pending order | OK | L70, L33. |
| r = close_t / close_(t-1) − 1 | OK | L35-36. |
| sd = population SD of 60 returns ending at t-1 | OK | 62 bars give 61 returns. `rets[:-1]` is the 60 returns ending at t-1. `pstdev` is the population SD (L37). |
| V = mean volume of the 50 bars ending at t-1 | OK | `hist[-51:-1]` is exactly 50 bars and excludes t (L38-39). |
| Signal: sd > 0, r > 3·sd, vol_t ≥ 2·V | OK | L40. The order of the checks prevents division by zero. |
| age = 0 at the buy; +1 on each later call while held with a bar; ≥ 40 → sell, delete the counter | OK | L85, L52-58. The fill bar is age 1. Smoke run: every non-final exit came exactly 40 SPY sessions after entry. |
| No bar → age does not advance | OK | L53-54. |
| Exits before entries; a stock exiting on t cannot be bought on t; a new signal while held is ignored and does not reset age | OK | L51-59 run before L67. L70 skips held stocks, which includes stocks exiting on t, so age is untouched. |
| Free slots = 10 − (held − exiting) − pending buys | OK | L62-63. |
| Rank by r/sd descending, ties alphabetical; unfilled signals discarded | OK | `sorted((-score, sym))[:free]` (L74, L79). On 2017-01-25, BA (4.95) was ranked above ISRG (3.69). |
| S = 0.98 × (cash + sold qty × close_t); target = 0.98 × PV / 10; qty = floor(max(0, min(target, S)) / close); S −= qty × close; qty 0 does not pass the slot on | OK | L77-84. |
| No stop, target or trims | OK | None in the code. |
| No extra rules | OK | None found. |

## Trade trace (smoke run 2017-01-01..2017-06-30, behaviour only)
1. Signal bar: PG, 2017-01-20 (3:00 pm CT label). Computed independently from the raw CSV: r = +3.25%, sd(60 returns to 01-19) = 0.951%, r/sd = 3.41 > 3. Volume was 2.52× the 50-bar mean ending 01-19.
2. Order: `ctx.buy(PG, 145)` with next_open. qty = floor(min(0.098 × PV, S) / 67.2001 close) = 145. age[PG] = 0.
3. Fill: 2017-01-23 open 66.9235 × (1 + 5 bps) = 66.957. That matches the trades.csv Entry Price.
4. Aging: age reaches 1 on 01-23 and 40 on 2017-03-20. `ctx.close` is called on 03-20.
5. Exit fill: 2017-03-21 open 70.1586 × (1 − 5 bps) = 70.1235. That is 40 sessions open to open, matching Exit Price.
6. Recorded P&L: (70.1235 − 66.957) × 145 = 459.15 and fees 0, which match the trades.csv row exactly.

Other smoke-run behaviour:
- 28 buy orders.
- All exits before the end of the test came after exactly 40 sessions.
- 7 positions were closed at the end of the test.
- 0 pending orders at the start of each on_bar.
- Held positions plus pending buys never exceeded 10.
- Exposure stayed at or below 98.5%.
- No errors.
No performance figures are recorded here.

## Notes for downstream agents
- Survivorship bias (bug 12): the skeptic should compare with random 40-day holds of the same list, as spec section 7 says.
- AMD 2015-01-02 is a zero-volume bad bar in the unseen period. Its impact is negligible, but it is noted.
- `tools/local_engine.py run` writes no trades.csv. I instrumented the Engine directly for the trace.

VERDICT: PASS
