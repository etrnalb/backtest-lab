# 0043 — Late-day momentum on big days (trade the last 30 minutes in the day's direction)

## 1. Thesis & mechanism
Leveraged-ETF rebalancing and dealers who are short options must trade in the direction of the day's move near the close,
pushing big moves further in the last half hour (Baltussen, Da, Lammers, Martens 2021, "Hedging demand and market
intraday momentum"). Weak candidate: the effect is a few basis points against 10 bps round-trip slippage.

## 2. Symbols, timeframe, benchmark
`symbols` order: SPY, QQQ, IWM, DIA. Intraday 30-minute bars (timeframe "30Min"), Alpaca from 2016; none saved yet.
Benchmark SPY. warmup_bars = 400. Bar labels are START times in Central Time: the 14:00 bar closes 14:30; the 14:30 bar
closes 15:00. The data may contain pre-market and after-hours bars; only the labels named below trigger anything.

## 3. Exact rules
- Early-close date = a weekday July 3, a weekday December 24, or the day after the fourth Thursday of November.
- Previous regular close C0 of a symbol: the close of the latest bar in its history dated before today that is labelled
  14:30 on a non-early-close date, or labelled 11:30 on an early-close date. Search ctx.history(sym, 400). None = skip.
- Entry, per symbol: only on a bar labelled 14:00, on a date that is not an early-close date, if the symbol has that bar,
  no position and no pending order. r = close_t / C0 - 1.
  - r > 0.01: buy at next open (the 14:30 bar's open).
  - r < -0.01: sell short at next open.
  - otherwise (including exactly +/-0.01): nothing.
- Exit: on any bar whose label is not 14:00, if a position is held in a symbol that has a bar at t: close it at this
  bar's close (normally the 14:30 bar, at 15:00 CT).
- Sizing (cash safety, 8% buffer): qty = floor(0.23 * ctx.portfolio_value / close_t) per symbol, longs and shorts, value
  read once per bar. Gross exposure at most 92%.
- Max positions 4 (one per symbol). No ranking, stop or target.

## 4. Parameters
- Threshold 1% (arbitrary), entry 30 minutes before the close (conventional). Tunable numbers: 2.

## 5. Fills
Entry next open (default). Exit market-on-close of the 14:30 bar: the exit time is fixed by the clock and needs no
signal.

## 6. Pre-registered pass bar (fixed now)
Run build first; stop if it fails. PF = profit factor. Intraday periods: build 2019-2022, unseen 2016-03 to 2018.
1. Build: PF >= 1.3 and Trades >= 30.
2. Unseen: PF >= 1.2 and NetPnL > 0.
3. slip2: PF >= 1.2.
4. strict and delay1m: PF > 0.8 * build PF.
5. Without best trade, build AND unseen separately: drop the one trades.csv row with the highest (P&L - Fees); PF of the
   remaining rows >= 1.1.
6. vs SPY, build AND unseen separately (stats.json): CAGR > BenchCAGR, OR (|MaxDDPct| <= 0.6 * |BenchMaxDD| AND
   CAGR >= 0.7 * BenchCAGR).
7. EXTRA (more than costs), build AND unseen separately: mean over trades.csv rows of the direction-adjusted return
   (Buy: Exit/Entry - 1; Sell: 1 - Exit/Entry) >= 0.0005.

Expected: about 60-150 trade rows a year, clustered in volatile years.

## 7. Known risks
- Very likely fails: low exposure (gate 6) and costs.
- 2020 alone may supply the result.
- Needs an Alpaca key; free-feed history may have gaps. Borrow cost for shorts is ignored.
