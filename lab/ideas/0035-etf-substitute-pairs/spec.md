# 0035 — Substitute-ETF pairs (market-neutral mean reversion of six related pairs)

## 1. Thesis & mechanism
Closely linked assets share fundamentals; one-sided flows (rebalancing, redemptions, sentiment) push one away from the
other, and arbitrageurs with limited capital close the gap over weeks (Gatev, Goetzmann, Rouwenhorst 2006).
Designed after seeing earlier lab results (long-only ideas passed PF through market drift; this removes drift).

## 2. Symbols, timeframe, benchmark
Pairs (A,B): (EWA,EWC), (GLD,SLV), (XLP,XLU), (XLI,IYT), (XLF,KRE), (XLK,SMH). `symbols` order: SPY, EWA, EWC, GLD, SLV,
XLP, XLU, XLI, IYT, XLF, KRE, XLK, SMH. SPY is never traded. EWA and EWC are not yet saved. Daily (1Day). Benchmark SPY.
warmup_bars = 65.

## 3. Exact rules
- If SPY has no bar at t: do nothing. A pair is processed only if both legs have a bar at t, their last 60 bars have
  identical dates, and neither has a pending order. Otherwise its counters do not advance.
- x = ln(close A / close B) for each of the 60 bars ending at t. z = (x_t - mean) / population standard deviation. sd = 0:
  skip.
- Entry (pair flat and not blocked): z <= -2: buy A, short B. z >= +2: short A, buy B. Next open. Set age = 0.
- While held: age += 1 on each processed bar after the signal bar (fill bar is age 1). Exit both legs at next open if
  (long A and z >= 0) or (short A and z <= 0) or age >= 20.
- If the exit was caused only by age (z condition false), set blocked; clear it on the first processed bar with |z| < 2.
  A cleared pair may enter only from the following bar. No re-entry on the exit bar. A z-score exit does not block.
- Sizing: each leg qty = floor(0.98 * ctx.portfolio_value / 12 / close_t) (gross at most 98% at entry; 2% buffer). If
  either leg's qty is 0, open neither.
- Max 6 pairs (12 positions), one slot per pair, so no ranking. New signals while a pair is held are ignored. No stop or
  target orders; no resizing.

## 4. Parameters
- Window 60 (conventional), entry 2 sd (conventional), exit 0 (conventional), max hold 20 (arbitrary). Tunable: 4.
  Pair list fixed by economic link (arbitrary).

## 5. Fills
Next open (default).

## 6. Pre-registered pass bar (fixed now; 38th idea in this lab)
Run build first; stop if it fails. PF = profit factor.
1. Build: PF >= 1.3 and Trades >= 30.
2. Unseen: PF >= 1.2 and NetPnL > 0.
3. slip2: PF >= 1.2.
4. strict and delay1m: PF > 0.8 * build PF.
5. Without best trade, build AND unseen separately: drop the one trades.csv row with the highest (P&L - Fees); PF of the
   remaining rows >= 1.1.
6. vs SPY, build AND unseen separately (stats.json): CAGR > BenchCAGR, OR (|MaxDDPct| <= 0.6 * |BenchMaxDD| AND
   CAGR >= 0.7 * BenchCAGR).
7. EXTRA (pair level), build AND unseen separately: sum (P&L - Fees) of the two legs of a pair sharing an Entry Time = one
   pair trade; PF of pair trades >= 1.2.

Expected: about 20-35 pair trades (40-70 rows) a year.

## 7. Known risks
- Very weak chance against gate 6: neutral books earn a few percent and cash pays nothing.
- Pairs can diverge for good (SMH vs XLK, KRE vs XLF in 2023-type stress).
- Borrow fees are not modelled; leg weights drift after entry.
- Pairs were chosen knowing how these assets are related today.
