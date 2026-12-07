# 0092 — GTAA-5: five asset classes, each held only while above its 210-day average (monthly check)

## 1. Thesis & mechanism
Asset-class returns trend over months because institutional allocators, pensions and risk-parity funds rebalance slowly and
chase performance, and because drawdowns in any asset class are autocorrelated (forced de-leveraging, redemptions). Holding each
of five low-correlation classes only while its price is above its ~10-month average (published GTAA / Faber timing model) keeps the
carry and diversification of the classes and exits most long bear markets. Payoff shape: multi-asset, long-only, mostly invested in
bull markets, partly in cash in bear markets, ~3-7 switches per year. Different from 0023 (Donchian breakout on 30 ETFs, 10 slots)
and 0052 (SSO core + trend-filtered diversifiers): this is the plain published five-class 10-month rule, equal 20% sleeves, no
leverage, no breakout logic, monthly decisions only.

## 2. Symbols, timeframe, benchmark
Symbols (all saved): SPY (calendar + benchmark; also a sleeve), EFA, IEF, DBC, VNQ. Daily bars. warmup_bars = 215.
Benchmark: SPY buy-and-hold (reported) PLUS the same five ETFs equal-weight (20% each) rebalanced monthly (EW5, standalone script).
The default vs-SPY gate cannot be met by construction in most regimes (five classes incl. bonds and commodities; engine pays no
interest on cash), so gate 6C below is the pre-registered fair bar. The default gate is REPORTED.

## 3. Exact rules
- Rebalance bar = first processed bar of a calendar month (known at its own close). Orders fill at the next processed bar's open.
- Conventions: processed bar = date SPY has a bar and the sleeve ETF has a bar (and its last 215 bars have the same dates as SPY).
  Cash sizing: buy qty = floor(min(A, B) / close_t) with A = 0.19 × ctx.portfolio_value (at the signal bar), B = 0.97 × ctx.cash − P  [pre-test amendment: was 0.97 × (ctx.cash − P), which applied the buffer to the residual and could commit ~99% of cash; no test had run],
  P = notional (qty × signal-bar close) of other PENDING BUY orders only (o.qty > 0 filter, known_bugs #36). Gross exposure must never
  exceed 100% (#18, #21). No leverage.
- On each rebalance bar, for each ETF X in {SPY, EFA, IEF, DBC, VNQ}: SMA210 = mean of the last 210 closes ending at t.
  - If close_t(X) > SMA210 and X is flat and has no pending order: send a buy (qty above) filled next open.
  - If close_t(X) <= SMA210 and X is held and has no pending sell: send a market sell of all shares filled next open.
  - Otherwise nothing (held sleeves are NOT resized; they drift).
- No stops, targets or intramonth exits. Held positions are checked on every rebalance bar (#6). Max positions 5. No ranking (all
  sleeves independent). Signal while holding: ignored. Proceeds of exits stay in cash (no parking asset).

## 4. Parameters
SMA window 210 bars (conventional: ≈10 months, Faber), sleeve size 19% (conventional: 20% less 5% buffer), cash buffer 0.97
(conventional). Rebalance frequency monthly (conventional). Tunable numbers: 1 (window). Symbol list is the published list.

## 5. Fills
Next open, both ways (default). Signal on the monthly first-bar close, fill at next open.

## 6. Pre-registered pass bar (fixed now)
Build 2017-01-01..2022-12-31; unseen 2010-11-01..2016-12-31. Run build first; stop if it fails.
1. Build: PF >= 1.3 and Trades >= 30. 2. Unseen: PF >= 1.2 and NetPnL > 0. 3. slip2 (10 bps/fill): PF >= 1.2.
4. strict = build (market orders only; known_bugs #29); delay1m: PF drops < 20% vs build.
5. Without best trade, build AND unseen: PF >= 1.1.
6C. Default vs-SPY gate REPORTED; it is replaced by (build AND unseen separately): (a) CAGR >= 4%; (b) CAGR/|MaxDDPct| >= SPY's of the
    period (build 0.33; unseen 0.71) AND >= EW5's of the period; (c) positive net P&L in at least 4 of the 6 calendar years of build and
    of unseen (2011-2016).
Why fair and reachable: 4% CAGR with a drawdown near a third of SPY's matches the published behaviour of the model; unseen SPY
Calmar 0.71 is a hard bar and may well fail - that is a legitimate verdict, not a reason to lower it. Expected: 40-100 rows in build.

## 7. Known risks
- Cash earns 0% in the engine (2022 H2 handicap is small; 2010-16 near zero anyway). Whipsaw in 2018, 2020, 2022 range markets.
- Five ETFs hold 20% each: no equity concentration, so return will trail SPY in the 2010s US bull; the Calmar bar is the real test.
- PF gates use rows that mix classes; the best-trade gate may be dominated by the end-of-test mark-to-market rows (#19-like).
- The 2022 stock-bond double loss is hindsight the author knows. Multiple testing: 92 ideas before this.
