# Review — 0027 high-volume premium on 19 ETFs

Reviewed: spec.md, strategy.py (66 lines), lab/known_bugs.md (1–18), FILL RULES in tools/local_engine.py.
Smoke run 2017-01-01..2017-06-30 for behaviour only (performance figures not looked at or recorded).

## known_bugs.md

| # | Item | Status | Reason (lines) |
|---|---|---|---|
| 1 | Data only via ctx | OK | only ctx.history/closes/positions/pending/cash/portfolio_value (19–66) |
| 2 | Next-open fills | OK | close and buy both `at="next_open"` (34, 65); spec 5 forbids MOC |
| 3 | Bar time labels | N/A | no clock-time rules |
| 4 | Enough history | OK | `len(vols) < 50` skip (49–50); warmup_bars 60 (11) |
| 5 | Window has no future bars, recomputed | OK | `ctx.history(sym, 50)` ends at t, recomputed every bar (48); prev = t-1..t-49, v = t (51) |
| 6 | Live exit for every position | OK | fill_t created for every held symbol (23–25), every held symbol checked each bar it has a bar (29–35); smoke check: no held symbol ever reached age >= 19 without a pending exit |
| 7 | Pending buys counted | OK | `pending_buys` subtracted from free (38–39); smoke: held - selling + pending buys never > 5 |
| 8 | No double exit | OK | `ctx.pending(sym)` skip (30) |
| 9 | OCO | N/A | no stops/targets |
| 10 | Sizing / whole shares / <= 100% | OK | min(portfolio_value/5, budget) // close, qty > 0 only (60–66); smoke: max exposure at bar start 99.8%, max 5 positions |
| 11 | Reversal | N/A | long only; buys only for non-held symbols (46) |
| 12 | Survivorship | N/A | ETF list |
| 13 | Missing / pre-launch bars | OK | `sym not in bars` skips exits (30) and signals (46); pre-launch history empty -> len check (49) |
| 14 | Adjusted price levels | OK | relative rules only (volume rank, ratio) |
| 15 | Data period | OK | daily, 1Day timeframe, daily gauntlet |
| 16 | No prints | OK | none |
| 17 | Params line | OK | engine-built in run_one (dates, slippage); nothing in strategy can break it |
| 18 | Cash check | OK | budget = 0.99*(cash + exits placed this bar at close_t) - pending buys at last close (57–59), decremented per buy (66); smoke: cash after each bar's fills min > 0 (intra-bar negative cash only from engine fill order of buy-before-sell on the same open, nets out) |

## Spec rules

| Rule | Status | Notes (lines) |
|---|---|---|
| Symbols, timeframe, warmup 60 | OK | 8–11 |
| Age counter: own bars after fill bar, created at fill, deleted at close, never reset | OK | 22–25 store the fill bar time (fill bar always has a bar for that symbol, and on_bar runs on it). Age = bars in last 20 with t > fill_t (32): exact for age <= 19, so `>= 19` fires at age 19. Missing bars do not advance it. Smoke: every non-end trade held exactly 20 own bars |
| Exit at age >= 19, next open, whole position | OK | 33–34 (`ctx.close`) |
| Signal: bar at t, 50 vols, v_t > 0, fewer than 5 of prev 49 >= v_t | OK | 46–52 |
| Eligible: not held (incl. being sold), no pending | OK | 46 (held still contains positions being sold this bar) |
| Free slots | OK | 39. Coder's choice: only exits placed this bar count as "being sold"; an older unfilled exit (only possible when that symbol has no bar today) counts as held. This is the literal reading ("on this bar") and conservative |
| Ranking v_t / mean(prev 49), ties alphabetical | OK | 53–54 |
| Only top `free` tried, no backfill for qty 0 | OK | 61. Matches spec: ranking picks which signals get the free slots; "qty 0 = no order" with no instruction to move down the list |
| Signal while holding ignored; rebuy after exit fill | OK | 46; position gone after the exit fills at the open, so a signal on that bar is allowed (consistent with "not held") |
| Missing bar: no signal/order, exit on next bar | OK | 30, 46 |
| Sizing budget formula, 1% buffer | OK | 57–59. Pending buy with no bar today valued at its last close (58) — the only available stand-in for close_t; acceptable |
| dollars = min(pv/5, remaining), floor qty, subtract | OK | 60–66 |
| No filters / stops / targets, max 5 | OK | none present |

Observation (not a PROBLEM): line 53 would raise ZeroDivisionError if all 49 previous volumes were 0; that cannot pass the
signal silently (it crashes loudly), and does not occur for these ETFs.

## Trace (XLE, smoke run)
1. Signal bar 2017-01-03 15:00 CT: XLE volume 49.2M; 3 of the previous 49 volumes >= it (< 5) -> signal; ratio 1.587.
2. Free slots available; qty = floor(min(100,000/5, budget) / close 25.5087) = 784; `ctx.buy(..., next_open)`.
3. Fill 2017-01-04 open 25.5288 + 5 bps = 25.5416 (trades.csv Entry Price 25.5416). fill_t = 2017-01-04 (age 0).
4. 2017-02-01: 19th XLE bar after the fill -> age 19 -> `ctx.close` at next open.
5. Exit fill 2017-02-02 open 24.2729 - 5 bps = 24.2608 (Exit Price 24.2608), 20 own bars after entry.
6. P&L (24.2608 - 25.5416) * 784 = -1004.15, matches the recorded row.

No PROBLEM found.

VERDICT: PASS
