# 0078 — Dow theory confirmation: hold SPY after industrials and transports both make highs, IEF after both make lows

## 1. Thesis & mechanism
Dow theory says a trend is real only when two related indexes confirm each other. Transports (IYT) are the economy's
demand-side tell: freight and travel rise before industrial output. When DIA (industrial leaders) and IYT both set new
63-day closing highs within a month of each other, goods demand and equity prices agree; both setting new lows signals a
broad growth scare. Leader/lagger confirmation is a lower-noise state variable than a single index trend, and the state
persists until the opposite confirmation, so switches are rare. It is a published technical doctrine rather than an
academic result; evidence is anecdotal. Different from 0022/0029 (one price vs average) and 0075 (counts of sectors).

## 2. Symbols, timeframe, benchmark
`symbols` order: SPY, IEF, DIA, IYT. Daily. Benchmark SPY. warmup_bars = 0. Daily bars close at 3:00 pm CT.

## 3. Exact rules
- Act only on complete bars (all 4). All orders market-on-close; signals use only bars before the current bar.
- Each complete bar: h = ctx.history(sym, 65) for DIA and IYT (valid only with 65 bars; else skip). Drop the current bar
  (64 left): P = last close, M63 = maximum and m63 = minimum of the 63 closes before P. HighEvent_s = P > M63;
  LowEvent_s = P < m63. Bar counter k increases by 1 per complete bar processed.
- Track per symbol: lastHigh_s = k of its latest HighEvent, lastLow_s likewise (state variables updated once per bar).
- BULL confirmation on this bar: at least one of DIA, IYT has a HighEvent on this bar AND both have lastHigh within the last
  21 bars (k - lastHigh <= 20). BEAR confirmation: the same with lows. If both on one bar (impossible in practice): ignore.
- State: initial (first bar with valid data): BULL if the last closes of SPY (history 201, drop current, 200 closes) are above
  their 200-close mean, else BEAR. Then BULL on a BULL confirmation, BEAR on a BEAR confirmation, otherwise unchanged.
- Holding: BULL = 100% SPY, BEAR = 100% IEF. If the held symbol differs from the state's symbol (or none is held): sell the
  held symbol, then buy with qty = floor(0.998 * ctx.cash / close). Max positions 1. No stop or target.

## 4. Parameters
High/low window 63 days (conventional quarter), confirmation window 21 days (conventional month), 200-day initial rule
(conventional), 0.998 buffer. Tunable numbers: 2.

## 5. Fills
Market-on-close with the signal lagged one bar (no look-ahead; sized at the fill price).

## 6. Pre-registered pass bar (fixed now)
Run build first; stop if it fails. PF = profit factor.
1. Build: PF >= 1.3 and Trades >= 30.
2. Unseen: PF >= 1.2 and NetPnL > 0.
3. slip2: PF >= 1.2.
4. strict and delay1m: PF > 0.8 * build PF.
5. Without best trade, build AND unseen separately: PF of the rest >= 1.1.
6. vs SPY, build AND unseen separately: CAGR >= BenchCAGR + 0.005, OR (|MaxDDPct| <= 0.6 * |BenchMaxDD| AND CAGR >= 0.7 * BenchCAGR).
7. vs constant mix CM (same average SPY share, no timing), build AND unseen separately: strategy CAGR >= CM CAGR + 0.005.
   CM is computed exactly as in spec 0075 section 6 (f = share of SPY-calendar dates on which SPY is held at the close, from
   trades.csv; IEF weight 1 - f; monthly rebalance; cost 0.0005 * sum|target - current|; standalone script; data rows after
   2022-12-31 deleted; build 2017-01-01..2022-12-31, unseen 2010-11-01..2016-12-31).
8. Drawdown cap, build AND unseen separately: |MaxDDPct| <= |BenchMaxDD| + 0.05.

Expected: 3-8 state changes a year (6-16 rows). Trades >= 30 in build may fail: that is the pre-registered outcome.

## 7. Known risks
- Slow confirmation: the second index sets its high late in a rally and its low late in a selloff, so exits come after most of
  the loss and re-entries after much of the rebound.
- IYT is oil-sensitive (airlines, trucking); 2014-15 oil collapse may create false bear states.
- DIA and IYT are both inside SPY; the confirmation may add nothing over SPY's own trend.
- Multiple testing: 74 ideas (75 journal rows) were tried before this batch of 12.
