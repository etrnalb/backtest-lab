# Review 0026 — industry 52-week-high nearness

Reviewed: spec.md, strategy.py (72 lines), lab/known_bugs.md (1-18), tools/local_engine.py FILL RULES + Engine/Ctx.
Smoke run 2017-01-01..2017-06-30 checked for behaviour only (orders, slots, cash sign); no performance figures looked at or recorded.

## Known bugs checklist

| # | Item | Status | Reason (lines) |
|---|---|---|---|
| 1 | Data only via ctx | OK | Only ctx.history/closes/positions/pending/cash/portfolio_value used (L20, L29, L41, L52, L57). No file reads or globals. |
| 2 | Next-open fills | OK | All orders `at=p["fill"]` = "next_open" (L11, L61, L71); spec section 5 says next open. |
| 3 | Bar time labels | OK | Daily bars stamped 15:00 CT of their own date; `t.isocalendar()` on that date gives the right ISO week (L21). |
| 4 | Enough history / warmup | OK | `len(closes) < n` skip (L30); warmup_bars=252 (L10). Engine gate is `cursor[XLK] >= 252` (engine L256) = 253 bars. All 14 ETFs + SPY start 2010-01-04 with 4258 rows each, so no late starters; L30 would handle one anyway. |
| 5 | Window recomputed, no future | OK | ranking() recomputed every signal bar from ctx.closes up to t (L23-35); nothing is cached. `ctx.history` slices data up to the cursor at t (engine L123-126), so SPY can't show future bars either. |
| 6 | Live exit logic for every held symbol | OK | Every held symbol is checked on each signal bar (L47-49). The spec makes the cadence weekly. Universe is fixed, so a symbol can't drop out of the ranking for good. A held symbol with no bar is kept only until the next signal (spec). |
| 7 | Count pending buys | OK | `waiting_buys` subtracted from free slots (L52-53), and pending symbols are excluded from entries (L66). |
| 8 | No second exit while pending | OK | `not ctx.pending(sym)` (L48). In practice this can't happen: a market order on a symbol that has a bar at t was already filled at t's open (process_orders runs before on_bar). Keeping the slot and counting no proceeds follows the spec's "held symbols not being sold on this bar". |
| 9 | OCO on stop+target | N/A | No stops or targets (spec). |
| 10 | Sizing | OK | min(portfolio_value/4, remaining budget), floor to whole shares, qty 0 = no order (L68-72). Total capped by cash budget. |
| 11 | Explicit reversal | N/A | Long only; `ctx.close` sells exactly the held qty. |
| 12 | Survivorship (single stocks) | N/A | ETFs only; the spec still lists the hindsight risk of the ETF list. |
| 13 | Missing bars / late ETFs | OK | `sym not in bars` skipped in ranking (L27); exits need `sym in bars` (L48); entries come only from `ranked` (bars present). Signal requires `"SPY" in bars` (L21). |
| 14 | Adjusted price levels | OK | Only ratios (score, 252-bar return); no absolute thresholds. |
| 15 | Data period vs gauntlet | OK | Daily strategy on Yahoo 2010+ data, daily gauntlet. Spec notes trading starts ~Jan 2011 in unseen (first call 2011-01-03 after 253 XLK bars). |
| 16 | No prints | OK | None. |
| 17 | Params line | OK | Built by the engine run_one (dates, slippage, strict); strategy does not interfere. |
| 18 | Cash never checked | OK | Budget = max(0, 0.99*(cash + close_t value of exits) - close_t value of pending buys) (L56-58), as in the spec. A gap above about 1% on a budget-limited entry could still dip cash slightly below 0. The 1% buffer is the spec's pre-registered choice. Smoke run: cash never went negative after any bar. |

## Spec rule-by-rule

| Spec rule | Code | Status |
|---|---|---|
| Signal: first call, then SPY ISO (year, week) change vs previous SPY bar | L15-21. SPY is not in `symbols`, but the engine appends the benchmark (`params["benchmark"]`, default "SPY"; gauntlet.json sets no other) to `Engine.symbols` (engine L139-140), so it loads and its bars/cursor advance. `started` is set per instance; each run builds a new Engine/instance and reloads the module. Smoke: signals on the first trading day of each week (e.g. Tue 2017-01-17 after MLK). | OK |
| Eligible: bar at t and 252 closes up to t | L27-31 | OK |
| Score = close_t / max(252 closes) | L32 | OK |
| Ties: close_t/close_(t-251)-1, then alphabetical, unrounded | L33-35; `closes[0]` is close_(t-251); sort key (-score, -ret, sym) | OK |
| Exit: rank > 7, or has bar but not eligible | L48 (`sym not in rank or rank > 7`) | OK |
| No bar: keep, no order, occupies slot | L48 `sym in bars` condition; counted in `len(held)` (L53) | OK |
| Rank 1-7 held: untouched | No top-up or trim code path | OK |
| Free slots = 4 - (held not sold now) - pending buys | L53 | OK |
| Entries: best-ranked, not held, no pending, no rebuy of a symbol sold now | L66 (`held` still contains symbols sold this bar) | OK |
| Budget with 1% buffer, proceeds at close_t, pending buys at close_t | L56-58. For a pending buy with no bar at t the code uses the last close (`ctx.closes(sym,1)[-1]`). close_t doesn't exist in that case, so this is the only sensible reading. It can't happen with the current aligned data. | OK |
| dollars = min(pv/4, remaining); qty = floor; subtract | L68-72 | OK |
| qty 0 = no order | L70. The pick isn't replaced by a lower-ranked symbol, which matches the spec ("fill free slots with the best-ranked..."; qty 0 = no order). | OK |
| Market orders at next open, max 4, no stop/target/age | L61, L71; slots=4 | OK |
| Extra rules not in spec | None found | OK |

## Trade trace (smoke run, 2017 H1)

1. Signal bar 2017-01-03 (first call of the test, cash 100,000, no positions). Ranking: XLF, XLK, KRE, XLE, XLI, XLB, XLY, SMH ...
2. Four free slots; budget 99,000. XLF, XLK and KRE take about 25,000 each. XLE gets the rest of the budget: about 24,030 / close 25.5087 = **942 shares** (budget-limited, so not 980).
3. Fill: XLE next bar 2017-01-04 open 25.5288 x 1.0005 slippage = **25.5416** (trades.csv entry price matches).
4. Next signal 2017-01-09 (Mon, ISO week 2): XLE ranks 8 > 7, so `rank exit`. XLY (rank 2, not held) gets the freed slot.
5. Exit fill 2017-01-10 open 25.0264 x 0.9995 = **25.0139**.
6. Recorded P&L = (25.0139 - 25.5416) x 942 = -497.1, which matches the row (-497.07 after rounding of the stored prices; fees 0).

Behaviour check: never more than 4 held + pending, no symbol rebought on its exit bar, cash never negative after a bar.

VERDICT: PASS
