# 0075 — Sector breadth gate: hold SPY while most sectors are in uptrends, else IEF

## 1. Thesis & mechanism
Index-level trend gates (0022 credit, 0029 trend, 0028 utilities) use one price. Breadth uses the participation of the 9
sectors: tops are often preceded by a shrinking number of sectors above their own long average (leaders narrow, laggards
roll over), and bear phases are broad. Portfolio managers de-risk sector by sector, so the count of sectors in downtrends
can lead the cap-weighted index, which is held up by a few mega-caps. Hysteresis (on at 6, off at 3) is meant to avoid the
weekly whipsaw that killed 0022. Weak evidence: classic technical-analysis breadth; expect 2018 and 2022 to decide it.

## 2. Symbols, timeframe, benchmark
`symbols` order: SPY, IEF, XLK, XLF, XLE, XLV, XLI, XLY, XLP, XLU, XLB. Daily (1Day). Benchmark SPY. warmup_bars = 0.
The last 9 are "the sectors". Daily bars close at 3:00 pm CT.

## 3. Exact rules
- Act only on "complete bars": all 11 symbols have a bar. Otherwise do nothing and change no state.
- All orders are market-on-close (at="close"). The signal uses only bars BEFORE the current bar (lagged one bar).
- Signal bar: the first complete bar of the test, and every complete bar whose ISO week differs from the previous complete
  bar's ISO week.
- For each sector: h = ctx.history(sym, 101). Valid only if it has 101 bars. Drop the current (last) bar, leaving 100.
  Above = (last of the 100 closes) > (mean of the 100 closes). N = number of sectors Above. If any sector is invalid: do
  nothing on this bar.
- State: ON if N >= 6; OFF if N <= 3; if N is 4 or 5 keep the previous state. At the first signal bar with valid data the
  state is ON if N >= 5, else OFF.
- Holding: ON = 100% SPY, OFF = 100% IEF. If the held symbol differs from the state's symbol (or nothing is held): sell the
  held symbol, then buy the state's symbol with qty = floor(0.998 * ctx.cash / close of the current bar), cash measured after
  the sell. Skip if qty = 0.
- A signal for a symbol already held does nothing. Max positions 1. No stop or target, no resizing.

## 4. Parameters
Lookback 100 days (arbitrary; 50/200 equally plausible), ON threshold 6 and OFF threshold 3 of 9 (arbitrary), weekly check
(conventional), 0.998 buffer (arbitrary). Tunable numbers: 3.

## 5. Fills
Market-on-close with the signal lagged one bar. Justification: no look-ahead, and sizing at the fill price (known_bugs #21).

## 6. Pre-registered pass bar (fixed now)
Run build first; stop if it fails. PF = profit factor.
1. Build: PF >= 1.3 and Trades >= 30.
2. Unseen: PF >= 1.2 and NetPnL > 0.
3. slip2: PF >= 1.2.
4. strict and delay1m: PF > 0.8 * build PF.
5. Without best trade, build AND unseen separately: drop the one row with the highest (P&L - Fees); PF of the rest >= 1.1.
6. vs SPY, build AND unseen separately (stats.json): CAGR >= BenchCAGR + 0.005, OR
   (|MaxDDPct| <= 0.6 * |BenchMaxDD| AND CAGR >= 0.7 * BenchCAGR).
7. vs constant mix CM (same average exposure, no timing), build AND unseen separately: strategy CAGR >= CM CAGR + 0.005.
8. Drawdown cap, build AND unseen separately: |MaxDDPct| <= |BenchMaxDD| + 0.05.

**CM (fixed now; standalone script, not the engine):** f = share of SPY-calendar dates in the period on which SPY is held at
the close, from that test's trades.csv (date d counts if Entry date <= d < Exit date of any SPY row). IEF weight = 1 - f.
Data: lab/data/1Day with every row dated after 2022-12-31 deleted first. Periods: build = 2017-01-01..2022-12-31; unseen =
2010-11-01..2016-12-31; calendar = SPY's dates. Rebalance to (f, 1 - f) at the close of the first date and the first date of
each later month; cost = 0.0005 * sum(|target - current value|), holdings then = target * (1 - cost / E). Start 100000, no
interest, deduct 0.0005 of holdings at the end. CAGR = (E_end / 100000)^(1 / years) - 1, years = (last - first).days / 365.25.

Expected: 4-12 switches a year (8-24 rows). Trades >= 30 in build may fail: that is the pre-registered outcome.

## 7. Known risks
- Whipsaw like 0022; 2021 to 2022 and Q4 2018 are the tests.
- Sector SPDRs are partly the same stocks as SPY, so breadth and index trend are correlated; the added information may be nil.
- The sector list and 100-day length were chosen knowing the index history; author knows 2018 and 2022.
- No cash interest in the engine: IEF carries the whole defensive yield.
- Multiple testing: 74 ideas (75 journal rows) were tried before this batch of 12 (0075-0086).
