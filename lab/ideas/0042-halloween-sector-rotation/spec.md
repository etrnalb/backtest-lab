# 0042 — Seasonal sector rotation (cyclicals November-April, defensives May-October)

## 1. Thesis & mechanism
Risk appetite and fund flows are seasonally weaker in summer and stronger from late autumn (year-end bonuses, pension
contributions, outlook optimism); the effect shows up as cyclical sectors beating defensives in winter and the reverse in
summer (Jacobsen & Visaltanachoti 2009). Unlike "sell in May", this stays invested. Designed after seeing earlier lab
results (low-exposure ideas could not meet the SPY return floor).

## 2. Symbols, timeframe, benchmark
`symbols` order: SPY, XLI, XLB, XLY, XLK, XLP, XLU, XLV. SPY = calendar/benchmark only. All saved. Daily (1Day).
Benchmark SPY. warmup_bars = 5.

## 3. Exact rules
- If SPY has no bar at t: do nothing.
- Signal bar: the first on_bar call of the test with a SPY bar, and every SPY bar whose calendar month differs from the
  previous SPY bar's.
- Target set by the month of t: months 11, 12, 1, 2, 3, 4 -> XLI, XLB, XLY, XLK. Months 5-10 -> XLP, XLU, XLV.
- On a signal bar, if any target or held symbol has no bar at t, or any order is pending: skip this month.
- Full monthly refresh: sell all held positions at next open, then (placed after the sells) buy every target at next
  open, equal weight.
- Sizing (cash safety, 8% buffer): n = number of targets (4 or 3); qty = floor(0.92 * ctx.portfolio_value / n / close_t),
  portfolio value read once.
- Max positions 4. No stop, target, ranking or partial resizing.

## 4. Parameters
- Season boundaries November and May (conventional). Sector groups fixed (conventional). Monthly refresh (arbitrary;
  restores equal weight). Tunable numbers: 0.

## 5. Fills
Next open (default).

## 6. Pre-registered pass bar (fixed now)
Run build first; stop if it fails. PF = profit factor.
1. Build: PF >= 1.3 and Trades >= 30.
2. Unseen: PF >= 1.2 and NetPnL > 0.
3. slip2: PF >= 1.2.
4. strict and delay1m: PF > 0.8 * build PF.
5. Without best trade, build AND unseen separately: drop the one trades.csv row with the highest (P&L - Fees); PF of the
   remaining rows >= 1.1.
6. vs SPY, build AND unseen separately (stats.json): CAGR > BenchCAGR, OR (|MaxDDPct| <= 0.6 * |BenchMaxDD| AND
   CAGR >= 0.7 * BenchCAGR).

Expected: 42 trade rows a year, but only 2 real decisions a year.

## 7. Known risks
- Very few independent observations (12 seasons in build); PF over monthly rows mostly measures market drift.
- Skeptic should compare with holding all seven sectors equally and with the reversed calendar.
- XLK was reshuffled in 2018; XLK strength may carry the winter leg.
