# 0039 — 12-1 month momentum on S&P 100 stocks (hold the 10 strongest, monthly)

## 1. Thesis & mechanism
Investors under-react to news and then chase it, and fund inflows keep buying recent winners, so relative strength over
the past year (skipping the last month, which tends to reverse) persists (Jegadeesh & Titman 1993). Designed after seeing
earlier lab results: 0020 and 0026 ranked ETFs; the new angle is the classic 12-1 rank on single stocks.
SURVIVORSHIP BIAS: the universe is today's S&P 100, and momentum picks exactly the names that later became large.
Results are strongly optimistic.

## 2. Symbols, timeframe, benchmark
`symbols` order: SPY first (calendar/benchmark, never traded), then the tickers of lab/universes/sp100.txt in file order
with BK replaced by BNY (101 tickers), hardcoded (no file reads). All saved. Daily (1Day). Benchmark SPY.
warmup_bars = 253.

## 3. Exact rules
- If SPY has no bar at t: do nothing.
- Signal bar: the first on_bar call of the test with a SPY bar, and every SPY bar whose calendar month differs from the
  previous SPY bar's. Nothing happens on other bars.
- On a signal bar, if any order is pending or any held stock has no bar at t: skip this month.
- Eligible: has a bar at t and at least 253 of its own bars up to and including t.
- mom = close 21 bars before t / close 252 bars before t - 1 (own bars; with c = closes(sym, 253): c[-22] / c[0] - 1).
- If fewer than 50 stocks are eligible: skip. Rank by mom, highest first; tie: ticker alphabetical. Target = top 10.
- Held stock not in target: sell all at next open. Held stock in target: keep untouched (no resizing). Place all sells
  before any buy.
- Sizing (cash safety, 12% buffer): PV = ctx.portfolio_value. P = ctx.cash + sum of qty * close_t over positions sold on
  this bar. S = 0.88 * P. For each target not held, in rank order: qty = floor(max(0, min(0.88 * PV / 10, S)) / close_t);
  S = S - qty * close_t. qty 0 = no order.
- Max positions 10. No stop, target or trims.

## 4. Parameters
- Lookback 252 (conventional), skip 21 (conventional), 10 holdings (arbitrary). Buffer 12% (safety). Tunable numbers: 3.

## 5. Fills
Next open (default).

## 6. Pre-registered pass bar (fixed now)
Run build first; stop if it fails. PF = profit factor.
1. Build: PF >= 1.3 and Trades >= 30.
2. Unseen: PF >= 1.2 and NetPnL > 0.
3. slip2: PF >= 1.2.
4. strict and delay1m: PF > 0.8 * build PF.
5. Without best trade, build AND unseen separately: drop the one trades.csv row with the highest (P&L - Fees); PF of the
   remaining rows >= 1.1.
6. vs SPY, build AND unseen separately (stats.json): CAGR > BenchCAGR, OR (|MaxDDPct| <= 0.6 * |BenchMaxDD| AND
   CAGR >= 0.7 * BenchCAGR).
7. EXTRA (survivorship haircut), build AND unseen separately: if gate 6 is met only by the return route, CAGR must be
   >= BenchCAGR + 0.05.

Expected: about 30-60 trade rows a year.

## 7. Known risks
- Survivorship is severe here; even +5% a year over SPY may be nothing but the stock list. The skeptic should compare
  with holding the whole list equal-weighted.
- Momentum crashes (2020 rebound, 2022 rotation).
- Winners held for years become large positions and one end-of-test row; check the without-best gate.
- GOOG and GOOGL can both be held (same company).
