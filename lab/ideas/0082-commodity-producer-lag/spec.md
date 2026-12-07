# 0082 — Commodity-to-producer lead-lag: swap SPY into energy or materials when oil or commodities have run ahead of them

## 1. Thesis & mechanism
Equity investors who follow sector ETFs process commodity news slowly (gradual information diffusion; Hong, Torous and
Valkanov 2007: industry returns lead the market; Driesprong et al. 2008: oil returns predict stock returns with a lag). If
oil (USO) or broad commodities (DBC) rose well above what energy stocks (XLE) or materials stocks (XLB) have priced over the
same 21 days, producers catch up over the following weeks as analysts revise earnings. Different from 0060 (customer-supplier
lead-lag by sector momentum) and 0061 (oil as a timing gate on SPY/IEF): here the commodity ETF is a leading input and the
equity sector ETF is bought only when the gap is large.

## 2. Symbols, timeframe, benchmark
`symbols` order: SPY, USO, XLE, DBC, XLB. Daily. Benchmark SPY. warmup_bars = 0. Daily bars close at 3:00 pm CT.
Pairs: (USO, XLE) and (DBC, XLB). USO and DBC are only used as signals and are never bought.

## 3. Exact rules
- Act only on complete bars (all 5). All orders market-on-close; signals use only bars before the current bar.
- First complete bar: buy SPY, qty = floor(0.998 * ctx.cash / close).
- Signal bar: every complete bar whose ISO week differs from the previous complete bar's. For each pair (c, f): h = history(sym,
  23); drop the current bar (22 left); L = (c_last / c_first - 1) - (f_last / f_first - 1), where first = the 22nd closing back
  from the last (21 returns). Invalid = skip.
- Entry (on a signal bar; no overlay held): list the pairs with L >= 0.06. If none: nothing. If one: swap 100% into its follower.
  If both: swap 50/50 into XLE and XLB. Swap = sell all SPY, then buy with B = 0.998 * ctx.cash / (number of followers), qty =
  floor(B / close). Record the entry bar number.
- Exit: on a signal bar, a held follower is sold if its pair has L <= 0 or 21 complete bars have passed since entry. When all
  followers are sold, buy SPY with 0.998 * cash. A held follower stays if its pair's L is between 0 and 0.06; a new
  qualifying pair is not added while an overlay is held.
- Max positions 2. No stop or target.

## 4. Parameters
Window 21 days (conventional month), gap threshold 6 points (arbitrary), weekly check (conventional), max hold 21 days
(conventional). Tunable numbers: 2.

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
7. Overlay rows (XLE/XLB sells) >= 20 in build. Overlay mean excess, build AND unseen separately: per overlay row, return of
   the follower from entry fill to exit fill minus SPY's return from the same entry date close to the same exit date close,
   mean >= +0.004.
8. Without the best 3 overlay rows, build mean excess > 0.

Expected: 6-14 overlay rows a year.

## 7. Known risks
- USO has large contango drag and reverse splits; a USO gap can be a futures-roll artifact rather than information. Reviewer:
  scan USO for |daily return| > 15% (April 2020) and for split jumps.
- Energy and materials rallies are often sector momentum; the same trades may be pure momentum with SPY-beating beta.
- Two pairs, few independent episodes (2011, 2016, 2020-22 commodity rallies).
- Multiple testing: 74 ideas (75 journal rows) were tried before this batch of 12.
