# 0036 — Code review (inverse-vol multi-asset basket)

Reviewed: `strategy.py` (48 lines) against `spec.md`, `lab/known_bugs.md` (items 1–19), and the FILL RULES and fill code in
`tools/local_engine.py`. Smoke run 2017-01-01 → 2017-06-30 (behaviour only; no performance figures looked at or recorded).

## Known-bugs checklist

| # | Item | Status | Reason (lines) |
|---|---|---|---|
| 1 | Data only via ctx | OK | Only `ctx.history`/`ctx.closes`/`bars` (L21, L33, L41); no file reads or globals. |
| 2 | Next-open fills | OK | `ctx.buy`/`ctx.close` use the default `at="next_open"` (L45, L48). The engine fills only when `o.placed < bar.t`; the smoke run shows signal 2017-01-03 filled at the 2017-01-04 open. |
| 3 | Bar time labels | OK | Daily bars are labelled 15:00 CT. The month test compares SPY bar dates only (L22). |
| 4 | Enough history / warmup | OK | `len(closes) < 61` → return (L34-35). warmup_bars=65 ≥ 61. `history("SPY", 2)` always has 2 bars after warmup. |
| 5 | Window not stale, no future | OK | Closes are re-read on every signal bar and end at the cursor (bar t). 60 simple returns from 61 closes; `pstdev` = population sd (L38). |
| 6 | Every position has live exit | OK | Every executed signal closes all held positions (L44-45). A position is held past a month only when the spec's skip rule fires (missing bar or pending order), and the next signal bar closes it. |
| 7 | Pending buys vs slots | OK | Exactly 4 symbols and one buy each. `ctx.pending()` blocks any refresh while orders are open (L27). |
| 8 | Double exits | OK | No refresh runs while anything is pending (L27). `ctx.close` cancels per symbol. |
| 9 | Stop/target OCO | N/A | There are no stops or targets (as the spec says). |
| 10 | Sizing | OK | Each quantity = floor(w·0.98·PV/close_t) (L40-41), whole shares, 0 → no order (L47). The weights sum to 1, so the planned buys total 98% of PV. Checked independently: the first-call quantities match a separate numpy computation exactly (171/238/218/1446). |
| 11 | Reversals | N/A | Long only. Same-symbol sell fills before the buy (see the fill-order note), so the position never crosses zero. |
| 12 | Survivorship (single stocks) | N/A | ETFs only. Hindsight in picking the asset list is noted in spec §7. |
| 13 | Missing symbol in bars | OK | `sym not in bars` → skip until the next signal bar (L31-32). On non-first calls, SPY absence → return (L19-20). All four have saved bars from 2010-01-04. |
| 14 | Absolute price thresholds | OK | None. Only returns and relative sizing are used. |
| 15 | Data source / periods | OK | Daily strategy, so it uses the daily gauntlet periods. |
| 16 | No printing | OK | No print calls. |
| 17 | Params line | OK | The engine writes the dates and slippage. The runner checks this on each run. |
| 18 | Cash never checked (free leverage) | OK (with note) | No explicit cash cap. The spec fixes a 2% buffer and no cap, so this matches the spec. Sells and buys fill at the same open, so cash after the refresh ≈ PV_open − 0.98·PV_t·Σw·(open/close_t) − slippage. Cash can only go negative if the new basket gaps up more than about 1.9% relative to the old holdings overnight (or more than about 1.9% on the very first call, which starts from cash). With these four ETFs and weights that change little from month to month, this is implausible and would at worst mean a few bps of leverage. Smoke run: cash after each refresh day is about +2% of PV (2014.79, 2227.18, 2351.37, 2227.09, 2139.40, 2084.88). Cash goes briefly negative between fills within one open (e.g. −1344 after the SPY buy, before the TLT sell). The engine has no margin or interest, so this has no effect on results. |
| 19 | Scaled positions distort trades.csv | OK | There are no partial sells or adds. Each month every position is closed to zero and a fresh one is opened, so each row is a true one-month holding. **Note for analyst:** the rows are 4 parallel slices of one allocation and not independent bets (spec §6/§7). PF and the without-best-trade gate say little; the equity-curve gates (6) carry the verdict. The full refresh also pays slippage on both sides for the whole book every month, which the spec intends. |

## Spec rules vs code

| Spec rule | Code | Status |
|---|---|---|
| Symbols SPY, TLT, GLD, DBC; 1Day; benchmark SPY; warmup 65 | L8-10; engine default benchmark SPY | OK |
| Signal = first call, or SPY bar in a new calendar month vs the previous SPY bar | L16-23 (`started` is set on the instance, so each engine run starts fresh) | OK |
| Missing bar / <61 closes / pending order → wait for the next signal bar | L27-35. `started` is set before the checks, so a skipped first call waits for the next month (the coder's choice is consistent with "until the next signal bar") | OK |
| sd = population sd of the last 60 returns ending at t; w = (1/sd)/Σ(1/sd) | L38-39 (simple close-to-close returns, as the coder chose) | OK |
| Sell all held, then buy all four, next open, sells placed first | L44-48. Engine: `process_orders` handles each symbol in turn, and within a symbol `sorted` is stable on rank (market = 0), so a same-symbol sell (placed earlier) fills before its buy. Confirmed in the smoke fills: id 5 (SPY −171) before id 9 (SPY +188). Across symbols, the order is SPY, TLT, GLD, DBC, which only affects intra-open cash. | OK |
| qty = floor(w·0.98·PV/close_t); 0 → no order | L40-41, L47 | OK |
| Max 4 positions; no stop, target, ranking, counters, partial resizing | Nothing extra | OK |
| Fills: next open | Default | OK |

No missing, different, or extra rules.

## Trade trace (smoke run, 2017 H1)

1. Signal bar 2017-01-03 15:00 CT (first call). PV 100,000. Closes: SPY 193.4877, TLT 89.9875, GLD 110.47, DBC 13.2311.
2. Inverse-vol weights × 0.98·PV / close → buy orders SPY 171 (id 1), TLT 238, GLD 218, DBC 1446. Placed at t, all `next_open`.
3. Fill bar 2017-01-04: SPY id 1 fills at open 193.8141 + 5 bps = 193.911 (the trades.csv entry price). Cash after all 4 buys = 2,014.79 (about 2%).
4. Next signal 2017-02-01 (SPY's month changed from Jan to Feb). Orders: close SPY −171 (id 5), etc., then buy SPY 188 (id 9), etc.
5. Fill bar 2017-02-02: id 5 fills at open 195.5321 − 5 bps = 195.4343. Then id 9 buys at 195.5321 + 5 bps, which opens a new position.
6. trades.csv row: entry 2017-01-04, exit 2017-02-02, SPY, qty 171, P&L = (195.4343 − 193.911)·171 = 260.49, ids "1,5". This matches the hand calculation.
7. 6 refreshes in H1 produced 24 rows (20 monthly closes + 4 end-of-test closes), consistent with the spec's expected 48 rows/yr.

VERDICT: PASS
