# 0024 — Month-end rebalancing-flow switch (equity core, move to IEF when stocks beat bonds this month)

## 1. Thesis & mechanism
Balanced funds, pensions and target-date funds hold fixed stock/bond weights and rebalance around month-end. When stocks have
beaten bonds month-to-date they must sell stocks and buy bonds in the last days of the month (Harvey, Mazzoleni, Melone,
"The unintended consequences of rebalancing"). The strategy holds equities all the time and swaps into IEF only for those few
days, so it is not a mostly-cash strategy. Relation to earlier work: 0019 (turn-of-month, rejected) was an unconditional
calendar hold from cash; this one is conditional on relative performance, trades the days BEFORE the turn and stays invested.

## 2. Symbols, timeframe, benchmark
Equity core: SPY, QQQ, IWM, MDY. Bond: IEF. All saved in lab/data/1Day. `symbols` order: SPY, QQQ, IWM, MDY, IEF.
Timeframe 1Day (bars labelled 3:00 pm CT). Benchmark SPY. warmup_bars = 30.

## 3. Exact rules
Definitions, for the current bar t:
- prev = the previous SPY bar (ctx.history("SPY", 2)[0]).
- R(t) = number of Monday-to-Friday calendar dates strictly after t's date and in the same calendar month (holidays are NOT
  removed; no exchange calendar is used).
- MTD(sym) = close_t / close of sym's last bar of the previous calendar month - 1.
- spread = MTD(SPY) - MTD(IEF).
- State BOND = IEF is held. State EQUITY = any of the four equity ETFs is held. FLAT = nothing held and nothing pending.

Evaluated once per bar, in this order, at most one action per bar:
1. If any order is pending, or any of the five symbols has no bar at t: do nothing.
2. FLAT: buy the equity core (sizing below). This happens only on the first call.
3. BOND: if R(t) <= 1, or t's month differs from prev's month: sell all IEF and buy the equity core.
4. EQUITY: if t is the first bar of its month with R(t) <= 5 (true when R(t) <= 5 AND (prev is in another month OR
   R(prev) > 5)), AND spread > 0: sell all four equity ETFs and buy IEF.
   spread <= 0 means stay in equities. The test is made only on that one bar each month.

All orders are market orders at the next open. No stop, no target. No hold/age counter exists.

Sizing:
- budget = 0.99 * (ctx.cash + sum over positions being sold on this bar of qty * close_t). The 1% is the cash buffer
  (known_bugs #18).
- Equity core: each of the four ETFs gets budget / 4; qty = floor((budget / 4) / close_t).
- IEF: qty = floor(budget / close_t).
- If qty is 0, no order for that symbol.
- Max positions: 4 (equity) or 1 (IEF). No ranking is needed (no competing signals). No adds or trims while holding; equity
  weights drift until the next switch.

## 4. Parameters
- entry day R <= 5 (conventional "last week of the month"), exit day R <= 1 (arbitrary; aims to be back in equities for the
  turn of the month), spread threshold 0 (conventional). 4 core ETFs equal weight (arbitrary, fixed). Tunable numbers: 3.

## 5. Fills
Next open (default). Slippage per gauntlet.

## 6. Pre-registered pass bar (fixed now)
Run build first; stop if it fails.
1. Build (2017-2022): ProfitFactor >= 1.3 and Trades >= 30.
2. Unseen (Nov 2010-2016): ProfitFactor >= 1.2 and NetPnL > 0.
3. slip2: ProfitFactor >= 1.2.
4. strict and delay1m: ProfitFactor > 0.8 * build ProfitFactor (strict equals build here: market orders only).
5. Build trades.csv with the single row of highest (P&L - Fees) removed: profit factor >= 1.1.
6. vs SPY, applied to build AND unseen separately (stats.json): CAGR > BenchCAGR, OR (|MaxDDPct| <= 0.6 * |BenchMaxDD| AND
   CAGR >= 0.7 * BenchCAGR).
7. EXTRA (mechanism), build AND unseen separately: mean switch edge > 0. For each IEF row in trades.csv: B = Exit Price /
   Entry Price - 1. For each equity symbol s: E_s = (Entry Price of the s row whose Entry Time equals the IEF row's Exit
   Time) / (Exit Price of the s row whose Exit Time equals the IEF row's Entry Time) - 1. Edge = B - mean(E_s over the four).
   IEF rows lacking any of the eight matching rows are excluded. Gate: arithmetic mean of Edge over remaining IEF rows > 0.

Expected: about 6-8 switch months a year, about 30-40 trade rows a year.

## 7. Known risks
- The trade count overstates evidence: one switch makes 5 rows, so there are only about 7 independent bets a year. The
  skeptic should treat gate 7 (about 40 events per period) as the real test.
- PF gates are weak here: long equity rows profit from market drift alone. Gates 6 and 7 carry the weight.
- 2022: stocks and bonds fell together; IEF is not a safe shelter.
- The effect is recently published and may be arbitraged or timed earlier by others.
- Switching out sacrifices part of the turn-of-month strength.
- The holiday-blind R(t) shifts the window by a day in some months.
- The 4-ETF core may trail SPY for reasons unrelated to the signal (small/mid caps lagged), failing gate 6.
