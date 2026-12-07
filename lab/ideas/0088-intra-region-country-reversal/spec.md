# 0088 — Intra-region country-ETF reversal: weekly long/short inside Europe and Asia-Pacific

## 1. Thesis & mechanism
US-listed single-country ETFs trade 8:30-15:00 CT, but their home markets are mostly closed during that window (Europe
closes about 10:30 CT, Asia is closed). Much of a country ETF's US-hours move is US-sentiment, fund-flow and creation/
redemption pressure on one name, not new local information, and it reverses once the home market opens. Ranking six countries
that share a region (similar economic news, correlated) and going long the two weakest / short the two strongest over the
past week isolates this relative, flow-driven part and cancels the region's market move. Different from 0033 (single-day
overreaction of countries after US moves, hedged with SPY; lost money), 0048 (3-year country reversal; long only), 0021
(weekly sector laggards; long only; US sectors). The new angle is dollar-neutral, within-region, weekly, country ETFs.

## 2. Symbols, timeframe, benchmark
Europe E: EWG EWU EWI EWD EWL EWN. Asia-Pacific A: EWJ EWY EWT EWH EWA FXI. `symbols` order: SPY, then E alphabetical, then A
alphabetical. SPY is a calendar and benchmark only. All saved in lab/data/1Day (confirm EWD, EWL, EWN, EWI, EWH, EWT, EWY present
via `python tools/data.py list`; download from Yahoo if any is missing). Daily. warmup_bars = 10. Benchmark SPY, reported.

## 3. Exact rules
- Act only on bars where SPY has a bar. Signal bar: the last scheduled NYSE trading day of each ISO calendar week, taken from
  the published NYSE holiday calendar (normally Friday; Thursday, or earlier, when Friday is a scheduled NYSE holiday).
  Holidays: New Year's Day, MLK Day, Presidents Day, Good Friday, Memorial Day, Juneteenth (from 2022), Independence Day,
  Labor Day, Thanksgiving, Christmas, each with the NYSE observed-day rules (a Saturday holiday is observed the prior Friday;
  a Sunday holiday the following Monday; NYSE stays open on the Friday when Jan 1 falls on a Saturday). This uses only the
  calendar known in advance, so there is no look-ahead (known_bugs #1). It gives the same dates as "last SPY bar of the ISO
  week" for all 678 weeks 2010-2022 (verified by the reviewer). The final bar of the test is not a signal bar.
  Fail loudly: the strategy must raise an error (RuntimeError) if an ISO week in which SPY had bars ends (a new ISO week's
  SPY bar arrives) with no signal having fired in the week. Silent skipped rebalances are not allowed (known_bugs #25).
- For each region separately: eligible = ETFs with a bar today and 6 bars (bar t-5..t, dates equal to SPY's). r5 = close_t /
  close_(t-5) - 1. If fewer than 6 eligible in the region, that region has no target this week.
- Region targets: LONG = the 2 eligible ETFs with the lowest r5; SHORT = the 2 with the highest r5 (ties to the earlier symbol).
- Orders at next open: close any held ETF not in its region's target on the same side (including side flips); open each
  target leg not already held on that side; keep held legs that remain targets (no re-trade, no resize).
- Sizing: each new leg qty = floor(0.98 * ctx.portfolio_value / 8 / close_t) (8 legs max, gross at most 98%, longs 49% / shorts
  49%). Short proceeds not used to fund longs; reviewer checks #18/#21 against largest next-open gap on signal days.
- Max 8 positions. No stop or target. A leg is always checked for exit on every signal bar (known_bugs #6).

## 4. Parameters
Lookback 5 days (conventional for weekly reversal), 2 longs / 2 shorts of 6 (arbitrary), weekly (conventional). Tunable: 2.
Region membership is judgment (arbitrary).

## 5. Fills
Next open (default). Signal uses the week's final close, order fills at Monday's open (or the next bar's open).

## 6. Pre-registered pass bar (fixed now)
Run build first; stop if it fails. Build 2017-01-01..2022-12-31; unseen 2010-11-01..2016-12-31.
1. Build: PF >= 1.3 and Trades >= 30 (rows).
2. Unseen: PF >= 1.2 and NetPnL > 0.
3. slip2 (10 bps per fill): PF >= 1.2.
4. strict and delay1m: PF > 0.8 * build PF (strict = build for market orders, #29; only delay1m is evidence).
5. Without best trade, build AND unseen separately: PF of the rest >= 1.1.
6. Default vs-SPY gate REPORTED, not required: a dollar-neutral book with no cash interest cannot match SPY's raw return
   (unreachable by construction). Gate 6N replaces it, build AND unseen: CAGR >= 3.0% AND CAGR/|MaxDDPct| >= SPY's of that
   period (build 0.33, unseen 0.71, recomputed from stats.json) AND |corr of daily equity returns with SPY| <= 0.35.
7. Leg-level, build AND unseen: the mean of (P&L - Fees) / entry notional over LONG rows and over SHORT rows must each be
   > -0.05% (the effect must not come from only one side, which would just be a market bet) and the combined mean >= +0.15%.
Expected: about 150-260 rows a year.

## 7. Known risks
- Costs: 8 legs with partial turnover; 10 bps round trip per leg may exceed the weekly reversal (0033 lost money on a related effect).
- Region-wide shocks hit shorts and longs unequally (EWJ yen, FXI regulation 2021).
- US beat foreign markets 2010-2022; the neutral book may simply earn nothing. Borrow fees not modelled.
- Region membership chosen today. Multiple testing: 86 ideas before this.
- Amendment (2026-12, pre-test clarification, same id 0088, no results existed): the original signal-bar wording ("the next SPY
  bar has a different ISO week") needs bar t+1, which is look-ahead (known_bugs #1). Replaced by the scheduled-NYSE-calendar
  definition in section 3, plus a fail-loud guard and Juneteenth (the coder's first calendar omitted it, #25; reviewer found
  it). Same signal dates for 2010-2022 (678 of 678 weeks). No pass-bar threshold changed.
