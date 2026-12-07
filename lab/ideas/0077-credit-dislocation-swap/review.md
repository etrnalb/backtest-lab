# 0077 — Code review (credit dislocation swap)

Reviewed: `strategy.py` (83 lines) against `spec.md`, `lab/known_bugs.md` #1-28, and the FILL RULES in `tools/local_engine.py`.

## Known-bugs checklist

| # | Item | Status | Reason (lines) |
|---|---|---|---|
| 1 | Data only via ctx | OK | Only `ctx.history`, `ctx.cash`, `ctx.position(s)` and `bars` are used (L14, 43, 52). No file reads or globals with prices. |
| 2 | `at="close"` only if spec says MOC | OK | Spec 3/5 say all orders market-on-close. Every order uses `at="close"` (L45, 67, 79). The signal is computed from bars before the current one (L17), so it can be known before the close. |
| 3 | Bar time labels | OK | Daily bars only. The engine labels them 15:00 CT. No clock-time rules. |
| 4 | Enough history | OK | L15: `len(a) < n or len(b) < n` returns None. `warmup_bars = 0` is set as the spec says. Signals become valid about 262 bars after 2010-01-04, around 2011-01-03 (see the analyst note). |
| 5 | Window has no future bars and is recomputed | OK | L17 drops the current bar. `z_score` runs fresh every bar (L64, L73). Nothing is cached. |
| 6 | Every position has live exit logic | OK | The overlay is checked every complete bar (L59-70). If z is None the 10-bar cap still exits (L66). SPY is the permanent core and the spec gives it no exit. |
| 7 | Pending buys counted | OK / N/A | All orders are MOC and fill immediately (`Engine.place`), so nothing is pending. Max 1 overlay is enforced by `self.held` (L59). |
| 8 | No double exits | OK | One `ctx.close` per exit (L67, L79), and `ctx.close` cancels other orders. |
| 9 | Stop/target OCO | N/A | The spec has no stops or targets. |
| 10 | Sizing / ≤100% | OK | The old position is closed first, so cash equals equity. Then qty = floor(0.998·cash/close) at the same close the fill uses. Worst-case cost is 0.998·1.001 = 0.999·cash at slip2, so cash never goes negative. In the synthetic trace, cash after each swap was +$150 to +$300. |
| 11 | Explicit reversals | N/A | Long only. |
| 12 | Survivorship | N/A | ETFs only. |
| 13 | Missing symbols | OK | L49 skips bars where any of the 4 symbols is missing. Through 2022 all 4 files have identical dates (3,272 bars, 2010-01-04 to 2022-12-30), so the date-alignment guard at L18 never fires. |
| 14 | Adjusted prices / thresholds | OK | Only ratios and log changes are used, no price levels. Ex-dividend scan below: no artifacts found. |
| 15 | Matching gauntlet periods | OK | Daily, so the daily gauntlet applies (build 2017-22, unseen Nov 2010-16). |
| 16 | No prints | OK | None. |
| 17 | Params line | OK | Written by the engine. The runner must confirm it. |
| 18 | Engine never checks cash | OK | MOC fill at the sizing price, and exits fill before buys on the same bar (L67→69, L79→80). |
| 19 | Scaled positions | N/A (note) | No partial sells or adds. Each swap is a full close then a full buy. See analyst notes on the core SPY rows. |
| 20 | MOC buy on last bar | NOTE | If a swap happens on the test's final bar, the newly bought leg becomes a zero-length row (Entry Time == Exit Time, P&L ≈ −slippage). Analyst: drop only such rows on the final bar. |
| 21 | % buffer vs gap | N/A | The fill is at the same close used for sizing, so there is no overnight gap. |
| 22 | Multi-leg rows | NOTE | Each signal produces two rows: the SPY core segment closed at entry, and the overlay round trip. See analyst notes. |
| 23 | Same-bar round trips | N/A | No entry and exit on the same bar, because L70 returns after an exit. |
| 24 | Spin-off / jump artifacts | OK | Scanned HYG/LQD/IEF for daily moves above 3% and 1-day ratio moves above 5 sd (through 2022). All are real stress dates: 2010-05-06 flash crash (closes look plausible), Aug 2011, Mar-Apr 2020 (incl. the 2020-04-09 Fed credit-facility rally), 2022-06-13, 2022-11-10 CPI. None is isolated or reverses the next day. |
| 25 | Hard-coded calendars | N/A | None. |
| 26 | Volume step changes | N/A | Volume is not used. |
| 27 | Adjusted dollar volume | N/A | Volume is not used. The ratio of two adjusted series is a total-return ratio, which is consistent over 5 days. |
| 28 | Flash-crash high/low | N/A | Closes only. The 2010-05-06 bars have extreme lows (HYG l=30.84 vs c=33.00), but h/l are never read. |

## Spec rules vs code

