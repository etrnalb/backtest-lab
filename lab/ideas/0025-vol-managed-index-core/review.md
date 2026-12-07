# Review — 0025 vol-managed index core

Reviewed: spec.md, strategy.py (67 lines), lab/known_bugs.md (1–18), FILL RULES + `Engine.fill/record/run` in tools/local_engine.py.
Smoke runs: real data 2017-01-01..2017-06-30 (behaviour only), plus a synthetic-data run (fake loader, calm → ±3% regime → calm)
to exercise trims and adds, which 2017 H1 does not trigger. No performance figures were looked at or recorded.

## Known bugs checklist

| # | Status | Reason (line numbers = strategy.py unless noted) |
|---|---|---|
| 1 | OK | Only `ctx.history/closes/position/cash/portfolio_value/pending` and `bars`; only import is `statistics.stdev` (l.7). |
| 2 | OK | `ctx.buy/sell` default `next_open` (l.63, 67). Confirmed: signal 2017-01-03 → fill 2017-01-04 open. |
| 3 | N/A | Daily bars, no clock-time rule; ISO week taken from bar date (l.24). |
| 4 | OK | `len(closes) < 22` → skip (l.35–37); warmup_bars = 30 ≥ 22 (l.13). |
| 5 | OK | `ctx.closes(sym, 22)` ends at t (symbol has a bar at t, l.33, so its cursor is t); recomputed every rebalance, nothing cached. |
| 6 | OK | Every symbol (held or not) is re-sized every rebalance week (l.31–54); only exit-by-design is test end (engine closes, verified). |
| 7 | N/A | 4 symbols, 4 slots, fixed sleeves; no slot competition. Budget does not subtract pending buys — matches spec; pending orders at a rebalance bar never occurred (0 in both runs: next-open orders always fill before the next week's on_bar). |
| 8 | OK | `ctx.pending(sym)` → skip (l.33); no stops/limits. |
| 9 | N/A | No stop/target. |
| 10 | OK | Sized from `ctx.portfolio_value` and close_t (l.29, 45); `int(...//price)` whole shares, qty>0 checks (l.50–51, 65–66); sleeves sum to 100%. |
| 11 | OK | Sells capped at `held` (l.50); a short cannot arise. |
| 12 | N/A | ETFs only. |
| 13 | OK | `sym not in bars` → skip (l.33); all four have 2010 history anyway. |
| 14 | OK | Only relative quantities (returns, vol, dollar ratios). |
| 15 | OK | 1Day, daily gauntlet. |
| 16 | OK | No prints. |
| 17 | OK | `run_one` builds Params from the test's start/end/slippage (engine l.323–325); check it in each stats.json. |
| 18 | OK | Budget = 0.99·(cash + Σ sell qty·close_t), pro-rata scale-down (l.57–60), exactly as spec. Verified first rebalance: desired 4×25,000 > 99,000 budget → ratio 0.99 → SPY 127 sh instead of 129. Min cash after any fill: +1,250 (2017 H1), +746 (synthetic, with trims/adds). Residual risk only from an overnight gap > ~1% on a bar where the budget binds; bounded and accepted by the spec. |

## Spec rules vs code

| Spec rule | Code | Status |
|---|---|---|
| Rebalance on first call, then when ISO (year, week) ≠ previous SPY bar's | l.23–27: `history("SPY",2)` filtered `b.t < t`, `[-1]` = last SPY bar strictly before t (correct both when SPY has a bar at t and when it does not). Synthetic run: 44 rebalances = 44 distinct ISO weeks, no duplicates, first call included. | OK |
| 21 returns from 22 closes, sample stdev ×√252 | l.35–41 (`statistics.stdev` divides by n−1) | OK |
| Target = 0.25·PV·min(1, 0.15/vol); vol=0 → 1 | l.42, 45 | OK |
| diff = target − held·close_t | l.44–45 | OK |
| Trade only if \|diff\| > 2.5%·PV, incl. first purchase | l.47 (`<=` → skip) | OK |
| Sell floor(\|diff\|/close), ≤ held | l.50 | OK |
| Buy desired = diff; budget/scale/floor; qty 0 → no order | l.54, 57–67 | OK |
| Market at next open; no stop/target/ranking/age | l.63, 67 | OK |
| No bar / <22 closes / pending → skip, holding unchanged | l.33–37 | OK |
| No extra rules | none found | OK |

## Engine accounting for partial sells / adds (verified)

- `Engine.fill` add branch: new avg = qty-weighted average of slipped fill prices; reduce branch: row P&L = (fill − avg)·qty, avg unchanged, remaining qty kept; cash −= qty·px both ways.
- Independent average-cost replay of every fill in the synthetic run reproduced every engine trade row exactly (symbol, qty, P&L), and Σ row P&L = final cash − start cash (to the cent); all positions closed at test end (4 "end" rows).

## Note for analyst / skeptic: how partial-sell rows affect Trades and PF

- Buys create no rows. **Trades = number of trim fills + one "end" row per symbol still held at test end** (normally 4). Not round trips.
- Each trim is booked against the running average cost, so in a rising market almost every trim is a winner → PF is inflated and can hit 99 (no losers). Unrealised gains/losses on the core holding are invisible to PF until the end rows.
- The 4 end rows close the whole remaining core (up to ~25% of equity each, average cost from years back) and are likely the largest rows: the "without best trade" gate mostly removes one of them, so it tests the end-date mark, not the edge.
- `Entry Time` stays at the first-ever entry of the position (not reset by later adds); `Fees`/`MAE`/`MFE` use that same start. Holding-time and MAE/MFE stats from analyze_trades are meaningless for this idea.
- As the spec says: judge on gates 6 and 7 (stats.json, equity-curve based), not PF.

## Trace (real data, 2017 H1)

1. 2017-01-03 (first call, `first_call` True): SPY closes 193.488; 21-day vol 8.1% → scale = min(1, 0.15/0.081) = 1.
2. diff = 0.25·100,000·1 − 0 = 25,000 > 2,500 band → desired buy 25,000 (same for QQQ/IWM/MDY → 100,000).
3. No sells; budget = 0.99·100,000 = 99,000 < 100,000 → ratio 0.99 → SPY qty = floor(24,750/193.488) = 127.
4. Order placed `next_open`; 2017-01-04 open 193.814 + 5 bps slippage → fill 193.911; cash −24,626.70.
5. No later week moved any sleeve outside the 2.5% band (calm period) → no further orders; cash stayed > 0.
6. Engine end-of-test close at 2017-06-30 last price → one trade row: entry 2017-01-04 at 193.911, qty 127, P&L = (exit − 193.911)·127.
7. Trim path (synthetic run): SPY bought 239 @103.217; 2016-05-03 sell 104 → row qty 104 at avg 103.217, 135 left; later adds moved avg to 113.470 and the end row closed 233 at that avg — matching the independent replay.

VERDICT: PASS
