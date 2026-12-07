# Review: 0028 utilities beta rotation

Reviewed: spec.md, strategy.py (59 lines), lab/known_bugs.md (1-18), FILL RULES and Ctx/Engine in tools/local_engine.py.
Smoke run: 2017-01-01 to 2017-06-30, checked behaviour only (no performance figures looked at or recorded).

## Known bugs checklist

| # | Item | Status | Reason (lines) |
|---|---|---|---|
| 1 | Data only via ctx | OK | Only `ctx.history`/`ctx.closes`/`bars` (L25, L31, L38, L52, L57); no file reads or globals with prices. |
| 2 | Next-open fills | OK | `fill="next_open"` (L15) passed to close/buy (L53, L59); spec 5 = next open. |
| 3 | Bar labels / clock | OK | Daily bars only; ISO week from the bar date (L26); no clock-time rule. |
| 4 | Enough history | OK | `len(closes) == n` with n = 21 (L30-32); None → no action (L41-42); warmup_bars = 30 (L14). |
| 5 | Window not stale / no future | OK | `ret` recomputed on every signal bar from closes up to t (L31); no caching. |
| 6 | Live exit logic for every position | OK | Every held symbol is in `ctx.positions()` and evaluated each signal bar (L45-53); spec has no other exit. |
| 7 | Pending buys vs slots | OK | Returns if `ctx.pending()` is non-empty (L38); at most 3 buys per rotation, after selling all. |
| 8 | No double exit | OK | Same pending guard (L38); `ctx.close` cancels per symbol. |
| 9 | OCO stop/target | N/A | No stops or targets (spec 3). |
| 10 | Sizing, whole shares, ≤ 100% | OK | budget = 0.99 * (cash + proceeds at close_t) equals equity at close_t when all is sold; floor, qty > 0 check (L55-59). |
| 11 | Explicit reversal | N/A | Long only. |
| 12 | Survivorship (single stocks) | N/A | ETFs only. |
| 13 | Symbol missing from bars | OK | Any of six missing → return (L38); all six trade since before 2010. |
| 14 | Absolute price thresholds | OK | Only relative returns. |
| 15 | Matching gauntlet periods | OK | Daily, Yahoo 2010+; spec uses the default daily gauntlet. |
| 16 | No printing | OK | None. |
| 17 | Params line | OK | Written by the engine (`run_one`); nothing in the strategy interferes. |
| 18 | Cash never checked | OK (note) | Buffer is exactly the spec's 1% (L55); pending guard means no pending buys are uncounted. Smoke run: cash after each rotation stayed positive (~$850-1,090 of $100k). Residual: if the buy group's open/close gap exceeds the sell group's by more than ~0.9% (~0.8% under slip2), cash goes slightly negative for a week (exposure ≤ ~100.2%); this is the pre-registered rule, magnitude negligible. |

## Spec rule-by-rule

| Spec rule | Code | Status |
|---|---|---|
| Symbols, order, timeframe, warmup 30 | L12-14 | OK |
| Signal bar: first call, or ISO (year, week) differs from previous SPY bar | L20-26: `history("SPY",2)` filtered to `b.t < t`, compares `isocalendar()[:2]`. Smoke: first call 2017-01-03, then Mondays, Tue 2017-01-17 after the holiday. | OK |
| First call used up even if skipped (judgment call) | `first_call` flips False before the missing/pending/history checks (L22-24, L38-42). Consistent with "do nothing until the next signal bar". | OK |
| ret = close_t / close_(t-20) - 1, needs 21 closes | L28-32; t is in the window because all six have a bar at t (L38). | OK |
| Under 21 closes → no action until next signal bar (judgment call) | L41-42 return; the next attempt is only on the next signal bar. | OK |
| DEFENSIVE if ret(XLU) > ret(SPY), tie OFFENSIVE | L43 strict `>`. | OK |
| Missing bar or any order pending → wait (judgment call: pending across all symbols) | L38 `ctx.pending()` with no symbol = all symbols; spec says "any order". | OK |
| Nothing held → buy target | `held` empty skips L46 and the sell loop; buys at L56-59. | OK |
| Held group differs → sell all, buy target; equal → nothing, no top-ups (judgment call: any held symbol outside target = differs) | L46: returns when every held symbol is in the target, so a partly filled group (qty-0 member) is not topped up, as spec says "no trims or top-ups". Any symbol outside target → sell all held (L51-53) and buy all three. | OK |
| Sizing: budget = 0.99*(cash + sum qty*close_t sold), each gets budget/3, floor, qty 0 = no order | L50-59; verified by hand below. | OK |
| Market orders next open, max 3 positions, no stop/target/ranking/age | Only market orders; target has 3 members and all others are sold first. | OK |
| Extras not in spec | None found. | OK |

## Trade trace (smoke run, 2017 H1)

1. Signal bar 2017-01-23 (ISO week 4; previous SPY bar 2017-01-20, week 3). ret(XLU) = -0.0012 ≤ ret(SPY) = +0.0017 → OFFENSIVE.
2. Held {XLU 1849, XLP 825, XLV 556} (bought at the 2017-01-04 open after the first call on 01-03) → not all in target → close all three, next_open.
3. Budget = 0.99 * (849.02 cash + 1849*17.8236 + 825*40.4706 + 556*59.0910) = 99,047; /3 = 33,016 → SPY floor(33,016/194.2694) = 169, QQQ 285, MDY 122 (matches orders).
4. Fills on 2017-01-24 open: XLU exit 17.8199 * (1 - 0.0005) = 17.8110; SPY entry 194.4842 * 1.0005 = 194.5814 (matches trades.csv).
5. XLU row: entry 2017-01-04 at 17.8804, exit 2017-01-24 at 17.8110, qty 1849, P&L -128.41 = (17.811 - 17.8804) * 1849 (to rounding), fees 0.
6. Cash after the 01-24 fills = 849.02 + sell proceeds 99,134.5 - buy cost 98,971.7 = 1,011.9, matching ctx.cash at the next rotation (2017-02-27): positive, no leverage.
7. Next rotation 2017-02-27 (ret XLU 0.0601 > SPY 0.0356 → DEFENSIVE) closes SPY/QQQ/MDY at the 02-28 open; rows come in groups of 3 as the spec expects.

No PROBLEM found.

VERDICT: PASS
