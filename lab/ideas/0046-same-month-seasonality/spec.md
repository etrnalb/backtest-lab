# 0046 — Same-calendar-month seasonality across ETFs (own the 5 that did best in this month in past years)

## 1. Thesis & mechanism
Some flows and risks recur on an annual clock (reporting, tax dates, commodity demand, sector news cycles), so an asset's
return in a given calendar month tends to repeat (Heston & Sadka 2008; Keloharju, Linnainmaa, Nyberg 2016, who find it
across country indexes and commodities too). It ignores recent momentum, so it is a different rank from 0020 and 0026.

## 2. Symbols, timeframe, benchmark
`symbols` order: SPY, XLK, XLF, XLE, XLV, XLI, XLY, XLP, XLU, XLB, SMH, XBI, KRE, XHB, IYT, EFA, EEM, EWJ, FXI, EWZ,
EWG, EWU, EWA, EWH, EWY, EWT, EWC, GLD, SLV, DBC, TLT. SPY = calendar/benchmark only (30 tradable). All saved.
Daily (1Day). Benchmark SPY. warmup_bars = 400.

## 3. Exact rules
- If SPY has no bar at t: do nothing.
- Signal bar: the first on_bar call of the test with a SPY bar, and every SPY bar whose calendar month differs from the
  previous SPY bar's.
- On a signal bar, if any order is pending or any held ETF has no bar at t: skip this month.
- Let Y, M = year and month of t. For each ETF use history(sym, 1600). R(y, M) = close of its last bar in (y, M) / close
  of its last bar in the preceding calendar month - 1, defined only if both months have a bar in the history.
- score = arithmetic mean of the defined R(y, M) for y = Y-1 down to Y-5. Eligible: bar at t and at least 2 defined
  values.
- If fewer than 15 ETFs are eligible: do nothing (keep any holdings). Rank by score, highest first; tie: ticker
  alphabetical. Target = top 5.
- Held and not in target: sell all at next open. Held and in target: keep untouched. Sells placed before buys.
- Sizing (cash safety, 10% buffer): PV = ctx.portfolio_value; P = ctx.cash + sum of qty * close_t over positions sold on
  this bar; S = 0.90 * P. For each target not held, in rank order: qty = floor(max(0, min(0.90 * PV / 5, S)) / close_t);
  S = S - qty * close_t. qty 0 = no order.
- Max positions 5. No stop, target or trims.

## 4. Parameters
- Up to 5 past years (arbitrary), at least 2 (arbitrary), 5 holdings (arbitrary). Tunable numbers: 3.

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

Expected: about 45 trade rows a year once trading.

## 7. Known risks
- Only 2-5 past observations per rank; the score is very noisy.
- The unseen period has idle time at the start (data begins 2010), which counts against CAGR in gate 6. Accepted.
- Commodity and international ETFs lagged SPY badly in both periods.
