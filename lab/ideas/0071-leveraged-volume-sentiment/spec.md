# 0071 — Speculation gauge: add 2x exposure when trading in leveraged ETFs is quiet, move that half to Treasuries when it is hot

## 1. Thesis & mechanism
Dollar volume in 2x ETFs relative to their plain 1x versions is a gauge of speculative appetite. Contrarian sentiment
research (Baker & Wurgler 2006; cited from memory, not checked) says expected returns are lower after speculative demand has
been high. Half the account always holds SPY; the other half holds SSO (2x) when the gauge is at or below its own one-year
median and IEF when it is above. Not in the journal: no earlier idea used leveraged-product activity as a signal.
This is a new, untested proxy, not a published trading rule.

## 2. Symbols, timeframe, benchmark
`symbols` order: SPY, SSO, IEF, QQQ, QLD. Daily (1Day). Benchmark SPY. warmup_bars = 0. Daily bars close at 3:00 pm CT.

## 3. Exact rules
- Act only on "complete bars": bars where all 5 symbols have a bar. Otherwise do nothing and change no state.
- All orders are market-on-close.
- Signal bar: the first complete bar of the test, and every complete bar whose ISO (year, week) differs from the previous
  complete bar's.
- Gauge on a signal bar:
  - Take ctx.history(sym, 273) for SSO, QLD, SPY, QQQ. Drop the current bar, leaving 272 bars each. Align the four by date;
    the gauge is valid only if each has 273 bars and all four date lists are identical.
  - For each day d: num_d = c*v(SSO) + c*v(QLD); den_d = c*v(SPY) + c*v(QQQ).
  - G_d = (sum of num over the 21 days ending d) / (sum of den over the same 21 days). This gives 252 values of G
    (272 - 20).
  - G_now = the most recent G; M = median of all 252 values (including G_now; with an even count, the mean of the two middle
    values). den sums must be > 0.
  - state = ON if G_now <= M, else OFF. If the gauge is invalid, state = NEUTRAL.
- Holdings by state: first half is always SPY. Second half: ON -> SSO; OFF -> IEF; NEUTRAL -> nothing separate (the whole
  account is one SPY position).
- Full reset (sell everything, then buy the state's holdings) on: the first signal bar of the test; the first signal bar of
  each calendar year; and any signal bar where the state moves into or out of NEUTRAL.
  - ON or OFF: B = 0.998 * ctx.cash / 2, measured once after the sells; buy floor(B / close) of SPY, then floor(B / close)
    of SSO or IEF.
  - NEUTRAL: buy floor(0.998 * ctx.cash / close) of SPY.
- Other signal bars where the state flips between ON and OFF: sell the whole SSO or IEF position, then buy
  floor(0.998 * ctx.cash / close) of the other one (ctx.cash after the sale, so it includes any leftover). SPY is not
  touched.
- State unchanged: no orders. No adds, no trims. Max positions 2. No stop or target.
- Skip any buy with qty = 0.

## 4. Parameters
Gauge window 21 days (conventional), median over 252 days (conventional), weekly check (conventional), 50/50 split
(arbitrary), 2x instrument (arbitrary), annual reset (conventional), 0.998 buffer (arbitrary). Tunable numbers: 3.

## 5. Fills
Market-on-close with the signal lagged one bar. Justification: no look-ahead, and sizing at the fill price. SSO exposure is
inside a fund; the account itself never borrows.

## 6. Pre-registered pass bar (fixed now)
Run build first; stop if it fails. PF = profit factor.
1. Build: PF >= 1.3 and Trades >= 30.
2. Unseen: PF >= 1.2, NetPnL > 0 and Trades >= 30.
3. slip2: PF >= 1.2.
4. strict and delay1m: PF > 0.8 * build PF.
5. Without best trade, build AND unseen separately: drop the one row with the highest (P&L - Fees); PF of the rest >= 1.1.
6. vs SPY, build AND unseen separately (stats.json): CAGR >= BenchCAGR + 0.005, OR
   (|MaxDDPct| <= 0.6 * |BenchMaxDD| AND CAGR >= 0.7 * BenchCAGR).
7. vs the same average exposure with no timing (CM), build AND unseen separately: strategy CAGR >= CM CAGR + 0.005.
8. Drawdown cap, build AND unseen separately: |MaxDDPct| <= |BenchMaxDD| + 0.08.

**How CM is computed (fixed now; a standalone script, not the engine):**
- f = share of SPY dates in the period on which SSO is held at the close, from that test's trades.csv: date d counts if
  Entry date <= d < Exit date for any SSO row. g = the same for IEF. n = 1 - f - g (NEUTRAL or flat days).
- Constant weights: SPY = 0.5 + 0.5 * n; SSO = 0.5 * f; IEF = 0.5 * g.
- Data: lab/data/1Day; delete every row dated after 2022-12-31 first. Periods: build = 2017-01-01..2022-12-31;
  unseen = 2010-11-01..2016-12-31. Calendar = SPY's dates inside the period.
- Rebalance to the constant weights at the close of the first date and of the first date of each later month.
  cost = 0.0005 * sum(|target - current value|), with target = weight * E; holdings are then target * (1 - cost / E).
  If one of the three has no bar on a rebalance date, skip that rebalance (on the first date, use the next date that has
  all three). Between rebalances weights drift. No interest.
- Start equity 100000 before the initial cost; deduct 0.0005 of holdings at the end.
  CAGR = (E_end / 100000)^(1 / years) - 1, years = (last date - first date).days / 365.25.

Expected: about 10-20 trade rows a year.

## 7. Known risks
- Share of trading in SSO/QLD has trended (3x funds took over), which biases a trailing-median rule.
- Leveraged-ETF volume rises in selloffs (dip buyers and hedgers), so OFF may often mean "after a crash", exiting near lows.
- Weekly flips around the median can whipsaw.
- Reviewer: confirm SSO/QLD/QQQ/SPY volume is split-adjusted consistently; unadjusted splits would corrupt the gauge.
- Author knows broadly how 2020 and 2021 speculation played out (hindsight in choosing the idea).
- Unseen starts with about 3-4 months of NEUTRAL (SPY only).
- Multiple testing: 68 ideas (69 journal rows) were tried before this batch of 6 (74 ids, 75 rows with it).
