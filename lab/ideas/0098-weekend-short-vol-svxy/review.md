# Code review — 0098 weekend short-vol SVXY

Files: spec.md, strategy.py (32 lines), lab/known_bugs.md #1-36, FILL RULES in tools/local_engine.py.
Data checked: lab/data/1Day/SVXY.csv and SPY.csv, through 2022-12-30 only (nothing from 2023 on was opened).

## Known bugs checklist

| # | Status | Reason |
|---|---|---|
| 1 | OK | Uses only `bars`, `t` and `ctx` (L13-32). No file reads or globals. |
| 2 | OK | `at="close"` on both entry (L32) and exit (L23). The spec (sections 3 and 5) says MOC both ways. The signal is just the weekday, which is known before the close. |
| 3 | OK | Daily bars are stamped 15:00 CT on their NY date (engine `load_bars`), so `t.weekday()` (L27) is the session's weekday. |
| 4 | N/A | No indicators. `warmup_bars=1` on SPY (L10) is harmless. |
| 5 | N/A | No windows and no cached state. |
| 6 | OK | Any held SVXY is closed on the first processed bar after entry (L22-24). The check runs before any weekday test. |
| 7 | OK | Only one symbol is traded. The MOC buy fills at once (engine `place`), so no buy can be pending. Entry only happens when flat (L22-24). |
| 8 | OK | Only one exit is placed. It fills at once, so nothing is left pending. `ctx.close` cancels the rest. |
| 9 | N/A | No stops or targets. |
| 10 | OK | L30: `int(0.10*portfolio_value // close)`, a whole number of shares, sent only if qty > 0 (L31). Gross is about 10%. |
| 11 | N/A | Long only, no reversal. |
| 12 | N/A | This is an ETF, not a stock list. |
| 13 | OK | L16-17 returns when SVXY (or SPY) is missing. SVXY's first bar is 2011-10-04, and before that the unseen test (gauntlet start 2010-11-01) does nothing. Without the guard the engine would raise on an MOC with no bar, and the guard stops that. |
| 14 | OK | No price-level thresholds. `px <= 0` (L27) is only a sanity check. |
| 15 | OK | Daily data, daily gauntlet. The spec narrows unseen to SVXY's available bars. |
| 16 | OK | No prints. |
| 17 | N/A | This is for the runner and analyst: check the Params line in stats.json. |
| 18 | OK | The book is flat at every entry (the exit comes first, and there is no entry on the exit bar, L24), so cash = equity and a 10% MOC buy cannot overdraw. |
| 19 | N/A | No scaling in or out. |
| 20 | OK (flag) | Build, slip2, strict and delay1m all end on Fri 2022-12-30. Unseen ends on Fri 2016-12-30. Each of these tests books one zero-length row (Entry Time == Exit Time, P&L ≈ −2×slip). I confirmed this on the 2017-06-30 (Fri) test end: row `2017-06-30 → 2017-06-30, −10.16`. The spec (section 3, last bullet) says to drop it. Analyst: drop only the row on the final bar. |
| 21 | OK | Sizing and fill use the same close (MOC), so no gap is possible. Slippage only takes it to ~10.01%. |
| 22 | N/A | One leg. |
| 23 | OK (flag) | These are NOT same-bar round trips. Every real row spans at least one night, so Entry == Exit happens only through the #20 artifact on the final bar. |
| 24 | OK (flag) | Scan details are below. Every \|close-to-close\| move > 15% from 2011-10-04 to 2022-12-30 matches a real volatility event, and there are no split-like jumps. Prices are about 2× the historical quotes (for example, 2018-02-06 is 24.48 vs about 12 traded), so a later reverse split has been back-adjusted smoothly. Returns are continuous. The spec's description of Feb 2018 is wrong; see the notes. |
| 25 | N/A | No hard-coded calendar. Entry is based on `weekday()==4`, read from the bar. |
| 26 | N/A | No volume rules. Volume steps in 2011-11, 2012-01/02 and 2022-11 are not used. |
| 27 | N/A | No dollar volume. |
| 28 | N/A | No range rules. |
| 29 | OK (flag) | Only market (MOC) orders are used, so `strict` matches `build` exactly and proves nothing. Only delay1m tests anything for gate 4. |
| 30 | N/A | Daily. |
| 31 | N/A | Daily. |
| 32 | N/A | ETF. |
| 33 | OK | No week-end calendar rule replaces "next bar". The exit counts bars (next processed bar), and the spec says a holiday Friday means no entry. No guard is needed. The checks against the real calendar are below. |
| 34 | N/A | Not a leveraged blend. Cash is checked under #18. |
| 35 | N/A | Single-leg rows. |
| 36 | N/A | `ctx.pending` is not used. |

