# 0066 — Dollar cycle: emerging markets while the dollar is falling, SPY while it is rising

## 1. Thesis & mechanism
A weaker dollar loosens financial conditions for emerging-market borrowers who owe in dollars and draws in global capital,
while a stronger dollar forces deleveraging (Bruno & Shin 2015 on the global dollar cycle). Fund flows follow with a lag. We
hold EEM when the dollar fell over the past month and SPY when it rose. HINDSIGHT: the author knows US stocks beat emerging
markets over most of the test years.

## 2. Symbols, timeframe, benchmark
`symbols` order: SPY, EEM, UUP (signal only). Daily (1Day). Benchmark SPY. warmup_bars = 0.

## 3. Exact rules
- Act only on "complete bars": bars where all 3 symbols have a bar. Otherwise do nothing and change no state.
- All orders are market-on-close.
- Signal bar: the first complete bar of the test, and every complete bar whose ISO (year, week) differs from the previous
  complete bar's.
- c = ctx.closes("UUP", 23). If len(c) = 23: m = c[-2] / c[0] - 1 (21-day return ending the previous bar);
  wanted = EEM if m < 0, else SPY (m = 0 gives SPY). If len(c) < 23: wanted = SPY.
- On a signal bar, if wanted differs from the held symbol (or nothing is held): sell all of the held symbol, then buy
  qty = floor(0.998 * ctx.cash / close_t of wanted), measured after the sell. Skip if qty = 0.
- If wanted is already held, do nothing (no resizing). Max positions 1. No stop, target or ranking.

## 4. Parameters
Lookback 21 days (conventional), threshold 0 (conventional), weekly (conventional). Tunable numbers: 1.

## 5. Fills
Market-on-close with the signal lagged one bar. Justification: no look-ahead, and sizing at the fill price.

## 6. Pre-registered pass bar (fixed now)
Run build first; stop if it fails. PF = profit factor. "Overlay rows" = rows with symbol EEM.
1. Build: PF >= 1.3 and Trades >= 30.
2. Unseen: PF >= 1.2, NetPnL > 0 and Trades >= 30.
3. slip2: PF >= 1.2.
4. strict and delay1m: PF > 0.8 * build PF.
5. Without best trade, build AND unseen separately: drop the one row with the highest (P&L - Fees); PF of the rest >= 1.1.
6. vs SPY, build AND unseen separately (stats.json): CAGR >= BenchCAGR + 0.005 (stricter than default), OR
   (|MaxDDPct| <= 0.6 * |BenchMaxDD| AND CAGR >= 0.7 * BenchCAGR).
Extra (stricter):
7. EEM rows only: PF >= 1.2 in build AND unseen.

Expected: about 10-16 switches a year.

## 7. Known risks
- Most of the dollar/EM relation is same-day, not predictive.
- The dollar signal flips often around zero (whipsaw).
- SPY rows make PF mostly US market drift; gate 7 isolates the EEM leg.
- Different from 0048/0033 (country reversal): one currency signal and one EM fund.
- Multiple testing: 58 ideas were tried before this batch of 10 (68 with it).
