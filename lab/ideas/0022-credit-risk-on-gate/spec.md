# 0022 — Credit risk-on gate: hold equities only when HYG/IEF is above its 50-day average

## 1. Thesis & mechanism
Credit markets price default and liquidity risk earlier than equities: high-yield bonds are held by institutions that cut risk
before stocks reprice (Gilchrist-Zakrajsek credit spreads; lead-lag between credit and equity, Kwan 1996; Norden & Weber
2009). When HYG underperforms Treasuries (IEF), risk is being withdrawn; staying out of equities avoids the big drawdowns
(2018 Q4, Feb-Mar 2020, 2022). The gate is a trend filter on a ratio, not on the equity price itself, so it is distinct from
the 200-day filters used elsewhere in the lab.

## 2. Symbols, timeframe, benchmark
Traded: SPY, QQQ, IWM. Signal-only (never traded): HYG, IEF. All in lab/data/1Day. HYG/IEF both exist from 2010 (HYG 2007).
Timeframe 1Day. Benchmark SPY.

## 3. Exact rules
- Ratio R_t = HYG close_t / IEF close_t (both adjusted; adjusted HYG includes its coupons, which makes R drift up: use the
  50-day mean of R, so the drift is small relative to noise; skeptic must check).
- Risk-on state: R_t > mean(R over last 50 bars including t) for 2 consecutive bars (t and t-1).
- Risk-off state: R_t < mean(R over last 50 bars) for 2 consecutive bars. Otherwise keep the previous state.
- Initial state at warmup end: whichever of the two tests above first applies.
- Transition to risk-on: buy SPY, QQQ, IWM at next open, each portfolio_value/3 at signal close, whole shares, capped by
  cash (known_bugs #18).
- Transition to risk-off: sell all three at next open. Cash earns 0.
- State is re-evaluated every bar and positions are reconciled to state each bar (any holding in risk-off is closed;
  known_bugs #6). If a buy was missed due to cash cap, no retries until the next transition.
- No stop.

## 4. Parameters
- ratio moving average 50 bars (conventional), confirmation 2 bars (arbitrary, whipsaw guard), 3 equal slots (structural).
Total tunable numbers: 2.

## 5. Fills
Next open (default).

## 6. Pre-registered pass bar
Default gates from CLAUDE.md. Stricter: build-period worst drawdown must be at least 30% smaller than SPY's and trades
>= 30 (3 symbols per switch counts as 3 trades). Expected 8-12 switches/yr = ~25-35 trades/yr.

## 7. Known risks
- Whipsaw: ratio chops around its mean in calm markets, each switch costs 3 round trips.
- HYG adjusted prices include dividends but IEF too; different yield levels could bias R's drift (2022 rate shock: IEF fell
  hard, which makes R rise while stocks fell, a false risk-on signal).
- Cash earning 0 handicaps the strategy versus SPY in return terms; judged mainly on the drawdown route.
- Only about 4-5 independent drawdown events in 2017-2022: very low statistical power.
