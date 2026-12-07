# Review — 0032 low-vol-sectors

Reviewed: `strategy.py` (54 lines) against `spec.md`, `lab/known_bugs.md` (1–19), and the engine FILL RULES / `Engine.run`,
`process_orders`, `Ctx.close`. Smoke run 2017-01-01..2017-06-30, behaviour only (instrumented copy of the engine loop in a
scratch script; no performance figures recorded).

## Known bugs checklist

| # | Item | Status | Reason (lines) |
|---|---|---|---|
| 1 | Data only via ctx | OK | Only `ctx.history`, `ctx.closes`, `bars` (current bar) used (L23, L39, L52); `statistics.pstdev` only import. |
| 2 | Next-open fills | OK | `ctx.close` / `ctx.buy` use default `at="next_open"` (L47, L54); smoke: placed 01-03, filled 01-04 open. |
| 3 | Bar time labels | N/A | Daily, no clock-time rule; month check uses date of the 15:00 CT label (L25). |
| 4 | Enough history / warmup | OK | `len(c) == n` with n = 61 (L34, L40); `warmup_bars = 65` >= 61 (L13). |
| 5 | Window recomputed, no future | OK | Vols recomputed on every signal bar from `ctx.closes` ending at t (L39-41); independently recomputed at 2017-01-03 and 2017-03-01: same 4 names. |
| 6 | Live exit logic for every position | OK | Every held symbol (`ctx.positions()`, L46) is closed on every executed signal bar; exit is the monthly refresh, as specced. Skipped signal (missing bar/pending) holds until next signal = spec rule. |
| 7 | Pending buys vs slots | OK | Returns if any order pending (L30); at most 4 buys from `selected[:4]` (L42); smoke max positions 4. |
| 8 | No double exit | OK | No orders pending when closes are placed (L30); `ctx.close` cancels that symbol's orders, buys placed afterwards so not cancelled. |
| 9 | Stop/target OCO | N/A | No stops/targets (spec). |
| 10 | Sizing | OK | `0.98 * portfolio_value / 4 // close_t`, int, qty 0 skipped (L50-54); Jan check: 98,000/4/39.9624 -> 613 XLP, matches. |
| 11 | Explicit reversal | N/A | Long only. |
| 12 | Survivorship (single stocks) | N/A | ETFs only. |
| 13 | Missing symbol in bars | OK | `any(sym not in bars ...)` -> skip (L30); `"SPY" in bars` guard on month test (L24). All 15 ETFs have bars from 2010. |
| 14 | Absolute price thresholds | N/A | Only relative returns. |
| 15 | Data period | OK | Daily spec, daily gauntlet. |
| 16 | No prints | OK | None. |
| 17 | Params line | OK | Engine-generated; not affected by strategy. |
| 18 | Cash never checked (free leverage) | OK | Sells and buys fill at the same open; buys are 98% of equity at close_t, so exposure > 100% only if the selected names gap up ~2% more than the portfolio overnight. Smoke: max gross/equity on signal bars 0.984, min cash/equity 0.017. Residual gap risk is inherent to the spec's sizing rule; acceptable. |
| 19 | Scaled positions | OK / note | No partial sells or adds: same-symbol sell fills before the re-buy (see below), so each trades.csv row is one full monthly round trip. Note for analyst: the re-buys of unchanged names are artificial round trips (spec says ~48 rows/yr); trade count and PF reflect monthly mark-to-market slices, not distinct decisions. |

## Spec rule by rule

| Spec rule | Code | Status |
|---|---|---|
| Symbols, order, SPY not a candidate | L10-11, L37 | OK |
| Daily, warmup 65 | L12-13 | OK |
| Signal = first call, or SPY bar with month != previous SPY bar | L21-27 (`started` consumed on first call even if then skipped; consistent with "do nothing until next signal bar") | OK |
| Any of 15 missing or any pending -> skip | L30 | OK |
| >= 61 closes, pstdev of last 60 returns ending t | L34-41 | OK |
| 4 lowest, ties alphabetical | `sorted((vol, sym))[:4]` (L42) | OK |
| Fewer than 4 candidates -> buy those at budget/4 each | L42, L52 (divides by `hold`=4, not by len) | OK (matches "budget/4") |
| Sell all held, then buy all 4 even if held; sells placed first | L46-54 | OK |
| budget = 0.98*PV, qty = floor(budget/4/close_t), 0 = no order | L50-54 | OK |
| Max 4, no stop/target/counters/partial resize | — | OK, nothing extra |
| Fills next open | default | OK |

**Fill order verified:** `process_orders` takes each symbol's due orders and stable-sorts by kind (all market, rank 0), so a
symbol's sell (placed first) fills before its re-buy at the same open: smoke 2017-02-02 XLI -460 then +464, XLY -659 then +649,
etc. Across different symbols the engine fills in `symbols` order (e.g. a new XLK buy can fill before an XLP sell); this has no
effect because the engine has no cash check and all fills use the same bar's open.

## Trade trace (smoke run)

1. Signal bar 2017-01-03 15:00 CT (first call; also a new month). Lowest 60-day vols: XLP, XLB, XLY, XLI (recomputed independently).
2. No positions; budget 0.98 x 100,000; XLP qty = floor(24,500 / 39.9624) = 613, market buy, next open.
3. Fill 2017-01-04 at XLP open 40.02 + 5 bps slippage = 40.0363 (trades.csv entry price).
4. 2017-02-01 is the first February SPY bar -> signal; XLP still selected; `ctx.close("XLP")` (-613) placed before buy +621.
5. Fill 2017-02-02 open 40.36: sell at 40.36 - 5 bps = 40.3426, then re-buy 621 at 40.36 + 5 bps.
6. Recorded row: XLP, entry 2017-01-04 40.0363, exit 2017-02-02 40.3426, qty 613, P&L = (40.3426 - 40.0363) x 613. Correct.

No problems found.

VERDICT: PASS
