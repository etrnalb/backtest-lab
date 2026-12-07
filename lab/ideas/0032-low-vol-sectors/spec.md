# 0032 — Low-volatility sector selection (hold the 4 calmest sector/industry ETFs, monthly)

## 1. Thesis & mechanism
Investors who cannot or will not use leverage, and managers chasing a benchmark, overpay for high-beta assets, leaving
low-volatility assets with better return per unit of risk (Frazzini & Pedersen 2014; Baker, Bradley, Wurgler 2011).
The aim is a smaller drawdown with most of the market's return. Designed after seeing earlier lab results (0025 scaled
exposure by volatility; this selects assets and stays fully invested).

## 2. Symbols, timeframe, benchmark
`symbols` order: SPY, XLK, XLF, XLE, XLV, XLI, XLY, XLP, XLU, XLB, SMH, XBI, KRE, XHB, IYT. SPY is calendar/benchmark
only and is not a candidate. All saved. Daily (1Day). Benchmark SPY. warmup_bars = 65.

## 3. Exact rules
- Signal bar: the first call of the test, and every SPY bar whose calendar month differs from the previous SPY bar's.
- If on a signal bar any of the 15 symbols has no bar, or any order is pending: do nothing until the next signal bar.
- For each of the 14 candidates with at least 61 closes: vol = population standard deviation of its last 60 daily returns
  (ending at t). Select the 4 lowest; ties: alphabetical.
- Full monthly refresh: first sell every held position (all at next open), then buy all 4 selected (next open), even if a
  name was already held. Sell orders must be placed before buy orders.
- Sizing: budget = 0.98 * ctx.portfolio_value (2% buffer); qty = floor((budget / 4) / close_t). qty 0 = no order.
- Max positions 4. No stop, target, counters or partial resizing.

## 4. Parameters
- Volatility window 60 days (conventional), 4 names (arbitrary), monthly (conventional). Tunable numbers: 2.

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

Expected: 48 trade rows a year (the monthly re-buys are artificial; real name changes are perhaps 10 a year).

## 7. Known risks
- PF is mostly market drift; gate 6 carries the weight.
- Selection will be concentrated in XLP, XLU, XLV: a rate shock hurts them together.
- Low-vol fell nearly as hard as the market in March 2020, so the drawdown route is doubtful.
- Monthly full refresh pays extra slippage.
