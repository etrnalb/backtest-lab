# 0050 — SPY core, switch to SSO (2x) for the day of scheduled FOMC announcements

## 1. Thesis & mechanism
Investors demand a premium for holding stocks into a scheduled policy decision, and prices have tended to drift up as the
uncertainty resolves (Lucca & Moench 2015, sample 1994-2011; Savor & Wilson 2013 on announcement-day premia). The date is
public months ahead. The capital stays in SPY and doubles to 2x for one close-to-close day per meeting. Published work
suggests the drift weakened after about 2015, which is the main way this fails.

## 2. Symbols, timeframe, benchmark
`symbols` order: SPY, SSO. Daily (1Day). Benchmark SPY. warmup_bars = 0.

## 3. Exact rules
Announcement dates (last day of each SCHEDULED meeting, from federalreserve.gov; hard-code exactly these):
- 2010: 01-27, 03-16, 04-28, 06-23, 08-10, 09-21, 11-03, 12-14
- 2011: 01-26, 03-15, 04-27, 06-22, 08-09, 09-21, 11-02, 12-13
- 2012: 01-25, 03-13, 04-25, 06-20, 08-01, 09-13, 10-24, 12-12
- 2013: 01-30, 03-20, 05-01, 06-19, 07-31, 09-18, 10-30, 12-18
- 2014: 01-29, 03-19, 04-30, 06-18, 07-30, 09-17, 10-29, 12-17
- 2015: 01-28, 03-18, 04-29, 06-17, 07-29, 09-17, 10-28, 12-16
- 2016: 01-27, 03-16, 04-27, 06-15, 07-27, 09-21, 11-02, 12-14
- 2017: 02-01, 03-15, 05-03, 06-14, 07-26, 09-20, 11-01, 12-13
- 2018: 01-31, 03-21, 05-02, 06-13, 08-01, 09-26, 11-08, 12-19
- 2019: 01-30, 03-20, 05-01, 06-19, 07-31, 09-18, 10-30, 12-11
- 2020: 01-29, 04-29, 06-10, 07-29, 09-16, 11-05, 12-16
- 2021: 01-27, 03-17, 04-28, 06-16, 07-28, 09-22, 11-03, 12-15
- 2022: 01-26, 03-16, 05-04, 06-15, 07-27, 09-21, 11-02, 12-14
Unscheduled meetings, conference calls and notation votes are excluded. The March 2020 meeting was cancelled on Sunday
2020-03-15, before any entry, so it is excluded. For a future holdout, the 2023+ scheduled dates from the Fed's published
calendar are appended with no other change.

- Evaluate only on bars where both SPY and SSO have a bar. All orders are market-on-close (`at="close"`).
- E(t) = the next weekday (Mon-Fri) after date t is in the list.
- First call: if E(t) buy SSO, else buy SPY.
- Holding SPY and E(t): sell all SPY, then buy SSO.
- Holding SSO and E(t) is false (this is the announcement day close): sell all SSO, then buy SPY.
- At most one switch per bar. No stop or target.
- Sizing: after the sell has filled, qty = floor(0.998 * ctx.cash / today's close of the symbol being bought).
- Max positions 1. No ranking.

## 4. Parameters
Holding window one day, prior close to announcement-day close (conventional); 2x ETF (arbitrary). Tunable numbers: 1.

## 5. Fills
Market-on-close. Justification: the signal is a calendar known months ahead, so there is no look-ahead at all.

## 6. Pre-registered pass bar (fixed now)
Run build first; stop if it fails. PF = profit factor. "Overlay rows" = trades.csv rows with symbol SSO. "Row return" =
(P&L - Fees) / (Entry Price * Quantity).
1. Build: PF >= 1.3 and Trades >= 30.
2. Unseen: PF >= 1.2 and NetPnL > 0.
3. slip2: PF >= 1.2.
4. strict and delay1m: PF > 0.8 * build PF.
5. Without best trade, build AND unseen separately: drop the one row with the highest (P&L - Fees); PF of the rest >= 1.1.
6. vs SPY, build AND unseen separately (stats.json): CAGR >= BenchCAGR + 0.010 (stricter than default), OR
   (|MaxDDPct| <= 0.6 * |BenchMaxDD| AND CAGR >= 0.7 * BenchCAGR).
Extra (stricter):
7. Overlay rows only: PF >= 1.3 in build, >= 1.2 in unseen and in slip2.
8. Overlay rows: mean row return >= +0.30% in build AND unseen.
9. slip2: CAGR > BenchCAGR.
10. MaxDDPct >= -0.45 in build AND unseen.

Expected: about 8 events a year (16 rows a year; 47 events in build).

## 7. Known risks
- Published effect, probably decayed; the unseen period overlaps the paper's discovery era.
- One-day SSO moves around meetings are large; a few days (2022) can dominate.
- Four fills per event (about 0.2% of equity) against an expected edge of a few tenths of a percent.
- The date list must be checked by the code reviewer against federalreserve.gov.
- Multiple testing: 48 ideas were tried before this batch of 10.
