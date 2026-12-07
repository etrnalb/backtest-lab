# 0020 — Monthly cross-asset momentum rotation (top 4 of 20 ETFs, absolute filter)

## 1. Thesis & mechanism
Assets that outperformed over the last 6 months tend to keep outperforming for 1-3 months (time-series and cross-sectional
momentum; Jegadeesh-Titman 1993, Moskowitz-Ooi-Pedersen 2012, Antonacci dual momentum). Mechanism: investor under-reaction and
herding, slow institutional allocation shifts, and trend persistence in macro flows. The absolute filter (return > 0)
moves money to cash in broad bear markets (2018 Q4, 2022), which is where 0018 failed. Different from the oversold-bounce
family: this is trend following at a monthly cadence.

## 2. Symbols, timeframe, benchmark
Universe (20, all in lab/data/1Day): SPY, QQQ, IWM, EFA, EEM, XLK, XLF, XLE, XLV, XLI, XLY, XLP, XLU, XLB, VNQ, TLT, IEF, HYG,
GLD, SLV. Timeframe 1Day. Benchmark SPY. All ETFs; no survivorship issue beyond the ETF list itself.

## 3. Exact rules
- Rebalance signal: the first bar of each calendar month (bar's month differs from previous bar's month).
- Score = close_t / close_(t-126 bars) - 1 for each symbol with >= 127 bars of history (skip others; handle missing symbols).
- Selection: take the top 4 symbols by score, keep only those with score > 0. Unfilled slots stay in cash (no interest).
- Orders (all next open): sell every held symbol not in the selection; buy every selected symbol not held. Symbols
  selected and already held are NOT traded (no top-up/trim).
- Sizing: new buys get portfolio_value/4 each at the signal close, whole shares, capped by available cash including exit
  proceeds filling at the same open minus pending buys, with a 0.5% buffer (known_bugs #18). Max 4 positions.
- Every held symbol is checked at every monthly rebalance (known_bugs #6); a held symbol with missing score is sold.
- Ties: higher score first; equal scores broken alphabetically.
- No stops. Positions only change monthly.

## 4. Parameters
- lookback 126 bars (conventional 6 months), top N = 4 (arbitrary, moderate diversification), score threshold 0 (conventional).
Total tunable numbers: 2 (+ monthly cadence, conventional).

## 5. Fills
Next open (default).

## 6. Pre-registered pass bar
Default gates from CLAUDE.md. Stricter: worst drawdown in the build period must be smaller than SPY's, and the strategy must
hold at least 30 trades in build and 60 in unseen. Expected ~20-30 trades/yr.

## 7. Known risks
- Momentum crashes at sharp reversals (2020 Mar-Apr, 2022 rotations) and whipsaw in range markets.
- 2010-2016 had weak, choppy cross-asset trends; the unseen period may fail.
- 20 assets include 4 bond/commodity ETFs which can dominate in rate-shock years.
- Cash earns 0 in the engine, understating the strategy (but also SPY dividends are in adjusted prices, so benchmark fair).
