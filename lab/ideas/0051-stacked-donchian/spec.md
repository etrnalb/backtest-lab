# 0051 — Stacked: half in SSO (about 1x stocks) plus the 0023 Donchian trend sleeve in the other half

## 1. Thesis & mechanism
A 2x ETF gives roughly full stock-market exposure with half the money, leaving the other half free for a second return
source: slow institutional money creates trends across asset classes (Hurst, Ooi, Pedersen). DESIGNED AFTER SEEING 0023,
which passed every profit-factor, cost and timing test in both periods but earned only 31-45% of SPY. The entry and exit
rules are 0023's, unchanged; the new angle is stacking them on top of equity exposure.

## 2. Symbols, timeframe, benchmark
`symbols` order: SPY, SSO, QQQ, IWM, DIA, MDY, XLK, XLF, XLE, XLV, XLI, XLY, XLP, XLU, XLB, SMH, XBI, KRE, XHB, IYT, EFA,
EEM, EWJ, FXI, EWZ, TLT, IEF, HYG, GLD, SLV, VNQ. The sleeve universe is the 30 symbols other than SSO (SPY included).
SSO is the core. Daily (1Day). Benchmark SPY. warmup_bars = 102.

## 3. Exact rules
- Act only on bars where SPY has a bar. All orders are market-on-close (`at="close"`), placed only for symbols that have a
  bar at t.
- All signals use data through the PREVIOUS bar of that symbol (bar s = t-1). Today's price is used only to size and fill.
- Sleeve EXIT: held sleeve symbol with close_s < min of the 50 closes before s: sell all.
- Sleeve ENTRY candidate: not held and close_s > max of the 100 closes before s (needs 101 closes before t).
- Reset bar: the first call of the test, and every SPY bar whose calendar year differs from the previous SPY bar's.
- Order of actions on a bar: (1) sleeve exits; (2) on a reset bar, sell all SSO if held; (3) on a reset bar (or on any
  later bar while no SSO is held), buy SSO; (4) sleeve entries.
- Core size: target = 0.50 * ctx.portfolio_value. Sleeve size: target = 0.049 * ctx.portfolio_value per position.
- Every buy: qty = floor(max(0, min(target, 0.998 * ctx.cash)) / close_t). qty 0 = no order.
- Max sleeve positions 10 (SSO not counted). A symbol sold on this bar is not rebought on this bar.
- Ranking when candidates exceed free slots: highest close_s / close_(s-100) - 1 first; tie: ticker alphabetical.
- Signal while holding: ignored. Sleeve positions are never resized. SSO is reset only on reset bars.

## 4. Parameters
Entry window 100, exit window 50 (conventional, copied from 0023), 10 slots (copied), core weight 50% (arbitrary: makes
about 1x stock exposure), annual reset (convention). Tunable numbers: 4.

## 5. Fills
Market-on-close with the signal lagged one bar. Justification: no look-ahead (the signal is known the evening before),
sizing at the fill price means no hidden leverage, and no large cash buffer is needed.

## 6. Pre-registered pass bar (fixed now)
Run build first; stop if it fails. PF = profit factor. "Sleeve rows" = all trades.csv rows with symbol other than SSO.
1. Build: PF >= 1.3 and Trades >= 30.
2. Unseen: PF >= 1.2 and NetPnL > 0.
3. slip2: PF >= 1.2.
4. strict and delay1m: PF > 0.8 * build PF.
5. Without best trade, build AND unseen separately: drop the one row with the highest (P&L - Fees); PF of the rest >= 1.1.
6. vs SPY, build AND unseen separately (stats.json): CAGR >= BenchCAGR + 0.010 (stricter than default), OR
   (|MaxDDPct| <= 0.6 * |BenchMaxDD| AND CAGR >= 0.7 * BenchCAGR).
Extra (stricter):
7. Sleeve rows only: PF >= 1.3 in build, >= 1.2 in unseen.
8. MaxDDPct >= -0.45 in build AND unseen.

Expected: about 40-70 trade rows a year.

## 7. Known risks
- Likely a close call: SSO's financing cost and volatility drag may use up much of what the sleeve adds.
- Sleeve equity ETFs add beta on top of the core; crashes can hit both (March 2020).
- Annual core reset rows are market drift and flatter PF; gate 7 isolates the sleeve.
- Hindsight: 0023's results in both periods are already known, so neither period is fresh for the sleeve.
- ETF list chosen today (SMH, XBI are known winners).
- Multiple testing: 48 ideas were tried before this batch of 10.
