# Review — 0074 close-location accumulation

Files checked: `spec.md` (incl. 2026-12-05 SMH amendment), `strategy.py` (64 lines), `lab/known_bugs.md` #1–#27,
FILL RULES and `Engine.place/fill/run` in `tools/local_engine.py`.

## Known bugs checklist

| # | Item | Status | Reason (lines) |
|---|---|---|---|
| 1 | Data only via ctx | OK | Only `ctx.history`, `bars`, `ctx.positions`, `ctx.cash` (L30, L53, L56, L60, L62). |
| 2 | `at="close"` only if spec says MOC | OK | Spec §3: "All orders are market-on-close". L55, L64. |
| 3 | Bar labels / times | OK | Daily bars at 15:00 CT, so `t.year/t.month` (L20, L49) are the trading date. |
| 4 | Enough history | OK | L31 requires exactly 64 bars. `warmup_bars = 0` follows the spec. History includes bars before the start date, because the engine moves the cursor before the window. All 13 have data from 2010-01-04, so they are valid from about April 2010, before the unseen start. |
| 5 | Window excludes future, recomputed | OK | L30-33: 64 bars up to t, current bar dropped. Recomputed on every signal bar, nothing cached. |
| 6 | Live exit logic for every holding | OK | L53-55 check every held symbol (including SPY) on each signal bar. The spec has no other exit. |
| 7 | Pending buys vs slots | OK | MOC orders fill at once inside `place()`, so nothing is pending. `to_buy` is built after the sells (L56-57). At most 4 buys, or 1 in the fallback. |
| 8 | Double exits | N/A | No stops or limits. |
| 9 | OCO | N/A | No stops or targets. |
| 10 | Sizing / ≤100% | OK | The spec sizes from cash after the sells, not from portfolio_value. Kept holdings are not resized, which follows the spec. Whole shares, skipped if 0 (L62-63). |
| 11 | Reversals | N/A | Long only. |
| 12 | Survivorship (stocks) | N/A | ETFs only. |
| 13 | Missing bars | OK | L18-19 skip any bar where one of the 14 has no bar, so the MOC `place()` can never raise. |
| 14 | Adjusted price levels | OK | No absolute price levels. CLV is a ratio of h/l/c. Scan: 0 bars with l ≤ o,c ≤ h violated on all 14 symbols, so OHLC are adjusted consistently and CLV does not change with the adjustment factor. |
| 15 | Matching periods | OK | Daily, daily gauntlet. |
| 16 | No prints | OK | None. |
| 17 | Params line | OK | Written by the engine (`run_one`). Runner must confirm. |
| 18 | Cash / free leverage | OK | Buys are sized from cash after the MOC sells and fill at the same close. Cost ≤ 0.998·cash·(1+slip) < cash at 5 and 10 bps. |
| 19 | Partial sells / scaled positions | OK (note) | No partial sells or adds. **Analyst note:** each January reset (L49-55) sells and rebuys symbols that are still wanted, so a continuous holding is split into two rows at the year boundary. Rows are calendar-capped and are not true signal round trips. This follows the spec. |
| 20 | MOC buy on last bar | OK | The last bars are build 2022-12-30 and unseen 2016-12-30, and neither is a signal bar. The holdout's last data bar is currently 2026-12-04, not a month's first bar. If the data is updated so its last bar is a month's first trading day, the final-bar rows will have Entry Time == Exit Time: drop them. |
| 21 | % buffer vs gap | OK | No overnight gap: the size comes from the same close it fills at. The 0.2% buffer only needs to cover slippage. |
| 22 | Multi-leg | N/A | Not hedged. Four independent legs per month is expected. |
| 23 | Same-bar round trips | N/A | None. Only #20 can apply. |
| 24 | Spin-off / fake jumps | OK | Scanned \|close-to-close\| > 15% on all 14 symbols, 2010-2022. Found XLE 2020-03-09 −20.1% and 2020-03-24 +16.0%, KRE 2020-03-09 −15.5% and 2020-11-09 +15.4% (vaccine day), XHB 2020-03-16 −18.4% and 2020-03-24 +15.5%. All are real COVID or oil moves, not artifacts. |
| 25 | Hard-coded calendars | N/A | None. |
| 26 | Volume step changes | OK | Scanned all 14 symbols for >3x changes in the 60-day median of share volume and dollar volume (60 days before vs 60 days after). XBI on 2011-03-07/09 (3.02x / 3.15x): a gradual rise from a low February (145k) to about 490k in April 2011. Prices are continuous, there is no split, and the level before 2011 was about 250-320k, so the change is real. SPY on 2020-01-10 (3.02x) is COVID volume, and SPY is not scored. No step at the XBI 2015 split, so volume is split-adjusted. Volume weights are used only within one symbol. |
| 27 | Adjusted dollar volume across symbols | N/A | Share volume is used only as within-symbol weights. No comparison across symbols. |

