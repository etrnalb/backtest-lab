# 0030 — Volatility risk premium (hold SVXY only while VIXY is below its 10-day average)

## 1. Thesis & mechanism
Hedgers pay a premium for volatility insurance, so VIX futures usually sit above spot and decay as they roll down; a
short-VIX-futures fund (SVXY) collects that. The premium is paid by forced and habitual hedgers. A falling VIXY (below
its short average) indicates calm and positive roll; a rising VIXY precedes the violent losses, so step aside.
Designed after seeing earlier lab results, and with knowledge of February 2018 and March 2020: that hindsight favours
any fast exit rule and must be discounted.

## 2. Symbols, timeframe, benchmark
`symbols` order: SPY, SVXY, VIXY. SPY = calendar and benchmark only; VIXY = signal only (never traded); SVXY = traded.
Daily (1Day). Benchmark SPY. warmup_bars = 30. SVXY and VIXY are not yet saved (VIXY starts 2011, SVXY late 2011, so
the first part of the unseen period is in cash). SVXY cut leverage from -1x to -0.5x in February 2018.

## 3. Exact rules
- If any of SPY, SVXY, VIXY has no bar at t, or an SVXY order is pending: do nothing.
- Require 10 VIXY closes up to and including t. m = their arithmetic mean; v = VIXY close at t.
- Held and v > m: sell all SVXY at next open.
- Not held and v < m: buy SVXY at next open, qty = floor(0.50 * ctx.portfolio_value / SVXY close_t), and no more than
  floor(0.98 * ctx.cash / SVXY close_t) (2% cash buffer). qty 0 = no order.
- v == m: keep the current state. Entry is level-based, including on the first eligible bar.
- Max positions 1. No stop, target, ranking, counters, trims or top-ups. A signal while holding is ignored.

## 4. Parameters
- Average length 10 (arbitrary), allocation 50% (arbitrary, risk limit), 2% buffer (convention). Tunable numbers: 2.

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
7. EXTRA (tail), build AND unseen separately: every trades.csv row has Exit Price / Entry Price - 1 >= -0.30.

Expected: about 20-30 trades a year (about 5 years of trading in the unseen period).

## 7. Known risks
- Overnight volatility spikes can remove most of the position before any exit fills.
- The product changed in 2018: unseen results (-1x) are not comparable with later ones (-0.5x).
- Costs: frequent crossings of a 10-day average.
- One or two crash dodges (or misses) can decide the whole result.
- VIXY's reverse splits make its adjusted price levels huge in early years; only relative comparison is used.
