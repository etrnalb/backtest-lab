# 0105 — Bear-market rally fade: short SPY/QQQ/IWM for 5 days after a +3% three-day bounce while below the 200-day average

## 1. Thesis & mechanism
In downtrends, sharp short-covering bounces run into supply from trapped longs and tactical sellers (people who "wait to get out at breakeven"), and the underlying
drivers of the decline (de-leveraging, earnings cuts) have not changed, so bounces tend to fade within days (2008, 2022-style bear rallies, Aug 2011, early 2016). It is
the mirror of the lab's oversold-bounce edge (0013) and the first short-side idea in the lab on index ETFs. Payoff shape: short, tiny exposure, event-driven, negatively
correlated to SPY, with the squeeze tail (March 2020 +9% days). Different from 0033/0088 (dollar-neutral country pairs).

## 2. Symbols, timeframe, benchmark
Symbols (saved): SPY (calendar), QQQ, IWM (all traded short). Daily; warmup_bars = 205. Benchmark: SPY reported; fair bar benchmark-matched (gate 6S).

## 3. Exact rules
- Processed bar: SPY and the ETF X both have a bar and last 205 bars share dates. Signal at t for X: close_t(X) < mean(last 200 closes) AND close_t(X)/close_(t-3)(X) − 1 >= 0.03
  AND X flat AND no pending order for X.
- Entry: market SELL SHORT at next open, qty = floor(0.30 × ctx.portfolio_value / close_t(X)). Max 3 positions (gross short 90%; engine credits proceeds; no margin interest or borrow fee
  modelled: ~0.3%/yr, negligible). Gross exposure (long + |short|) must never exceed 100% on any bar; if the gap makes it so, buy-to-cover is NOT used to repair (cap qty with 0.95 factor: qty = floor(min(0.30 × PV, 0.95 × (1 − gross)×PV) / close_t(X))).
- Exit: bar-count: age = 0 on the fill bar; age += 1 on each later processed bar of X; at age = 4 send a market buy-to-cover filling at the NEXT open (5 bars open-to-open).
  Protective stop: if close_t(X) >= 1.05 × entry fill price at any bar before age 4, send market cover for the next open. No pyramiding; signal while short ignored.
  Held position checked every bar (#6).

## 4. Parameters
200-day average (conventional), 3-day rise +3% (arbitrary), hold 5 bars (arbitrary), stop 5% (arbitrary). Tunable: 3.

## 5. Fills
Next open, both ways.

## 6. Pre-registered pass bar (fixed now)
Build 2017-01-01..2022-12-31; unseen 2010-11-01..2016-12-31.
1. Build: PF >= 1.3 and Trades >= 30. 2. Unseen: PF >= 1.2 and NetPnL > 0. 3. slip2: PF >= 1.2.
4. strict = build (market only); delay1m: drop < 20%. 5. Without best trade, build AND unseen: PF >= 1.1.
6S. Default vs-SPY gate REPORTED; replaced by, build AND unseen separately: (a) mean net short return per trade (P&L − Fees over entry notional, sign: positive = price fell) >= +0.40%;
    (b) minus the unconditional mean 5-bar open-to-open SHORT return of the same ETFs on ALL days with close < 200-day average (no bounce condition; standalone script, costs deducted) >= +0.30%
    (the bounce, not just the downtrend, must carry the edge); (c) MaxDDPct no worse than -12%; (d) without March 2020 (drop Entry Time 2020-03): build PF >= 1.2.
Expected: 10-25 trades a year in downtrend years, near zero in 2017/2019/2021; trades >= 30 in six years is not assured (the gate is not loosened).

## 7. Known risks
- Short bias loses in the 2010-2021 bull; signals only exist below the 200-day average, mostly 2018 Q4, 2020 H1, 2022 (build) and 2011, 2015-16 (unseen): few independent episodes.
- Short squeezes (Nov 2022 and Mar 24 2020 style) hit at open fills; the 5% stop is only checked at closes and fills at next open (gap through).
- Engine short handling (cash credit, no borrow fee) must be reviewed; 92 ideas before this.
