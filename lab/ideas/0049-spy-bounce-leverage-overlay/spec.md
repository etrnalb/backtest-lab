# 0049 — SPY core, switch to SSO (2x) during oversold bounces

## 1. Thesis & mechanism
After a sharp two-day drop inside an uptrend, forced and nervous sellers demand liquidity and those who supply it are paid
with a short rebound (Nagel 2012). The lab's one surviving edge (0013) is this bounce, but as a stand-alone strategy it
sits mostly in cash and cannot beat SPY. Here the capital stays in SPY at all times and doubles to 2x only during the bounce
window. DESIGNED AFTER SEEING 0013, 0014, 0016 and 0018: the signal numbers are 0013's, unchanged; the new angle is the
leverage overlay on an always-invested core, SPY only.

## 2. Symbols, timeframe, benchmark
`symbols` order: SPY, SSO. Daily (1Day). Benchmark SPY. warmup_bars = 200.

## 3. Exact rules
Evaluate only on bars where both SPY and SSO have a bar. All orders are market-on-close (`at="close"`).
- Signals use SPY data up to and including today's close:
  - RSI2 = Wilder RSI, period 2, computed on the last 60 SPY closes (seed = simple mean of the first 2 gains/losses).
  - SMA200 = mean of the last 200 closes; SMA5 = mean of the last 5 closes (both include today).
  - ENTRY condition: RSI2 < 10 AND close > SMA200. EXIT condition: close > SMA5.
- State = what is held: FLAT (nothing), CORE (SPY), OVERLAY (SSO).
- FLAT (first call): if ENTRY is true buy SSO, else buy SPY.
- CORE and ENTRY true: sell all SPY, then buy SSO.
- OVERLAY and EXIT true: sell all SSO, then buy SPY.
- At most one switch per bar. ENTRY while already in OVERLAY is ignored (no adding). No stop, no target, no time limit.
- Sizing: after the sell has filled, qty = floor(0.998 * ctx.cash / today's close of the symbol being bought).
- Max positions 1. No ranking needed.

## 4. Parameters
RSI period 2, threshold 10, trend average 200, exit average 5 (all conventional, copied from 0013); 2x ETF (arbitrary
choice of leverage). Tunable numbers: 4.

## 5. Fills
Market-on-close. Justification: the signal depends only on the price, which is known to within a few cents a few minutes
before the close; SPY and SSO closing auctions are deep; the edge is known to be partly overnight. Sizing at the fill price
also means cash can never go negative.

## 6. Pre-registered pass bar (fixed now)
Run build first; stop if it fails. PF = profit factor. "Overlay rows" = trades.csv rows with symbol SSO. "Row return" =
(P&L - Fees) / (Entry Price * Quantity).
1. Build: PF >= 1.3 and Trades >= 30.
2. Unseen: PF >= 1.2 and NetPnL > 0.
3. slip2: PF >= 1.2.
4. strict and delay1m: PF > 0.8 * build PF.
5. Without best trade, build AND unseen separately: drop the one row with the highest (P&L - Fees); PF of the rest >= 1.1.
6. vs SPY, build AND unseen separately (stats.json): CAGR >= BenchCAGR + 0.010 (stricter than default), OR
   (|MaxDDPct| <= 0.6 * |BenchMaxDD| AND CAGR >= 0.7 * BenchCAGR).
Extra (stricter), because core SPY rows make whole-book PF mostly market drift:
7. Overlay rows only: PF >= 1.3 in build, >= 1.2 in unseen and in slip2.
8. Overlay rows: mean row return >= +0.40% in build AND unseen.
9. At least 30 overlay rows in build.
10. slip2: CAGR > BenchCAGR.
11. MaxDDPct >= -0.45 in build AND unseen.

Expected: about 5-10 overlay episodes a year (10-20 rows a year).

## 7. Known risks
- Designed knowing the bounce worked on indexes in the lab's earlier tests, including these years; build is not fresh.
- 2x during a fast crash that starts above the 200-day average (Feb 2020) with no stop.
- Four fills per episode (about 0.2% of equity at 5 bps) eats a large part of a small edge.
- Extra return could be leverage alone; gate 8 and the skeptic should compare with random-date SSO windows of equal length.
- RSI near 10 could differ between the 2:50 pm price and the official close.
- A switch on the test's last bar creates a zero-length row (known_bugs #20).
- Multiple testing: 48 ideas were tried before this batch of 10.
