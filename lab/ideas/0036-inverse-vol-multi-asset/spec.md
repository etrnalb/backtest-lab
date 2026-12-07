# 0036 — Inverse-volatility multi-asset basket (stocks, long bonds, gold, commodities)

## 1. Thesis & mechanism
Leverage-averse investors crowd into equities, so low-risk assets have offered more return per unit of risk; weighting by
inverse volatility balances risk across assets that respond to different economic shocks (Asness, Frazzini, Pedersen
2012, "Leverage aversion and risk parity"). Unlevered, the hope is a much smaller drawdown with acceptable return.
Designed after seeing earlier lab results (vs-SPY gate failures; this targets its drawdown route).

## 2. Symbols, timeframe, benchmark
`symbols` order: SPY, TLT, GLD, DBC. DBC is not yet saved. Daily (1Day). Benchmark SPY. warmup_bars = 65.

## 3. Exact rules
- Signal bar: the first call of the test, and every SPY bar whose calendar month differs from the previous SPY bar's.
- If on a signal bar any of the four has no bar or fewer than 61 closes, or any order is pending: do nothing until the
  next signal bar.
- sd_i = population standard deviation of the last 60 daily returns ending at t. w_i = (1/sd_i) / sum(1/sd).
- Full monthly refresh: first sell all held positions, then buy all four, all at next open (sells placed first). qty_i =
  floor(w_i * 0.98 * ctx.portfolio_value / close_t) (2% buffer). qty 0 = no order.
- Max positions 4. No stop, target, ranking, counters or partial resizing.

## 4. Parameters
- Window 60 (conventional), monthly (conventional). Asset list fixed (conventional four asset classes). Tunable: 1.

## 5. Fills
Next open (default).

## 6. Pre-registered pass bar (fixed now; 38th idea in this lab)
Run build first; stop if it fails. PF = profit factor.
1. Build: PF >= 1.3 and Trades >= 30.
2. Unseen: PF >= 1.2 and NetPnL > 0.
3. slip2: PF >= 1.2.
4. strict and delay1m: PF > 0.8 * build PF.
5. Without best trade, build AND unseen separately: drop the one trades.csv row with the highest (P&L - Fees); PF of the
   remaining rows >= 1.1.
6. vs SPY, build AND unseen separately (stats.json): CAGR > BenchCAGR, OR (|MaxDDPct| <= 0.6 * |BenchMaxDD| AND
   CAGR >= 0.7 * BenchCAGR).

Expected: 48 trade rows a year (monthly re-buys; there is no real signal, so the rows are not independent bets).

## 7. Known risks
- Likely fails gate 6 on return, especially in the unseen period (commodities fell hard 2011-2015).
- 2022: stocks and bonds fell together.
- It is an allocation, not a timing edge; PF says little.
- Gold's and bonds' histories were known when the list was chosen.
