# 0102 — Credit lags equity: buy HYG for 5 days after a strong SPY week that HYG failed to follow

## 1. Thesis & mechanism
High-yield bonds trade in thin, dealer-intermediated markets and ETF prices can lag the equity market in incorporating news; academic work finds
corporate-bond returns follow lagged equity returns of the same firms (information diffuses slowly through bond markets). After a strong SPY week
(+2% or more) in which HYG captured less than a quarter of the move, the credit price has room to catch up as dealers and ETF arbitrageurs re-mark.
Payoff shape: one bond ETF, ~8 a year trades of 5 days, low exposure. Different from 0077 (credit blowout reverse), 0085 and 0090: the trigger is a
cross-asset lag, entered long-only in credit.

## 2. Symbols, timeframe, benchmark
Symbols (saved): SPY (signal + calendar only, never traded), HYG (traded). Daily; warmup_bars = 10. HYG has full history from 2010. Benchmark: SPY reported;
fair bar is benchmark-matched (gate 6L) because low exposure cannot beat SPY.

## 3. Exact rules
- Processed bar: SPY and HYG both have a bar (and the last 6 bars share dates).
- rs = close_t(SPY)/close_(t-5)(SPY) − 1; rh = close_t(HYG)/close_(t-5)(HYG) − 1.
- Signal at t: rs >= 0.02 AND rh <= 0.25 × rs AND HYG flat AND no pending order. (rh may be negative: that also qualifies.)
- Entry: market buy at the next open, qty = floor(min(0.95 × ctx.portfolio_value, 0.97 × ctx.cash) / close_t(HYG)).
- Exit: bar-count: age = 0 on the fill bar; age += 1 each later processed bar; at age = 4 send a market sell filling at the NEXT open (5 bars open-to-open).
  No stop, no early exit, no pyramiding. A new signal is allowed once flat with no pending order. Max positions 1. Held checked every bar (#6).

## 4. Parameters
Window 5 days (conventional), SPY threshold +2.0% (arbitrary), lag ratio 0.25 (arbitrary), hold 5 bars (conventional). Tunable: 3.

## 5. Fills
Next open, both ways.

## 6. Pre-registered pass bar (fixed now)
Build 2017-01-01..2022-12-31; unseen 2010-11-01..2016-12-31.
1. Build: PF >= 1.3 and Trades >= 30. 2. Unseen: PF >= 1.2 and NetPnL > 0. 3. slip2: PF >= 1.2.
4. strict = build; delay1m: drop < 20%. 5. Without best trade, build AND unseen: PF >= 1.1.
6L. Default vs-SPY REPORTED; replaced by, build AND unseen separately: (a) mean net return per trade minus the unconditional mean 5-bar open-to-open HYG return over all days of the
    period (standalone script, 10 bps round-trip cost deducted) >= +0.25%; (b) mean net return per trade minus the mean 5-bar open-to-open HYG return on days with rs >= 2%
    but WITHOUT the lag condition (subset baseline) >= +0.15% (the lag, not the equity rally, must carry the edge); (c) MaxDDPct no worse than -10%.
7. Without March 2020 (drop Entry Time 2020-03): build PF >= 1.2.
Expected: 5-12 trades a year; trades >= 30 in six years is likely but not assured.

## 7. Known risks
- HYG moves less than SPY after strong weeks as usual (low beta); the lag condition may just select calm HYG days. HYG price may jump on ex-dividend days (adjusted series, small).
- Strong SPY weeks cluster in 2020 and 2022 rebounds: few independent episodes. ETF price lags in creation/redemption are arbitraged more than the underlying bonds.
- 92 ideas before this.