## Spec rule-by-rule

| Spec rule | Code | Status |
|---|---|---|
| 14 symbols, order, 1Day, warmup 0, SPY benchmark | L6-8 | OK |
| Complete bars only, no state change otherwise | L18-19 run before any state update | OK |
| Signal = first complete bar, or month differs from the previous complete bar | L20-24, with `prev_month` updated only on complete bars | OK |
| 64 bars, drop the last, CLV formula with 0 if h = l, score = Σclv·v / Σv, invalid if Σv = 0 | L30-42. The h == l case adds 0 to the numerator but keeps v in the denominator, which is correct. Recomputed independently for 2017-01-03, 02-01 and 03-01: identical top 4. | OK |
| All 13 valid → top 4 by score, ties to the earlier symbol, else {SPY} | L42-46: sort on (−score, index) | OK |
| Coder note: one invalid symbol → SPY fallback | Matches "If all 13 are valid … Otherwise wanted = {SPY}". In practice it never fires in any gauntlet test: full history from 2010-01-04 and no zero-volume bars. | OK |
| Full reset on the first signal bar of the test and of each year: sell all, buy all wanted | L49-55, and positions are empty before L57 | OK |
| Coder note: full reset in the SPY fallback sells and rebuys SPY | Matches "sell every holding, then buy every wanted symbol" | OK |
| Other signal bars: sell non-wanted, keep held wanted, no resizing, buy missing | L53-57 | OK |
| B = 0.998·cash / n_to_buy, measured once after the sells; qty = floor(B / close); rank order; skip if 0 | L60-64. `wanted` keeps the score order. | OK |
| Max 4 positions (1 in fallback), no stop or target | Follows from the above | OK |
| No extra rules | None found | OK |

## Trade trace (2017 H1 smoke run, trades written to scratchpad only)

1. 2017-01-03 15:00 CT is the first complete bar of the test, so it is a signal bar and a full reset (book empty).
   Scores are computed from the 63 bars ending 2016-12-30. Top 4: XLF 0.2375, KRE 0.2321, IYT 0.1109, XLB 0.0955
   (recomputed independently).
2. B = 0.998 × 100,000 / 4 = 24,950. XLF close 19.6504, so qty = floor(1269.7) = 1269.
3. MOC buy fills at 19.6504 × 1.0005 = 19.6602. trades.csv Entry Price is 19.6602, qty 1269.
4. 2017-02-01 signal: top 4 is the same set (XLF, KRE, XLB, IYT), so there are no orders. Correct.
5. 2017-03-01 signal: top 4 is XLV, XLU, XLK, XLP, so XLF is sold MOC at close × 0.9995 = 21.0859.
6. Recorded P&L = (21.0859 − 19.6602) × 1269 = 1809.12, which matches the row. Fees are 0 because slippage is in the prices.
   The four new buys are sized from cash after the four sells. The XLU, XLP and XLV rows start 2017-03-01, as expected.

## Notes for the analyst and skeptic (not code problems)
- **Data, range-based signal:** flash-crash prints are in the data. On 2015-08-24 XLK, XLF, XLV and XBI have high-low ranges
  of about 19-22% of the close; on 2010-05-06 KRE has 28% and XBI 20%. A very low print pushes that day's CLV toward +1, and
  the day has heavy volume. 2010-05-06 is outside every scored window. 2015-08-24 is inside the windows for 2015-09-01,
  10-01 and 11-02. Removing that day leaves 2015-09 and 2015-10 unchanged (same top-4 set) and changes 2015-11 by one
  holding (XLY becomes XLB). The effect is small, but the skeptic should know about it.
- Annual reset rows and end-of-test rows are calendar cut-offs (see #19). Judge mainly on gates 6 and 7 (equity-curve CAGR
  vs SPY and vs EW).
- Holdout (#20): if the data's last bar is a month's first trading day, drop the rows with Entry Time == Exit Time.

## Findings
No PROBLEM items.

VERDICT: PASS
