# 0095 — Silver/gold ratio as a cyclical-demand gate: SPY while the ratio is above its 100-day average, else IEF

## 1. Thesis & mechanism
Roughly half of silver demand is industrial while gold is almost purely monetary, so SLV/GLD rises when markets price stronger
real-economy demand and speculative risk appetite, and falls in growth scares and liquidity squeezes (the ratio fell before and during
2008, 2011, 2015, 2018 Q4, 2020 Q1 and 2022). Because commodity metals respond to growth news in thin futures markets before slowly
repricing equities, the ratio may lead equity risk appetite by days to weeks. Payoff shape: always invested, SPY or Treasuries.
Different from 0022 (credit ratio), 0028 (defensive-sector ratio) and 0078 (Dow theory): the signal is a precious-metals ratio.

## 2. Symbols, timeframe, benchmark
Symbols (saved): SPY (traded), IEF (traded), SLV, GLD (signal only). Daily; warmup_bars = 105. Benchmark: SPY, REQUIRED (default
gate) plus constant-mix gate below.

## 3. Exact rules
- Processed bar: SPY, IEF, SLV, GLD all have a bar and last 105 bars have identical dates.
- R_t = close_t(SLV)/close_t(GLD); M = mean of last 100 R values ending at t. Check on the first processed bar of each ISO week
  (known at its own close; known_bugs #33 avoided by not using a holiday list).
- State starts SPY. If state = SPY and R_t < 0.98 × M: switch to IEF. If state = IEF and R_t > 1.02 × M: switch to SPY.
- Switch = market sell of the old ETF and buy of the new one, both at the next open. Buy qty = floor(0.97 × (ctx.cash +
  0.97 × qty_old × close_t(old))/ close_t(new)) minus the buy-side pending notional filter (o.qty > 0 only, #36). At the first bar of the test buy SPY with 0.97 × cash.
  Gross never > 100% (#18, #21, #34; no leveraged ETFs). Max 1 position. Held ETF checked every bar (#6).

## 4. Parameters
Window 100 (conventional), band 2% (arbitrary), weekly check (conventional). Tunable: 2.

## 5. Fills
Next open, both ways.

## 6. Pre-registered pass bar (fixed now)
Build 2017-01-01..2022-12-31; unseen 2010-11-01..2016-12-31.
1. Build: PF >= 1.3 and Trades >= 30. 2. Unseen: PF >= 1.2 and NetPnL > 0. 3. slip2: PF >= 1.2.
4. strict = build (market orders only); delay1m: drop < 20%. 5. Without best trade, build AND unseen: PF >= 1.1.
6. Default vs-SPY gate REQUIRED (higher yearly return, or drop >= 40% smaller with >= 70% of SPY's yearly return), in build AND unseen.
7. Constant-mix gate: strategy CAGR >= CAGR of a constant SPY/IEF mix rebalanced monthly at the strategy's own average SPY weight
   (standalone script) + 0.5 pt, in build AND unseen (proves the timing, not just lower beta).
Expected: 6-15 switches a year, so trades >= 30 is likely but not assured (rows are exits of SPY or IEF).

## 7. Known risks
- Silver is volatile and has its own supply/ETF-flow noise; the ratio can trend without equity information. A real chance of just
  being lower beta (gate 7). 2020-21 precious-metals boom/bust distorts the sign. IEF lost in 2022 when it was the parking asset.
- 92 ideas before this; family 0022/0028/0075 all failed vs SPY.
