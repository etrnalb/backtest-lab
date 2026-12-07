# 0104 — Bond-volatility deleveraging gate: index sleeves go to cash while Treasury volatility is 1.5x its one-year median

## 1. Thesis & mechanism
Treasury volatility (the MOVE index idea) drives term-structure risk, collateral haircuts, mortgage hedging flows and the leverage of risk-parity,
volatility-targeting and carry funds. When realised bond volatility jumps well above its norm, those funds are forced to reduce exposure to all assets,
including equities, tightening financial conditions (2013 taper, Q4 2018, March 2020, 2022). The gate uses a market the equity-only filters (0025 realised-vol
target on SPY) ignore. Payoff shape: long-only equity sleeves that step out during rate-volatility stress; mostly invested. Different from 0090 (reversal in bonds)
and 0075/0056 (equity breadth/correlation): the signal is bond-market realised volatility.

## 2. Symbols, timeframe, benchmark
Symbols (saved): SPY (calendar), TLT (signal only, never traded), QQQ, IWM (sleeves with SPY). Daily; warmup_bars = 280. Three sleeves of 31% each.
Benchmark: SPY, default gate REQUIRED, plus constant-mix.

## 3. Exact rules
- Processed bar: SPY, TLT, QQQ, IWM all have a bar and last 280 bars share dates. Evaluate on the first processed bar of each ISO week (known at its close).
- v_t = sample standard deviation of the last 21 daily TLT simple returns (ending t) × sqrt(252). Q_t = v_t / median(v_(t-251..t)) where v is computed each day of the last 252 days
  (needs 273 closes of TLT, same dates as SPY).
- State starts OFF (invested). If OFF and Q_t >= 1.50: state ON (stress). If ON and Q_t <= 1.20: state OFF.
- When state turns ON: market-sell all three sleeves at the next open. When OFF: if flat and no pending order, market-buy each sleeve qty = floor(min(0.31 × ctx.portfolio_value,
  0.97 × (ctx.cash − P)) / close_t) at next open (P = pending BUY notional, o.qty > 0, #36). Test start in OFF buys at the first processed bar.
  Max 3 positions; gross never > 100% (#18/#21). Proceeds sit in cash (no interest). Held sleeves checked every weekly bar (#6).

## 4. Parameters
Vol window 21 days (conventional), baseline = 252-day median (conventional), ON 1.50x (arbitrary), OFF 1.20x (arbitrary), weekly (conventional). Tunable: 2.

## 5. Fills
Next open, both ways.

## 6. Pre-registered pass bar (fixed now)
Build 2017-01-01..2022-12-31; unseen 2010-11-01..2016-12-31.
1. Build: PF >= 1.3 and Trades >= 30 (rows; may fail: stress episodes are few, ~3-6 a year x3 sleeves). 2. Unseen: PF >= 1.2 and NetPnL > 0. 3. slip2: PF >= 1.2.
4. strict = build; delay1m: drop < 20%. 5. Without best trade, build AND unseen: PF >= 1.1.
6. Default vs-SPY gate REQUIRED, build AND unseen.
7. Constant-mix gate: CAGR >= a constant (sleeves : cash) mix at the strategy's own average invested fraction + 0.5 pt, both periods; and in at least 4 of 6 calendar years of each period the gate state must differ from the preceding 1-year state or the report must mark it (information gate: >= 8 ON episodes across the two periods).
   (Wording unchanged; exact computation is in section 7, "Clarification of gate 7".)
Expected: 12-25 rows a year.

## 7. Known risks
- Bond volatility spikes in 2020 and 2022 coincide with equity moves; 2022 stress began after the equity top; exits may be late and re-entries at higher prices. In 2013 and 2018 the filter may have been wrong.
- Strictly in cash during stress, never rewarded for being out if equities bounce. Median baseline resets during a long stress (2022): the ratio may fall below 1.2 while rates remain volatile.
- Three equity sleeves are one bet. 92 ideas before this; gate-family 0022/0025/0056/0075 all failed vs SPY.
- Clarification of gate 7 (written before any test; no results exist; no threshold or trading rule changed). Computed by a standalone script from the engine's daily equity curve and saved daily bars only; no data after 2022-12-31 is read.
  (a) Periods: build 2017-01-01..2022-12-31, unseen 2010-11-01..2016-12-31, each evaluated separately. Day 0 = the first fill date of the strategy in that period; end = last processed bar <= period end.
  (b) Average invested fraction f (per period) = arithmetic mean over all processed daily closes from day 0 to end of (market value of open sleeves at close) / (portfolio value at close), from the strategy's own equity curve. Cash earns 0.
  (c) Constant mix = 3 equal sleeves of SPY, QQQ, IWM, each with target weight f/3, remainder (1 - f) in cash at 0%. Same start capital and day 0 as the strategy. Initial buy at the day-0 open; rebalanced back to target weights at the next open after the first processed bar of each calendar month. Each fill costs the engine's base-case slippage (5 bps per fill) on traded notional, no other costs. Fractional shares allowed in the mix; the strategy keeps its integer-share fills.
  (d) CAGR = (end equity / start capital)^(365.25 / calendar days from day 0 to end) - 1, for both the strategy and the mix. "Beat by 0.5 pt" means CAGR_strategy - CAGR_mix >= 0.005 (absolute, e.g. 9.0% vs 8.5% passes), required in the build period AND in the unseen period separately. A miss in either fails gate 7.
  (e) Information clause (second part of gate 7): for each calendar year Y of a period (build 2017-2022; unseen 2011-2016, 2010 excluded as partial; 6 years each), take the state (ON/OFF) at the last processed bar of Y and compare it with the state at the last processed bar of Y-1 (for 2017 and 2011: the last processed bar of 2016 and 2010). The clause is a disclosure, not a pass/fail input: the report prints the count of years (of 6) that differ and prints "information gate: MARKED" if that count is < 4 in either period or if total ON episodes (OFF-to-ON transitions) across the two periods are < 8. Marking does not by itself change the PASS/FAIL arithmetic of gates 1-7(a-d).
