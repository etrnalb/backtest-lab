# 0105 analysis: bear-rally fade short (SPY/QQQ/IWM)

Source: `tools/analyze_trades.py compare` on results/{build,unseen,slip2,strict,delay1m}. No 2023+ data used, no --final. Extra figures (by symbol, entry-year, borrow cost) were computed from the trades.csv files. Per-trade return = (P&L - Fees) / (entry price x qty). The tool buckets "by year" by EXIT year, so its 2018/2019 numbers differ from my entry-year table below.

## Table
| test | trades | /yr | win | PF | PF w/o best | yearly return | worst drop | time invested | bench yearly | bench worst drop |
|---|---|---|---|---|---|---|---|---|---|---|
| build 2017-22 | 77 | 18.6 | 55% | 1.77 | 1.55 | 3.38% | -10.7% | 14% | 11.17% | -33.7% |
| unseen 2010-16 | 39 | 8.4 | 51% | 1.59 | 1.40 | 1.38% | -9.8% | 6% | 13.19% | -18.6% |
| slip2 (10 bps) | 77 | 18.6 | 55% | 1.65 | 1.45 | 2.99% | -11.0% | 14% | 11.17% | -33.7% |
| strict | 77 | 18.6 | 55% | 1.77 | 1.55 | 3.38% | -10.7% | 14% | 11.17% | -33.7% |
| delay1m | 77 | 18.6 | 55% | 1.77 | 1.55 | 3.42% | -10.7% | 14% | 11.13% | -33.7% |

