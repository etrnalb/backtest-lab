# 0093 — Credit carry with a spread-trend stop (HYG and LQD held only while their ratio to IEF is above its 100-day average)

## 1. Thesis & mechanism
Corporate-bond ETFs pay a carry (price series here is dividend-adjusted, so total return is captured) that is earned in most months,
and lose it all in rare spread-widening episodes that persist for weeks because credit funds face redemptions, dealers hold little
inventory, and mutual-fund liquidity mismatch forces slow, trending selling. Staying in credit only while the credit/duration-matched
Treasury price ratio is in an uptrend collects carry and skips most widening trends. Payoff shape: bond-asset, low volatility,
long-only, quasi-income. Different from 0022 (credit ratio gates equity ETFs, whipsaw) and 0077 (short-horizon reversal of the ratio):
the traded asset is the credit ETF itself and the ratio gate has a hysteresis band.

## 2. Symbols, timeframe, benchmark
Symbols (saved): SPY (calendar + benchmark only, never traded), HYG, LQD, IEF (ratio denominator only, never traded). Daily.
warmup_bars = 105. Benchmark: SPY (reported); fair comparison = HYG/LQD 50/50 buy-and-hold (BH2) and SPY Calmar (gate 6C below).

## 3. Exact rules
- Processed bar: SPY, HYG, LQD, IEF all have a bar and the last 105 bars have the same dates as SPY's.
- For X in {HYG, LQD}: ratio_t = close_t(X) / close_t(IEF). M = mean of the last 100 ratios ending at t. State is per sleeve.
  - Flat and no pending order: ENTER when ratio_t >= 1.01 × M.
  - Held and no pending sell: EXIT (market sell all) when ratio_t <= 0.99 × M.
- Evaluate every processed bar. Entry/exit fill at the next processed bar's open.
- Sizing: buy qty = floor(min(A, B) / close_t(X)), A = 0.47 × ctx.portfolio_value, B = 0.97 × (ctx.cash − P), P = notional (qty × signal
  close) of other pending BUY orders only (o.qty > 0; known_bugs #36). Max 2 positions (one per ETF), gross never > 100%
  (#18, #21). No leverage. No stop other than the ratio exit. Proceeds stay in cash.
- Signal while holding: ignored. Held ETFs are checked every bar (#6).

## 4. Parameters
Ratio window 100 (conventional), band 1% each side (arbitrary), sleeve size 47% (conventional 50% less buffer), buffer 0.97
(conventional). Tunable: 2 (window, band).

## 5. Fills
Next open, both ways.

## 6. Pre-registered pass bar (fixed now)
Build 2017-01-01..2022-12-31; unseen 2010-11-01..2016-12-31. Build first; stop if it fails.
1. Build: PF >= 1.3 and Trades >= 30. 2. Unseen: PF >= 1.2 and NetPnL > 0. 3. slip2: PF >= 1.2.
4. strict = build (market orders only); delay1m: PF drops < 20%.
5. Without best trade, build AND unseen: PF >= 1.1.
6C. Default vs-SPY gate REPORTED; replaced by (build AND unseen): (a) CAGR >= 3%; (b) CAGR/|MaxDDPct| >= SPY's of the period (build 0.33;
    unseen 0.71) AND >= BH2's; (c) invested-time-weighted: net P&L positive in at least 4 of 6 calendar years in each period.
Why fair: a credit-carry book cannot beat SPY's raw return; it must offer better return per unit of drawdown than both SPY and the
untimed credit pair, otherwise the filter adds nothing. Expected: 15-40 trades a year.

## 7. Known risks
- 2017-2021 credit bull inflates carry; March 2020 spread jump happened in 2-3 weeks (a 100-day filter may exit late: gap risk on the
  worst days). HYG distribution adjustment makes price reflect yield; engine pays no interest on idle cash.
- Whipsaw around 2018 Q4 and 2022; the ratio mixes credit spread and duration noise (IEF).
- 92 ideas tested before this: multiple testing.
