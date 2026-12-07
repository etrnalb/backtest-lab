# 0081 — Betting against beta on large stocks: hold the 20 lowest-beta names of a 95-stock list, monthly

## 1. Thesis & mechanism
Investors who cannot use leverage (pension funds, mutual funds with benchmark limits, retail) overpay for high-beta stocks to
get more market exposure, so low-beta stocks earn more than the CAPM predicts per unit of risk (Frazzini and Pedersen 2014;
Black 1972). The effect is a known, published factor with a funding-constraint mechanism. 0032 and 0069 tested the idea on 14
sector ETFs (no edge over equal-weight); here single stocks give a wide dispersion of beta. Unlike 0039/0047 it is not a
return signal. Survivorship bias is severe: the list is today's S&P 100 survivors (known_bugs #12), so the bar is raised.

## 2. Symbols, timeframe, benchmark
`symbols` order: SPY, then the 95 stocks in this list, alphabetical: AAPL ABBV ABT ACN ADBE AMAT AMD AMGN AMT AMZN AVGO AXP BA
BAC BKNG BLK BMY BRK.B C CAT CL CMCSA COF COP COST CRM CSCO CVS CVX DE DIS DUK EMR FDX GD GE GILD GM GOOGL GS HD HON IBM INTC
INTU ISRG JNJ JPM KO LIN LLY LMT LOW LRCX MA MCD MDLZ MDT META MMM MO MRK MS MSFT MU NEE NFLX NKE NOW NVDA ORCL PEP PFE PG PM
QCOM RTX SBUX SCHW SO SPG T TMO TMUS TSLA TXN UNH UNP UPS USB V VZ WFC WMT XOM. (DHR excluded: spin-off artifact, known_bugs
#24; GOOG excluded: duplicate of GOOGL; GEV, PLTR, UBER are in the saved data but excluded: too short for the early tests.)
Daily. Benchmark SPY. warmup_bars = 0. "The list" = these stocks, eligible only when they have a bar on the signal bar.

## 3. Exact rules
- Act only on bars where SPY has a bar. Signal bar: the first such bar of the test and every one whose calendar month differs
  from the previous one's. All orders market-on-close; signals use only bars before the current bar.
- For each stock with a bar today and ctx.history(sym, 254) of 254 bars (and the same dates in SPY's history): drop the current
  bar (253 closes), form 252 daily simple returns for the stock and SPY (stocks missing any date are not eligible).
  beta = cov(stock, SPY) / var(SPY) (sample).
- Scan: before ranking, any stock with a daily |return| > 25% in those 252 returns is not eligible this month (known_bugs #24;
  reviewer lists them for the skeptic).
- wanted = the 20 eligible stocks with the LOWEST beta; ties to the earlier symbol. If fewer than 20 are eligible: wanted = {SPY}.
- Full reset on the first signal bar of the test and the first signal bar of each calendar year: sell all, then buy every
  wanted symbol. Other signal bars: sell held symbols not in wanted, keep held wanted, buy wanted not held.
- Buy quantity: after all sells on that bar, B = 0.998 * ctx.cash / (number of symbols to buy), measured once before the first
  buy; qty = floor(B / close). Skip if qty = 0. Max positions 20. No stop or target.

## 4. Parameters
Beta window 252 days (conventional), 20 holdings (arbitrary), monthly (conventional), annual reset, 25% jump scan. Tunable
numbers: 2.

## 5. Fills
Market-on-close with the signal lagged one bar (no look-ahead; sized at the fill price).

## 6. Pre-registered pass bar (fixed now; stricter because of survivorship)
Run build first; stop if it fails. PF = profit factor.
1. Build: PF >= 1.3 and Trades >= 30.
2. Unseen: PF >= 1.2 and NetPnL > 0.
3. slip2: PF >= 1.2.
4. strict and delay1m: PF > 0.8 * build PF.
5. Without best trade, build AND unseen separately: PF of the rest >= 1.1.
6. vs SPY, build AND unseen separately: CAGR >= BenchCAGR + 0.02, OR (|MaxDDPct| <= 0.6 * |BenchMaxDD| AND CAGR >= 0.7 * BenchCAGR).
7. vs the same list equal-weight (EW), build AND unseen separately: strategy CAGR >= EW CAGR + 0.005 AND strategy |MaxDDPct| <=
   0.85 * |EW MaxDD|. EW = standalone script on lab/data/1Day, rows after 2022-12-31 deleted, list = the eligible set, rebalanced
   at the close of the first date and of the first date of each later month, cost 0.0005 * sum|target - current|, start 100000,
   0.0005 of holdings deducted at the end, no interest; periods build 2017-01-01..2022-12-31, unseen 2010-11-01..2016-12-31.

Expected: 80-150 trade rows a year.

## 7. Known risks
- Survivorship: today's survivors have low failure risk, which helps low-beta stocks as much as others; the EW comparison
  controls the average bias but not the interaction.
- Low-beta stocks are heavily sector-tilted (staples, utilities, pharma); the result may be a sector bet, and it trails in
  the long growth rally of 2010-2021.
- Beta from 252 days is noisy; the DHR-type artifact scan is required.
- Multiple testing: 74 ideas (75 journal rows) were tried before this batch of 12.
