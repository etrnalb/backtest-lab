# 0055 — Buyback-window tilt: 1.5x stocks while companies can buy back, 0.5x stocks plus bonds in blackouts

## 1. Thesis & mechanism
Corporate buybacks are among the largest net buyers of US stocks, and most firms pause discretionary purchases from a few
weeks before quarter-end until their earnings release. If that demand supports prices, returns should be higher in the
open windows than in the blackouts. The two states are about 50/50 in time and average about 1x stock exposure, so beating
SPY needs timing and not just more leverage. The academic evidence for an index-level effect is weak; treat as a long shot.

## 2. Symbols, timeframe, benchmark
`symbols` order: SPY, SSO, IEF. Daily (1Day). Benchmark SPY. warmup_bars = 0.

## 3. Exact rules
- Act only on bars where SPY, SSO and IEF all have a bar. All orders are market-on-close.
- State of a date by month-day: OPEN if in [01-25, 03-10), [04-25, 06-10), [07-25, 09-10) or [10-25, 12-10) (start included,
  end excluded). Otherwise BLACKOUT.
- Structure: a "core half" in SPY and a "swing half" that is SSO in OPEN and IEF in BLACKOUT.
- Reset bar: the first call of the test; also the first OPEN bar the strategy sees in each LATER calendar year than the
  year of the first call (so at most one reset per year, and no second reset in the first year).
- On a reset bar: sell everything, buy SPY (target 0.50 * ctx.portfolio_value), then buy the swing symbol for the current
  state (target 0.50 * ctx.portfolio_value).
- Any other bar where the held swing symbol does not match the state: sell all of the held swing symbol, then buy the
  correct one (target = all cash). SPY is not touched.
- Every buy: qty = floor(max(0, min(target, 0.998 * ctx.cash)) / close_t). qty 0 = no order.
- Max positions 2. No stop or target.

## 4. Parameters
Window boundaries: the 25th of the month after quarter-end (open) and the 10th of the quarter's last month (blackout)
(arbitrary round dates from the usual description of blackout practice, not fitted). Weights 50/50 (arbitrary). Tunable
numbers: 3.

## 5. Fills
Market-on-close. Justification: the signal is the calendar, known in advance.

## 6. Pre-registered pass bar (fixed now)
Run build first; stop if it fails. PF = profit factor.
1. Build: PF >= 1.3 and Trades >= 30.
2. Unseen: PF >= 1.2 and NetPnL > 0.
3. slip2: PF >= 1.2.
4. strict and delay1m: PF > 0.8 * build PF.
5. Without best trade, build AND unseen separately: drop the one row with the highest (P&L - Fees); PF of the rest >= 1.1.
6. vs SPY, build AND unseen separately (stats.json): CAGR >= BenchCAGR + 0.010 (stricter than default), OR
   (|MaxDDPct| <= 0.6 * |BenchMaxDD| AND CAGR >= 0.7 * BenchCAGR).
Extra (stricter):
7. Mean row return (P&L - Fees) / (Entry Price * Quantity) of SSO rows >= +1.5% in build AND unseen.
8. MaxDDPct >= -0.45 in build AND unseen.

Expected: about 8-10 trade rows a year.

## 7. Known risks
- Calendar pattern with weak evidence; overlaps seasonal and earnings-season effects.
- March 2020 falls mostly in a blackout window; the author knows this. Check the result without 2020.
- SPY rows are market drift and flatter PF.
- Real blackout dates differ by company; this is a coarse proxy.
- Multiple testing: 48 ideas were tried before this batch of 10.
