# 0077 — Credit dislocation swap: after a 2-sigma 5-day underperformance of credit vs Treasuries, swap SPY into the credit ETF for 10 days

## 1. Thesis & mechanism
Credit ETFs (HYG, LQD) trade as baskets of illiquid bonds. In stress, ETF holders sell the ETF because they cannot sell the
bonds, so the ETF falls faster than its Treasury benchmark (IEF) for a few days and then partly recovers as authorised
participants and bond dealers absorb the flow (a liquidity-provision premium, as in March 2020 and Dec 2018). A 2-sigma
5-day fall of the credit-to-Treasury price ratio marks that forced-selling state. 0022 used the ratio as a trend gate and
whipsawed; this is a short-horizon mean reversion of the same ratio and trades the credit ETF itself. Core is SPY so the
account is invested.

## 2. Symbols, timeframe, benchmark
`symbols` order: SPY, HYG, LQD, IEF. Daily. Benchmark SPY. warmup_bars = 0. Daily bars close at 3:00 pm CT.

## 3. Exact rules
- Act only on complete bars (all 4 symbols). All orders market-on-close; signals use only bars before the current bar.
- First complete bar: buy SPY, qty = floor(0.998 * ctx.cash / close).
- Signal series: for s in {HYG, LQD}: ratio_u = close_s,u / close_IEF,u. h = ctx.history of 262 bars for s and IEF; drop the
  current bar (261 left); x_u = ln(ratio_u / ratio_{u-5}) for each of the last 256 bars; z = x_last / (sample standard
  deviation of the last 252 x values). Invalid with fewer bars: no signal.
- Entry (core holding SPY, no overlay position): if min(z_HYG, z_LQD) <= -2.0, pick that symbol (the more negative z).
  Sell all SPY, then buy the symbol with qty = floor(0.998 * ctx.cash / close). Record the bar number.
- Exit (overlay held): at the first complete bar where z of the held symbol >= 0, or 10 complete bars after the entry bar,
  whichever is first: sell all, then buy SPY with 0.998 * cash. No new entry on an exit bar.
- Max positions 1. No stop or target.

## 4. Parameters
Change window 5 days, sd window 252 days, threshold -2.0, zero-cross exit, max hold 10 days; all conventional or arbitrary.
Tunable numbers: 3 (threshold, 5-day window, 10-day cap).

## 5. Fills
Market-on-close, signal lagged one bar; no look-ahead; sized at fill price.

## 6. Pre-registered pass bar (fixed now)
Run build first; stop if it fails. PF = profit factor.
1. Build: PF >= 1.3 and Trades >= 30.
2. Unseen: PF >= 1.2 and NetPnL > 0.
3. slip2: PF >= 1.2.
4. strict and delay1m: PF > 0.8 * build PF.
5. Without best trade, build AND unseen separately: PF of the rest >= 1.1.
6. vs SPY, build AND unseen separately: CAGR >= BenchCAGR + 0.005, OR (|MaxDDPct| <= 0.6 * |BenchMaxDD| AND CAGR >= 0.7 * BenchCAGR).
7. Overlay rows (HYG/LQD round trips) >= 20 in build; overlay mean excess, build AND unseen separately: mean over overlay
   round trips of (credit ETF return from entry fill to exit fill) - (SPY return over the same fills' dates, close to
   close) >= +0.003.
8. Without the best 3 overlay round trips, mean excess in build > 0.

Expected: 8-25 overlay trips a year clustered in stress years. Many of them hold a lower-beta asset than SPY during a selloff.

## 7. Known risks
- Credit ETFs are less volatile than SPY: mean excess may be negative in selloffs even if the bounce is real.
- 2018Q4, 2020 and 2022 supply most signals; the unseen period (2011, 2015-16) has fewer.
- HYG/LQD data are dividend-adjusted; ratio drift is small over 5 days but check ex-dividend gaps.
- Core SPY gives PF and CAGR a floor; judge the overlay rows (gate 7), not the headline.
- Multiple testing: 74 ideas (75 journal rows) were tried before this batch of 12.
