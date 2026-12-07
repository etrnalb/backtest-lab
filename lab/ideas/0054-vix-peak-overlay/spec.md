# 0054 — SPY core, switch to SSO (2x) for 10 days after a volatility spike has peaked

## 1. Thesis & mechanism
When volatility jumps, volatility-targeting funds, risk-parity books and margin-constrained traders must cut exposure. Once
volatility starts to fall that forced selling ends and they buy back gradually, while those providing liquidity earn a
raised premium (Nagel 2012; Moreira & Muir discuss the flows). VIX short-term futures (VIXY) serve as the fear gauge. Same
broad family as 0049 (buy fear), but the trigger is volatility, there is no price or trend filter, and the horizon is two
weeks. DESIGNED AFTER SEEING 0013 and 0030, with knowledge of the 2018 and 2020 spikes.

## 2. Symbols, timeframe, benchmark
`symbols` order: SPY, SSO, VIXY (signal only, never traded). Daily (1Day). Benchmark SPY. warmup_bars = 0. VIXY begins in
January 2011; until it has enough bars the strategy simply holds SPY.

## 3. Exact rules
- Act only on bars where both SPY and SSO have a bar. All orders are market-on-close.
- ENTRY can be true only if VIXY has a bar at t and at least 30 VIXY bars before t; otherwise ENTRY is false.
- s = the previous VIXY bar (t-1).
- spike(d) is true if VIXY close_d > 1.15 * mean of the 20 VIXY closes ending at d.
- ENTRY: spike(d) is true for at least one d among the 10 VIXY bars ending at s, with d dated after the last overlay exit
  bar (any d if there has been no exit yet), AND VIXY close_s < mean of the 5 VIXY closes ending at s.
- First call: if ENTRY buy SSO, else buy SPY.
- Holding SPY and ENTRY: sell all SPY, then buy SSO.
- EXIT: on the 10th SPY bar after the SSO entry bar, sell all SSO, then buy SPY. No re-entry on that bar.
- ENTRY while in SSO is ignored (the holding period is not extended). No stop or target.
- Sizing: after the sell has filled, qty = floor(0.998 * ctx.cash / close_t of the symbol being bought).
- Max positions 1.

## 4. Parameters
Spike ratio 1.15 (arbitrary), average 20 (conventional), calm average 5 (conventional), hold 10 days (arbitrary). The
10-bar memory of a spike and the 30-bar minimum history are arbitrary. Tunable numbers: 4 (spike ratio, hold, 20, 5).

## 5. Fills
Market-on-close with the signal lagged one bar. Justification: no look-ahead, and sizing at the fill price.

## 6. Pre-registered pass bar (fixed now)
Run build first; stop if it fails. PF = profit factor. "Overlay rows" = rows with symbol SSO. "Row return" =
(P&L - Fees) / (Entry Price * Quantity).
1. Build: PF >= 1.3 and Trades >= 30.
2. Unseen: PF >= 1.2 and NetPnL > 0.
3. slip2: PF >= 1.2.
4. strict and delay1m: PF > 0.8 * build PF.
5. Without best trade, build AND unseen separately: drop the one row with the highest (P&L - Fees); PF of the rest >= 1.1.
6. vs SPY, build AND unseen separately (stats.json): CAGR >= BenchCAGR + 0.010 (stricter than default), OR
   (|MaxDDPct| <= 0.6 * |BenchMaxDD| AND CAGR >= 0.7 * BenchCAGR).
Extra (stricter):
7. Overlay rows only: PF >= 1.3 in build, >= 1.2 in unseen and in slip2.
8. Overlay rows: mean row return >= +1.20% in build AND unseen.
9. At least 20 overlay rows in build.
10. MaxDDPct >= -0.45 in build AND unseen.

Expected: about 4-8 episodes a year (8-16 rows a year).

## 7. Known risks
- A first peak inside a bigger crash (early March 2020, 2022) puts 2x exposure into a fall.
- Few episodes; a handful of rebounds can carry everything.
- VIXY decays steadily, which makes a rise above its own average harder; the threshold is not calibrated.
- May fire too rarely and fail the count gate.
- Multiple testing: 48 ideas were tried before this batch of 10; 0049 and 0054 are correlated tries.
