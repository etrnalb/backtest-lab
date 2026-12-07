# 0021 — Weekly sector laggard reversal (buy 2 worst of 9 sectors, uptrend only)

## 1. Thesis & mechanism
Short-horizon (1 week) returns reverse because of liquidity-provision: sector funds and baskets hit by large one-week
selling (fund flows, forced de-risking) are pushed below fair value and recover as liquidity providers are paid
(Lehmann 1990; Jegadeesh 1990; Nagel 2012). Works on RELATIVE losers inside a healthy market. New angle versus the dead
oversold-bounce family (0013-0018): ranks sectors against each other (not an absolute RSI trigger), is always invested
2 of 9 sectors so trades are plentiful, and is switched off by the SPY 200-day filter, which should avoid 2018 Q4 and 2022
where 0018 lost.

## 2. Symbols, timeframe, benchmark
Symbols (in lab/data/1Day): XLK, XLF, XLE, XLV, XLI, XLY, XLP, XLU, XLB. Signal filter symbol: SPY (in lab/data/1Day, read
only for the filter, never traded). Timeframe 1Day. Benchmark SPY.

## 3. Exact rules
- Signal day: the first bar of each ISO week (the bar's ISO week differs from the previous bar's).
- Filter: SPY close > mean of last 200 SPY closes. If false, target is no positions.
- Score: 5-bar return = close_t / close_(t-5) - 1 for each sector. Picks = the 2 sectors with the LOWEST score.
- Orders (next open): sell every held sector not in the picks (all held if filter false); buy every pick not held.
  A pick already held is kept.
- Sizing: each pick gets portfolio_value/2 at the signal close, whole shares, capped by available cash including exit
  proceeds filling at the same open minus pending buys, 0.5% buffer (known_bugs #18). Max 2 positions.
- Safety: any position older than 7 trading bars is closed at next open (guarantees live exit logic, known_bugs #6).
- No stop. Typical hold = 1 week.
- Ties broken alphabetically.

## 4. Parameters
- lookback 5 bars (conventional 1 week), picks 2 (arbitrary), SPY filter 200 bars (conventional), safety hold 7 bars (guard).
Total tunable numbers: 3.

## 5. Fills
Next open (default).

## 6. Pre-registered pass bar
Default gates from CLAUDE.md. Stricter: PF >= 1.3 must hold in EACH of build years 2018 and 2022 taken alone is NOT required,
but the strategy must not lose more than 5% in either of those years; and the analyst must show the long-minus-short
spread (worst-2 vs best-2 sector next-week return) is positive, to confirm the mechanism and not just beta.
Expected ~60-90 trades/yr.

## 7. Known risks
- Sector momentum at 1-week horizon may be positive in some regimes (2020-2021), killing the reversal.
- Holding 2 of 9 sectors is mostly market beta: edge may be indistinguishable from SPY with lower exposure.
- Costs: ~80 trades/yr at 5 bps per fill is ~0.8%/yr; 2x slippage test is important.
- Monday-signal weeks after holidays shift the cadence.
