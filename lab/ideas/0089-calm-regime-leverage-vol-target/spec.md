# 0089 — Volatility-targeted SPY with calm-regime leverage (SPY + SSO blend, exposure 0.2x to 1.5x)

## 1. Thesis & mechanism
Realized volatility is persistent but returns per unit of risk do not rise with volatility (Moreira and Muir 2017), so holding
less when vol is high and more when it is low improves risk-adjusted return. 0025 (15% target, no leverage, exposure capped at
1.0x) cut the drop by 42% but earned only 64% of SPY's return because it was under-invested most of the time. NEW ANGLE (named,
as required for a re-test): a target near SPY's own long-run vol (17%) and exposure allowed up to 1.5x via SSO (2x SPY ETF), so
average exposure is about 1.0x and the return shortfall of 0025 is the thing under test. The account is never above 100%
invested (SSO supplies the extra exposure); no margin.

## 2. Symbols, timeframe, benchmark
`symbols`: SPY, SSO. Daily. warmup_bars = 25. Benchmark SPY AND a constant-exposure mix (CM): same SPY/SSO blend held at the
strategy's own time-average exposure e_bar (computed after the run from its daily exposure), rebalanced at the first bar of
each month, same costs. CM answers "is the timing worth anything beyond just the average leverage".

## 3. Exact rules
- Signal bar: the first SPY bar of each ISO calendar week (and the first bar of the test). Uses bar t's own completed close;
  orders fill at the next bar's open.
- sigma = population sd of the last 21 daily SPY simple returns (needs 22 closes) * sqrt(252).
- e_target = min(1.5, 0.17 / sigma). No lower floor (sigma 85% gives 0.2x).
- Weights: if e_target <= 1: SPY = e_target, SSO = 0. If e_target > 1: SSO = e_target - 1, SPY = 2 - e_target. (Always
  SPY + SSO weights <= 1, effective exposure SPY + 2*SSO = e_target.)
- e_current = (market value of SPY + 2 * market value of SSO) / ctx.portfolio_value. Rebalance only if |e_target - e_current| >=
  0.15; otherwise do nothing.
- Rebalance: at next open sell what must shrink first, then buy what must grow. Dollar targets = weight * 0.99 * ctx.portfolio_value
  (1% buffer; buys also capped by cash after same-open sells, known_bugs #18/#21). Whole shares. Max positions 2.
- First signal bar of the test always rebalances. No stop or target. Held positions are rechecked every signal bar.

## 4. Parameters
Target vol 17% (arbitrary; chosen to match SPY's average vol, not tuned), window 21 days (conventional), cap 1.5x (arbitrary),
band 0.15 (arbitrary). Tunable: 4.

## 5. Fills
Next open (default).

## 6. Pre-registered pass bar (fixed now)
Run build first; stop if it fails. Build 2017-01-01..2022-12-31; unseen 2010-11-01..2016-12-31. Rows are partial trims plus
closes (known_bugs #19): PF and trade-count gates are weak evidence here, so gates 6-8 decide.
1. Build: PF >= 1.3 and Trades >= 30. 2. Unseen: PF >= 1.2 and NetPnL > 0. 3. slip2: PF >= 1.2.
4. strict and delay1m: PF > 0.8 * build PF (strict = build; delay1m only evidence).
5. Without best trade, build AND unseen: PF >= 1.1 (the last row is a mark-to-market, #19).
6. vs SPY, build AND unseen separately: CAGR >= SPY CAGR + 1.0 pt, OR (|MaxDD| <= 0.6 * |SPY MaxDD| AND CAGR >= 0.7 * SPY CAGR).
7. vs constant mix CM (above), build AND unseen: CAGR >= CM CAGR + 0.5 pt, AND |MaxDD| <= |CM MaxDD| * 1.0.
8. Absolute drawdown <= 40% in both periods; CAGR/|MaxDD| >= SPY's in both periods.
Fair-bar note: SPY is the right benchmark because average exposure is about 1.0x; CM is stricter than SPY on leverage choice.

## 7. Known risks
- Feb 2020: sigma was low entering the crash, so 1.4-1.5x exposure just before -34% in 5 weeks; weekly lag in 2020 and 2022.
- SSO includes financing and expense drag (about 0.9%/yr plus swap costs); 2010-2022 was a strong index decade (hindsight).
- Near-copy of 0025/0029/0072 families; Moreira-Muir effect shrinks after costs (documented). Multiple testing: 86 ideas before this.
