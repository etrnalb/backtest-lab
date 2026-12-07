# 0097 — Index drawdown stop with rebound re-entry (SPY, QQQ, IWM sleeves; exit at -8% from the 252-day high, re-enter after +6% off the low)

## 1. Thesis & mechanism
Large equity drawdowns are rarely instant: they are sequences of lower highs driven by forced selling (margin calls, volatility-targeted
funds, redemption waves), so a loss of 8% from the 1-year high has a higher-than-normal chance of continuing to -15% or worse, whereas
quick V-shaped recoveries show up as a +6% rebound off the trough (short-covering and dip-buyers confirm). A symmetrical rule that
steps out after an 8% drawdown and steps back after a 6% rebound cuts the tail but participates in most recoveries. Payoff shape:
long-only, often fully invested, stepping to cash in stress. Different from 0072 (leveraging into corrections), 0012 (new cash dips) and
0022/0075 (trend/credit gates): the signal is the drawdown itself with a rebound re-entry, not a moving average.

## 2. Symbols, timeframe, benchmark
Symbols (saved): SPY (calendar, benchmark, sleeve), QQQ, IWM. Daily. warmup_bars = 255. Benchmark: SPY, default gate REQUIRED.

## 3. Exact rules
- Three independent sleeves S in {SPY, QQQ, IWM}; each is IN or OUT. Processed bar: SPY and S both have a bar, last 255 bars same dates.
- H_t = max of the last 252 closes of S ending at t (includes t). L = lowest close of S since the OUT state began (from the bar where the
  exit order was sent through t; tracked state, uses closes up to t only).
- Start of test: sleeve IN (buy at the first processed bar's close signal, fill next open). Held and no pending sell: EXIT (market sell all,
  next open) when close_t(S) <= 0.92 × H_t. OUT and no pending order: RE-ENTER (market buy, next open) when close_t(S) >= 1.06 × L
  AND close_t(S) > 0.92 × H_t (so it does not buy back into a position that would stop out immediately; the second clause blocks the whipsaw).
- Sizing: qty = floor(min(0.31 × ctx.portfolio_value, (0.97 × ctx.cash − P)  [pre-test amendment: was 0.97 × (ctx.cash − P), buffer on the residual; no test had run]) / close_t(S)), P = pending BUY notional (o.qty > 0 only, #36).
  Max 3 positions; gross never > 100% (#18/#21). Proceeds sit in cash while OUT (no interest, conservative).
- Signal while holding: ignored. Held sleeves checked every bar (#6).

## 4. Parameters
Stop 8% (arbitrary), rebound 6% (arbitrary), high window 252 (conventional), sleeve 31% (conventional 1/3 less buffer). Tunable: 2.

## 5. Fills
Next open, both ways (gap through the stop is a real cost: the exit fill is at the next open).

## 6. Pre-registered pass bar (fixed now)
Build 2017-01-01..2022-12-31; unseen 2010-11-01..2016-12-31.
1. Build: PF >= 1.3 and Trades >= 30 (rows; may fail: ~10-14 cycles expected x 3 sleeves). 2. Unseen: PF >= 1.2 and NetPnL > 0.
3. slip2: PF >= 1.2. 4. strict = build (market only); delay1m: drop < 20%. 5. Without best trade, build AND unseen: PF >= 1.1.
6. Default vs-SPY gate REQUIRED, build AND unseen (higher yearly return, OR worst drop >= 40% smaller with >= 70% of SPY's yearly return).
7. Constant-mix gate: CAGR >= a constant (sleeve basket : cash) mix at the strategy's own average invested fraction + 0.5 pt, both periods.
Expected: 30-80 rows in build.

## 7. Known risks
- Whipsaw: 2018 Q4, 2020, 2022 V-rebounds and bear rallies repeatedly trigger exits and re-entries (the +6% rebound re-enters at higher prices).
- Three equity sleeves are one bet; March 2020 gap-down can hit stops far below -8%.
- Parameters were picked as round numbers without testing; any change later is a new idea id.
- 92 ideas before this.
