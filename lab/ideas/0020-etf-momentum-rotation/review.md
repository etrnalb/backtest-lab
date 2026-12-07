# Review — 0020 ETF momentum rotation

Reviewed: `strategy.py` (62 lines) against `spec.md`, `lab/known_bugs.md` (1–18) and the FILL RULES / `Engine` code in
`tools/local_engine.py`. Smoke-run only (no gauntlet): 2017-01-01..2017-06-30, plus two short windows to check the first-bar
rebalance at the unseen start (2010-11-01..2011-01-31) and the delay1m start (2017-02-01..2017-03-31). No performance numbers used.

Data: all 20 symbols exist in `lab/data/1Day`, each 4257 bars from 2010-01-04 to 2026-12-04, with identical timestamps
(fully aligned with SPY). So the "missing bar" paths (lines 30, 45) are correct but never fire with the current data.

## Known bugs checklist

| # | Item | Status | Reason (lines) |
|---|---|---|---|
| 1 | Only ctx for data | OK | Only `ctx.history/closes/positions/pending/cash/portfolio_value` and `bars` (L20, 32, 41, 45, 50–52). |
| 2 | Next-open fills | OK | `fill="next_open"` (L13) used by `ctx.close` (L47) and `ctx.buy` (L61); engine fills only when `o.placed < bar.t`. |
| 3 | Bar time labels | OK | Daily bars are labelled 15:00 CT of their own date; month comparison on `t` / prior SPY bar `.t` (L23) is the correct date. |
| 4 | Enough history | OK | `len(closes) == 127` per symbol (L27, 33); `warmup_bars=126` means SPY cursor ≥126 = 127 bars (engine L237/263). Data from 2010-01-04 gives ~210 bars before the unseen start. |
| 5 | Window recomputed | OK | Scores are recomputed from `ctx.closes` at each rebalance; nothing is cached (L28–34). |
| 6 | Live exit for every position | OK | Every symbol in `ctx.positions()` is checked at every rebalance and sold if not selected, including missing score (L41–47). The spec says positions only change monthly. |
| 7 | Pending buys counted | OK | Pending buys are subtracted from available cash (L50), and selected symbols with a pending order are skipped (L56). |
| 8 | No double exit | OK | One `ctx.close` per held symbol per rebalance (it cancels other orders). Market orders always fill on the next bar, so nothing is pending from the month before. |
| 9 | Stop/target OCO | N/A | The strategy has no stops or targets (spec: "No stops"). |
| 10 | Sizing / whole shares / ≤100% | OK | `target = portfolio_value/4` (L52), `int(...)` shares, `qty > 0` (L59–60); held ⊆ selected, so there are at most 4 positions. |
| 11 | Explicit reversals | N/A | Long only; `ctx.close` exits exactly the held quantity. |
| 12 | Survivorship (stocks) | N/A | ETF universe. |
| 13 | Missing symbols | OK | `sym not in bars` skipped (L30); held without bar is priced from last close (L45). All 20 symbols are present and aligned. |
| 14 | Adjusted price levels | OK | Uses only the relative score (a return); no price thresholds. |
| 15 | Matching data/periods | OK | 1Day, daily gauntlet periods. |
| 16 | No prints | OK | None. |
| 17 | Params line | OK | The engine builds it (`start..end|slip|strict`); the strategy has nothing to do here. |
| 18 | Cash cap + buffer | OK (note) | `available = (cash + exit_proceeds − pending_buys) × 0.995` (L50–51), decremented per buy (L62), as the spec requires. **Note:** open gaps plus slippage can still exceed the 0.5% buffer by a small amount. In the smoke runs, minimum cash was −$93 (2017-06-02) and −$135 (2010-11-02), with peak exposure of 100.09% / 100.14%. This overshoot is small and corrects itself: the next rebalance sizes from actual (negative) cash. It is the residual gap risk the spec accepted, not missing logic. Backtest-runner/skeptic: report min cash in the build run. If it is ever below about −1% of equity, treat that as a finding. |

## Spec rule by rule

| Spec rule | Code | Status |
|---|---|---|
| Rebalance on first bar of month (month ≠ previous bar's month) | L20–24, previous bar = SPY's prior bar, so the first test bar is judged against the warm-up bar | OK. All gauntlet starts are the 1st of a month (build 2017-01-01, unseen 2010-11-01, delay1m → 2017-02-01). The first bar is truly the first bar of that month, so the "first day rebalances" call matches the spec literally. Verified: rebalances fired on 2017-01-03, 2010-11-01, 2017-02-01. |
| Score = close_t/close_(t−126) − 1, ≥127 bars | L27–34 (`closes[0]` is 126 bars back) | OK. The extra `closes[0] > 0` guard is harmless. |
| Top 4 by score, keep score > 0 | L37–38: slice top 4 first, then filter >0 | OK (matches the order in the spec). |
| Ties: higher score, then alphabetical | key `(-score, sym)` L37 | OK |
| Sell held not in selection; missing score sold | L43–47 | OK |
| Buy selected not held; held+selected untouched | L55–57 | OK |
| Size PV/4 at signal close, whole shares, cap by cash + exit proceeds − pending buys, 0.5% buffer | L45–46, 50–52, 58–62 | OK |
| Max 4 positions | held kept ⊆ selected (≤4) and new buys only from selected | OK |
| No stops; monthly only | Nothing places orders outside rebalance bars | OK |
| Fills next open | L13 | OK |

No missing, different, or extra rules.

## Trade trace (smoke run 2017 H1, XLK)

1. Signal bar 2017-01-03 15:00 CT (first bar of Jan; prior SPY bar 2016-12-30). XLK ranked in the top 4 with score > 0. Cash $100,000, PV $100,000.
2. The buys are placed in rank order: XLF 1272, IWM 208, XLE 980, which uses $74,969 of `available` = $99,500. XLK gets min(25,000, 24,531) / close 22.1223, which gives **1108 shares** (the cap works).
3. Fill: 2017-01-04 open 22.1405 × 1.0005 slippage = **22.1516** (trades.csv entry price 22.1516 ✓).
4. Exit signal: 2017-02-01 (first bar of Feb). XLK dropped out of the top 4, so `ctx.close` is called with "rotate out". XLI was bought in the same rebalance.
5. Exit fill: 2017-02-02 open 22.8115 × 0.9995 = **22.8001** ✓.
6. P&L = (22.8001 − 22.1516) × 1108 = 718.5. trades.csv shows **718.56**, fees 0 ✓.

VERDICT: PASS
