# 0082 — code review (commodity-to-producer lead-lag)

Reviewed: `strategy.py` (79 lines) against `spec.md`, `lab/known_bugs.md` #1-28, and the FILL RULES in `tools/local_engine.py`.
Only 2017-01-01..2017-06-30 was run, to trace trades; no performance numbers were looked at.

## Known-bugs checklist

| # | Item | Status | Reason (lines) |
|---|---|---|---|
| 1 | Data only via ctx | OK | Only `ctx.history`, `ctx.position` and `ctx.cash` are used. `PAIRS` (l.7) is a symbol map, not prices. No file reads. |
| 2 | `at="close"` only if spec says MOC | OK | Spec §3/§5: all orders are market-on-close. Every order uses `at="close"` (l.36, 61, 73, 78). |
| 3 | Bar time labels | OK | Daily bars are at 15:00 CT. The trace shows -06:00 in Jan and -05:00 after DST. ISO week comes from `t.isocalendar()` (l.43). |
| 4 | Enough history | OK | l.25 needs exactly 23 bars for both symbols, otherwise returns None (spec: "Invalid = skip"). `warmup_bars = 0` follows spec §2. Data starts 2010-01-04, so the unseen test (from 2010-11-01) has history. |
| 5 | Window has no future bars, recomputed each bar | OK | l.27-28 drop the current bar, leaving 22 closes = 21 returns, from the bar before t. L is recomputed on every signal bar (l.53); nothing is cached. |
| 6 | Every position has live exit logic | OK | Followers are checked on every signal bar (weekly, as the spec says; see ambiguity #4). The max-hold rule (l.60) forces an exit within about 25 bars even if L is None. SPY is the default holding and is sold only to swap. |
| 7 | Pending buys vs slots | N/A | MOC orders fill immediately inside `place()`, so nothing is ever pending. At most 2 followers can be held (one per pair). |
| 8 | Double exits | N/A | Same reason: no pending orders. `del entry_bar` (l.62) runs once per close. |
| 9 | Stop/target OCO | N/A | No stops or targets (spec §3). |
| 10 | Sizing / ≤100% | OK | Sized from `ctx.cash` after the SPY sale has filled (l.73-74), at this bar's close, with a 0.2% buffer. Fill = close × (1 + 5 or 10 bps). Trace: 4376 × 23.99 = 104,980 of 105,149 cash. |
| 11 | Explicit reversals | N/A | Long only. |
| 12 | Survivorship | N/A | Only ETFs. |
| 13 | Missing symbols | OK | l.40 skips bars where any of the 5 symbols is missing. All 5 files have 4257 identical dates from 2010-01-04 (checked), so the windows line up. |
| 14 | Adjusted price levels | OK | Only ratios are used. (XLE adjusted closes are about 2.5× below the real quotes because of a later split plus dividends. Returns are unaffected.) |
| 15 | Matching gauntlet periods | OK | Daily strategy, daily gauntlet (build 2017-22, unseen 2010-11..2016). |
| 16 | No prints | OK | None. |
| 17 | Params line | N/A | Engine-side; the runner checks it. |
| 18 | Cash never checked | OK | Buys fill at the same close they are sized from, after the sale's proceeds are already in cash. The buffer (20 bps) is larger than slip2's 10 bps. Cash stays ≥ 0 (trace: 167.96 left after the XLE buy). |
| 19 | Scaled positions | OK / note | No adds or trims: each symbol is bought once and closed in full. SPY is bought only when it is flat (l.65 is reached only after the swap sold it). |
| 20 | MOC buy on last bar | OK / note | The build, slip2, strict and delay1m tests end 2022-12-30, and unseen ends 2016-12-30. Both are Fridays, and the Monday of each week was a holiday, so the signal bar was Tuesday. No signal falls on the final bar, so no zero-length artefact. The end-of-test row is the forced close of whatever is held. |
| 21 | % buffer is not a cash cap / gap | N/A | No next-open fills, so there is no overnight gap between sizing and fill. |
| 22 | Multi-leg rows | NOTE for analyst | A 50/50 entry books XLE and XLB as two rows with the same Entry Time (trace 2017-04-17). Trades.csv also contains SPY "holding" rows between overlays. Trades and PF therefore mix SPY segments and overlay legs. That is what the spec pre-registered. Gates 7-8 are per overlay row (XLE/XLB only), as the spec defines. |
| 23 | Same-bar round trips | N/A | None. Minimum hold is 1 week. |
| 24 | Adjustment artefacts / jumps | OK (scan below) | No split or adjustment jumps. Every USO move over 10% is a dated real event. |
| 25 | Hard-coded calendars | N/A | None. |
| 26 | Volume conversions | N/A | Volume not used. |
| 27 | Adjusted dollar volume | N/A | Volume not used. |
| 28 | Flash-crash ranges | N/A | Only closes are used. |

## Spec rule-by-rule

| Spec rule | Code | Status |
|---|---|---|
| Symbols SPY, USO, XLE, DBC, XLB in this order; daily; warmup 0 | l.11-13 | OK |
| USO/DBC never bought | Buys only `SPY` (l.36) and `picks` ⊂ {XLE, XLB} (l.69, 78) | OK |
| Complete bars only (all 5) | l.40 | OK |
| First complete bar: buy SPY, floor(0.998·cash/close) | l.47-49, l.34 | OK |
| Signal bar = ISO week ≠ previous complete bar's | l.43-45, 50. prev_week is updated only on complete bars | OK |
| L = c-return − f-return over 21 returns, current bar dropped, invalid = skip | l.21-31 (None when history is short or prices ≤ 0). Hand check 2017-02-27: closes 2017-01-25 → 2017-02-24; USO +1.33%, XLE −5.28%; L = 0.0661 (matches) | OK |
| Entry only when no overlay is held; L ≥ 0.06; one pair → 100%, two → 50/50 | l.56-66 (return) then l.69-79 | OK |
| Swap: sell all SPY, then B = 0.998·cash/n, qty = floor(B/close); record entry bar | l.72-79 | OK |
| Exit on a signal bar: L ≤ 0 or ≥ 21 complete bars since entry | l.58-62 (`bar_no - entry_bar >= 21`) | OK |
| When all followers are sold, buy SPY with 0.998·cash | l.64-65 | OK |
| Held follower stays if 0 < L < 0.06; no new pair added while overlay held | Falls through l.60. l.66 returns before entry logic | OK |
| Max 2 positions, no stop/target | Structural (2 followers, SPY sold on swap) | OK |
| No extra rules | None found | OK |

## Adjudication of the coder's ambiguities

I did not receive the coder's written list. These rulings cover the three named in the brief, plus the other interpretation points I found in the code.

- **#2 One action per bar (exit bar cannot also enter).** Matches the spec. The entry rule applies only when "no overlay held", and the exit rule says that when all followers are sold, "buy SPY". On a bar where the last follower exits, the spec's action is to buy SPY, even if the other pair now qualifies. That pair can be entered on the next signal bar. l.66 is correct.
- **#3 Idle cash after a partial exit.** Matches the spec. SPY is bought only "when all followers are sold". A follower with 0 < L < 0.06 "stays", and no other pair is added. The sold leg's proceeds stay in cash until the other leg exits (trace: 2017-05-01 → 2017-05-08, 53,883 in cash). This cash drag is part of the pre-registered rules. It is not a bug, and changing it would need a new id.
- **#4 Exits only on signal bars.** Matches the spec. The text is "Exit: on a signal bar, a held follower is sold if…". Because of this, the 21-bar max hold is reached at the first weekly bar with ≥ 21 bars elapsed, which is usually 25 bars after entry (24 in a holiday week). Analyst and skeptic should treat the effective max hold as about 5 weeks, not 21 days.
- **First complete bar is not a signal bar** (l.47-49 return). Acceptable. The spec gives the first bar its own rule (buy SPY), and it has no "previous complete bar" to compare weeks with.
- **"22nd close back from the last"** is read as `c[0]` of the 22 remaining closes, i.e. 21 returns. This matches the spec's own "(21 returns)".
- **Entry where every follower qty = 0** (SPY sold, nothing bought) would leave the book in cash with no SPY re-buy. This cannot happen at $100k (it needs adjusted XLE/XLB above about $50k a share), so it is not a PROBLEM. An optional `assert` would make it fail loudly.

## USO / data scans (spec §7, bug #24)

Checked all 5 symbols, 2010-01-04 .. data end: |close-to-close| > 15%, plus USO > 10% and USO open gaps > 10%.
- **Reverse split (1:8, 2020-04-28):** fully adjusted. Closes on 04-27/28/29 are 17.52 / 17.04 / 18.00, a continuous series with no jump. No other split-like ratios (×2, ×0.5, ×8) in any symbol.
- **USO moves > 15%:** 2020-03-09 −25.3% (Saudi–Russia price war; XLE −20.1% the same day); 2020-03-18 −17.5%; 2020-04-02 +16.7% and 04-03 +15.5% (OPEC+ cut talk); 2020-04-21 −25.1% (the day after May WTI went negative, when USO's June contract fell sharply). These are real moves of the ETF's own NAV. They are not data errors, and they were tradable prices for USO holders.
- **USO 10-15%:** 2019-09-16 +12.2% (Abqaiq attack), 2020-03 / 04 crash days, 2021-11-26 −11.2% (Omicron), 2022-03-09 −11.7%. All are real. (There are also two 2026 days, inside the holdout vault; not examined.)
- **Roll artefacts:** none. No big move falls on a roll date outside these known events. A roll swaps contracts at equal value, so it does not jump the ETF price. Contango shows up as slow drag, which makes USO's 21-day return smaller and so makes entries *less* likely.
- **Note for skeptic:** in March–May 2020, USO's return differs a lot from WTI spot because of its roll schedule changes and its move to further-out contracts. L is very negative through April 2020, which means exits and no entries. Check any XLE entry made from May to July 2020: whether USO's rebound was a real lead or the base effect of its collapse.
- XLE has 2 moves > 15% (2020-03-09, 2020-03-24), both real. DBC, XLB and SPY have none.

## One trade traced end to end (run 2017-01-01..06-30, trades inspected, stats not viewed)

1. **Signal bar** Mon 2017-02-27 (new ISO week). Window = closes 2017-01-25..2017-02-24, excluding today. L(XLE) = 0.0661 ≥ 0.06; L(XLB) = 0.0012. No overlay held, so this is an entry with one pick.
2. **Swap out:** `ctx.close("SPY", at="close")` fills 515 SPY at 203.6844 × 0.9995 = 203.5826 (trades row: SPY exit 203.5826). Cash = 304.01 + 104,845 = 105,149.03.
3. **Order:** qty = floor(0.998 × 105,149.03 / 23.9782) = 4376 XLE. It fills at this bar's close: 23.9782 × 1.0005 = 23.9902 (row: entry 23.9902). Cash left 167.96. Entry_bar = 38.
4. **Holding:** next signal bar Mon 2017-03-06 (bar 43). L(XLE) = −0.0114 ≤ 0, so exit (max hold not reached: 5 < 21).
5. **Exit:** `ctx.close("XLE", at="close")` at 24.1624 × 0.9995 = 24.1503 (row: exit 24.1503). No followers are left, so buy SPY: 517 shares at 204.3019 the same close.
6. **P&L:** (24.1503 − 23.9902) × 4376 = 700.73, which matches the trades.csv row (fees 0).
7. Also confirmed in the trace: 2017-04-17 both pairs ≥ 0.06, so 50/50 XLE 2234 + XLB 2445. On 2017-05-01 only XLB exits (L −0.034); XLE stays (L 0.0205) and cash sits idle. On 2017-05-08 XLE exits (L −0.056), so SPY is bought.

## Notes for runner / analyst / skeptic

- **strict test:** the strategy uses no limit orders, so `strict` will be identical to `build`. Gate 4 (strict) passes automatically and carries no information. Only delay1m tests anything there.
- **Trades.csv contents:** it holds SPY segment rows plus overlay rows (#22). For gate 7, filter Symbols ∈ {XLE, XLB}. For the excess return, use SPY's close on the row's Entry Time date and Exit Time date. The overlay fill prices include slippage, while the SPY leg in the spec's formula uses raw closes. That is as specified, and slightly conservative.
- **End-of-test forced close:** the last row is a forced close of whatever is held. If it is an overlay row, it is a truncated trade.
- The effective max hold is about 25 bars (see #4).

No PROBLEM found.

VERDICT: PASS
