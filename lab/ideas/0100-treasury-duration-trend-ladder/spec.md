# 0100 — Treasury duration ladder: TLT while TLT trends up, else IEF while IEF trends up, else SHY

## 1. Thesis & mechanism
Bond prices trend over months because yield changes follow monetary-policy cycles that central banks telegraph and move gradually (the Fed
hikes or cuts in series), and because duration-matching buyers and index trackers chase realised performance. Long-duration bonds lose most
in a hiking cycle (2013, 2018, 2022) and gain most in easing/flight-to-quality episodes. Holding the longest duration while its own trend is up,
stepping down to intermediate and then to short duration (SHY, almost no rate risk) when trends break, harvests the term premium in good regimes
and avoids the 2022 rout. Payoff shape: single Treasury ETF at a time, low volatility, mostly invested. Different from 0038 (TLT/IEF month-end calendar), 0086 (steepener filter for banks) and
0090 (5-day reversal): this is a time-series trend ladder.

## 2. Symbols, timeframe, benchmark
Symbols (saved): SPY (calendar + reported benchmark only), TLT, IEF, SHY (all traded). Daily; warmup_bars = 155. Benchmark: SPY (reported) and IEF buy-and-hold (BHI);
the fair bar is bond-benchmark-matched (gate 6C) because a Treasury book cannot match SPY's return.

## 3. Exact rules
- Processed bar: SPY, TLT, IEF, SHY all have a bar and the last 155 bars share dates. Evaluate every processed bar.
- sT = mean of the last 150 TLT closes; sI = mean of the last 150 IEF closes (both ending at t). Desired holding D_t is chosen with hysteresis:
  - If currently TLT: D = TLT unless close_t(TLT) < 0.99 × sT; else go to the rule for non-TLT below.
  - If not currently TLT (or TLT was just dropped): D = TLT only if close_t(TLT) > 1.01 × sT.
  - Else if currently IEF: D = IEF unless close_t(IEF) < 0.99 × sI. Else if not IEF: D = IEF only if close_t(IEF) > 1.01 × sI.
  - Else D = SHY.
- If D differs from the held ETF and no order is pending: market sell the held ETF and market buy D, both at next open: buy qty = floor(0.97 × (ctx.cash +
  0.97 × qty_old × close_t(old)) / close_t(D)). Start of test: buy per D with 0.97 × cash. One position. Gross never > 100% (#18/#21). Held ETF checked every bar (#6).

## 4. Parameters
Window 150 (conventional-ish), band 1% (arbitrary), priority order TLT > IEF > SHY (the mechanism). Tunable: 2.

## 5. Fills
Next open, all legs.

## 6. Pre-registered pass bar (fixed now)
Build 2017-01-01..2022-12-31; unseen 2010-11-01..2016-12-31.
1. Build: PF >= 1.3 and Trades >= 30. 2. Unseen: PF >= 1.2 and NetPnL > 0. 3. slip2: PF >= 1.2.
4. strict = build (market only); delay1m: drop < 20%. 5. Without best trade, build AND unseen: PF >= 1.1.
6C. Default vs-SPY REPORTED; replaced by (build AND unseen): (a) CAGR >= 3%; (b) CAGR/|MaxDDPct| >= SPY's of the period (build 0.33; unseen 0.71) AND
    CAGR >= BHI's CAGR + 1.0 pt; (c) positive net P&L in at least 4 of the 6 calendar years in each period.
Why fair: Treasury returns of 3% with a drawdown of ~8% would match SPY's build Calmar, and beating IEF buy-and-hold by a point is what the timing must prove.
Expected: ~10-25 switches a year; trades >= 30 in build is likely.

## 7. Known risks
- 2010-2016 included the 2013 taper tantrum and 2015-16 rebounds; 2020 March: TLT up then violently down in a week (gap exits at next open).
- Whipsaw between TLT and IEF in rate ranges; SHY earns little (adjusted price includes yield). Bar (b) is hard in unseen (0.71).
- 92 ideas before this.
