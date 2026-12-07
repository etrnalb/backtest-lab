# 0080 — Breadth washout swap: after nearly every sector falls 1.5% in one day, swap SPY into QQQ and IWM for 5 days

## 1. Thesis & mechanism
When 8 or 9 of the 9 SPDR sectors fall at least 1.5% in a single day, the selling is indiscriminate: forced deleveraging,
margin calls, volatility-target funds and ETF redemptions rather than information about any sector. Such days are usually
near short-term lows and high-beta assets (growth, small caps) rebound most as the forced sellers finish. Different from 0013
and 0018 (RSI2 of one price), 0053 (volume), 0054 (VIXY spike): the trigger is cross-sectional breadth of a single-day
drop. Core SPY keeps the account invested; the overlay swaps into higher-beta ETFs.

## 2. Symbols, timeframe, benchmark
`symbols` order: SPY, QQQ, IWM, XLK, XLF, XLE, XLV, XLI, XLY, XLP, XLU, XLB. Daily. Benchmark SPY. warmup_bars = 0.
The last 9 are "the sectors". Daily bars close at 3:00 pm CT.

## 3. Exact rules
- Act only on complete bars (all 12). All orders market-on-close; signals use only bars before the current bar.
- First complete bar: buy SPY, qty = floor(0.998 * ctx.cash / close).
- Signal: on the current bar, look at the PRIOR complete bar d and the one before it: for each sector, r = close_d /
  close_{d-1} - 1. W = number of sectors with r <= -0.015. Signal if W >= 8. Needs 2 bars of history per sector.
- Entry (core in SPY, no overlay held, signal true): sell all SPY, then V = ctx.cash; buy QQQ qty = floor(0.5 * 0.998 * V /
  close of QQQ) and IWM qty = floor(0.5 * 0.998 * V / close of IWM). Record the bar number. Signals during an overlay are ignored.
- Exit: at the close of the 5th complete bar after the entry bar: sell QQQ and IWM, then buy SPY with 0.998 * cash.
- Max positions 2 (SPY alone otherwise). No stop or target.

## 4. Parameters
Sector drop 1.5% (arbitrary), count 8 of 9 (arbitrary), hold 5 days (conventional), 50/50 QQQ/IWM split. Tunable numbers: 3.

## 5. Fills
Market-on-close with the signal lagged one bar: the buy happens at the close of the day AFTER the washout day (no look-ahead,
sized at the fill price). The rebound day itself is therefore missed; that is the honest cost.

## 6. Pre-registered pass bar (fixed now)
Run build first; stop if it fails. PF = profit factor.
1. Build: PF >= 1.3 and Trades >= 30.
2. Unseen: PF >= 1.2 and NetPnL > 0.
3. slip2: PF >= 1.2.
4. strict and delay1m: PF > 0.8 * build PF.
5. Without best trade, build AND unseen separately: PF of the rest >= 1.1.
6. vs SPY, build AND unseen separately: CAGR >= BenchCAGR + 0.005, OR (|MaxDDPct| <= 0.6 * |BenchMaxDD| AND CAGR >= 0.7 * BenchCAGR).
7. Overlay rows (QQQ and IWM sells) >= 20 in build. Overlay mean excess, build AND unseen separately: per overlay trip, the
   average of the QQQ and IWM returns (entry fill to exit fill) minus SPY's close-to-close return over the same entry and exit
   dates, mean over trips >= +0.004.
8. Without the best 3 overlay trips, build mean excess > 0.

Expected: 3-8 overlay trips a year (each = 2 rows), clustered in 2018, 2020 and 2022.

## 7. Known risks
- Very few independent episodes; March 2020 contributes a large share of the trips and is both the best and worst case.
- QQQ and IWM can keep falling in a bear market: the swap adds beta on the way down.
- Thresholds were chosen knowing typical crash-day breadth; no tuning is allowed after results.
- Multiple testing: 74 ideas (75 journal rows) were tried before this batch of 12.
