# 0045 — Tax-loss rebound switch (SPY most of the year; the year's 20 worst stocks mid-December to late January)

## 1. Thesis & mechanism
Taxable holders sell losers before December 31 to book losses, and managers drop them before year-end reports; once that
forced selling stops, prices recover in January (Reinganum 1983; Ritter 1988). Holding SPY the rest of the year makes the
comparison with SPY fair. Designed after seeing earlier lab results (low-exposure ideas failed the SPY return floor).
SURVIVORSHIP BIAS: today's S&P 100 losers are by definition losers that survived. Strongly optimistic.

## 2. Symbols, timeframe, benchmark
`symbols` order: SPY first (traded as the core, and benchmark), then the tickers of lab/universes/sp100.txt in file order
with BK replaced by BNY (101 tickers), hardcoded. All saved. Daily (1Day). Benchmark SPY. warmup_bars = 5.

## 3. Exact rules
- If SPY has no bar at t: do nothing. If any order is pending, or any held symbol has no bar at t: do nothing today.
- Loser window = (month 12 and day >= 15) OR (month 1 and day < 24).
- A. Switch to losers: month 12, day >= 15, and this December has not been processed yet. Mark it processed (on the
  first such bar, whether or not it succeeds).
  - Eligible stock: bar at t and at least one bar dated in the previous calendar year (use history(sym, 300)).
  - ytd = close_t / close of its last bar of the previous calendar year - 1. If fewer than 50 are eligible: do nothing
    more.
  - Take the 20 lowest ytd (sign does not matter); tie: ticker alphabetical.
  - Sell SPY if held (placed first), then buy the 20 at next open.
  - P = ctx.cash + SPY qty * SPY close_t (SPY part 0 if not held). qty = floor(0.88 * P / 20 / close_t) per stock.
- B. Switch back: stocks are held and t is outside the loser window: sell all stocks at next open (placed first), then
  buy SPY: P = ctx.cash + sum of qty * close_t of the stocks sold; qty = floor(0.92 * P / close_SPY).
- C. Core: nothing is held and A did not fire on this bar: buy SPY at next open, qty = floor(0.92 *
  ctx.portfolio_value / close_SPY).
- Cash safety: 12% buffer on stocks, 8% on SPY. Max positions 20. No stop, target, trims or other trades.

## 4. Parameters
- Entry from December 15 (arbitrary), exit from January 24 (arbitrary), 20 stocks (arbitrary). Tunable numbers: 3.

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
7. EXTRA (the loser leg itself), build AND unseen separately: using only rows whose symbol is not SPY, mean of
   (Exit Price / Entry Price - 1) >= 0.02.
8. EXTRA (survivorship haircut), build AND unseen separately: if gate 6 is met only by the return route, CAGR must be
   >= BenchCAGR + 0.01.

Expected: about 21 trade rows a year.

## 7. Known risks
- Only one event per year (6 in build): luck can dominate; Jan 2019 and Jan 2021 rebounds may carry it.
- Survivorship flatters losers most of all. Tax-loss effects are weak in mega caps.
- The 8% idle cash in SPY drags against the benchmark.
