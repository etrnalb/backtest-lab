# 0047 — Residual short-term reversal on S&P 100 stocks (buy last month's biggest market-adjusted losers, monthly)

## 1. Thesis & mechanism
Heavy selling of one stock for non-market reasons forces liquidity providers to take the other side, and they are paid by
a rebound over the next weeks. Removing the market component isolates that stock-specific pressure (Blitz, Huij,
Lansdorp, Verbeek 2013). Designed after seeing 0015 and 0021 (daily RSI dips and raw sector laggards failed); the new
angle is beta-adjusted, volatility-scaled monthly reversal. SURVIVORSHIP BIAS: severe for loser-buying.

## 2. Symbols, timeframe, benchmark
`symbols` order: SPY first (market factor/benchmark, never traded), then the tickers of lab/universes/sp100.txt in file
order with BK replaced by BNY (101 tickers), hardcoded. All saved. Daily (1Day). Benchmark SPY. warmup_bars = 253.

## 3. Exact rules
- If SPY has no bar at t: do nothing.
- Signal bar: the first on_bar call of the test with a SPY bar, and every SPY bar whose calendar month differs from the
  previous SPY bar's.
- On a signal bar, if any order is pending or any held stock has no bar at t: skip this month.
- Eligible: bar at t, and its last 253 bar dates equal SPY's last 253 bar dates.
- Over the 252 daily returns ending at t, fit stock = a + b * SPY by ordinary least squares. e_d = stock_d - a - b *
  SPY_d. score = (sum of the last 21 e_d) / (population standard deviation of all 252 e_d). Zero sd = ineligible.
- If fewer than 50 are eligible: skip. Rank by score, LOWEST first; tie: ticker alphabetical. Target = first 10.
- Held and not in target: sell all at next open. Held and in target: keep untouched. Sells placed before buys.
- Sizing (cash safety, 12% buffer): PV = ctx.portfolio_value; P = ctx.cash + sum of qty * close_t over positions sold on
  this bar; S = 0.88 * P. For each target not held, in rank order: qty = floor(max(0, min(0.88 * PV / 10, S)) / close_t);
  S = S - qty * close_t. qty 0 = no order.
- Max positions 10. No stop, target or trims.

## 4. Parameters
- Formation 21 days (conventional), regression window 252 (conventional), 10 holdings (arbitrary). Tunable numbers: 3.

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

Expected: about 90-110 trade rows a year.

## 7. Known risks
- Survivorship: every loser in this list eventually recovered enough to stay in the S&P 100.
- Reversal has weakened in large caps; losers after bad news keep drifting (the opposite of 0031's thesis).
- Deep drawdowns in crashes (2020). Monthly turnover is high.