## Spec vs code, rule by rule

| Spec rule | Code | Status |
|---|---|---|
| Processed bar = SPY and SVXY both have a bar | L16-17 | OK. From 2011-10-04 to 2022 the two calendars are identical (0 dates missing on either side). |
| Entry on a Friday processed bar. Holiday Friday = no entry, no replacement | L27 | OK. 19 weeks have no Friday bar (Good Fridays, 2014-07-04, 2015-07-03, 2015-12-25, 2016-01-01, 2020-07-03, 2020-12-25, 2021-01-01, 2021-12-24). There is no entry in those weeks, which matches the spec. |
| qty = floor(0.10 × PV / close), close > 0, needs a bar | L27, L30-31 | OK. Verified: 0.1×100000/104.25 → 95 shares on 2017-01-06. |
| MOC entry | L32 | OK |
| Exit MOC on the next processed SVXY bar (age 1), by bar count, never carried | L22-23 | OK. The position only exists after the entry bar's on_bar has finished, so the first later on_bar always closes it. Of the Friday entries, 56 exit on a Tuesday (Monday holiday). One exits on Wednesday: 2012-10-26 → 2012-10-31, held across the two Hurricane Sandy closures. That trade is in unseen. Skeptic: this one row covers 5 calendar days. |
| No same-bar exit before the next bar exists | L22-24 | OK. The entry is the last action on its bar. |
| Max 1 position, no pyramiding, signal while holding ignored, checked every bar | L22-24 | OK. A Friday can never be an exit bar in 2011-2022 (all exits fall on Mon to Wed). If one ever were, L24 skips the entry ("ignored"), which follows the spec. |
| No stop, gross ≤ 10% | none / L30 | OK |
| Last-bar artifact handled by the analyst | engine | OK, flagged under #20. |
| No extra rules in code | — | OK. The only extra is the `px <= 0` guard, which the spec asks for. |

## Data scan (SVXY, 2011-10-04 .. 2022-12-30, \|close/prev close − 1\| > 15%)

| Date | Day | Close-to-close | Open gap | Event (real) | Held by the strategy? |
|---|---|---|---|---|---|
| 2011-11-09 | Wed | −19.2% | −7.6% | Italy yields / euro crisis | no |
| 2015-06-29 | Mon | −16.5% | −6.2% | Greek referendum weekend | **yes (exit bar)** |
| 2015-08-21 | Fri | −16.3% | −5.3% | China selloff | entry bar (bought at close after the drop) |
| 2015-08-24 | Mon | −18.8% | −31.2% | Flash-crash Monday | **yes (exit bar)** |
| 2016-06-13 | Mon | −15.0% | −4.3% | pre-Brexit VIX spike | **yes** |
| 2016-06-24 | Fri | −26.4% | −21.8% | Brexit result | entry bar |
| 2016-09-09 | Fri | −16.0% | −3.9% | Fed-hawkish selloff | entry bar |
| 2017-05-17 | Wed | −18.3% | −6.1% | Comey memo | no |
| 2017-08-17 | Thu | −16.6% | −2.7% | VIX spike (Barcelona / N. Korea) | no |
| 2018-02-05 | Mon | −32.0% | −5.3% | Volmageddon, regular session | **yes: entry Fri 02-02 at 211.20, exit Mon 02-05 at 143.64** |
| 2018-02-06 | Tue | −83.0% | −83.7% | After-hours collapse of Feb 5 (XIV termination) shows up in this bar | **no** (flat by Mon close) |
| 2018-02-08 | Thu | −22.3% | −0.5% | follow-through | no |
| 2020-03-16 | Mon | −19.5% | −13.3% | COVID | **yes** |
| 2020-06-11 | Thu | −16.9% | −5.6% | COVID second wave scare | no |

