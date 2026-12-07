# 0067 — Cross-asset momentum: hold a sector only if both its own past year and Treasuries' past year were positive

## 1. Thesis & mechanism
Capital moves slowly between bonds and stocks: after bonds have rallied (falling yields), money and cheaper financing reach
equities with a delay (Pitkajarvi, Suominen & Vaittinen 2020, "Cross-asset signals and time series momentum"). Equity trend
signals confirmed by bond momentum were stronger in their sample than trend alone. We apply a long-only version to 14 sector
and industry ETFs in equal sleeves. DESIGNED AFTER SEEING 0023, 0052 and 0057, and knowing that bonds fell in 2022. Weak
chance: it holds no stocks whenever bond momentum is negative.

## 2. Symbols, timeframe, benchmark
`symbols` order: SPY (calendar and benchmark, never traded), XLK, XLF, XLE, XLV, XLI, XLY, XLP, XLU, XLB, SMH, XBI, KRE, XHB,
IYT, IEF (signal only). Daily (1Day). Benchmark SPY. warmup_bars = 0.

## 3. Exact rules
- Act only on "complete bars": bars where all 16 symbols have a bar. Otherwise do nothing and change no state.
- All orders are market-on-close.
- Signal bar: the first complete bar of the test, and every complete bar whose calendar month differs from the previous
  complete bar's month.
- For any symbol X: c = ctx.closes(X, 254); valid only if len(c) = 254; R(X) = c[-2] / c[0] - 1 (252-day return ending the
  previous bar).
- A sector ETF is eligible if R(it) and R(IEF) are both valid and both > 0.
- Exits: on a signal bar, sell all of every held sector that is not eligible.
- Entries: then, for each eligible sector not held, in list order: T = ctx.portfolio_value / 14;
  qty = floor(min(T, 0.998 * ctx.cash) / close_t), using ctx.cash after earlier orders on this bar. Skip if qty <= 0.
- Held eligible sectors are not resized. Unused sleeves are cash (no fallback holding, including on the first call).
- Max positions 14. No stop, target or ranking beyond list order.

## 4. Parameters
Lookback 252 days (conventional), threshold 0 (conventional), 14 equal sleeves (arbitrary). Tunable numbers: 1.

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

Expected: about 20-35 trade rows a year (they cluster when the bond signal flips).

## 7. Known risks
- One bond signal moves all 14 sleeves together, so rows are far from independent; the real number of decisions is small.
- The engine pays no interest on cash, which understates this strategy.
- Likely to miss the 70% return floor, as 0023 did.
- The first months of the unseen period are all cash because 254 bars are needed.
- Multiple testing: 58 ideas were tried before this batch of 10 (68 with it).
