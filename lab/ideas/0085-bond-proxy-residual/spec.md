# 0085 — Bond-proxy residual reversal: swap SPY into utilities, staples or REITs after a 2-sigma 5-day drop not explained by stocks or bonds

## 1. Thesis & mechanism
Utilities, staples and REITs are held by income-seeking investors who trade them against Treasury yields and the market. After
removing each ETF's exposure to SPY and to IEF (two-factor regression on 126 days), a large 5-day residual fall means
idiosyncratic selling (fund redemptions, rebalancing, news overreaction) with no change in the macro drivers. Residual
(factor-neutral) short-term reversal is stronger than raw reversal (Blitz, Huij, Lansdorp, Verbeek 2013; 0047 on stocks) and
bond-proxy sectors have stable factor loadings. Differs from 0021 (raw weekly sector laggards under a SPY filter) and 0035 (pairs).
Core SPY keeps the account invested.

## 2. Symbols, timeframe, benchmark
`symbols` order: SPY, IEF, XLU, XLP, VNQ. Daily. Benchmark SPY. warmup_bars = 0. Daily bars close at 3:00 pm CT.

## 3. Exact rules
- Act only on complete bars (all 5). All orders market-on-close; signals use only bars before the current bar.
- First complete bar: buy SPY, qty = floor(0.998 * ctx.cash / close).
- For s in {XLU, XLP, VNQ}: h = ctx.history of 133 bars for s, SPY and IEF; drop the current bar (132 closes); daily simple
  returns over the last 131 days. Fit OLS with intercept on the FIRST 126 of those returns: r_s = a + b1 * r_SPY + b2 * r_IEF.
  Residuals e_u = r_s,u - (b1 * r_SPY,u + b2 * r_IEF,u) (alpha excluded) for the 126 fit days: sd = sample sd of e_u.
  The LAST 5 daily returns (not in the fit) give E = sum of the last 5 e_u. z = E / (sd * sqrt(5)). Invalid = no signal.
- Entry (core in SPY, no overlay): if min z over the three <= -2.0, pick that symbol: sell all SPY, buy it with
  qty = floor(0.998 * ctx.cash / close). Record bar number.
- Exit: first complete bar where its z >= 0, or 10 complete bars after entry: sell all, buy SPY with 0.998 * cash.
- Max positions 1. No stop or target.

## 4. Parameters
Fit window 126 days (conventional), 5-day residual (conventional), threshold -2.0 (arbitrary), hold cap 10 days
(arbitrary). Tunable numbers: 3.

## 5. Fills
Market-on-close with the signal lagged one bar (no look-ahead; sized at the fill price).

## 6. Pre-registered pass bar (fixed now)
Run build first; stop if it fails. PF = profit factor.
1. Build: PF >= 1.3 and Trades >= 30.
2. Unseen: PF >= 1.2 and NetPnL > 0.
3. slip2: PF >= 1.2.
4. strict and delay1m: PF > 0.8 * build PF.
5. Without best trade, build AND unseen separately: PF of the rest >= 1.1.
6. vs SPY, build AND unseen separately: CAGR >= BenchCAGR + 0.005, OR (|MaxDDPct| <= 0.6 * |BenchMaxDD| AND CAGR >= 0.7 * BenchCAGR).
7. Overlay rows (XLU/XLP/VNQ sells) >= 20 in build. Overlay mean excess, build AND unseen separately: per overlay row, follower
   return (entry fill to exit fill) minus SPY's close-to-close return over the same dates, mean >= +0.003.
8. Without the best 3 overlay rows, build mean excess > 0.

Expected: 8-20 overlay rows a year.

## 7. Known risks
- Defensive sectors lag SPY in rallies: a swap into them during a rebound gives up SPY beta, so mean excess may be negative.
- Residuals fit on 126 days drift when rate sensitivity changes (2022); z can be extreme without a real dislocation.
- Needs a two-factor OLS; reviewers should check the fit uses only the first 126 returns, never the evaluation days.
- Multiple testing: 74 ideas (75 journal rows) were tried before this batch of 12.
