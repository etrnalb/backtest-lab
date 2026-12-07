# 0103 — Overextension trim: halve an index sleeve when it is 10%+ above its 200-day average, restore at 6%

## 1. Thesis & mechanism
When an index trades far above its 200-day average, the market has been ahead of fundamentals for months and returns are dominated by sentiment; such
extremes have preceded lower-than-average forward returns and sharper pullbacks (trend exhaustion, crowded positioning, volatility-targeting funds already max-levered)
yet pure trend rules are out of the market for the whole bull. Trimming only the stretched part keeps the compounding while pruning exposure at its most extended.
Payoff shape: long-only equity, mostly 100% invested, brief 50% periods at tops. Different from 0025/0089 (volatility targets) and 0072 (buy leverage after dips): the
trigger is price extension from the long average, with a partial position change.

## 2. Symbols, timeframe, benchmark
Symbols (saved): SPY (calendar + sleeve), QQQ, IWM, DIA. Four independent sleeves of 24% each. Daily; warmup_bars = 205. Benchmark: SPY, default gate REQUIRED.

## 3. Exact rules
- Processed bar: SPY and the sleeve ETF have a bar, last 205 bars same dates. Evaluate on the first processed bar of each ISO week (known at its own close).
- E_t = close_t / mean(last 200 closes) − 1. Each sleeve has state FULL or HALF.
- Start of test: buy each sleeve with qty = floor(min(0.24 × ctx.portfolio_value, (0.97 × ctx.cash − P)) / close_t) at next open (P = pending BUY notional, o.qty > 0, #36).  [pre-test amendment: cash cap was 0.97 × (ctx.cash − P), buffer on the residual; corrected on lines 16 and 19; no test had run]
  If E_t >= 0.10 at that first bar, buy half and set HALF.
- FULL and no pending order and E_t >= 0.10: market sell floor(shares/2) at next open; store trimmed = shares sold; state HALF.
- HALF and no pending order and E_t <= 0.06: market buy `trimmed` shares (capped at floor((0.97 × ctx.cash − P) / close_t), also capped so total sleeve value <= 0.24 × PV) at next open; state FULL.
  If E_t < 0 while HALF the sleeve is restored anyway (state FULL; no further rule). 
- No stops. Max 4 positions; gross never > 100% (#18, #21). Held sleeves checked every weekly bar (#6).

## 4. Parameters
SMA 200 (conventional), trim trigger +10% (arbitrary), restore +6% (arbitrary), trim fraction 50% (arbitrary), weekly (conventional). Tunable: 3.

## 5. Fills
Next open, all legs.

## 6. Pre-registered pass bar (fixed now)
Build 2017-01-01..2022-12-31; unseen 2010-11-01..2016-12-31. Rows are trims plus end-of-test closes (known_bugs #19): PF is inflated by trims of a rising core.
1. Build: PF >= 1.3 and Trades >= 30 (rows). 2. Unseen: PF >= 1.2 and NetPnL > 0. 3. slip2: PF >= 1.2.
4. strict = build; delay1m: drop < 20%. 5. Without best trim row (never the end-of-test mark-to-market rows), build AND unseen: PF >= 1.1.
6. Default vs-SPY gate REQUIRED on equity curve, build AND unseen.
7. Constant-mix gate: CAGR >= CAGR of a constant (equal-weight four-sleeve : cash) mix at the strategy's own average invested fraction + 0.5 pt, both periods; and total number of trim events >= 20 in build.
Expected: 4-10 trims a year per index.

## 7. Known risks
- Overextension in 2013-2017, 2019-2021 was followed by more gains: trimming then costs return (the likely failure). Average exposure may be 85-90%, pulling CAGR below SPY.
- Four sleeves are one bet; trims cluster on the same weeks. Round-number thresholds, no tuning.
- 92 ideas before this.
