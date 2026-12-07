# 0048 — Long-term reversal across country ETFs (own the 5 worst 3-year performers)

## 1. Thesis & mechanism
Investors extrapolate several bad years too far and withdraw money from a country; as conditions normalize, its market
mean-reverts relative to others (De Bondt & Thaler 1985; Balvers, Wu, Gilliland 2000 for national indexes). It is a
slow value-like effect. Weak candidate: designed knowing that US stocks beat most foreign markets in the test years, so
passing the SPY gate is very unlikely.

## 2. Symbols, timeframe, benchmark
`symbols` order: SPY, EWA, EWC, EWD, EWG, EWH, EWI, EWJ, EWL, EWN, EWP, EWQ, EWS, EWT, EWU, EWW, EWY, EWZ, FXI.
SPY = calendar/benchmark only. Not yet saved: EWD, EWI, EWL, EWN, EWP, EWQ, EWS, EWW. Daily (1Day). Benchmark SPY.
warmup_bars = 757.

## 3. Exact rules
- If SPY has no bar at t: do nothing.
- Signal bar: the first on_bar call of the test with a SPY bar, and every SPY bar whose calendar month differs from the
  previous SPY bar's.
- On a signal bar, if any order is pending or any held ETF has no bar at t: skip this month.
- Eligible: bar at t and at least 757 own bars. ret = close_t / close 756 bars before t - 1.
- If fewer than 12 are eligible: skip. Rank by ret, LOWEST first; tie: ticker alphabetical. Target = first 5.
- Full monthly refresh: sell all held at next open, then (placed after the sells) buy the 5 targets at next open.
- Sizing (cash safety, 10% buffer): P = ctx.cash + sum of qty * close_t over positions sold on this bar;
  qty = floor(0.90 * P / 5 / close_t) per target. qty 0 = no order.
- Max positions 5. No stop, target or partial resizing.

## 4. Parameters
- Lookback 756 days (conventional 3 years), 5 holdings (arbitrary). Tunable numbers: 2.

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

Expected: 60 trade rows a year (monthly re-buys; far fewer real changes).

## 7. Known risks
- The 3-year warm-up leaves the unseen period trading only from about 2013, and the idle time counts in gate 6. Accepted.
- Value traps; strong dollar. Several of these ETFs trade thinly, so 5 bps may be too kind.
- Monthly rows are not independent bets.
