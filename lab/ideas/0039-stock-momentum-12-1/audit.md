# 0039 audit: checking the saved build and unseen trades for silent errors

Scope: `results/build/trades.csv` (194 rows) and `results/unseen/trades.csv` (196 rows), checked against `lab/data/1Day/*.csv`.
Every data read was cut off at `t < 2023`, and nothing dated 2023 or later was read or computed. Performance numbers were not
recomputed. review.md and strategy.py were not changed.
Script: /tmp/claude-1000/s/545912598171/scratchpad/audit.py (scratch, not kept).

## Summary
| Check | Result |
|---|---|
| Fills match raw data (all 390 rows) | OK |
| Split/dividend adjustment on the largest winners | OK |
| Impossible prices (OHLC order, prices <= 0, fills outside the day's range) | OK, none |
| Fake price jumps in the universe | **PROBLEM: DHR 2016-07-05 +61.2% (spin-off artifact, known bug #23). It distorted DHR's rank for 11 months.** |
| No ticker traded before 253 own bars | OK |
| BNY is Bank of New York Mellon | OK (plausible) |
| No borrowing (equity and exposure rebuilt) | OK at every close; see the note on fill order at the open |

## 1. Largest winners compared with raw prices
For every row, I checked that Entry = that day's open × 1.0005 and Exit = that day's open × 0.9995 (or the close × 0.9995 for
end-of-test rows). I also checked that both prices fall inside the day's low-high range and that P&L = (Exit − Entry) × Qty.
All 390 rows match; the largest difference is $1.91 on NVDA (35,076 shares, caused by 4-decimal rounding).

The top 8 winners in each period:
- Build: TSLA 2020-03→2021-09 +63.4k, NVDA 2020-01→2021-04 +21.7k, COP 2021-11→2022-12-30 (end-of-test row) +20.5k,
  AMD +19.7k, AAPL +13.7k, NVDA 2017-18 +12.2k, XOM (end row) +10.2k, DE +8.0k.
- Unseen: NVDA 2015-11→2016-12-30 (end row) +67.6k, AMD 2016-06→2016-12-30 (end row) +41.0k, MU +26.8k, TSLA +26.4k,
  AVGO +19.9k, GILD +16.5k, META +12.4k, AMZN +9.5k.
- Splits that happened during these holds (TSLA 5:1 2020-08-31, AAPL 4:1 2020-08-31, NVDA 4:1 2021-07-20) and later splits
  (TSLA 3:1 2022) leave no jump in the data. For example, TSLA's entry price of 53.67 equals the real ~$805 divided by 15.
  The adjustment is consistent.
- Every daily move of more than 15% during these holds is a known real event: NVDA 2016-11-11 +29.8% (earnings),
  TSLA in Feb/Mar 2020 and 2020-09-08 −21%, AMD 2016-04-22 +52% (outside its hold). No winner's P&L comes from a data artifact.
- I scanned every one of the 101 tickers for |daily close or gap move| > 25% before 2023. Each hit is a real event
  (NFLX, TMUS/MetroPCS 2011-12, META, CRM, COP/SPG/UBER March 2020, PLTR) **except DHR 2016-07-05**: close 41.94 → open 65.10,
  close 67.61 (+61.2%). This is the Fortive spin-off, and the history before it is over-adjusted (known_bugs #23, found
  later in 0041, after this review). Other spin-off dates (COP 2012, MDLZ 2012, ABT 2013, PFE 2020, MRK 2021, IBM 2021,
  HON 2018, GE 2021) show normal moves. T 2022-04-11 (+7.7%, WBD spin) and RTX 2020-04-03 cannot be confirmed without raw
  quotes, but neither was traded near those dates.

### DHR impact (PROBLEM)
No position was held across the jump, but 12-1 momentum looks back 252 bars, so the jump inflated DHR's momentum on every
signal from 2016-09-01 through 2017-07-03:

| Signal | DHR rank as tested (mom) | Rank with the jump removed (mom) |
|---|---|---|
| 2016-09-01 | 3 (+0.94) | 45 (+0.20) |
| 2017-01-03 | 3 (+0.73) | 59 (+0.08) |
| 2017-07-03 | 6 (+0.75) | 74 (+0.09) |
| 2017-08-01 | 75 | 75 (the jump has left the window) |

The resulting rows:
- unseen DHR 2016-09-02→2016-12-30: −1,403
- build DHR 2017-01-04→2017-08-02: +251

DHR's own P&L is real money and small, but one of the 10 slots was given to a false signal for 11 months. The stock that
should have held that slot is missing from both periods. Each period's stats.json is therefore computed on contaminated data.
The size of the effect is unknown but probably small compared with PF 2.66 and 5.56. It was not measured because that would
require a rerun.
**Fix:** correct DHR's pre-2016-07-05 history (re-download or adjust it; for the bars before 2016-07-05, scaling them by
≈1.612 removes the jump), then rerun build and unseen under a new idea id (0039b), as the pre-registration rule requires.
Alternatively, the human can explicitly accept the known contamination.

## 2. Bar count and BNY
- For each row, I took the signal bar to be the SPY bar just before the entry date. All 390 entries had at least 253 of their
  own bars on that date, and all signals were the first SPY bar of a month. The one exception is unseen 2011-01-04, which is
  the first on_bar call after warmup (SPY reaches 253 bars that day), as the spec says.
- Late-listed tickers: PLTR (first bar 2020-09-30, first entry 2021-10-04), UBER (2019-05-10 → 2021-01-05),
  ABBV (2013-01-02 → 2017-11-02), META (2012-05-18 → 2013-09-04), NOW (2012-06-29 → 2013-08-02),
  GM (2010-11-18 → 2013-08-02), TSLA (2010-06-29 → 2012-05-02). Each is more than 12 months after listing. GEV never traded.
- BNY has 3,272 continuous bars from 2010-01-04 to 2022-12-30, with no gaps beyond market holidays.
  - Volume is 4.5–9.7M shares a day. The old BNY ticker (a BlackRock NY municipal closed-end fund) traded thinly at about
    $15.
  - Adjusted closes run from 12–22 (2010–12) to 56 at the 2022 high, with the 2020 COVID drop to 22.8. This matches BK's
    price path.
  - Daily-return correlation: 0.77 with JPM, 0.76 with USB, 0.73 with SCHW.
  - Conclusion: this is Bank of New York Mellon's history under the new ticker. It was traded only once
    (unseen 2013-02→03, +29).
- GOOG and GOOGL were held together 3 times (expected under spec 7). This is not a bug.

## 3. Equity and exposure rebuild (no borrowing)
I replayed every fill with cash starting at 100,000 and valued positions at each day's close from the raw data.

| | Build | Unseen |
|---|---|---|
| Final cash − 100k | 223,813 (= NetPnL) | 310,448 (= NetPnL 310,444; rounding) |
| Lowest end-of-day cash | +1,524.50 (2021-08-03) | +1,704.57 (2014-04-02) |
| Highest exposure / equity | 99.5% (2021-08-12) | 99.2% (2014-04-02) |
| Most positions held | 10 | 10 |
| Lowest cash at the open, all sells first | +1,524.50 | +1,704.57 |
| Lowest cash at the open, engine's symbol order | −56,453 (2022-04-04) | −44,518 (2016-10-04) |

- No negative cash at any close, and no short positions. Gross exposure never went above equity, so there was no borrowing.
- Note: the engine fills same-open orders in alphabetical symbol order, so a buy can be booked before the sale that pays for
  it. The cash dip this causes lasts only inside one open, and the final cash is the same. The review already noted this.
  It is not a P&L error, but in a real cash account the buys must be sent after the sells (or rely on unsettled proceeds).
- Exposure drifts to about 99% because held winners are never trimmed and the 12% buffer applies only to new buys. That
  matches the spec. It is not leverage.

## Verdict
The fills, adjustment, bar counts, BNY identity and cash checks are clean. One silent data error was found: the DHR spin-off
jump changed which stocks were selected from 2016-09 to 2017-07 in both the unseen and build periods. I appended a note on
this effect on lookback signals to known_bugs #23. Duplicate numbering in known_bugs: two items are numbered 23.

AUDIT: PROBLEM FOUND (DHR data artifact contaminates selection 2016-09 → 2017-07; rerun as 0039b after fixing the data)
