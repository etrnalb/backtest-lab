# 0031 — News-jump drift on large stocks (buy after an unusual up day on heavy volume, hold 40 days)

## 1. Thesis & mechanism
A very large up move on heavy volume usually marks real news, often earnings. Investors anchor and funds build positions
over weeks (capacity limits), so prices keep drifting in the direction of the news (post-announcement drift; Chan 2003
on drift after news). Price and volume stand in for the announcement date, which the lab does not have.
Designed after seeing earlier lab results (0015 failed on stocks; 0027 tested volume alone on ETFs; the new angle is a
price jump AND volume on single stocks). SURVIVORSHIP BIAS: the universe is today's S&P 100, so results are optimistic.

## 2. Symbols, timeframe, benchmark
`symbols` order: SPY first (calendar/benchmark, never traded), then the 101 tickers of lab/universes/sp100.txt in file
order, hardcoded in the strategy (no file reads). Daily (1Day). Benchmark SPY. warmup_bars = 65. 100 tickers are saved;
BK is not yet saved.

## 3. Exact rules
- If SPY has no bar at t: do nothing (counters do not advance either).
- A stock is eligible on t if it has a bar at t, at least 62 bars up to and including t, no position, and no pending order.
- r = close_t / close_(t-1) - 1. sd = population standard deviation of the 60 daily returns ending at t-1.
  V = arithmetic mean of volume over the 50 bars ending at t-1. Bars are that stock's own bars (no gap filling).
- Signal: sd > 0 AND r > 3 * sd AND volume_t >= 2 * V.
- Exit: age[sym] is set to 0 when its buy order is placed. On each later call where the stock is held and has a bar,
  age += 1, then if age >= 40: sell all at next open and delete the counter (fill bar is age 1, so 40 sessions
  open-to-open). If the stock has no bar, age does not advance. A new buy starts again at 0.
- Order on each bar: exits first, then entries. A stock exiting on t cannot be bought on t. A new signal while holding is
  ignored and does not reset age.
- Max positions 10. Free slots = 10 - (held - exiting on t) - pending buys.
- Ranking: highest r / sd first; tie: ticker alphabetical. Unfilled signals are discarded (no queue).
- Sizing: P = ctx.cash + sum of qty * close_t over positions sold on this bar; S = 0.98 * P (2% buffer). For each buy:
  target = 0.98 * ctx.portfolio_value / 10; qty = floor(max(0, min(target, S)) / close_t); S = S - qty * close_t.
  qty 0 = no order (the slot is not given to the next candidate on that bar).
- No stop, no target, no trims.

## 4. Parameters
- Jump 3 sd (conventional), volume 2x (conventional), hold 40 days (arbitrary, within the drift literature), slots 10
  (arbitrary). Lookbacks 60 and 50 fixed by convention. Tunable numbers: 4.

## 5. Fills
Next open (default). The jump day itself is never captured.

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
7. EXTRA (survivorship haircut), build AND unseen separately: if gate 6 is met only by the return route, CAGR must be
   >= BenchCAGR + 0.02.

Expected: about 40-60 trades a year.

## 7. Known risks
- Survivorship: today's winners drift upward by construction; late additions (PLTR, UBER, GEV etc.) amplify this.
- PF gates mostly reflect long exposure to winners; the skeptic should compare with random 40-day holds of the same list.
- Jumps from takeovers or market-wide rebounds (2020) are not news about the firm.
- Drift in mega caps has weakened.
