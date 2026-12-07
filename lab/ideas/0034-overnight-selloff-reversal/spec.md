# 0034 — Overnight reversal after a weak close (buy index ETFs at the close, sell next open)

## 1. Thesis & mechanism
When the day ends on heavy selling, liquidity providers take on inventory into the close and demand a price discount,
which tends to be recovered overnight as European trading absorbs it (Boyarchenko, Larsen, Whelan 2023, "The overnight
drift"; the paper studies futures, so ETFs are an approximation). Designed after seeing earlier lab results: it is a
cousin of the oversold bounce (0013, 0018). The new angle is a one-night hold and a close-location trigger.

## 2. Symbols, timeframe, benchmark
`symbols` order: SPY, QQQ, IWM, DIA, MDY. All saved. Daily (1Day). Benchmark SPY. warmup_bars = 5.

## 3. Exact rules
- A symbol is eligible on t if it has a bar at t, at least 2 bars, no position and no pending order. If SPY has no bar at
  t, do nothing.
- IBS = (close - low) / (high - low) of bar t. If high == low: no signal.
- Signal: IBS <= 0.2 AND close_t < close_(t-1).
- Entry: buy at this bar's close. qty = floor(0.98 * ctx.portfolio_value / 5 / close_t) (2% buffer), with
  ctx.portfolio_value read once before the first order of the bar.
- Exit: immediately after each buy, place a sell of the same qty at next open. No other exit.
- Max positions 5 (all symbols can fire; no ranking needed). No stop, target or counters. A symbol can signal again on
  the day it was sold at the open.

## 4. Parameters
- IBS threshold 0.2 (conventional). Hold = one night (structural). Tunable numbers: 1.

## 5. Fills
Entry market-on-close, exit next open. Justification: the trade is the close-to-open move itself; IBS and the sign of the
day are computable a few minutes before the close (order about 2:50 pm CT), with some error near the threshold.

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

Expected: about 150-220 trade rows a year (about 40-60 independent nights).

## 7. Known risks
- Costs: 10 bps round trip (20 in slip2) is the same order as the likely edge.
- Weak chance against gate 6 (invested a small fraction of the time, no interest on cash).
- Adjusted daily high/low and the 4:00 pm ET print are not exactly what a trader sees before the close.
- Crash gaps overnight.
