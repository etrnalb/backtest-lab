# 0039 — analysis (12-1 momentum, S&P 100, top 10, monthly)

Periods: build 2017-2022, unseen Nov 2010-2016. No 2023+ results; --final not run.
Universe is today's S&P 100 (survivorship bias, spec 1 and 7). All figures start from $100,000.

## Tests

| test | trades | /yr | win | PF | PF w/o best | yearly | worst drop | invested | SPY yearly | SPY worst drop |
|---|---|---|---|---|---|---|---|---|---|---|
| build | 194 | 32.4 | 60% | 2.66 | 2.19 | 21.7% | -34.0% | 100% | 11.2% | -33.7% |
| unseen | 196 | 32.7 | 64% | 5.56 | 4.56 | 25.8% | -23.5% | 97% | 13.2% | -18.6% |
| slip2 | 194 | 32.4 | 59% | 2.62 | 2.16 | 21.4% | -34.0% | 100% | 11.2% | -33.7% |
| strict | 194 | 32.4 | 60% | 2.66 | 2.19 | 21.7% | -34.0% | 100% | 11.2% | -33.7% |
| delay1m | 190 | 32.2 | 59% | 2.63 | 2.16 | 21.3% | -34.0% | 100% | 11.1% | -33.7% |

- Net P&L: build $223,813; unseen $310,444; slip2 $219,044; strict $223,813; delay1m $212,772.
- strict is identical to build: the strategy uses only market orders, so strict fills test nothing here.
- Worst drop is mark-to-market. The closed-trade drawdown in results/summary.md is smaller (build -$57,939 vs -$76,413).

## Year by year

Mark-to-market returns come from an in-memory rerun of build and unseen (end dates 2016/2022, nothing written to results).
It reproduced the stored CAGR and net. "Realized" is the P&L of trades.csv rows by exit year.

### Build

| year | strategy | SPY | strategy worst drop in year | SPY worst drop in year | rows closed (wins) | realized |
|---|---|---|---|---|---|---|
| 2017 | 31.8% | 20.8% | -8.6% | -2.6% | 21 (15) | $14,830 |
| 2018 | 4.6% | -4.6% | -26.4% | -19.3% | 23 (16) | $32,663 |
| 2019 | 31.8% | 31.2% | -5.5% | -6.6% | 41 (24) | $13,199 |
| 2020 | 67.0% | 18.3% | -34.0% | -33.7% | 29 (16) | $19,035 |
| 2021 | 10.4% | 28.7% | -17.3% | -5.1% | 31 (22) | $151,564 |
| 2022 | -3.4% | -18.2% | -18.1% | -24.5% | 49 (23) | -$7,478 |

### Unseen

| year | strategy | SPY | strategy worst drop in year | SPY worst drop in year | rows closed (wins) | realized |
|---|---|---|---|---|---|---|
| 2010 (Nov-Dec, warm-up) | 0.0% | 6.6% | 0.0% | -3.7% | 0 | $0 |
| 2011 | -2.3% | 1.9% | -23.5% | -18.6% | 29 (12) | -$9,821 |
| 2012 | 19.7% | 16.0% | -10.3% | -9.7% | 34 (21) | $11,674 |
| 2013 | 67.9% | 32.3% | -5.7% | -5.6% | 34 (25) | $36,656 |
| 2014 | 32.7% | 13.5% | -17.2% | -7.3% | 24 (18) | $64,352 |
| 2015 | 10.1% | 1.2% | -10.2% | -11.9% | 38 (26) | $50,167 |
| 2016 | 43.1% | 12.0% | -15.9% | -10.3% | 37 (23) | $157,416 |

The strategy trailed SPY in 2021 (build) and 2011 (unseen), plus the 2010 warm-up months.
2021's large realized P&L is mostly gains built up earlier and closed that year.

## Long vs short

Long only. All rows and all net P&L are long.

## Profit concentration

| test | top 5 rows, share of net | PF without top 5 rows | top 5 tickers, share of net | PF without those tickers | end-of-test rows | their net | share of net | PF without them |
|---|---|---|---|---|---|---|---|---|
| build | 62.1% | 1.63 | 57.3% | 1.90 | 10 | $39,914 | 17.8% | 2.43 |
| unseen | 58.5% | 2.89 | 58.2% | 3.01 | 10 | $118,516 | 38.2% | 4.04 |
| slip2 | 62.9% | 1.60 | 58.0% | 1.87 | 10 | $39,178 | 17.9% | 2.40 |
| strict | 62.1% | 1.63 | 57.3% | 1.90 | 10 | $39,914 | 17.8% | 2.43 |
| delay1m | 63.1% | 1.60 | 57.8% | 1.87 | 10 | $38,523 | 18.1% | 2.40 |

