# 0072 — Correction leverage: each index sleeve holds 1x normally and 2x from a 10% correction until it is nearly recovered

## 1. Thesis & mechanism
In a correction, volatility-targeting funds, risk-parity funds, margin accounts and frightened holders cut exposure for
reasons unrelated to long-run value, so expected returns for those willing to hold more are higher. Five index sleeves each
hold the plain ETF, switch to its 2x version once the index is 10% below its one-year high, and switch back once it is within
2% of that high. New angle versus the journal: 0012 timed NEW CASH into SPY, 0049 used 5-day RSI2 bounces, 0054 used VIX
spikes; none held leverage through a whole correction-to-recovery cycle. DESIGNED KNOWING that US corrections in 2011-2020
mostly recovered quickly and that 2022 did not recover within that year.

## 2. Symbols, timeframe, benchmark
`symbols` order: SPY, QQQ, IWM, MDY, DIA, SSO, QLD, UWM, MVV, DDM. Daily (1Day). Benchmark SPY. warmup_bars = 0.
Sleeves in order: (SPY, SSO), (QQQ, QLD), (IWM, UWM), (MDY, MVV), (DIA, DDM). Daily bars close at 3:00 pm CT.

## 3. Exact rules
- Act only on "complete bars": bars where all 10 symbols have a bar. Otherwise do nothing and change no state.
- All orders are market-on-close.
- Each sleeve has a state, NORMAL or DIP. Every sleeve starts NORMAL at the start of the test.
- On every complete bar, first update each sleeve's state from its 1x ETF: take ctx.closes(one_x, 253) and drop the current
  close, leaving 252. If fewer than 253 closes exist, state stays NORMAL. dd = last of the 252 / max of the 252 - 1.
  - NORMAL -> DIP if dd <= -0.10.
  - DIP -> NORMAL if dd >= -0.02.
  - Otherwise unchanged.
- A sleeve's wanted symbol: NORMAL -> its 1x ETF; DIP -> its 2x ETF.
- Full reset on the first complete bar of the test and the first complete bar of each calendar year (after the state
  update): sell every holding, then B = 0.998 * ctx.cash / 5, measured once after the sells; for each sleeve in order buy
  floor(B / close) of its wanted symbol.
- Every other complete bar: for each sleeve in order whose held symbol differs from its wanted symbol:
  cash_before = ctx.cash; sell the whole held position; P = ctx.cash - cash_before; buy
  floor(0.998 * min(P, ctx.cash) / close) of the wanted symbol.
- If a sleeve holds nothing (a previous qty was 0), it waits for the next full reset.
- No other trades: no adds, no trims, no stop, no target. Max positions 5. Skip any buy with qty = 0.

## 4. Parameters
Entry drawdown 10% (conventional "correction"), exit drawdown 2% (arbitrary), high window 252 days (conventional), 2x
instruments (arbitrary), 5 sleeves equal (conventional), annual reset (conventional), 0.998 buffer (arbitrary).
Tunable numbers: 3.

## 5. Fills
Market-on-close with the signal lagged one bar. Justification: no look-ahead, and sizing at the fill price. Leverage is
inside the 2x funds; the account itself never borrows.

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
8. Drawdown cap, build AND unseen separately: |MaxDDPct| <= |BenchMaxDD| + 0.15.

**How CM is computed (fixed now; a standalone script, not the engine):**
- For each sleeve k, f_k = share of SPY dates in the period on which its 2x ETF is held at the close, from that test's
  trades.csv: date d counts if Entry date <= d < Exit date for any row of that symbol.
- Constant weights: 1x_k = 0.2 * (1 - f_k); 2x_k = 0.2 * f_k.
- Data: lab/data/1Day; delete every row dated after 2022-12-31 first. Periods: build = 2017-01-01..2022-12-31;
  unseen = 2010-11-01..2016-12-31. Calendar = SPY's dates inside the period.
- Rebalance to the constant weights at the close of the first date and of the first date of each later month.
  target = weight * E; cost = 0.0005 * sum(|target - current value|); holdings are then target * (1 - cost / E).
  If any of the ten has no bar on a rebalance date, skip that rebalance (on the first date, use the next date that has all
  ten). Between rebalances weights drift. No interest.
- Start equity 100000 before the initial cost; deduct 0.0005 of holdings at the end.
  CAGR = (E_end / 100000)^(1 / years) - 1, years = (last date - first date).days / 365.25.

Expected: about 10-20 trade rows a year (including 5 annual reset rows).

## 7. Known risks
- Only a handful of independent episodes (about 2 in unseen, 4 in build); five sleeves are one bet, not five. Trade count
  and PF overstate the evidence. The skeptic should count episodes.
- A long bear market (2000-02, 2008) is the real danger and is in neither period; losses at 2x could exceed 70%.
- The drawdown in March 2020 may break gate 8. That is intended: fail means fail.
- State is path-dependent: a test that starts mid-correction with dd between -10% and -2% starts NORMAL.
- PF is largely annual-reset drift. 2x funds have decay and fees (reflected in their prices).
- Reviewer: scan the five 2x ETFs for split-adjustment jumps.
- Multiple testing: 68 ideas (69 journal rows) were tried before this batch of 6 (74 ids, 75 rows with it).
