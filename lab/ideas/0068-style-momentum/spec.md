# 0068 — Style momentum: hold the 2 best of 6 Russell style boxes by last month's return

## 1. Thesis & mechanism
Many investors allocate by style (growth/value, large/mid/small) and chase the styles that just did well, so flows into a
style persist for a while (Barberis & Shleifer 2003 on style investing; Teo & Woo 2004 on style-level return continuation).
Each month we hold the two best of six style ETFs over the past 21 days. Cousin of the rotation ideas 0020/0026/0058: the new
elements are the style universe and the one-month horizon. The author knows large growth led much of the test period.

## 2. Symbols, timeframe, benchmark
`symbols` order: SPY, IWF, IWD, IWP, IWS, IWO, IWN. Daily (1Day). Benchmark SPY. warmup_bars = 0. The last six are "the style
list"; all six are not yet in lab/data and must be downloaded.

## 3. Exact rules
- Act only on "complete bars": bars where all 7 symbols have a bar. Otherwise do nothing and change no state.
- All orders are market-on-close.
- Signal bar: the first complete bar of the test, and every complete bar whose calendar month differs from the previous
  complete bar's month.
- For each style ETF: c = ctx.closes(sym, 23); valid only if len(c) = 23; score = c[-2] / c[0] - 1.
- If all six are valid: wanted = the 2 highest scores (sign ignored); ties go to the earlier symbol in the list. Otherwise:
  wanted = {SPY}.
- Full reset on the first signal bar of the test and the first signal bar of each calendar year: sell every holding, then buy
  every wanted symbol.
- Other signal bars: sell held symbols not in wanted; keep held wanted symbols (no resizing); buy wanted symbols not held.
- Buy quantity (every buy, including first call and SPY fallback): after all sells on that bar,
  B = 0.998 * ctx.cash / (number of symbols to buy on this bar), measured once; qty = floor(B / close_t). Buy in rank order.
  Skip if qty = 0.
- Max positions 2 (1 in the fallback). No stop or target.

## 4. Parameters
Lookback 21 days (conventional), 2 holdings (arbitrary), monthly (conventional), annual reset (conventional).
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

Expected: about 12-20 trade rows a year.

## 7. Known risks
- Style boxes are highly correlated; the choice may be noise and the result close to SPY minus costs.
- The edge may rest entirely on the 2020-2021 growth/value swings.
- PF of an always-invested rotation is mostly market drift; gate 6 matters.
- Multiple testing: 58 ideas were tried before this batch of 10 (68 with it).
