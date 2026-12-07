# 0062 — Quarter-end window dressing: swap SPY for the quarter's best sectors in the last two weeks of the quarter

## 1. Thesis & mechanism
Fund managers report holdings at quarter end and are paid on quarter-end marks, so they add to the quarter's winners before
the report date (Lakonishok et al. 1991 on window dressing; Carhart et al. 2002 on quarter-end marking up). We hold SPY and,
from about the 15th of the third month until the last weekday of the quarter, swap into the three sector/industry ETFs with
the best quarter-to-date return. It is calendar-specific, unlike the monthly momentum ideas 0020/0026.

## 2. Symbols, timeframe, benchmark
`symbols` order: SPY, XLK, XLF, XLE, XLV, XLI, XLY, XLP, XLU, XLB, SMH, XBI, KRE, XHB, IYT. Daily (1Day). Benchmark SPY.
warmup_bars = 0. The last 14 symbols are "the sector list".

## 3. Exact rules
- Act only on "complete bars": bars where all 15 symbols have a bar. Otherwise do nothing and change no state.
- All orders are market-on-close.
- Q = a quarter-end month (3, 6, 9, 12). LW(Q) = the last Monday-to-Friday date of that month in that year (holidays are
  not considered).
- Entry condition at bar t: t.month is in {3,6,9,12} AND t.day >= 15 AND date(t) < LW(t.month) AND no entry has yet been made
  for this (year, month).
- Ranking: for each sector ETF, h = ctx.history(sym, 80); b = the last bar in h dated before the first day of the current
  calendar quarter; s = h[-2] (previous bar). score = s.c / b.c - 1. If any of the 14 has no such b, skip this event (stay in
  SPY and mark the event used). Take the 3 highest scores; ties go to the earlier symbol in the list.
- Entry action: sell all SPY, then B = 0.998 * ctx.cash / 3, measured once; buy qty = floor(B / close_t) of each of the 3, in
  rank order.
- Exit condition (while holding sectors): date(t) >= LW(entry month, entry year), OR t.month differs from the entry month.
- Exit action: sell all three, then buy qty = floor(0.998 * ctx.cash / SPY close_t) of SPY.
- First call of the test: if the entry condition is true, rank and buy the 3 sectors directly (same B formula); otherwise
  buy SPY with qty = floor(0.998 * ctx.cash / SPY close_t).
- No resizing, stop or target. A symbol with qty = 0 is skipped. Max positions 3.

## 4. Parameters
Entry day 15 (arbitrary), 3 sectors (arbitrary), quarter-to-date ranking (conventional). Tunable numbers: 2.

## 5. Fills
Market-on-close; entry signal lagged one bar, exit is a calendar rule. Justification: no look-ahead, and window-dressing
buying happens at the close.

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
7. Mean excess of overlay rows >= +0.20% in build AND unseen.
8. At least 40 overlay rows in build and in unseen.

Expected: 4 events a year, 16 rows a year.

## 7. Known risks
- Four events a year; one quarter (2020, 2022) can carry the result.
- Window dressing is documented mainly in single stocks; sector ETFs may show nothing.
- The core SPY exposure makes PF and gate 1 mostly market drift; gate 7 is the real test.
- Ends on the calendar's last weekday; if that day is a holiday the exit happens on the next month's first bar.
- Multiple testing: 58 ideas were tried before this batch of 10 (68 with it).
