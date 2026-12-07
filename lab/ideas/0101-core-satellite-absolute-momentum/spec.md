# 0101 — Core-satellite: 70% SPY held always + 30% satellite in the best absolute-momentum ETF of six

## 1. Thesis & mechanism
Past winners among broad asset classes keep winning for a few months because of slow-moving fund flows and under-reaction, but pure rotation
(0020, 0058, 0068) tied up the whole book and lost to SPY. A permanent 70% SPY core keeps the equity premium and limits tracking error, while a
30% satellite owns the single strongest of six dissimilar assets (QQQ, IWM, EFA, EEM, VNQ, GLD) by 126-day return, and sits in cash if none is
positive (absolute-momentum filter). Payoff shape: mostly index beta with a tactical sleeve. Different from 0051/0052 (SSO-core with a diversifier basket)
and 0053/0064 (SPY swaps into sectors): unlevered, six asset classes, one name at a time, monthly.

## 2. Symbols, timeframe, benchmark
Symbols (saved): SPY (core + calendar), QQQ, IWM, EFA, EEM, VNQ, GLD (satellite). Daily; warmup_bars = 130. Benchmark: SPY, default gate REQUIRED.

## 3. Exact rules
- Core: at the first processed bar of the test buy SPY with qty = floor(0.68 × ctx.portfolio_value / close_t) (fills next open). Never sold until the end of the test;
  never rebalanced.
- Satellite: on the first processed bar of each calendar month (known at its close), for each satellite X with a bar and a 127-bar history with same dates as SPY: r126 =
  close_t / close_(t-126) − 1. Best = the X with the highest r126, ties broken by list order QQQ, IWM, EFA, EEM, VNQ, GLD. If best r126 > 0 target = best, else target = none.
- If target = held satellite: do nothing. If target differs: market sell the held satellite (if any) and, if target exists, market buy qty = floor(min(0.29 × ctx.portfolio_value,
  0.97 × (ctx.cash − P + 0.97 × qty_old × close_t(old))) / close_t(target)); P = other pending BUY notional (o.qty > 0, #36). All at next open. Max 2 positions (core + one satellite);
  gross never > 100% (#18, #21). Satellite held is checked every month (#6).

## 4. Parameters
Lookback 126 days (conventional), core 70% / satellite 30% (conventional), universe six ETFs (fixed). Tunable: 2.

## 5. Fills
Next open, both ways.

## 6. Pre-registered pass bar (fixed now)
Build 2017-01-01..2022-12-31; unseen 2010-11-01..2016-12-31. Rows: satellite trades plus one core row at test end; known_bugs #19.
1. Build: PF >= 1.3 and Trades >= 30 (satellite rows only counted). 2. Unseen: PF >= 1.2 and NetPnL > 0 (satellite rows only). 3. slip2: PF >= 1.2.
4. strict = build; delay1m: drop < 20%. 5. Without best SATELLITE trade (never drop the core mark-to-market row), build AND unseen: PF >= 1.1.
6. Default vs-SPY gate REQUIRED, build AND unseen, on total equity (higher yearly return, OR drop >= 40% smaller with >= 70% of SPY's return).
7. Satellite-skill gate: strategy CAGR >= CAGR of 70% SPY + 30% equal-weight of the six satellites (monthly rebalanced, standalone) + 0.5 pt, both periods.
Expected: ~10-14 satellite switches a year (about 60-80 rows in build).

## 7. Known risks
- The core is 70% SPY: the combination can only add or subtract a few points from SPY; costs on frequent satellite switches matter.
- Momentum crashes (2009-like rebounds are outside data); six-asset list chosen with hindsight of what diversified.
- 92 ideas before this (rotation family 0020/0026/0058/0068 all failed vs SPY).
