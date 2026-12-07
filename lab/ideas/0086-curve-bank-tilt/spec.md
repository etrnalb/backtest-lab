# 0086 — Curve-steepening bank tilt: hold banks instead of SPY while long Treasuries lag short Treasuries

## 1. Thesis & mechanism
Banks earn the spread between long-term lending rates and short-term funding costs (net interest margin). When long Treasuries
underperform short Treasuries (the TLT/SHY price ratio falls), the curve is steepening on the long end and bank earnings
expectations improve; sell-side estimate revisions follow with a lag, and sector funds adjust slowly. The signal is a rate
curve proxy, not a bank price signal, so it is not a return rotation like 0020/0026/0058, and it differs from 0057 (rate level
by IEF return) and 0083 (inflation expectations). Hindsight warning: the idea is formed knowing banks did well in 2013 and
2021 and badly in March 2023 (not in these tests).

## 2. Symbols, timeframe, benchmark
`symbols` order: SPY, XLF, KRE, TLT, SHY. Daily. Benchmark SPY. warmup_bars = 0. Daily bars close at 3:00 pm CT.
SHY (iShares 1-3 Year Treasury Bond ETF, from 2002) is NOT yet in lab/data and must be downloaded once with tools/data.py.
TLT and SHY are signals only and are never bought.

## 3. Exact rules
- Act only on complete bars (all 5). All orders market-on-close; signals use only bars before the current bar.
- First complete bar: buy SPY, qty = floor(0.998 * ctx.cash / close).
- Signal bar: every complete bar whose ISO week differs from the previous complete bar's.
- Slope proxy: for TLT and SHY h = ctx.history(sym, 64); drop the current bar (63 left; 62 returns); S = ln((TLT_last / TLT_first)
  / (SHY_last / SHY_first)). Invalid = no change.
- State STEEP: enter when S <= -0.03; leave when S >= 0. No change otherwise (hysteresis).
- Entry (core SPY, state STEEP becomes true on a signal bar): sell all SPY; V = ctx.cash; buy XLF qty = floor(0.5 * 0.998 * V /
  close) and KRE qty = floor(0.5 * 0.998 * V / close).
- Exit (state leaves STEEP on a signal bar): sell XLF and KRE, then buy SPY with 0.998 * cash.
- Max positions 2. No stop or target.

## 4. Parameters
Window 62 returns (conventional quarter), enter -3% (arbitrary), exit 0 (natural), weekly check (conventional). Tunable numbers: 2.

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
7. vs constant mix CM (same share of time in banks, no timing), build AND unseen separately: strategy CAGR >= CM CAGR + 0.005.
   CM: f = share of SPY-calendar dates in the period on which XLF is held at the close (from trades.csv); weights SPY = 1 - f,
   XLF = f/2, KRE = f/2; monthly rebalance, cost 0.0005 * sum|target - current|, no interest, start 100000, 0.0005 of holdings
   deducted at the end; data from lab/data/1Day with rows after 2022-12-31 deleted; build 2017-01-01..2022-12-31, unseen
   2010-11-01..2016-12-31; standalone script.
8. Overlay rows (XLF/KRE sells) >= 20 in build; overlay mean excess vs SPY over the same dates >= +0.004, build AND unseen.

Expected: 3-8 STEEP episodes a year (6-16 overlay rows).

## 7. Known risks
- Banks trail SPY for most of 2010-2021 (low-rate era) and 2023 stress is outside the tests; the result may be a bank beta bet.
- Crude proxy: TLT/SHY moves with level as well as slope; inflation shocks (2022) lower TLT/SHY without helping banks.
- KRE has flash-crash prints (known_bugs #28 concerns range rules, not used here).
- SHY needs a download; adjusted-price artifacts from monthly distributions are small but check |daily return| > 1%.
- Multiple testing: 74 ideas (75 journal rows) were tried before this batch of 12.
