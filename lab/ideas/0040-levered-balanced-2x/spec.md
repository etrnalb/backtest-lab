# 0040 — Levered balanced portfolio (2x stocks SSO 60% / 2x long Treasuries UBT 40%, monthly)

## 1. Thesis & mechanism
Many investors cannot or will not use leverage, so they overbuy risky assets to reach return targets; a balanced mix then
offers more return per unit of risk and can be levered up (Asness, Frazzini, Pedersen 2012). Long Treasuries have often
risen when stocks fell (flight to safety). Designed after seeing earlier lab results (0036 earned too little unlevered,
0029 levered stocks only), and with knowledge that 2022 was very bad for this mix and 2010-2020 very good.

## 2. Symbols, timeframe, benchmark
`symbols` order: SPY, SSO, UBT. SPY = calendar/benchmark only. SSO is saved; UBT is not yet saved. Daily (1Day).
Benchmark SPY. warmup_bars = 5.

## 3. Exact rules
- If SPY has no bar at t: do nothing.
- Signal bar: the first on_bar call of the test with a SPY bar, and every SPY bar whose calendar month differs from the
  previous SPY bar's.
- On a signal bar, if SSO or UBT has no bar at t, or any order is pending: skip this month.
- Full monthly refresh: sell all held positions at next open, then (placed after the sells) buy both at next open.
- Sizing (cash safety, 18% buffer because both ETFs are 2x): PV = ctx.portfolio_value.
  qty SSO = floor(0.82 * PV * 0.60 / close_t of SSO); qty UBT = floor(0.82 * PV * 0.40 / close_t of UBT).
- Max positions 2. No stop, target, ranking or partial resizing.

## 4. Parameters
- 60/40 split (conventional), monthly (conventional), buffer 18% (safety). Tunable numbers: 1.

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
7. EXTRA (leverage risk), build AND unseen separately: MaxDDPct >= -0.40.

Expected: 24 trade rows a year (monthly re-buys; not independent bets).

## 7. Known risks
- 2022: stocks and long bonds fell together at 2x; build may well fail.
- Hindsight: falling rates from 2010 to 2020 made long bonds look like a perfect hedge.
- PF says little for an allocation. UBT is thin; 5 bps slippage may be too kind.
