# 0026 — 52-week-high nearness across 14 sector/industry ETFs (hold 4, always invested)

## 1. Thesis & mechanism
Investors anchor on the 52-week high and under-react to good news when price is near it, so names closest to their high
keep outperforming (George & Hwang 2004; Hong, Jordan & Liu 2011 report it is largely an industry effect). Funds that
anchor sell too early and must chase later. Designed after seeing 0020 (momentum, rejected) and 0023 (trend, too little
return): the new angle is a nearness-to-high signal instead of a past return or breakout, equity industries only, and no
cash filter, so capital is not idle.

## 2. Symbols, timeframe, benchmark
XLK, XLF, XLE, XLV, XLI, XLY, XLP, XLU, XLB, SMH, XBI, KRE, XHB, IYT (all saved in lab/data/1Day). Timeframe 1Day.
Benchmark SPY (also used only to detect week changes). warmup_bars = 252, so the unseen test starts trading about January
2011 rather than November 2010.

## 3. Exact rules
- Signal bar: the first call of the test, and every bar whose ISO (year, week) differs from that of the previous SPY bar.
- Eligible: symbol has a bar at t and at least 252 closes up to and including t.
- Score = close_t / max(last 252 closes, including close_t). Maximum 1.0.
- Ranking, best first: higher score; ties by higher close_t / close_(t-251) - 1 (oldest close in the same 252-close window);
  then alphabetical. Compare unrounded values.
- Exit: sell all of a held symbol if its rank is worse than 7 (rank 8 or lower).
- Entry: free slots = 4 - number of held symbols not being sold on this bar - number of pending buys. Fill free slots with
  the best-ranked eligible symbols that are not held and have no pending order. A symbol sold on this bar is not rebought
  on this bar. A new entry may have any rank, taken in rank order (it will normally be in the top 4-7).
- A held symbol that is still rank 1-7 is untouched (no top-up or trim; signal while holding is ignored).
- A held symbol with no bar at t is kept, gets no order, and occupies a slot until the next signal bar. A held symbol that
  has a bar but is somehow not eligible is sold.
- Sizing: budget = max(0, 0.99 * (ctx.cash + sum of qty * close_t over positions sold on this bar) - sum of qty * close_t
  of pending buys); the 1% is the cash buffer. In rank order, dollars = min(ctx.portfolio_value / 4, remaining budget);
  qty = floor(dollars / close_t); subtract qty * close_t from remaining budget. qty 0 = no order.
- All market orders at next open. Max positions 4. No stop, target or hold/age counter.

## 4. Parameters
- high window 252 (conventional 52 weeks), hold 4 (arbitrary), exit rank 7 (arbitrary, top half of 14, turnover buffer),
  weekly cadence (conventional). Tunable numbers: 3.

## 5. Fills
Next open (default).

## 6. Pre-registered pass bar (fixed now)
Run build first; stop if it fails.
1. Build: ProfitFactor >= 1.3 and Trades >= 30.
2. Unseen: ProfitFactor >= 1.2, NetPnL > 0.
3. slip2: ProfitFactor >= 1.2.
4. strict and delay1m: ProfitFactor > 0.8 * build ProfitFactor (strict equals build: market orders only).
5. Without the row of highest (P&L - Fees): profit factor >= 1.1, in build AND (stricter) in unseen.
6. vs SPY, build AND unseen separately: CAGR > BenchCAGR, OR (|MaxDDPct| <= 0.6 * |BenchMaxDD| AND CAGR >= 0.7 * BenchCAGR).
No other extra gate.

Expected: about 30-60 trades a year.

## 7. Known risks
- Fully invested in equities: the drawdown route is unlikely, so it must beat SPY's yearly return outright.
- Correlated with ordinary momentum; momentum reversals (spring 2020, late 2020) hurt.
- In bear markets the nearest-to-high names are defensives; rebounds are missed.
- Positive PF can come purely from market drift; the benchmark gate is the real test.
- Sector ETF list chosen today (XBI, SMH are known past winners); mild hindsight.
- Dividend-adjusted highs differ slightly from the quoted highs investors anchor on.
- Costs from weekly rank churn.