Net P&L: build $22,013, unseen $8,820, slip2 $19,292. Worst trade is about -$2.1k in every test. Build PF without the best 3 trades is 1.32. Unseen PF without the best 3 trades is 1.07, which is below 1.1 (the gate only tests without the best 1).
Note on "time invested": stats.json reports 14% (build) and 6% (unseen). The brief mentions about 43% invested. I could not reproduce 43% from stats.json. It may be exposure while a position is open (up to 3 x 30% = 90% gross), so treat it as unverified.
Note on strict and delay1m: strict is identical to build (market orders only, per #29). delay1m has the same 77 trades and PF, so the delay changes nothing. The yearly return moves only because of the start date.

## Year by year (entry-year basis; trades / net P&L / mean per-trade return)
Build:
| year | trades | net $ | mean | win |
|---|---|---|---|---|
| 2017 | 0 | 0 | n/a | n/a |
| 2018 | 7 | -1,421 | -0.66% | 29% |
| 2019 | 4 | -1,247 | -1.05% | 25% |
| 2020 | 19 | +1,296 | +0.31% | 47% |
| 2021 | 1 | -212 | -0.72% | 0% |
| 2022 | 46 | +23,598 | +1.64% | 65% |

Unseen:
| year | trades | net $ | mean | win |
|---|---|---|---|---|
| 2011 | 22 | +6,801 | +1.09% | 55% |
| 2012 | 1 | -1,057 | -3.30% | 0% |
| 2013 | 0 | 0 | n/a | n/a |
| 2014 | 1 | -550 | -1.71% | 0% |
| 2015 | 6 | +178 | +0.12% | 50% |
| 2016 | 9 | +3,447 | +1.21% | 56% |
| 2010 (Nov-Dec) | 0 | 0 | n/a | n/a |

Tool exit-year view for build: 2018 +619, 2019 -3,287, 2020 +1,296, 2022 +23,386. Unseen: 2011 +6,801, 2012 -1,057, 2014 -550, 2015 +178, 2016 +3,447.
Trade count per year: build 0/7/4/19/1/46, so the 30-trade gate is met only because of 2020 and 2022. Unseen 0/22/1/0/1/6/9. Four of the 13 years have 0 trades.

## Long vs short, symbols
All trades are short (77 build, 39 unseen).
| symbol | build trades | build net $ | build mean | unseen trades | unseen net $ | unseen mean |
|---|---|---|---|---|---|---|
| IWM | 32 | +13,171 | +1.36% | 18 | +2,211 | +0.45% |
| QQQ | 25 | +4,822 | +0.62% | 10 | +3,932 | +1.32% |
| SPY | 20 | +4,021 | +0.64% | 11 | +2,677 | +0.84% |

## Concentration
- Build: 2022 is 46 of 77 trades and $23,598, which is 107% of the net. Excluding 2022, build net is -$1,584 (it is about breakeven or negative across the other 5 years).
- Build best trades: IWM 2020-03-05 +$6,118; QQQ 2022-05-05 +$3,386; IWM 2022-05-05 +$3,334; SPY 2022-05-05 +$2,423; QQQ 2022-09-12 +$2,420. The top 3 are 58% of net and the top 5 are 80%. The three 2022-05-05 entries are one event.
- 2020 as a whole: 19 trades, +$1,296, which is 5.9% of build net. March 2020 alone: 6 trades, +$4,210 (19% of net), so the rest of 2020 lost about $2.9k. PF without 2020-03 is 1.71 (I recomputed 1.708), almost unchanged. March 2020 is not the driver.
- Unseen: Aug-Oct 2011 (22 trades) is 77% of net. The top 3 trades are 88% of net. Best trades: IWM 2011-09-15 +$2,889; QQQ 2016-02-02 +$2,569; SPY 2011-09-16 +$2,268. Worst: QQQ 2011-10-07 -$2,151.
- Independent episodes: about 2 in build (2022 bear, March 2020) and about 2 in unseen (2011, early 2016). The 123 trades are heavily clustered, and several fire the same day on correlated ETFs.

## Short-side facts
- No borrow fee or margin interest is modelled. Gross exposure reached 101.36% at the 2020-03-26 close (the spec's cap was 100%, checked at the signal and not at later closes).
- Realistic borrow cost, computed from mean calendar hold 7.0 days (build) and 7.1 days (unseen), using actual entry notional (about $31.9k per trade). Cost per trade is rate x hold / 365.
| borrow rate | cost per trade | build mean (0.934% before) | build total $ | unseen mean (0.782% before) | unseen total $ |
|---|---|---|---|---|---|
| 0.3%/yr | 0.006% | 0.928% | -$141 | 0.776% | -$72 |
| 1.0%/yr | 0.019% | 0.915% | -$468 | 0.763% | -$242 |
| 3.0%/yr (stress) | 0.057% | 0.877% | -$1,405 | 0.724% | -$725 |
Even at 3%/yr, borrow costs are about 6% of build net and the 6S(a) bar of +0.40% is still cleared. The larger real short-side risks are hard-to-borrow or recall events (unlikely on SPY/QQQ/IWM), the unmodelled dividend payout owed on shorts (about 1.3-1.8%/yr, so roughly 0.03% over 7 days, comparable to the borrow), and the next-open gap squeeze. Slip2 (10 bps per fill) already costs about $2.7k in build.

## vs holding the benchmark (SPY)
| period | strategy yearly | SPY yearly | strategy worst drop | SPY worst drop | strategy ret/|DD| | SPY ret/|DD| |
|---|---|---|---|---|---|---|
| build | 3.4% | 11.2% | -10.7% | -33.7% | 0.32 | 0.33 |
| unseen | 1.4% | 13.2% | -9.8% | -18.6% | 0.14 | 0.71 |

The CLAUDE.md default vs-SPY gate FAILS in both periods.
- The yearly return is below SPY's.
- The drop is 68% smaller in build and 47% smaller in unseen, which clears the 40% bar, but the yearly return is only 30% (build) and 10% (unseen) of SPY's, against the required 70%.
- Spec gate 6S replaced this default gate; see below.

## Gate check (pre-registered, spec.md section 6)
| gate | result | number |
|---|---|---|
| 1 Build PF >= 1.3, trades >= 30 | PASS | PF 1.77, 77 trades |
| 2 Unseen PF >= 1.2, net > 0 | PASS | PF 1.59, +$8,820 |
| 3 slip2 PF >= 1.2 | PASS | 1.65 |
| 4 strict = build; delay1m drop < 20% | PASS | strict identical to build; delay1m PF 1.77, 0% drop |
| 5 Without best trade, build and unseen PF >= 1.1 | PASS | 1.55 and 1.40 |
| 6S(a) mean net short return >= +0.40% | PASS | build +0.934%, unseen +0.782% |
| 6S(b) excess over unconditional below-200dma short >= +0.30% | PASS | build +1.185%, unseen +1.556% (as computed upstream; I did not recompute). The implied unconditional baseline is about -0.25% (build) and -0.77% (unseen). |
| 6S(c) MaxDDPct no worse than -12% | PASS | -10.7%, -9.8% |
| 6S(d) build PF without 2020-03 >= 1.2 | PASS | 1.71 |
| Default CLAUDE.md vs-SPY gate (replaced by 6S) | FAIL | 3.4% vs 11.2% (build), 1.4% vs 13.2% (unseen) |

## What the numbers say
- Every pre-registered gate passes (1-5 and 6S a-d). The CLAUDE.md default vs-SPY gate fails in both periods, with returns of 3.4% and 1.4% against SPY's 11.2% and 13.2%.
- The result rests on very few independent episodes. Build is 107% 2022 (ex-2022 net is -$1,584), unseen is 77% Aug-Oct 2011, and the top 3 trades are 58% and 88% of net. Unseen PF without the best 3 trades is 1.07. Outside the bear years the signals are rare (0-7 trades a year) and net negative, and March 2020 is not the driver (PF 1.71 without it).
- The unmodelled borrow cost is small. Even a 3%/yr stress rate takes only about 0.06% off the +0.93% mean per trade. Remaining short-side risks are gap squeezes, the 101.36% gross reading, and the dividend cost on shorts, which is not modelled.
