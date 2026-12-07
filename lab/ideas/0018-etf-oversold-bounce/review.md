# Review — 0018 ETF oversold bounce (round 2)

Reviewed: spec.md (unchanged since 09:35, before round 1), strategy.py (edited 10:03), lab/known_bugs.md (1–18),
FILL RULES and the Ctx/Engine code in tools/local_engine.py.
Checks run: 2017-01-01..2017-06-30 only (instrumented engine runs at 5 bps, 10 bps, strict fills with a 1-month delay; raw-bar trace).
No performance numbers looked at.

## History
- **Round 1: FAIL.** Item 10 (sizing): qty = (equity/5) // close was never capped by cash, and the engine allows negative cash.
  In 2017 H1, exposure peaked at 100.23% (cash −$239 on 2017-04-04), and 4 of 125 bars ended with negative cash. Added as known_bugs #18.
- **Coder fix (round 1 → 2):** in the sizing block (lines 61–72), `avail = cash + exiting qty × today's close − pending-buy qty × last close`,
  `budget = min(portfolio_value/5, avail/len(picks))`, and `qty = int(budget // (close × 1.02))`. No rule or parameter changed.

## Known-bugs checklist

| # | Item | Status | Reason (strategy.py lines) |
|---|---|---|---|
| 1 | Data only via ctx | OK | Only `ctx.positions/pending/closes/position/cash/portfolio_value` and `bars` (31–72). |
| 2 | Next-open fills | OK | `fill="next_open"` (27) used for exits (39) and buys (72), as spec rule 4 requires. |
| 3 | Bar labels / clock times | N/A | Daily rules on closes. |
| 4 | Enough history | OK | `warmup_bars=200` (25), `len(closes) < 200` skip (55–56), `len(cx) == 5` (38). |
| 5 | Window indicators fresh | OK | RSI is recomputed every bar from `ctx.closes(sym, 60)` (57), which ends at t. |
| 6 | Live exit logic for every holding | OK | Every `ctx.positions()` key is checked every bar it has a bar (35–40). |
| 7 | Count pending buys | OK | `waiting_buys` are subtracted from the free slots (43–44). Probe: max positions + pending buys = 5 in all three runs. |
| 8 | No double exit | OK | `not ctx.pending(sym)` (36); `ctx.close` cancels the symbol's other orders. |
| 9 | Stop/target OCO | N/A | No stops or targets. |
| 10 | Sizing, total allocation ≤ 100% | **OK (fixed)** | 66–72. API check: `ctx.position(s)` returns an int qty (engine line 105–107), so `qty × bars[s].c` is correct. `ctx.cash` and `ctx.portfolio_value` are properties, so they are used correctly without `()`. `o.qty` is a signed int, and `waiting_buys` holds only qty > 0. `ctx.closes(o.symbol, 1)[-1]` is safe, because a pending buy's symbol always had ≥ 200 bars when it was picked. `exiting` symbols are always in `bars` (36), so `bars[s].c` cannot fail. If avail is negative, qty ≤ 0 and the `if qty > 0` guard skips the buy. Probes (2017 H1): **0 of 125 bars end with negative cash**, and max gross exposure is 98.3% (5 bps), 98.4% (10 bps) and 98.4% (strict + 1-month delay, 105 bars). Intrabar cash still dips to −$18.1k (2017-06-13) because buys can fill before another symbol's sell at the same open. That is harmless, because everything settles at the same open. |
| 11 | Explicit reversal | N/A | Long-only; `ctx.close` sells exactly the held qty. |
| 12 | Survivorship | OK | ETFs only. |
| 13 | Missing bars / late launches | OK | `sym not in bars` skips (36, 52) and the 200-bar check (55). |
| 14 | No absolute price levels | OK | Rules are relative only. |
| 15 | Data source matches gauntlet | OK (doc note) | `timeframe="1Day"` uses Yahoo daily data and the daily gauntlet. The spec title still says "Alpaca data". That is cosmetic only, because the body says daily Yahoo bars. idea-agent should fix it. It does not block. |
| 16 | No prints | OK | None. |
| 17 | Params line valid | OK | `2017-01-01..2017-06-30\|slip 5bps\|strict False\|1Day\|SPY,...` (also 10 bps / strict / delayed start shown correctly). |
| 18 | Engine never checks cash | OK | This is the same fix as #10. |

Residual risk (non-blocking): exit proceeds are estimated at today's close. If several exiting ETFs gap down at the next open by more than the
2% buy buffer at the same moment, a bar could end slightly negative. The overshoot would be a fraction of a percent, would last one night, and would
self-correct, because the next bar's `avail` starts from the (negative) `ctx.cash`. The backtest-runner can check
"min end-of-bar cash" on the build run if it wants extra assurance.

## Spec rule by rule

| Spec rule | Code | Status |
|---|---|---|
| 1. Not held, 2-day Wilder RSI < 10 AND close > 200-SMA → candidate | 51–59, RSI 9–17 | OK (unchanged since round 1) |
| 2. ≤ 5 positions, lowest RSI first | 42–46, `sorted(cands)[:free]` (63) | OK |
| 2. Each 1/5 of account, no leverage | 66–72: `min(equity/5, avail/n)` divided by `close × 1.02` | OK. Each position is about 19.6% of equity instead of 20% because of the 2% gap/slippage buffer. That is a sizing implementation detail, not a rule change. |
| 3. Exit when close > 5-SMA | 35–40 | OK (unchanged) |
| 4. All orders fill at next open | 39, 72 | OK |
| Extra rules not in spec | none. The diff from round 1 only touches the sizing block and its comment (61–72). Params (27) and symbols (21–23) are unchanged. | OK |

## Trace (IYT, first trade of 2017, after the fix)

1. Signal bar 2017-01-03 (15:00 CT): IYT close 36.2783, 2-day RSI 3.10 < 10, 200-SMA 32.2514 < close → candidate. 5 free slots, no holdings.
2. Sizing: avail = cash 100,000 (nothing exiting or pending); budget = min(100,000/5, 100,000/1) = 20,000;
   qty = int(20,000 // (36.2783 × 1.02 = 37.0039)) = **540** (was 551 in round 1). `ctx.buy(..., at="next_open")`.
3. Fill 2017-01-04: open 36.3543 × 1.0005 = **36.3725** = trades.csv Entry Price, Quantity 540.
4. Exit signal on 2017-01-04: close 36.6134 > 5-SMA 36.4602 → `ctx.close`, next open.
5. Exit fill 2017-01-05: open 36.4905 × 0.9995 = **36.4723** = trades.csv Exit Price.
6. P&L = (36.4723 − 36.3725) × 540 = 53.89, versus a recorded **53.88** (the stored prices are rounded). Fees 0. Matches.

## Notes for others
- idea-agent: change the spec.md title "Alpaca data" to "Yahoo daily data" (doc only, same id).

VERDICT: PASS
