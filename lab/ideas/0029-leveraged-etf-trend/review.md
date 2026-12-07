# 0029 code review: leveraged-ETF trend filter

I read spec.md, strategy.py (52 lines), lab/known_bugs.md (items 1-19) and the FILL RULES and engine in tools/local_engine.py.
I ran a smoke test on 2017-01-01..2017-06-30 to check behaviour only. I did not look at performance.

## Known-bugs checklist

| # | Item | Status | Reason (strategy.py lines) |
|---|---|---|---|
| 1 | Data only via ctx | OK | L30 uses `ctx.closes` only. PAIRS (L8) holds symbol names, no prices. No file I/O. |
| 2 | Next-open fills | OK | L17 `fill="next_open"`, used at L39 and L51. Spec 5 says next open. |
| 3 | Bar time labels | N/A | Daily, no clock-time rule. |
| 4 | Enough history | OK | L31 `len(closes) < 100` skips the pair. warmup_bars=120 (L16). The engine gates on SPY's cursor. |
| 5 | Window recomputed each bar | OK | L30-33 recompute the mean every bar from the window ending at t, with no caching. |
| 6 | Every holding has live exit logic | OK | The exit runs for every held traded symbol on every bar where both bars exist and nothing is pending. All 16 files have identical dates (checked), so a held symbol never skips a bar. |
| 7 | Count pending buys vs slots | OK | Slots are one per pair. L28 skips a pair whose traded symbol has a pending order and L36 skips held pairs, so there can be at most 8 positions (smoke max = 8). |
| 8 | No second exit while pending | OK | L28 `ctx.pending(traded)`. `ctx.close` cancels other orders. |
| 9 | Stop/target OCO | N/A | No stops or targets (spec 3). |
| 10 | Sizing from portfolio_value and current price, whole shares, ≤100% | OK | L45 and L49 match the spec formula. floor gives whole shares and `qty > 0` is checked at L50. Total allocation is ≤ 98% at the closes. See #18 for gaps. |
| 11 | Explicit reversal | N/A | Long only. |
| 12 | Survivorship (single stocks) | N/A | ETFs only. |
| 13 | Missing bars / late launch | OK | L28 checks `signal in bars and traded in bars`, and L21 checks for SPY. All 16 files start 2010-01-04. |
| 14 | Absolute price thresholds | OK | Only relative rules (c vs 0.99/1.01 × m). |
| 15 | Data start vs gauntlet | OK | Daily; Yahoo 2010+; the unseen test starts Nov 2010, more than 200 bars after the data starts. |
| 16 | No printing | OK | No print calls. |
| 17 | Params line | OK | The engine writes it in `run_one`. This is for the runner to confirm. |
| 18 | Cash never checked / negative cash | OK (residual risk, see note) | L44 caps buys by 0.98 × (cash + proceeds of this bar's exits). L49 `max(0, …)` blocks any buy once spendable ≤ 0, so overspending cannot compound. Pending buys are not subtracted (coder's choice, as the spec says). This has no effect because every bar's pending order fills at the next bar: the dates match across all 16 files, and the smoke test found 0 bars with an order still pending at on_bar. |
| 19 | Scaled positions | N/A | No trims or top-ups. Each trades.csv row is one round trip. |

### Note on #18 (2x ETFs, 2% buffer)
Orders are sized at close_t and fill at the next open. Cash goes negative only on a bar where the buys use all the
spendable cash and the open of the names bought (after slippage) is more than about 2% above close_t. The same applies when an exit
in the same bar fills below close_t. In the raw data (pre-2023, prices only), the 2x ETFs open more than 2% above the prior close on 139-368 days each.
The largest gaps up are 11-21%. So a gap on a full-deployment day can push exposure a few percent above 100%. That extra
exposure is free, because the engine charges no interest on negative cash, and it lasts until the next exit. It cannot grow: L49
blocks new buys while spendable ≤ 0. The smoke test stayed safe (min cash +1,553, max exposure 98.6%). The spec sets the
2% buffer before any testing, and the code follows it exactly, so this is not a code PROBLEM. **The analyst and skeptic should check
the equity curve for bars with negative cash** (for example, rerun with a wrapper that records `min(eng.cash)`). If a test
shows exposure above about 102%, any edge that depends on those periods should be discounted.

## Spec rules vs code

| Spec rule | Code | Status |
|---|---|---|
| Symbols, order, timeframe, warmup 120 | L13-16 | OK |
| Pairs SPY->SSO … XLE->DIG | L8-9 | OK |
| No SPY bar: do nothing | L21-22 | OK |
| Pair needs both bars, 100 closes, no pending on traded | L28-32 | OK. "neither the traded symbol" is read as the traded symbol only. Signal symbols are never traded, so they never have orders and the two readings are the same. |
| m = mean of the last 100 closes including t; c = close t | L30, L33-34 | OK |
| Exit: held and c < 0.99 m, sell all next open | L36-39 | OK. Strict `<`. |
| Entry: not held and c > 1.01 m, level-based, also on the first call | L40-41 | OK. Strict `>`. Smoke: all 8 entered on the first call (2017-01-03). |
| Between bands keep state; equality does nothing | strict inequalities | OK |
| P = cash + sum of qty × close_t of this bar's sells; S = 0.98 P | L25, L38, L44 | OK. All exits are summed before any sizing (sizing happens after the loop). |
| target = 0.98 × PV / 8; qty = floor(max(0, min(target, S)) / close_t); S -= qty × close_t; qty 0 = no order | L45-52 | OK |
| Ranking: c/m - 1 descending, tie alphabetical by traded symbol | L41, L47 | OK |
| No stop/target/counters/trims; signal while holding ignored | L36 branch | OK. No extra rules. |

No missing, different or extra rules.

## Trade trace (DIG, smoke run 2017 H1)
1. 2017-01-03 (first call) XLE close 25.509, 100-day mean 23.700, c/m = 1.0763 > 1.01. DIG is not held, so it is an entry candidate.
2. Cash is 100,000 and target = 0.98 × 100,000 / 8 = 12,250. qty = floor(12,250 / 45.0715) = 271. Buy is placed with `next_open`.
3. Fill on 2017-01-04: DIG open 45.2635 × 1.0005 slippage = 45.2861, which matches trades.csv Entry Price 45.2861. The row is labelled 2017-01-04 15:00 CT by engine convention.
4. 2017-02-21 c/m = 0.9985, between the bands, so it is held. 2017-02-22 XLE c/m = 0.9831 < 0.99, so `ctx.close(DIG)` sells 271 next open.
5. Fill on 2017-02-23: DIG open 39.6953 × 0.9995 = 39.6755, which matches Exit Price 39.6755.
6. P&L = (39.6755 - 45.2861) × 271 = -1,520.49, which matches trades.csv. Fees are 0. A re-entry happens only when c > 1.01 m again (UWM shows exit → re-entry → exit within the period).

Smoke behaviour: 125 on_bar calls from 2017-01-03. Max 8 positions. 0 bars with stale pending orders. Min cash stayed positive and max exposure was 98.6%.
Trade rows are one per round trip, plus end-of-test closes.

VERDICT: PASS
