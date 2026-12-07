# 0083 — Inflation-expectations tilt: shift half of SPY into energy/materials when TIPS outperform Treasuries, into QQQ when they lag

## 1. Thesis & mechanism
The price ratio TIP/IEF rises when market inflation expectations (breakevens) rise. Rising breakevens raise the revenue
outlook of commodity producers (energy, materials) and raise the discount rate on long-duration growth stocks; falling
breakevens do the opposite. Positioning in sector funds adjusts slowly to this macro state. The signal is a macro state, not
a price trend of the sectors themselves, so it differs from 0057 (rate regime by IEF return), 0042 (calendar) and 0067 (sector
trend confirmed by bonds). Half of the book stays in SPY to limit the tracking error. Hindsight warning: the build period
contains the 2021-22 inflation shock; the unseen period contains the 2010-2016 disinflation.

## 2. Symbols, timeframe, benchmark
`symbols` order: SPY, QQQ, XLE, XLB, TIP, IEF. Daily. Benchmark SPY. warmup_bars = 0. Daily bars close at 3:00 pm CT.
TIP (iShares TIPS Bond ETF, from 2003) is NOT yet in lab/data and must be downloaded once with tools/data.py before running.
TIP and IEF are only signals and are never bought.

## 3. Exact rules
- Act only on complete bars (all 6). All orders market-on-close; signals use only bars before the current bar.
- Signal bar: the first complete bar of the test and every one whose calendar month differs from the previous one's.
- For TIP and IEF: h = ctx.history(sym, 65); drop the current bar (64 left); BE = ln((TIP_last / TIP_first) / (IEF_last / IEF_first)),
  first = the 64th closing, i.e. 63 returns. Invalid = no signal change.
- Regime: UP if BE >= +0.010; DOWN if BE <= -0.010; else FLAT.
- Targets: FLAT = 100% SPY. UP = 50% SPY, 25% XLE, 25% XLB. DOWN = 50% SPY, 50% QQQ.
- Execution on a signal bar when the regime differs from the previous signal bar's (or at the first signal bar, or on the first
  signal bar of each calendar year as a full reset): sell every holding; V = ctx.cash; buy each target symbol with qty =
  floor(weight * 0.998 * V / close). No change when the regime is unchanged (weights drift).
- Max positions 3. No stop or target.

## 4. Parameters
Window 63 days (conventional quarter), threshold 1.0% (arbitrary), 50% tilt (arbitrary), monthly (conventional), annual
reset. Tunable numbers: 3.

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
7. vs constant mix CM (same average weights, no timing), build AND unseen separately: strategy CAGR >= CM CAGR + 0.005.
   CM: f_UP, f_DOWN = share of SPY-calendar dates in the period (from the strategy's regime log, as the share of dates on which
   XLE is held, resp. QQQ is held in a DOWN regime); weights SPY = 1 - 0.5 f_UP - 0.5 f_DOWN, XLE = 0.25 f_UP, XLB = 0.25 f_UP,
   QQQ = 0.5 f_DOWN; monthly rebalance, cost 0.0005 * sum|target - current|, no interest, start 100000, 0.0005 of holdings
   deducted at the end; data from lab/data/1Day with rows after 2022-12-31 deleted; build 2017-01-01..2022-12-31, unseen
   2010-11-01..2016-12-31; standalone script.
8. Tilt rows: sector sleeve mean excess (XLE/XLB vs SPY over the same dates, per held row) in UP and QQQ vs SPY in DOWN
   reported separately for build and unseen; informational, no pass/fail.

Expected: 6-12 regime changes a year (rows: ~20-40 a year given the sell-all reset).

## 7. Known risks
- Both regimes depend on the 2021-22 episode in build; unseen has little UP.
- Energy and materials are also momentum-driven: UP may just buy a commodity rally already under way.
- QQQ in DOWN adds tech beta in a regime where yields fall; it can coincide with growth scares.
- TIP needs a download: runner must confirm TIP adjusted prices have no distribution artifacts (TIPS pay semiannual
  dividends; reviewer scans for |daily return| > 3%).
- Multiple testing: 74 ideas (75 journal rows) were tried before this batch of 12.