All of these are real moves, not adjustment artifacts. The data shows the leverage change too. SVXY's daily-return beta to SPY was 4.2 (sd 3.8%) in 2012-2017. It was 1.85 (sd 2.0%) from 2018-03 to 2019 and 1.4 (sd 2.3%) from 2020-06 to 2022. That fits −1x → −0.5x from 2018-02-28. The spec states this change (sections 2 and 7).

## Notes for analyst / skeptic (they do not change the verdict)

1. **Spec section 1/4/7 misdescribes Feb 2018.** In the daily bars, the weekend trade loses −32.0% of the position, about −3.2% of equity, on Mon 2018-02-05. The −83% happened after hours on Feb 5 and lands in the Tue 2018-02-06 bar, which the strategy does not hold. The spec's "fell more than 80% on Monday" and "repeat of Feb 2018 costs ~8%" do not describe what was simulated. The strategy dodged the biggest loss in its history only because the termination happened after the 3 pm CT close. A repeat inside Friday-close to Monday-close would cost about 8% of equity. Skeptic: treat the build-period worst drop as **lucky timing**, not as a measured tail. Gates 5 and 6W(c) do not cover this case.
2. The spec's "Why fair" calls exposure "stable inverse", but it changes from −1x to −0.5x inside build. Gate 6W(a) compares against a baseline from the same product and period, so the comparison is still matched. However, pooled build per-trade means mix two exposure regimes: about 2 months at −1x and about 4.8 years at −0.5x. Analyst: also report 6W(a) split at 2018-02-28.
3. `strict` = `build` exactly (#29). Gate 4 evidence comes from delay1m only.
4. Every test ends on a Friday, so each one has exactly one #20 row on its final bar. Drop that row only.
5. The unseen period really runs from 2011-10-04 to 2016-12-30, about 5.2 years. The first Friday entry is 2011-10-07.
6. The Wednesday exit after Hurricane Sandy (2012-10-26 → 2012-10-31) is consistent with the spec, but it is not a weekend trade.

## Trade trace (2017-01-01 .. 2017-06-30 run, rows read straight from the engine)

1. Signal bar: Fri 2017-01-06 15:00 CT. Both SPY and SVXY have bars, position is 0, weekday()==4, SVXY close = 104.25.
2. Order: qty = int(0.10 × 100,000 // 104.25) = 95. `ctx.buy("SVXY", 95, at="close")`.
3. Fill: same bar's close plus 5 bps: 104.25 × 1.0005 = 104.3021, recorded as Entry Price 104.3021 at 2017-01-06T15:00-06:00. Cash 100,000 → 90,091 (≈ 9.9% invested).
4. The next processed bar is Mon 2017-01-09. At the start of on_bar the position is 95, so `ctx.close(at="close")` sells 95 at 104.46 × 0.9995 = 104.4078. The code returns, so there is no entry that bar.
5. Recorded: P&L = (104.4078 − 104.3021) × 95 = 10.04, Fees 0. This matches the trades row `2017-01-06 → 2017-01-09, 95, 10.04`.
6. Holiday checks: Fri 2017-01-13 → Tue 2017-01-17 (MLK). Good Friday 2017-04-14 has no bar, so there is no entry that week. The test ends Fri 2017-06-30 with the #20 row `2017-06-30 → 2017-06-30, −10.16`.

Process note: one `run` printed its summary line to my terminal by mistake (the redirect was wrong). I did not use it, and it plays no part in this review.

VERDICT: PASS
