# Review: 0023 Donchian trend across 30 ETFs

Reviewed: spec.md, strategy.py (71 lines), lab/known_bugs.md (1-18), FILL RULES in tools/local_engine.py.
Smoke run: `run --start 2017-01-01 --end 2017-06-30` finished without errors. I only looked at the trades list and the cash/order log, not at performance.

## Known bugs checklist

| # | Status | Reason (lines) |
|---|---|---|
| 1 | OK | All data comes from `ctx.closes` and `bars`. There are no file reads and no global prices (L16-71). |
| 2 | OK | Every order uses `at=p["fill"]` = `"next_open"` (L14, 36, 70). The spec says next open. |
| 3 | OK | Daily bars only. No clock-time rules. |
| 4 | OK | Both windows check their length: `len(closes) < n+1 -> skip` (L33, L56). `warmup_bars=100` makes SPY (engine symbols[0]) have 101 bars before `on_bar` runs (engine `cursor >= warm`). |
| 5 | OK | Windows are recomputed every bar from `ctx.closes`. Nothing is cached. `closes[-1]` is today because the symbol is in `bars`, so `closes[:-1]` is t-1..t-n. |
| 6 | OK | Every held symbol with a bar today is checked (L24-38). A held symbol with no bar is skipped (L25-26). That is correct: there is no new close to test, its cursor is stale, and it gets checked again on its next bar. ETFs don't leave the universe. |
| 7 | OK | Pending buys and exiting positions are counted when computing free slots (L41-42). New entries are capped at `[:free]` (L65). |
| 8 | OK | A held symbol with a pending sell is skipped. It still counts as exiting, and its proceeds are counted (L27-31). |
| 9 | N/A | No stop or target orders. |
| 10 | OK | Size = `portfolio_value/10 // close` (L63, 67). Whole shares. Orders with qty 0 are skipped (L69). |
| 11 | N/A | Long only. |
| 12 | OK | Universe is ETFs only. |
| 13 | OK | Entries skip symbols missing from `bars` and symbols with fewer than 101 bars (L53, 56). |
| 14 | OK | Rules use relative prices only. No absolute price levels. |
| 15 | OK | Daily data (2010+). Default daily gauntlet periods. |
| 16 | OK | No prints. |
| 17 | N/A | This is a gauntlet output check. It's the runner's job. |
| 18 | OK | `avail = cash + exit proceeds (qty x close) - pending buys (qty x last close)` (L64). Each buy is capped at `avail // (px*1.005)`, and `avail` is reduced after each buy (L68, 71). Smoke run: cash at each `on_bar` never went below +$17.59 with 10 positions held, so exposure stayed at or below 100%. Cash went negative only within the bar, because the engine can fill a buy before a sell at the same open. |

## Spec rules

| Rule | Status | Note |
|---|---|---|
| Entry: close_t > max(t-1..t-100), not held or pending, next open | OK | L53-58. |
| Exit: close_t < min(t-1..t-50), next open, checked every bar | OK | L32-36. `ctx.close` cancels any other orders. |
| No stop or target | OK | None in the code. |
| Max 10 positions | OK | L42. Slots freed by exits filling at the same open can be reused, as the spec's sizing line allows. |
| Size PV/10 at signal close, whole shares, cash cap with exit proceeds minus pending buys, 0.5% buffer | OK | L63-71. |
| Ranking: highest 100-day return, then alphabetical | OK | `ret = c/closes[0]-1`, where `closes[0]` = close_(t-100). Sorted on `(-ret, sym)` (L59-65). |
| No pyramiding; re-entry allowed | OK | `sym in held or ctx.pending(sym)` → skip (L53). |
| Skip until 101 bars | OK | L56. |
| Benchmark SPY | OK | Engine default. |

## Coder's judgment calls

- **Buy cap `qty*close*1.005 <= cash + pending exit proceeds - pending buys`:** OK. This matches spec rule 3 and known_bugs #18.
- **Held symbols with no bar today are skipped:** OK. See #6.
- **Entry needs 101 bars, exit needs 51, `warmup_bars=100` on SPY:** OK. This is correct off-by-one handling. Warmup bars before `--start` count, because the engine fills the cursor outside the test window.
- **A ranked signal sized to 0 shares still uses its slot:** acceptable. The spec gives slots to the top `free` signals by rank and says nothing about refilling them. The other choice, moving down the list to buy cheaper ETFs with leftover cash, would add an unwritten rule. The slot is used only for that bar and is free again on the next bar.
- Minor, not a problem: pending buys in `pending_cost` have no 0.5% buffer. This only matters when a buy waits through a missing bar, which is rare. The effect is tiny.

## Trade trace (XLF, smoke run, checked against lab/data)

1. Signal 2017-01-04 (3:00 pm CT bar): XLF close 19.8092 > previous-100 max 19.7758. 100-day return +23.1% ranked it 1st of 4 signals that day.
2. Order: `buy XLF 505 next_open`. PV/10 ≈ 10,004, and 10,004 // 19.8092 = 505. Cash was enough for this buy.
3. Fill 2017-01-05 open 19.7507 x 1.0005 slippage = 19.7606, which matches trades.csv "Entry Price".
4. Exit signal 2017-04-13: close 19.2087 < previous-50 min 19.4331. That day `ctx.close` placed a sell for 505. The freed slot and the estimated proceeds were used for an SLV entry the same bar.
5. Fill on the next bar, 2017-04-17 (04-14 was Good Friday): open 19.2591 x 0.9995 = 19.2495, which matches "Exit Price".
6. Recorded P&L = (19.2495 - 19.7606) x 505 = -258.11, which matches trades.csv.

VERDICT: PASS
