# 0037b — Option-expiration week long (index ETFs into the third Friday)

> Version b (orchestrator, autopilot): 0037 failed code review because a 2% buffer allowed ~104% exposure on large overnight
> gaps (price data only). Only change: buffer 2% -> 6%. Fixed before any gauntlet run. A reviewer smoke run had printed a
> short-window summary line for 0037; it was not used. Pass bar unchanged.

## 1. Thesis & mechanism
In the week of monthly option expiration, expiring open interest and decaying time value make dealers unwind hedges, which
has tended to mean buying the large, optionable underlyings (Stivers & Sun 2013, "Returns and option activity over the
option-expiration week for S&P 100 stocks"). Designed after seeing earlier lab results (0019 and 0024 were other calendar
windows).

## 2. Symbols, timeframe, benchmark
`symbols` order: SPY, QQQ, DIA, IWM. All saved. Daily (1Day). Benchmark SPY. warmup_bars = 5.

## 3. Exact rules
- F = the third Friday (calendar date, holidays not removed) of the month of bar t's date d.
- Entry, per symbol: it has a bar at t, no position, no pending order, F - 8 days <= d <= F - 7 days, and no buy order was
  already placed for this F. Buy at next open (normally Friday of the prior week's open, since the signal is that
  Thursday).
- Exit, per symbol: held and d >= F_entry - 1 day, where F_entry is the F stored at entry (normally the Thursday signal,
  filled at the third Friday's open). Sell at next open. Holiday cases follow these date rules mechanically.
- If SPY has no bar at t: do nothing.
- Sizing: qty = floor(0.94 * ctx.portfolio_value / 4 / close_t) (6% buffer), portfolio value read once per bar. Max 4
  positions, one per symbol, no ranking. No stop or target.

## 4. Parameters
- Entry window (F-8 to F-7) and exit date (F-1): structural, defined by the calendar. Symbol list arbitrary. Tunable: 0.

## 5. Fills
Next open (default).

## 6. Pre-registered pass bar (fixed now; 38th idea in this lab)
Run build first; stop if it fails. PF = profit factor.
1. Build: PF >= 1.3 and Trades >= 30.
2. Unseen: PF >= 1.2 and NetPnL > 0.
3. slip2: PF >= 1.2.
4. strict and delay1m: PF > 0.8 * build PF.
5. Without best trade, build AND unseen separately: drop the one trades.csv row with the highest (P&L - Fees); PF of the
   remaining rows >= 1.1.
6. vs SPY, build AND unseen separately (stats.json): CAGR > BenchCAGR, OR (|MaxDDPct| <= 0.6 * |BenchMaxDD| AND
   CAGR >= 0.7 * BenchCAGR).
7. EXTRA (more than drift), build AND unseen separately: arithmetic mean over trades.csv rows of
   (Exit Price / Entry Price - 1) >= 0.003.

Expected: 48 trade rows a year (12 independent events).

## 7. Known risks
- Very weak chance against gate 6: invested about a quarter of the time.
- Only 12 events a year; four symbols move together.
- Published on S&P 100 stocks; ETF version is an extrapolation, and weekly and daily options have changed the flows.
