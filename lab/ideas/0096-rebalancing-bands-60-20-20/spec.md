# 0096 — Threshold-band rebalancing premium: 60% SPY / 20% TLT / 20% GLD, rebalance only when a weight drifts 4 points

## 1. Thesis & mechanism
When assets are imperfectly correlated and mean-reverting in relative terms, a portfolio rebalanced back to fixed weights systematically
sells what rose and buys what fell (the "rebalancing premium" / volatility harvesting; also the structural counter-flow of pension and
target-date funds). Rebalancing only when a weight leaves a band (not on a calendar) trades less and rebalances when the opportunity is
largest. Payoff shape: always invested, three assets, defensive tilt, a few rebalance events a year. Different from 0036 (inverse-vol
monthly weights), 0040 (levered balanced) and 0052: fixed weights, band-triggered, no signal and no leverage.

## 2. Symbols, timeframe, benchmark
Symbols (saved): SPY, TLT, GLD. Daily. warmup_bars = 5 (no indicators). Benchmarks: SPY (default gate REQUIRED) and DRIFT = the same 60/20/20
bought on the first bar and never rebalanced (standalone script, same costs). The mechanism claim is rebalanced vs DRIFT.

## 3. Exact rules
- Processed bar: SPY, TLT, GLD all have a bar. Target weights w = (0.60, 0.20, 0.20).
- First processed bar of a test: buy qty_i = floor(0.97 × w_i × ctx.portfolio_value / close_t(i)) at the next open.
- After that, on every processed bar t with no pending orders in any of the three: compute weights on closes:
  W_i = shares_i × close_t(i) / Σ_j shares_j × close_t(j) (the three holdings only). If max_i |W_i − w_i| >= 0.04, REBALANCE:
  V = Σ_j shares_j × close_t(j). target_shares_i = floor(w_i × V / close_t(i)). For each i with shares_i > target_shares_i send a market
  sell of the difference; for each i with shares_i < target_shares_i send a market buy of min(difference, cap), where the total buy
  notional (at signal closes) is capped at 0.97 × (ctx.cash + 0.97 × Σ sell notional at signal closes) (scale all buys down pro rata to
  fit; known_bugs #18, #21, #34; o.qty > 0 filter for pending buys, #36). All orders fill at the next open.
- No other trades. Gross never > 100%. Held positions checked every bar for the band (#6).

## 4. Parameters
Weights 60/20/20 (conventional), band 4 points (arbitrary), buffer 0.97 (conventional). Tunable: 1 (band).

## 5. Fills
Next open, all legs.

## 6. Pre-registered pass bar (fixed now)
Build 2017-01-01..2022-12-31; unseen 2010-11-01..2016-12-31. This book is judged on equity-curve gates (known_bugs #19, #22): rows are
trims and end-of-test closes, PF is inflated; still reported and required at the default levels.
1. Build: PF >= 1.3 and Trades >= 30 (rows). 2. Unseen: PF >= 1.2, NetPnL > 0. 3. slip2: PF >= 1.2.
4. strict = build; delay1m: drop < 20%. 5. Without best trade, build AND unseen: PF >= 1.1 (analyst: drop best rebalance package, not the final close).
6. Default vs-SPY gate REQUIRED in build AND unseen (higher yearly return, OR worst drop >= 40% smaller with >= 70% of SPY's yearly return).
7. Rebalancing-premium gate, build AND unseen: CAGR >= DRIFT's CAGR + 0.25 pt AND MaxDD no worse than DRIFT's + 1 pt AND >= 8 rebalance
   events in build and >= 8 in unseen.
Expected: 3-8 rebalance events a year (each = 2-3 rows). Gate 6 is hard in the unseen period (SPY 13.2%; 60% equity cannot reach 70% unless
bonds/gold performed), and that is acceptable: a failed gate is a verdict.

## 7. Known risks
- SPY's one-way bull run means rebalancing out of SPY costs return; the premium can be negative (2010-2021 TLT/GLD vs SPY trend).
- 2022: TLT and SPY fell together; rebalancing into TLT during the fall is a loss.
- Only three assets chosen with hindsight of what diversified; weights are not tuned (conventional).
- 92 ideas before this.
