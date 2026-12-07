# 0059 — FOMC cycle: hold SSO (2x) only in even weeks of the Fed meeting cycle, cash otherwise

## 1. Thesis & mechanism
Cieslak, Morse and Vissing-Jorgensen (2019, sample 1994-2016) report that the US equity premium since 1994 was earned in
weeks 0, 2, 4 and 6 counted from each scheduled FOMC meeting, which they tie to the roughly biweekly rhythm of Fed Board
deliberation and information release that lowers risk premia. Holding 2x about half the time keeps average market exposure
near 1x, so beating SPY requires the timing to be real. Different from 0050 (one announcement day per meeting, SPY core):
this uses the whole cycle and sits in cash in odd weeks. The unseen period lies inside the paper's sample; only 2017-2022 is
partly out of sample.

## 2. Symbols, timeframe, benchmark
`symbols` order: SPY (calendar and benchmark, never traded), SSO. Daily (1Day). Benchmark SPY. warmup_bars = 0.

## 3. Exact rules
Scheduled announcement dates (last day of each scheduled meeting; hard-code exactly these, same list as 0050):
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

Unscheduled meetings and the cancelled March 2020 meeting are excluded. For a future holdout, append the 2023+ scheduled
dates from the Fed's published calendar with no other change.

Definitions ("weekday" = Monday to Friday; exchange holidays still count as weekdays):
- For a weekday d: n = first listed date >= d (may not exist); p = last listed date <= d.
- even(d) is true if n exists and exactly one weekday x satisfies d < x <= n (d is the day before an announcement).
  Otherwise: if p does not exist, false; else k = number of weekdays x with p < x <= d (k = 0 when d = p), and even(d) is
  true if k is in {0,1,2,3, 9,10,11,12,13, 19,20,21,22,23, 29,30,31,32,33}.

Trading, on every bar where both SPY and SSO have a bar (otherwise do nothing), all orders market-on-close:
- d = the first weekday after date t.
- If even(d) and SSO is not held: buy qty = floor(0.998 * ctx.cash / SSO close_t). Skip if qty = 0.
- If not even(d) and SSO is held: sell all SSO. Hold cash.
- Otherwise do nothing (no resizing). First call of the test follows the same two rules (cash if not even(d)).
- No stop, target or ranking. Max positions 1.

## 4. Parameters
Week windows (from the paper, conventional here), 2x via SSO (arbitrary). Tunable numbers: 1 (leverage choice).

## 5. Fills
Market-on-close. Justification: the signal is a calendar known months ahead, so there is no look-ahead.

## 6. Pre-registered pass bar (fixed now)
Run build first; stop if it fails. PF = profit factor.
1. Build: PF >= 1.3 and Trades >= 30.
2. Unseen: PF >= 1.2, NetPnL > 0 and Trades >= 30.
3. slip2: PF >= 1.2.
4. strict and delay1m: PF > 0.8 * build PF.
5. Without best trade, build AND unseen separately: drop the one row with the highest (P&L - Fees); PF of the rest >= 1.1.
6. vs SPY, build AND unseen separately (stats.json): CAGR >= BenchCAGR + 0.010 (stricter than default), OR
   (|MaxDDPct| <= 0.6 * |BenchMaxDD| AND CAGR >= 0.7 * BenchCAGR).
Extra (stricter):
7. slip2: CAGR > BenchCAGR, or the drawdown branch of gate 6 holds on the slip2 run.
8. MaxDDPct >= -0.45 in build AND unseen.

Expected: about 28-32 round trips a year.

## 7. Known risks
- Published effect; may have decayed, and the unseen period is in-sample for the paper.
- About 30 round trips a year at 10 bps each costs roughly 3% a year of equity (6% under slip2). This is the likeliest failure.
- No 2020 March meeting means the weeks after mid-March 2020 are cash; that happens to avoid part of the crash (luck, not edge).
- 2x exposure with odd-week cash can still have a deeper drawdown than SPY.
- The date list must be checked by the code reviewer.
- Multiple testing: 58 ideas were tried before this batch of 10 (68 with it). Some of 68 can pass by chance.
