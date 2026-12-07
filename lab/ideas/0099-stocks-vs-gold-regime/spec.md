# 0099 — Stocks-versus-gold regime: hold SPY while SPY/GLD is above its 150-day average, else GLD

## 1. Thesis & mechanism
The relative price of stocks to gold summarises the market's preference for real-economy risk versus monetary safety (debasement fears,
negative real rates, geopolitical stress). Such regimes are persistent over months because of slow-moving macro drivers (real yields, central
bank policy, reserve manager flows into gold, retail risk appetite). Holding the winner of the relative contest with hysteresis follows the regime,
and gold is a non-correlated parking asset in equity bear markets that, unlike cash, can itself rise. Payoff shape: always invested, two assets,
~4-8 switches a year. Different from 0036/0052 (diversified inverse-vol or SSO-core blends) and 0022/0095 (equity vs Treasury gates): the alternative
is gold, not bonds.

## 2. Symbols, timeframe, benchmark
Symbols (saved): SPY, GLD. Daily; warmup_bars = 155. Benchmark: SPY, default gate REQUIRED, plus a constant-mix gate.

## 3. Exact rules
- Processed bar: SPY and GLD have a bar and the last 155 bars share dates. Evaluate on the first processed bar of each ISO week (known at its close).
- Ratio_t = close_t(SPY)/close_t(GLD); M = mean of the last 150 ratio values ending at t.
- State starts SPY. If state = SPY and ratio_t < 0.98 × M: switch to GLD. If state = GLD and ratio_t > 1.02 × M: switch to SPY.
- Switch = market sell of the old ETF and market buy of the new, both at the next open: buy qty = floor(0.97 × (ctx.cash + 0.97 × qty_old × close_t(old)) /
  close_t(new)). At the first processed bar of the test: buy SPY with 0.97 × cash. Max 1 position; gross never > 100% (#18, #21, #34). Held ETF checked every bar (#6).

## 4. Parameters
Window 150 (conventional-ish), band 2% each side (arbitrary), weekly check (conventional). Tunable: 2.

## 5. Fills
Next open, both ways.

## 6. Pre-registered pass bar (fixed now)
Build 2017-01-01..2022-12-31; unseen 2010-11-01..2016-12-31.
1. Build: PF >= 1.3 and Trades >= 30 (may fail: ~20-40 expected). 2. Unseen: PF >= 1.2 and NetPnL > 0. 3. slip2: PF >= 1.2.
4. strict = build; delay1m: drop < 20%. 5. Without best trade, build AND unseen: PF >= 1.1.
6. Default vs-SPY gate REQUIRED, build AND unseen.
7. Constant-mix gate: CAGR >= CAGR of the monthly-rebalanced constant SPY/GLD mix at the strategy's own average SPY weight + 0.5 pt, both periods.

## 7. Known risks
- 2011-2015 gold bear and 2013-2021 SPY dominance: GLD parking was a poor asset in the unseen period; in 2020 March gold fell with stocks.
- Ratio gates in this lab (0022, 0028, 0075, 0078) all lost to SPY. 92 ideas before this.
