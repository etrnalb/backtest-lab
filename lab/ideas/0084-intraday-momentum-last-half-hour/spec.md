# 0084 — Intraday momentum: the first half-hour plus the 13:30-14:00 bar predict the last half-hour

## 1. Thesis & mechanism
Gao, Han, Li and Zhou (2018, "Market intraday momentum") find that the S&P 500 ETF's return in the first 30 minutes
(including the overnight gap) and in the second-to-last 30 minutes predicts the last 30 minutes' return, because of
infrequent portfolio rebalancing, late informed trading and dealer hedging of options. Here the two returns are summed and the
last half hour is traded in their direction when the sum exceeds 0.4%. 0043 tested a different trigger (the whole-day return
above 1% at 14:00) and lost money every year; this uses a lower, two-part trigger. Costs (10 bps round trip at default
slippage) are the main enemy; the published effect is on the order of 3-8 bps.

## 2. Symbols, timeframe, benchmark
`symbols` order: SPY, QQQ, IWM, DIA. 30-minute bars (lab/data/30Min, Alpaca from 2016). Benchmark SPY. warmup_bars = 400.
Bar labels are START times in Central Time: the 08:30 bar closes 09:00; the 14:00 bar closes 14:30; the 14:30 bar closes
15:00. Only the labels named below trigger anything.

## 3. Exact rules
- Early-close date = a weekday July 3, a weekday December 24, or the day after the fourth Thursday of November: no trading.
- Previous regular close C0: the close of the latest bar in ctx.history(sym, 400) dated before today, labelled 14:30 on a
  non-early-close date, or labelled 11:30 on an early-close date. None = skip.
- Entry, per symbol: only on a bar labelled 14:00, if the symbol has that bar and today's 08:30 bar (found in history), no
  position, no pending order. r1 = close of today's 08:30 bar / C0 - 1. r13 = close of the 14:00 bar / open of the 14:00 bar - 1.
  S = r1 + r13. If S > 0.004: buy at next open (the 14:30 bar's open). If S < -0.004: sell short at next open. Otherwise nothing.
- Exit: on the bar labelled 14:30 close any position at that bar's close (at="close"). Safety: any position on a bar dated
  after its entry date is closed at that bar's close.
- Sizing: qty = floor(0.23 * ctx.portfolio_value / close of the 14:00 bar), per symbol, longs and shorts; max gross 92%.
  Max positions 4. No stop or target.

## 4. Parameters
Threshold 0.4% (arbitrary), entry 14:30 for the last 30 minutes (conventional; the paper's window). Tunable numbers: 1.

## 5. Fills
Entry next open (default). Exit market-on-close of the 14:30 bar (fixed by the clock).

## 6. Pre-registered pass bar (fixed now)
Intraday periods: build 2019-2022, unseen 2016-03 to 2018. Run build first; stop if it fails. PF = profit factor.
1. Build: PF >= 1.3 and Trades >= 30.
2. Unseen: PF >= 1.2 and NetPnL > 0.
3. slip2: PF >= 1.2.
4. strict and delay1m: PF > 0.8 * build PF.
5. Without best trade, build AND unseen separately: PF of the rest >= 1.1.
6. vs SPY, build AND unseen separately: CAGR > BenchCAGR, OR (|MaxDDPct| <= 0.6 * |BenchMaxDD| AND CAGR >= 0.7 * BenchCAGR).
7. EXTRA (more than costs), build AND unseen separately: mean over trades.csv rows of the direction-adjusted return (Buy:
   Exit/Entry - 1; Sell: 1 - Exit/Entry) >= 0.0005.
8. Long rows and short rows each reported separately (build): both PF >= 1.0 (a one-sided result counts as a failure).

Expected: 60-150 trade rows a year. Gate 6 is probably failed by low exposure: say so in the verdict.

## 7. Known risks
- Costs: the effect is smaller than the 10 bps round trip; quite likely fails PF and gate 7.
- The published effect was strongest in 2008-2013 volatility; weaker later (the unseen period 2016-2018 is calm).
- Short-sale borrow cost is ignored.
- Related to 0043 (same exit, different trigger): correlated try.
- Multiple testing: 74 ideas (75 journal rows) were tried before this batch of 12.
