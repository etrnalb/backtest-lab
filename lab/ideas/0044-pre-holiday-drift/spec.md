# 0044 — Pre-holiday drift (own index ETFs only for the session before a market holiday)

## 1. Thesis & mechanism
Short sellers close positions before market closures to avoid holding risk, selling pressure dries up, and mood is
better; returns on the day before a holiday have been far above average (Ariel 1990). Weak candidate: about 9 days a year
cannot reach SPY's return, and the effect is widely published.

## 2. Symbols, timeframe, benchmark
`symbols` order: SPY, QQQ, IWM, MDY. All saved. Daily (1Day). Benchmark SPY. warmup_bars = 5.

## 3. Exact rules
- Holiday set H, built by rule for years 2009-2027 (hardcoded logic; no data look-ahead):
  - New Year: January 1; if Sunday, January 2; if Saturday, no holiday.
  - Third Monday of January; third Monday of February; last Monday of May; first Monday of September; fourth Thursday of
    November.
  - Good Friday: 2009-04-10, 2010-04-02, 2011-04-22, 2012-04-06, 2013-03-29, 2014-04-18, 2015-04-03, 2016-03-25,
    2017-04-14, 2018-03-30, 2019-04-19, 2020-04-10, 2021-04-02, 2022-04-15, 2023-04-07, 2024-03-29, 2025-04-18,
    2026-04-03, 2027-03-26.
  - Juneteenth, 2022 onward: June 19; Saturday -> June 18; Sunday -> June 20.
  - July 4 and December 25: Saturday -> the Friday before; Sunday -> the Monday after.
  - Unscheduled closures are not included.
- For each h in H: E = latest weekday before h that is not in H. B = latest weekday before E that is not in H.
- Exit first: if holding and t's date >= the E of the current trade: sell all at this bar's close.
- Entry: if t's date equals some B (and the SPY bar exists), nothing is held and nothing was sold on this bar: buy all
  four at this bar's close and remember that E. If t's date is not exactly a B, no entry (a missed B is skipped).
- A symbol with no bar is skipped on entry; on exit it is sold at the close of its next bar.
- Sizing (cash safety, 8% buffer): qty = floor(0.23 * ctx.portfolio_value / close_t), value read once.
- Max positions 4. No ranking, stop or target.

## 4. Parameters
- One session held (conventional), 23% per ETF (structural). Tunable numbers: 0.

## 5. Fills
Market-on-close for entry and exit. Justification: the signal is the calendar only, known long in advance.

## 6. Pre-registered pass bar (fixed now)
Run build first; stop if it fails. PF = profit factor.
1. Build: PF >= 1.3 and Trades >= 30.
2. Unseen: PF >= 1.2 and NetPnL > 0.
3. slip2: PF >= 1.2.
4. strict and delay1m: PF > 0.8 * build PF.
5. Without best trade, build AND unseen separately: drop the one trades.csv row with the highest (P&L - Fees); PF of the
   remaining rows >= 1.1.
6. vs SPY, build AND unseen separately (stats.json): CAGR > BenchCAGR, OR (|MaxDDPct| <= 0.6 * |BenchMaxDD| AND
   CAGR >= 0.7 * BenchCAGR).
7. EXTRA, build AND unseen separately: mean over trades.csv rows of (Exit Price / Entry Price - 1) >= 0.0015.

Expected: about 36 trade rows a year (9 independent events).

## 7. Known risks
- Almost certain to fail gate 6 on return.
- The four ETFs are one bet; very small samples. Effect has faded since publication.
