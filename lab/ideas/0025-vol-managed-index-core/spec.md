# 0025 — Volatility-managed index core (scale SPY/QQQ/IWM/MDY down when realized volatility is high)

## 1. Thesis & mechanism
Volatility clusters, but expected return does not rise in proportion to it over the following weeks (Moreira & Muir 2017,
"Volatility-managed portfolios"). Cutting exposure when recent volatility is high therefore removes more risk than return;
slow-moving investors and forced de-risking keep high-volatility spells persistent. Exposure is usually high (never above
100%), aiming at the drawdown route of the benchmark gate. Different from 0022 (on/off credit gate): size changes
continuously and the signal is the held asset's own volatility.

## 2. Symbols, timeframe, benchmark
SPY, QQQ, IWM, MDY (all saved in lab/data/1Day), in that `symbols` order. Timeframe 1Day. Benchmark SPY. warmup_bars = 30.

## 3. Exact rules
- Rebalance bar: the first call of the test, and every bar whose ISO (year, week) differs from that of the previous SPY bar.
  Nothing happens on other bars.
- For each symbol: r_i = close_i / close_(i-1) - 1 for its last 21 daily returns (needs 22 closes up to and including t).
  vol = sample standard deviation (divide by n-1) of those 21 returns * sqrt(252).
- Target dollars = 0.25 * ctx.portfolio_value * min(1, 0.15 / vol). If vol = 0, the min() is 1.
- diff = target dollars - (held qty * close_t).
- Trade the symbol only if |diff| > 0.025 * ctx.portfolio_value (this also applies to the first purchase; a first target
  below the band is not bought).
  - diff < 0: sell floor(|diff| / close_t) shares, never more than held.
  - diff > 0: buy; desired dollars = diff.
- Cash buffer / no leverage: budget = max(0, 0.99 * (ctx.cash + sum of sell qty * close_t placed on this bar)). If the sum
  of desired buy dollars exceeds budget, multiply every desired buy by budget / sum. Then qty = floor(dollars / close_t);
  qty 0 means no order.
- All orders market at next open. No stop, target, ranking or hold/age counter. Max positions 4.
- A symbol with no bar at t or fewer than 22 closes, or with a pending order, is skipped until the next rebalance bar (its
  holding is unchanged). Unused weight stays in cash.

## 4. Parameters
- vol window 21 (conventional, 1 month), target volatility 15% (conventional, near the long-run index level), rebalance
  band 2.5% of equity (arbitrary), weekly cadence (conventional). Sleeve 25% each (fixed). Tunable numbers: 3.

## 5. Fills
Next open (default). Partial sells are booked by the engine against average cost, one trades.csv row each.

## 6. Pre-registered pass bar (fixed now)
Run build first; stop if it fails.
1. Build: ProfitFactor >= 1.3 and Trades >= 30.
2. Unseen: ProfitFactor >= 1.2, NetPnL > 0.
3. slip2: ProfitFactor >= 1.2.
4. strict and delay1m: ProfitFactor > 0.8 * build ProfitFactor (strict equals build: market orders only).
5. Build trades.csv without the row of highest (P&L - Fees): profit factor >= 1.1.
6. vs SPY, build AND unseen separately: CAGR > BenchCAGR, OR (|MaxDDPct| <= 0.6 * |BenchMaxDD| AND CAGR >= 0.7 * BenchCAGR).
7. EXTRA, build AND unseen separately: CAGR / |MaxDDPct| > BenchCAGR / |BenchMaxDD| (stats.json).

Expected: about 30-60 trade rows (sells) a year.

## 7. Known risks
- PF gates are nearly meaningless: trims of a long position in a rising market are almost all winners, and a PF of 99 (no
  losers) is possible. Judge on gates 6 and 7.
- The drawdown route needs a 40% smaller drop (about 20% build, about 11% unseen, going by SPY figures in the journal).
  That is demanding, especially unseen; this is the most likely failure.
- Sudden crashes from calm (Feb 2018, Feb-Mar 2020) hit before volatility rises; exposure is then restored late.
- Four highly correlated indexes: this is effectively one bet.
- No interest on cash in the engine.
- Published results rely partly on leverage in calm periods, which is not allowed here.
