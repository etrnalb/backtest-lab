# 0063 — Anti-lottery sectors: hold the 4 sector/industry ETFs with the most negative return skew

## 1. Thesis & mechanism
Investors overpay for lottery-like payoffs (positive skew) and demand a premium to hold assets that crash (Barberis & Huang
2008; Amaya et al. 2015 find realized skewness predicts returns negatively). Each month we hold the four sector or industry
ETFs whose daily returns over the past year had the lowest skew. DESIGNED AFTER SEEING 0032 (low volatility, which matched
SPY); the measure here is the third moment, not volatility.

## 2. Symbols, timeframe, benchmark
`symbols` order: SPY, XLK, XLF, XLE, XLV, XLI, XLY, XLP, XLU, XLB, SMH, XBI, KRE, XHB, IYT. Daily (1Day). Benchmark SPY.
warmup_bars = 0. The last 14 symbols are "the sector list".

## 3. Exact rules
- Act only on "complete bars": bars where all 15 symbols have a bar. Otherwise do nothing and change no state.
- All orders are market-on-close.
- Signal bar: the first complete bar of the test, and every complete bar whose calendar month differs from the previous
  complete bar's month.
- For each sector ETF: c = ctx.closes(sym, 254). Valid only if len(c) = 254. Use x = c[:-1] (253 closes ending the previous
  bar); r_i = x[i] / x[i-1] - 1 (252 returns); m = mean(r); m2 = mean((r - m)^2); m3 = mean((r - m)^3);
  skew = m3 / m2^1.5.
- If all 14 are valid: wanted = the 4 with the lowest skew; ties go to the earlier symbol in the list. Otherwise:
  wanted = {SPY}.
- Full reset on the first signal bar of the test and the first signal bar of each calendar year: sell every holding, then buy
  every wanted symbol.
- Other signal bars: sell held symbols not in wanted; keep held wanted symbols (no resizing); buy wanted symbols not held.
- Buy quantity (every buy, including first call and SPY fallback): after all sells on that bar,
  B = 0.998 * ctx.cash / (number of symbols to buy on this bar), measured once; qty = floor(B / close_t). Buy in rank order
  (lowest skew first). Skip if qty = 0.
- Max positions 4 (1 in the fallback). No stop or target.

## 4. Parameters
Lookback 252 days (conventional), 4 holdings (arbitrary), monthly (conventional), annual reset (conventional).
Tunable numbers: 2.

## 5. Fills
Market-on-close with the signal lagged one bar. Justification: no look-ahead, and sizing at the fill price.

## 6. Pre-registered pass bar (fixed now)
Run build first; stop if it fails. PF = profit factor.
1. Build: PF >= 1.3 and Trades >= 30.
2. Unseen: PF >= 1.2, NetPnL > 0 and Trades >= 30.
3. slip2: PF >= 1.2.
4. strict and delay1m: PF > 0.8 * build PF.
5. Without best trade, build AND unseen separately: drop the one row with the highest (P&L - Fees); PF of the rest >= 1.1.
6. vs SPY, build AND unseen separately (stats.json): CAGR >= BenchCAGR + 0.005 (stricter than default), OR
   (|MaxDDPct| <= 0.6 * |BenchMaxDD| AND CAGR >= 0.7 * BenchCAGR).
No other extra gate.

Expected: about 15-25 trade rows a year.

## 7. Known risks
- The published effect is on single stocks; sector indexes diversify most idiosyncratic skew away.
- A 252-day skew is dominated by one or two days, so picks jump when a large day enters or leaves the window.
- The first about 3 months of the unseen period are the SPY fallback.
- PF of an always-invested rotation is mostly market drift; gate 6 matters.
- Multiple testing: 58 ideas were tried before this batch of 10 (68 with it).