| Spec rule | Code | Status |
|---|---|---|
| Symbols SPY, HYG, LQD, IEF; daily; warmup 0 | L32-34 | OK |
| Act only on complete bars | L49 | OK |
| First complete bar: buy SPY, floor(0.998·cash/close) | L55-57, L43 | OK. The bar returns right after buying, so entry is not checked on bar 1. That is a one-bar interpretation, and holding SPY is a precondition of the entry rule. |
| ratio = close_s / close_IEF; history 262; drop current → 261 | L14, L17, L20 | OK |
| x_u = ln(ratio_u/ratio_{u-5}) for the last 256 bars | L22: i = 5..260, so 256 values. The oldest x uses ratio[0], so no index wraps. | OK |
| z = x_last / sample sd of the last 252 x | L23-28: n−1 denominator. The sd window includes x_last, and z is not demeaned (x_last/sd), as the spec says. | OK |
| Invalid with fewer bars → no signal | L15-16. Misaligned dates (L18) and sd ≤ 0 (L26) also give None. Both are unreachable on this data. | OK |
| Entry: holding SPY, no overlay, min z ≤ −2 → more negative symbol | L59 (no overlay), L77 min, L78 threshold and SPY held. If only one z is valid, that one is used. Ties go to HYG. | OK |
| Sell all SPY, then buy the symbol with 0.998·cash; record bar number | L79-83 | OK |
| Exit: first bar with z_held ≥ 0, or 10 complete bars after entry | L66: `n − entry_n >= 10`. In the synthetic test, entry at n=303 exited at n=313, and a z-cross exit happened 4 bars after entry. | OK |
| Sell all, then buy SPY with 0.998·cash; no new entry on the exit bar | L67-70 | OK |
| Max 1 position, no stop/target | Single `self.held` | OK |

**Extra "buy SPY if no position" behavior (L54-57).** `if not pos:` fires on bar 1, which is the spec rule. After that it cannot be reached. Every swap closes one leg and buys the other on the same bar with qty > 0, because cash is about $100k and price is at most a few hundred dollars. So the book is never flat at the start of a later bar. The safety branch at L61-63 cannot be reached either. Neither one adds a rule that could change results. **OK.**

**Window arithmetic, checked independently.** A separate recomputation with my own code, on synthetic data, gave the same numbers: 261 ratios, 256 x values, sd over 252. It matched the strategy's z exactly (bar 301: −1.43, bar 303: −5.88). The signal lags by one bar: a shock on bar 300 first shows up in z on bar 301.

**Ex-dividend check (spec risk 3).** If HYG were not dividend-adjusted, its first trading day of each month would show a drop of about 0.4%. It does not: the mean on those days is +0.047% (median +0.076%), vs +0.016% on other days. LQD (+0.010%) and IEF (−0.014%) show nothing either. The data is adjusted and there are no ex-dividend gaps.

## Trade trace

The real 2017 H1 run produced no overlay signal. The only action was a SPY buy on 2017-01-03 (515 shares, cash left $304; z_HYG −0.52, z_LQD −0.06). To trace an overlay trade I ran the strategy through the real engine on synthetic bars, using `DATA_LOADER` with HYG forced −3%/day on bars 300-302:

1. Bar 302 (2017-03-01): z_HYG = −4.00, from bars ≤ 301 (current bar dropped). z_LQD = 0.77. SPY is held and there is no overlay, so this is an entry.
2. Close SPY at this bar's close: 499 sh @ 202.9612 (close × 1.0005 slippage against). That books the SPY row at +$1,427.74 and cash becomes $101,429.75.
3. Buy HYG: floor(0.998 × 101,429.75 / 68.0054) = 1,488 sh, filled @ 68.0394 (close + 5 bps). Cash left $185.18. `entry_n` = 303.
4. Bars 303-311: z_HYG stays below 0 (−5.88 … −0.23 … −0.80), so the position is held.
5. Bar 312 (n = 313 = entry_n + 10): the max-hold exit fires. HYG is sold @ 66.1369 MOC and SPY is rebought, 481 sh, cash $179.12.
6. Recorded row: HYG, 2017-03-01 → 2017-03-15, (66.1369 − 68.0394) × 1488 = −$2,830.92. This matches trades.csv.
7. The z-cross exit also works: an LQD entry at n=331 (z −2.13) exited at n=335 when z_LQD = 0.55 ≥ 0.

## Notes for the analyst / skeptic

- **trades.csv mixes two kinds of rows (#19/#22).** SPY core rows are long segments between overlays, plus a large end-of-test mark-to-market row. Overlay rows are HYG/LQD round trips. `Trades`, headline PF and "without best trade" are dominated by the SPY rows. Judge the idea on gate 7/8 using overlay rows only. Compute SPY's close-to-close return over each overlay row's Entry Time → Exit Time from `lab/data/1Day/SPY.csv`. Gate 5's "without best trade" will mostly remove the final SPY mark-to-market row.
- **#20:** if a swap lands on the final bar of a test, drop that one zero-length row. Do not drop any other rows.
- **Unseen warm-up:** z needs 262 bars from 2010-01-04, so no overlay can trigger before about 2011-01-03. Unseen effectively starts in Jan 2011, and Nov-Dec 2010 is plain SPY.
- **Skeptic:** every large ratio move in HYG/LQD is a real stress event (listed under #24), so overlay signals there are genuine, not data artifacts. The data scan stopped at 2022-12-31 to respect the holdout vault.

No new bug classes found; `known_bugs.md` not changed.

VERDICT: PASS