End-of-test rows are positions still open on the last day (2022-12-30 or 2016-12-30), closed at the last price.
Removing rows or tickers here only recomputes the row statistics; it is not a rerun of the strategy.

**Top 5 rows, build:** TSLA (2020-03 to 2021-09) $63,418; NVDA (2020-01 to 2021-04) $21,718; COP (2021-11 to end) $20,481;
AMD (2019-11 to 2021-04) $19,666; AAPL (2019-12 to 2021-04) $13,664.

**Top 5 rows, unseen:** NVDA (2015-11 to end) $67,561; AMD (2016-06 to end) $40,972; MU (2013-05 to 2015-03) $26,802;
TSLA (2013-06 to 2014-09) $26,366; AVGO (2014-03 to 2016-03) $19,920.

In unseen, the NVDA and AMD end rows together are $108,533, 35% of net.

**Top 5 tickers by net**

| build (77 tickers traded) | rows | net | share | unseen (79 tickers traded) | rows | net | share |
|---|---|---|---|---|---|---|---|
| TSLA | 5 | $54,359 | 24.3% | NVDA | 2 | $64,706 | 20.8% |
| NOW | 5 | $22,960 | 10.3% | AMD | 2 | $42,403 | 13.7% |
| COP | 4 | $20,899 | 9.3% | MU | 1 | $26,802 | 8.6% |
| NVDA | 4 | $18,294 | 8.2% | AVGO | 6 | $25,488 | 8.2% |
| AAPL | 2 | $11,776 | 5.3% | GILD | 4 | $21,343 | 6.9% |

**Top 5 tickers by trade count** (ties ordered by net)

| build | rows | net | unseen | rows | net |
|---|---|---|---|---|---|
| AVGO | 7 | $661 | TMUS | 7 | $4,720 |
| LRCX | 6 | $5,734 | AVGO | 6 | $25,488 |
| TMUS | 6 | -$1,161 | LOW | 6 | $6,688 |
| TSLA | 5 | $54,359 | AAPL | 6 | $6,428 |
| NOW | 5 | $22,960 | PM | 6 | $608 |

## Versus holding SPY

| period | | yearly | worst drop | yearly / abs(worst drop) |
|---|---|---|---|---|
| build | strategy | 21.7% | -34.0% | 0.64 |
| build | SPY | 11.2% | -33.7% | 0.33 |
| unseen | strategy | 25.8% | -23.5% | 1.10 |
| unseen | SPY | 13.2% | -18.6% | 0.71 |

An equal-weight hold of the same stock list (spec 7) was not computed here.

## Gate check (pre-registered, spec 6)

| gate | result | numbers |
|---|---|---|
| 1. Build PF >= 1.3, trades >= 30 | PASS | PF 2.66, 194 trades |
| 2. Unseen PF >= 1.2, net > 0 | PASS | PF 5.56, $310,444 |
| 3. slip2 PF >= 1.2 | PASS | 2.62 |
| 4. strict and delay1m PF > 0.8 x build PF (2.13) | PASS | strict 2.66, delay1m 2.63 |
| 5. PF without best row >= 1.1 | PASS | build 2.19, unseen 4.56 |
| 6. vs SPY, build | PASS (return route) | 21.7% vs 11.2%. Drop route not met: 34.0% > 20.2% limit |
| 6. vs SPY, unseen | PASS (return route) | 25.8% vs 13.2%. Drop route not met: 23.5% > 11.2% limit |
| 7. Return >= SPY + 5 points, build | PASS | +10.5 points |
| 7. Return >= SPY + 5 points, unseen | PASS | +12.6 points |

## What the numbers say

- Every pre-registered gate passes; yearly return was 10.5 points (build) and 12.6 points (unseen) above SPY, with small changes under 10 bps slippage and a 1-month delay.
- The worst drop was not smaller than SPY's: -34.0% vs -33.7% in build and -23.5% vs -18.6% in unseen.
- Profit is concentrated: 5 rows give 62% (build) and 59% (unseen) of net, and positions still open at the end give 38% of unseen net; the universe's survivorship bias applies to exactly such winners.
