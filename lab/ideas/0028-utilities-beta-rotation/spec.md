# 0028 — Utilities-signal beta rotation (switch between index core and defensive sectors, never cash)

## 1. Thesis & mechanism
Utilities are bond-like and defensive; when they outperform the market over the past month, large allocators are moving to
safety and rates are usually falling, which has tended to precede weaker, more volatile equity weeks (Gayed & Bilello 2014,
"An intermarket approach to beta rotation"). Slow institutional reallocation lets the signal persist. Designed after seeing
0022 (credit risk-on gate, rejected for whipsaw and idle cash): the new angle is a different signal and rotating into
defensive equities instead of cash. Evidence is practitioner-grade, not peer reviewed.

## 2. Symbols, timeframe, benchmark
Offensive: SPY, QQQ, MDY. Defensive: XLU, XLP, XLV. Signal: XLU versus SPY. All saved in lab/data/1Day. `symbols` order:
SPY, QQQ, MDY, XLU, XLP, XLV. Timeframe 1Day. Benchmark SPY. warmup_bars = 30.

## 3. Exact rules
- Signal bar: the first call of the test, and every bar whose ISO (year, week) differs from that of the previous SPY bar.
- ret(sym) = close_t / close_(t-20 bars) - 1 (needs 21 closes up to and including t).
- Target = DEFENSIVE if ret(XLU) > ret(SPY); otherwise (including a tie) OFFENSIVE.
- If any of the six symbols has no bar at t, or any order is pending: do nothing until the next signal bar.
- If nothing is held: buy the target group. If the held group differs from the target: sell all held positions and buy the
  target group. If it equals the target: do nothing (no trims or top-ups).
- Sizing: budget = 0.99 * (ctx.cash + sum of qty * close_t over positions sold on this bar); 1% cash buffer. Each of the
  3 symbols in the target group gets budget / 3; qty = floor((budget / 3) / close_t). qty 0 = no order.
- All market orders at next open. Max positions 3. No stop, target, ranking or hold/age counter.

## 4. Parameters
- lookback 20 bars (conventional, 4 weeks), weekly cadence (conventional). Group members are fixed (arbitrary; the paper
  uses utilities alone for the defensive leg and a broad index for the offensive leg). Tunable numbers: 1.

## 5. Fills
Next open (default).

## 6. Pre-registered pass bar (fixed now)
Run build first; stop if it fails.
1. Build: ProfitFactor >= 1.3 and Trades >= 30.
2. Unseen: ProfitFactor >= 1.2, NetPnL > 0.
3. slip2: ProfitFactor >= 1.2.
4. strict and delay1m: ProfitFactor > 0.8 * build ProfitFactor (strict equals build: market orders only).
5. Build trades.csv without the row of highest (P&L - Fees): profit factor >= 1.1.
6. vs SPY, build AND unseen separately: CAGR > BenchCAGR, OR (|MaxDDPct| <= 0.6 * |BenchMaxDD| AND CAGR >= 0.7 * BenchCAGR).
7. EXTRA (mechanism), build AND unseen separately: mean spell edge > 0. A defensive spell = the XLU, XLP, XLV rows of
   trades.csv sharing an Entry Time T1 and Exit Time T2. D = mean of their (Exit Price / Entry Price - 1). For each of SPY,
   QQQ, MDY: O_s = (Entry Price of the s row with Entry Time T2) / (Exit Price of the s row with Exit Time T1) - 1.
   Edge = D - mean(O_s). Spells lacking any of the nine rows are excluded. Gate: arithmetic mean of Edge > 0.

Expected: about 8-15 switches a year, about 25-45 trade rows a year.

## 7. Known risks
- Whipsaw: a 20-day relative return near zero flips often.
- Rows come in groups of 3, so independent bets are only about 4-8 defensive spells a year.
- PF gates mostly reflect being long equities; gates 6 and 7 carry the weight.
- Defensive sectors still fall hard in crashes (March 2020), so the drawdown route is unlikely.
- Utilities now trade partly on power demand and rates, which can break the signal.
- Published by practitioners after a long backtest; much of the period tested here overlaps or follows it.
