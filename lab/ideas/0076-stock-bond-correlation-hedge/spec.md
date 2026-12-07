# 0076 — Stock-bond correlation regime: bonds hedge only when they have been moving against stocks

## 1. Thesis & mechanism
Treasuries hedge equities only when the dominant shock is growth (stocks down, yields down, bonds up: negative correlation).
When inflation or rates dominate (2022), stocks and bonds fall together and the hedge fails. The 126-day correlation of SPY
and TLT is a slow-moving regime marker. Hold 70% SPY plus a 30% sleeve that is TLT in the negative-correlation regime and
cash in the positive one. This is not a return rotation: it tests whether the hedge sleeve can be made reliable. It is unlike
0036 (inverse vol weights) and 0052/0040 (leveraged balanced mixes) because the signal is the correlation itself.
Hindsight warning: the build period contains 2022, the textbook positive-correlation year.

## 2. Symbols, timeframe, benchmark
`symbols` order: SPY, TLT. Daily (1Day). Benchmark SPY. warmup_bars = 0. Daily bars close at 3:00 pm CT.

## 3. Exact rules
- Act only on complete bars (both symbols have a bar). All orders market-on-close; signals use only bars before the current bar.
- Signal bar: the first complete bar of the test, and every complete bar whose calendar month differs from the previous
  complete bar's month.
- h = ctx.history(sym, 128) for SPY and TLT; valid only with 128 bars. Drop the current bar, leaving 127 closes, giving 126
  daily simple returns each. corr = Pearson correlation of the two return series. If invalid, do nothing.
- Regime NEG if corr < 0, else POS.
- Full reset on the first signal bar of the test and the first signal bar of January, April, July and October: sell every
  holding; V = ctx.cash after sells; buy SPY qty = floor(0.70 * 0.998 * V / close); if NEG also buy TLT qty =
  floor(0.30 * 0.998 * V / close). In POS the 30% stays cash.
- Other signal bars, only if the regime differs from the one at the previous signal bar: NEG -> POS: sell all TLT.
  POS -> NEG: buy TLT with qty = floor(min(0.30 * ctx.portfolio_value, 0.998 * ctx.cash) / close).
- No other trading (no resizing; weights drift between resets). Max positions 2. No stop or target.

## 4. Parameters
Window 126 days (conventional half-year), threshold 0 (natural), 70/30 split (arbitrary), quarterly reset (arbitrary),
0.998 buffer. Tunable numbers: 2.

## 5. Fills
Market-on-close, signal lagged one bar (no look-ahead; sized at the fill price).

## 6. Pre-registered pass bar (fixed now)
Run build first; stop if it fails. PF = profit factor.
1. Build: PF >= 1.3 and Trades >= 30.
2. Unseen: PF >= 1.2 and NetPnL > 0.
3. slip2: PF >= 1.2.
4. strict and delay1m: PF > 0.8 * build PF.
5. Without best trade, build AND unseen separately: PF of the rest >= 1.1.
6. vs SPY, build AND unseen separately: CAGR >= BenchCAGR + 0.005, OR (|MaxDDPct| <= 0.6 * |BenchMaxDD| AND CAGR >= 0.7 * BenchCAGR).
7. vs always-hedged mix CM = 70% SPY / 30% TLT rebalanced at the close of the first date and the first date of each month
   (cost 0.0005 * sum|target - current|, no interest, start 100000, 0.0005 of holdings deducted at the end; data from
   lab/data/1Day with rows after 2022-12-31 deleted; periods build 2017-01-01..2022-12-31, unseen 2010-11-01..2016-12-31;
   standalone script): strategy CAGR >= CM CAGR + 0.005 in build, and >= CM CAGR - 0.002 in unseen (the switch must not
   cost anything when correlations were negative).
8. Drawdown cap, build AND unseen: |MaxDDPct| <= 0.8 * |BenchMaxDD|.

Expected: 6-12 rows a year. Chance vs SPY is low: 70% equity trails SPY's return and cannot cut the drop by 40%.

## 7. Known risks
- Gate 6 is probably failed by construction; the real value is the CM comparison, which rests mostly on 2022.
- Correlation flips slowly, so the switch comes after the first leg of losses.
- Author knows 2022. Few independent regime episodes (about 2 in 12 years).
- Multiple testing: 74 ideas (75 journal rows) were tried before this batch of 12.
