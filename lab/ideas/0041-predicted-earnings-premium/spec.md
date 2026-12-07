# 0041 — Predicted-announcement premium (buy a few days before a news day is expected to recur)

## 1. Thesis & mechanism
Stocks tend to earn a premium around scheduled earnings announcements: attention draws buyers and holders demand pay for
event risk (Frazzini & Lamont 2007). Announcements recur about every 63 trading days, so past "news days" (big volume and
big move) both one quarter and one year ago predict the next one without any earnings calendar. Designed after seeing
0027 and 0031, which bought AFTER a volume/price event; this buys BEFORE its expected repeat.
SURVIVORSHIP BIAS: today's S&P 100.

## 2. Symbols, timeframe, benchmark
`symbols` order: SPY first (calendar/benchmark, never traded), then the tickers of lab/universes/sp100.txt in file order
with BK replaced by BNY (101 tickers), hardcoded. All saved. Daily (1Day). Benchmark SPY. warmup_bars = 320.

## 3. Exact rules
- If SPY has no bar at t: do nothing (counters do not advance either).
- All bar offsets use the stock's own bars; offset 0 is the bar at t, offset k is k bars earlier.
- Bar j is an "event bar" if volume_j >= 2 * V_j AND |r_j| >= 2 * sd_j AND sd_j > 0. r_j = close_j / close_(j-1) - 1.
  V_j = mean volume of the 50 bars before j (V_j must be > 0). sd_j = population standard deviation of the 60 daily
  returns ending at bar j-1.
- Eligible: has a bar at t, at least 311 bars, not held, no pending order.
- Signal: at least one event bar at an offset from 55 to 60 inclusive AND at least one event bar at an offset from 244
  to 249 inclusive (next announcement expected 3-8 bars ahead).
- Exit: age[sym] = 0 when the buy order is placed. On each later call where the stock is held and has a bar, age += 1;
  if age >= 10: sell all at next open and delete the counter.
- Each bar: exits first, then entries. A stock exiting on t cannot be bought on t. Signals while holding are ignored.
- Max positions 10. Free slots = 10 - (held - exiting on t) - pending buys.
- Ranking: highest volume_j / V_j among the stock's qualifying event bars at offsets 55-60, first; tie: ticker
  alphabetical. Unfilled signals are discarded (they may fire again on a later bar if still true).
- Sizing (cash safety, 12% buffer): P = ctx.cash + sum of qty * close_t over positions sold on this bar; S = 0.88 * P.
  For each buy: qty = floor(max(0, min(0.88 * ctx.portfolio_value / 10, S)) / close_t); S = S - qty * close_t.
  qty 0 = no order.
- No stop, target or trims.

## 4. Parameters
- Volume 2x (conventional), move 2 sd (arbitrary), hold 10 bars (arbitrary), 10 slots (arbitrary). Windows 55-60 and
  244-249 follow from the 63/252-day calendar (fixed). Tunable numbers: 4.

## 5. Fills
Next open (default).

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
7. EXTRA (more than drift), build AND unseen separately: mean over trades.csv rows of (Exit Price / Entry Price - 1)
   >= 0.006.
8. EXTRA (survivorship haircut), build AND unseen separately: if gate 6 is met only by the return route, CAGR must be
   >= BenchCAGR + 0.02.

Expected: about 30-80 trades a year (uncertain).

## 7. Known risks
- Often in cash, so likely to miss gate 6 on return.
- Event bars are a rough proxy for earnings; the signal may be noise.
- Survivorship; signals cluster in earnings seasons, so slots fill and ranking matters.
