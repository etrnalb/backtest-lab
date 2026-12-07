# 0056 — Correlation-spike gate: leave SPY for IEF when sectors suddenly move together

## 1. Thesis & mechanism
When investors sell the whole market at once (index and ETF redemptions, de-risking), sector correlations jump and the
market is fragile: more selling tends to follow and diversification stops working (Kritzman et al. 2011, "absorption
ratio"; Pollet & Wilson 2010 on average correlation). Stepping into Treasuries until correlation normalizes aims at a much
smaller drawdown with most of the return. Unlike 0022 and 0028 (rejected risk gates using credit and utilities prices),
the signal is co-movement, not direction. DESIGNED AFTER SEEING those rejections.

## 2. Symbols, timeframe, benchmark
`symbols` order: SPY, IEF, XLK, XLF, XLE, XLV, XLI, XLY, XLP, XLU, XLB. The nine sector ETFs are signals only. Daily (1Day).
Benchmark SPY. warmup_bars = 202.

## 3. Exact rules
- Act only on bars where all 11 symbols have a bar. All orders are market-on-close.
- Signal bar: the first call of the test, and every SPY bar whose ISO (year, week) differs from the previous SPY bar's.
- Returns are daily close-to-close, data through the previous bar s = t-1.
- C20 = mean of the 36 pairwise Pearson correlations among the nine sectors over the last 20 returns ending at s.
  C200 = the same over the last 200 returns ending at s. D = C20 - C200.
- First call: hold IEF if D > 0.10, else SPY.
- Holding SPY and D > 0.10: sell all SPY, buy IEF.
- Holding IEF and D < 0.00: sell all IEF, buy SPY. Otherwise keep.
- Sizing: after the sell has filled, qty = floor(0.998 * ctx.cash / close_t).
- Max positions 1. No stop or target.

## 4. Parameters
Short window 20 (conventional), long window 200 (conventional), exit threshold +0.10 (arbitrary), re-entry threshold 0.00
(arbitrary). Tunable numbers: 4.

## 5. Fills
Market-on-close with the signal lagged one bar. Justification: no look-ahead, and sizing at the fill price.

## 6. Pre-registered pass bar (fixed now)
Run build first; stop if it fails. PF = profit factor.
1. Build: PF >= 1.3 and Trades >= 30.
2. Unseen: PF >= 1.2 and NetPnL > 0.
3. slip2: PF >= 1.2.
4. strict and delay1m: PF > 0.8 * build PF.
5. Without best trade, build AND unseen separately: drop the one row with the highest (P&L - Fees); PF of the rest >= 1.1.
6. vs SPY, build AND unseen separately (stats.json): CAGR >= BenchCAGR + 0.005 (stricter than default), OR
   (|MaxDDPct| <= 0.6 * |BenchMaxDD| AND CAGR >= 0.7 * BenchCAGR).
Extra (stricter):
7. The strategy's worst drop is smaller than SPY's (|MaxDDPct| < |BenchMaxDD|) in build AND unseen.

Expected: about 6-10 trade rows a year (below the 20 preferred; gate 1 may fail on count).

## 7. Known risks
- Correlation often jumps after the fall has already happened, so it sells low and re-enters late.
- Treasuries fell with stocks in 2022.
- PF of SPY rows is mostly drift.
- Few switches; results rest on 2018, 2020 and 2022.
- Multiple testing: 48 ideas were tried before this batch of 10.
