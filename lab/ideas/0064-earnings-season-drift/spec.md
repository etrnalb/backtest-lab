# 0064 — Earnings-season industry drift: after the main reporting weeks, hold the season's best sectors for a month

## 1. Thesis & mechanism
News in the first reports of a season spreads slowly across an industry and into later guidance, estimate revisions and fund
allocations (Ramnath 2002 on intra-industry information transfer; Hou 2007 on slow industry diffusion). In January, April,
July and October we rank sector ETFs by their return since the month began, which is when the market reacts to reports, and
swap SPY into the top three for about a month. Cousin of 0027/0031 (event drift) and of momentum, but it only acts after
reporting weeks and ranks a window of under one month.

## 2. Symbols, timeframe, benchmark
`symbols` order: SPY, XLK, XLF, XLE, XLV, XLI, XLY, XLP, XLU, XLB, SMH, XBI, KRE, XHB, IYT. Daily (1Day). Benchmark SPY.
warmup_bars = 0. The last 14 symbols are "the sector list".

## 3. Exact rules
- Act only on "complete bars": bars where all 15 symbols have a bar. Otherwise do nothing and change no state.
- All orders are market-on-close.
- Entry condition at bar t: t.month in {1,4,7,10} AND t.day >= 25 AND no entry has yet been made for this (year, month).
- Ranking: for each sector ETF, h = ctx.history(sym, 30); b = the last bar in h dated before the 1st of month t; s = h[-2]
  (previous bar). score = s.c / b.c - 1. If any of the 14 has no such b, skip this event (stay in SPY and mark it used).
  Take the 3 highest; ties go to the earlier symbol in the list.
- Entry action: sell all SPY, then B = 0.998 * ctx.cash / 3, measured once; buy qty = floor(B / close_t) of each, rank order.
- Exit condition (while holding sectors), with E = entry month + 1 (never crosses a year: 2, 5, 8, 11): (t.month = E AND
  t.day >= 25), OR t is in any month later than E or a later year.
- Exit action: sell all three, then buy qty = floor(0.998 * ctx.cash / SPY close_t) of SPY.
- First call of the test: if the entry condition is true, rank and buy the 3 sectors (same B formula); otherwise buy SPY with
  qty = floor(0.998 * ctx.cash / SPY close_t).
- No resizing, stop or target. Skip a symbol if qty = 0. Max positions 3.

## 4. Parameters
Entry/exit day 25 (arbitrary), 3 sectors (arbitrary), month-to-date ranking (arbitrary), hold about one month (conventional).
Tunable numbers: 3.

## 5. Fills
Market-on-close; ranking lagged one bar. Justification: no look-ahead, and sizing at the fill price.

## 6. Pre-registered pass bar (fixed now)
Run build first; stop if it fails. PF = profit factor. "Overlay rows" = rows whose symbol is not SPY. "Excess" for an overlay
row = (P&L - Fees) / (Entry Price * Quantity) minus (SPY close on exit date / SPY close on entry date - 1).
1. Build: PF >= 1.3 and Trades >= 30.
2. Unseen: PF >= 1.2, NetPnL > 0 and Trades >= 30.
3. slip2: PF >= 1.2.
4. strict and delay1m: PF > 0.8 * build PF.
5. Without best trade, build AND unseen separately: drop the one row with the highest (P&L - Fees); PF of the rest >= 1.1.
6. vs SPY, build AND unseen separately (stats.json): CAGR >= BenchCAGR + 0.005 (stricter than default), OR
   (|MaxDDPct| <= 0.6 * |BenchMaxDD| AND CAGR >= 0.7 * BenchCAGR).
Extra (stricter):
7. Mean excess of overlay rows >= +0.40% in build AND unseen.
8. At least 40 overlay rows in build and in unseen.

Expected: 4 events a year, 16 rows a year.

## 7. Known risks
- Four events a year; sector ETFs may price earnings news at once.
- The core SPY exposure makes PF mostly market drift; gate 7 is the real test.
- Not independent of 0062 (same sector list, same swap shape); count them as correlated tries.
- Multiple testing: 58 ideas were tried before this batch of 10 (68 with it).
