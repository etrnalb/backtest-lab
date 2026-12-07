# Review: 0101 core-satellite absolute momentum (round 1)

Inputs: spec.md, strategy.py (69 lines), lab/known_bugs.md #1-40, including both entries numbered 37 (items after #36 were added while this review was in progress), FILL RULES in tools/local_engine.py.
Smoke test: 2017-01-01..2017-06-30 only, run through an instrumented harness that logged orders and fills. I did not look at any
performance numbers. The data scans cover 2010-01-04..2022-12-30 only (no 2023+ data).

## Known bugs checklist

| # | Status | Reason (lines) |
|---|---|---|
| 1 | OK | Only `ctx.history/closes/positions/pending/cash/portfolio_value` and `bars` are used (L18-69). No file reads or globals. |
| 2 | OK | Every order uses `at=p["fill"]` = "next_open" (L14, L26, L57, L69). Spec §5 says next open. |
| 3 | OK | Daily bars. The month key is `(t.year, t.month)` of the 15:00 CT bar label, which is the trading date (L29). |
| 4 | OK | L36 checks SPY len == 127 and L43 checks the satellite len == 127. warmup_bars=130 (L13): the engine needs SPY cursor >= 130, so at least 131 bars. Unseen starts at SPY bar 209, build at bar 1762. |
| 5 | OK | r126 is recomputed from a fresh `ctx.history` at every month trigger, nothing is cached, and the window ends at t (L42-45). |
| 6 | OK | The held satellite is re-checked at every monthly trigger and sold whenever target differs, including target = none (L50-61). The core is never sold, as spec says. A satellite excluded by the alignment filter is still sold, not frozen. |
| 7 | OK | Pending buy notional is subtracted (L64-65). At most one satellite is possible: the old one is closed before any new buy (L57). |
| 8 | OK | One `ctx.close` per switch, which cancels the symbol's orders. No second exit can be placed while one is pending, because orders fill on the next bar. |
| 9 | N/A | No stops or targets. |
| 10 | OK | Sized from `portfolio_value` and the signal close, floored, `qty > 0` guards (L24-25, L67-68). Gross stays under 100%: see #18/#21. |
| 11 | N/A | Long only. |
| 12 | N/A | ETFs only. |
| 13 | OK | All seven ETFs have bars from 2010-01-04. `sym not in bars` is handled (L40), and so is `SPY not in bars` (L18). |
| 14 | OK | Only relative returns. No price-level thresholds. |
| 15 | OK | Daily with daily gauntlet periods (spec §6). |
| 16 | OK | No prints. |
| 17 | N/A at review | The runner must confirm the Params line in each stats.json. |
| 18 | OK | Cap = 0.97 x (cash - pending buys + 0.97 x old value) (L55-66). Worst case is cash = 0 before the switch. Cash stays >= 0 if (target open/close) / (old open/close) <= ~1.06 at 5 bps (~1.059 at 10 bps). On all 156 month-first fill days 2010-2022, the worst pair ratio is 1.0535 (GLD vs IWM, 2011-09-02), so it does not breach. In the 2017 H1 smoke test, end-of-bar cash after each switch was 1.9-2.9% of equity. The margin is thin (~0.6 pt), so the forward-tester should watch for a >6% relative gap. |
| 19 | APPLIES (info) | No partial sells. Satellite rows are clean round trips. The core gives exactly one end-of-test mark-to-market row (Symbols = SPY), and so does the last satellite. Analyst: per spec §6, count only rows with Symbols != SPY for Trades/PF/without-best, and never drop the SPY row from equity gates. |
| 20 | N/A | No MOC. A next_open order placed on the final bar is discarded. That cannot happen in these tests because no test end is a month's first bar. |
| 21 | OK | The first bar of each test is not flat-cash sizing at 97% of one name. Core (68%) + satellite (29%) = 97% at close, so ~3% gap headroom. SPY gap on the first fill day: +0.17% (2017-01-04), +0.75% (2010-11-02), +0.16% (2010-12-02), 0.00% (2017-02-02, delay1m). The largest gap on any month-first+1 day 2010-2022 is +2.81% (EEM 2011-11-02). |
| 22 | APPLIES (info) | Core and the first satellite share Entry Time on the first fill day (e.g. 2017-01-04). They are separate sleeves, not a hedged package. Do NOT group by Entry Time. |
| 23 | N/A | Holds span bars. |
| 24 | OK | Scan 2010-2022, |close-to-close| > 8% or |gap| > 6%: none above 25%. All hits are real market events: 2010-05-10 (EU rescue: EFA +6.5%, EEM +7.2%), 2011-08-08/09 (US downgrade), 2013-04-15 (GLD -8.8%, gold crash), 2015-08-24/25 (flash crash, gaps only), 2016-06-24 (Brexit, EFA -8.6%), 2020-03 (COVID, VNQ -17.7% on 03-16), 2020-11-09 (vaccine, IWM gap +8.1%), 2022-03-16 (EEM +8.1%, China policy rally). No bad OHLC rows, zero/negative prices or duplicates in EFA/EEM/VNQ/GLD/QQQ/IWM/SPY. |
| 25 | N/A | No hard-coded calendar. |
| 26 | N/A | No volume. |
| 27 | N/A | No volume. |
| 28 | N/A | No range indicators. |
| 29 | APPLIES (info) | Market orders only, so `strict` = `build` exactly. Gate 4's "strict" passes automatically and is not evidence; only delay1m tests anything. |
| 30 | N/A | Daily. |
| 31 | N/A | Daily. |
| 32 | N/A | ETFs. |
| 33 | OK | The month trigger is a change in (year, month) of the actual bar. It needs no t+1 and no holiday list. Signal dates = the first SPY bar of each month: 156 months 2010-2022. |
| 34 | OK (info) | Not leveraged. Same-bar fills run in `symbols` order, so the buy can fill before the sell (smoke test: intra-bar cash -27,003 on 2017-04-04, +2,091 after both fills). Harmless because cash is unchecked. The end-of-bar state is what matters and it is positive. |
| 35 | N/A | One satellite at a time, no independent packages. |
| 36 | OK | L64 filters `o.qty > 0`. Synthetic and real case: every switch puts an exit and a new buy on the same bar. On 2017-04-03 the pending list was [(IWM, -241)], which was excluded, and QQQ was sized 241 = floor(min(29,947, 30,194) / 124.258) as the spec formula gives. On the first bar, the pending core buy (SPY 351) was counted. |
| 37 | **PROBLEM** | L40 and L43 silently `continue` on a missing bar or a 127-bar date mismatch. There are 0 mismatches 2010-2022 (all 7 files have the same 3,272 dates), so build and unseen are unaffected. In holdout/paper, ONE missing bar has silent effects. (a) A missing satellite bar drops that ETF from the ranking for 127 bars: the held satellite gets force-sold, or the best one is skipped. (b) A missing SPY bar (L18 returns while satellites trade) misaligns every satellite against `spy_dates`, so target = none and the book sits out of the satellite for ~6 months. (c) If the held satellite has no bar at t, L58 uses a stale close and its sell fills at that ETF's next bar while the new buy fills at the next open, which means >100% gross (#18). |
| 37 (second entry, 0095) | **PROBLEM** (same fix) | L32 sets `last_month` before the L36 return (a "period seen" marker set before a guard). After warmup L36 cannot fail (SPY always has >= 131 bars), and the held-satellite sweep is not below any alignment `return`. The fail-loud requirement is still unmet: see the first #37 row. |
| 38 | APPLIES (info) | No trims. Each satellite row is one round trip, and a switch = one sell row on one Exit Time. At test end, the SPY row and the last satellite row share an Exit Time and are both mark-to-market, not a package. Do not group by Entry Time (#22 note above). |
| 39 | APPLIES (info) | The `r126 > 0` threshold and the ranking use ADJUSTED closes. Over 126 bars, real unadjusted quotes understate return by about one half-year of yield: VNQ ~2 pt, EFA/EEM ~1-1.5 pt, SPY/IWM ~0.7 pt, QQQ ~0.3 pt, GLD 0. Near-zero or near-tie months can flip live. Forward-tester: compute r126 on dividend-adjusted closes. |
| 40 | N/A | The only tail event the spec names ("2009-like rebounds") is outside the data. No event-date claim to check. |

## Spec rule-by-rule

| Spec rule | Code | Status |
|---|---|---|
| Core: first processed bar, qty = floor(0.68 x PV / close), next open, never sold or rebalanced | L22-26. The flag is set once. No sell path for SPY (L50 excludes SPY). | OK |
| Satellite decision on the first processed bar of each calendar month | L29-32. The first in-window bar always triggers because `last_month` starts as None. | OK |
| Core buy and satellite decision on the same first bar: P includes the core buy | L64 counts the pending SPY buy. 2017-01-03: P = 351 x 193.49 = 67,914, avail = 0.97 x 32,086 = 31,123 > 0.29 x PV = 29,000, so IWM qty 241. | OK |
| Satellite eligible only with a bar and 127 bars with the same dates as SPY | L35-44 (h[0] = t-126) | OK as written. See #37 for the fail-loud guard. |
| r126 = close_t / close_(t-126) - 1; best = max; ties by list order | L45-47, strict `>` keeps the earlier symbol. Independently recomputed for the 6 month-first bars of 2017 H1: IWM, IWM, IWM, QQQ, IWM, QQQ, matching the engine's orders. | OK |
| best r126 > 0, else none | L48 | OK |
| target == held: do nothing; else sell held, buy target | L50-61 | OK |
| Buy qty = floor(min(0.29 PV, 0.97 x (cash - P + 0.97 x qty_old x close_t(old))) / close_t(target)) | L55-67. `ctx.position(old)` is read after `ctx.close`, which is still the full qty because it is pending. | OK. Stale close only in #37(c). |
| Max 2 positions, gross <= 100% | See #7, #18, #21 | OK |
| No extra rules | None found | OK |

## Trade trace (2017 H1 smoke run)

1. 2017-01-03 (first bar of the test and of January): core `buy SPY 351` (floor(0.68 x 100,000 / 193.4877)). r126 is IWM +20.68% (best) vs QQQ +11.89%, so the target is IWM. P = 67,914, size = min(29,000, 31,123), so `buy IWM 241`.
2. 2017-01-04: both fill at the open. IWM open 120.5412 x 1.0005 = 120.6015 = the trades.csv entry price. Cash after = 2,872.
3. 2017-02-01 and 2017-03-01: target is still IWM, so nothing happens. That is correct.
4. 2017-04-03 (signal close): QQQ +12.00% > IWM +10.28%. `close IWM` (-241) and `buy QQQ 241` (sized with old proceeds 0.97 x 241 x 120.8706).
5. 2017-04-04: IWM sells at 120.7816 x 0.9995 = 120.7212 = the exit price. Recorded P&L = (120.7212 - 120.6015) x 241 = 28.86, which matches the row.
6. The test end closes SPY and the last satellite (QQQ) at the last close (2017-06-30). These are the two #19 mark-to-market rows.

## Required fix (coder)

- Add a fail-loud data guard instead of the silent skips. This does not change any 2010-2022 result, because 0 mismatches were found.
  - At the top of `on_bar` (before L18): `missing = [s for s in self.symbols if s not in bars]`. If `missing`, raise RuntimeError(f"{t}: no bar for {missing}").
  - At L43: if `len(h) == n` and the dates differ from `spy_dates`, raise instead of `continue`.
  - L40 and L58's stale-close path then become unreachable after warmup.

## Notes for analyst / skeptic

- Count Trades/PF/without-best on satellite rows only (Symbols != SPY). The SPY row is a single mark-to-market (#19).
- `strict` = `build` (#29).
- The #18 gap headroom is about 0.6 pt over the worst 2010-2022 fill day. Not a problem in-sample, but watch for it in paper trading.

Round 1 verdict: FAIL (superseded by round 2 below)

## Changes (round 2, coder, as submitted)

- strategy.py top of on_bar: replaced `if "SPY" not in bars: return` with a check of all 7 symbols; raises RuntimeError(f"{t}: no bar for {missing}").
- strategy.py satellite loop: a 127-bar history whose dates differ from SPY now raises RuntimeError instead of `continue`. The `len(h) < n` skip is kept.
- The `len(spy_dates) < n` warmup return is unchanged and silent. No rule change; 2010-2022 results are unchanged (identical dates in all 7 files).

# Review: round 2

Inputs: the round 2 strategy.py (73 lines), spec.md (unchanged since 15:59, before round 1), lab/known_bugs.md (now including the entries added
since round 1), FILL RULES and `Engine.run` in tools/local_engine.py. Every data check below used bars truncated at 2022-12-31. I looked at no
2023+ data and no performance numbers. Harness: /tmp/claude-1000/s/752982250201/scratchpad/verify.py

## What changed (diff vs round 1)

- L18-21: `missing = [s for s in self.symbols if s not in bars]`. If any of the 7 symbols is missing, it raises `RuntimeError`.
  This replaces the round 1 `if "SPY" not in bars: return`.
- L45-48: `len(h) < n` still `continue`s. A full 127-bar history whose dates differ from SPY's now raises. It used to `continue`.
- Nothing else changed. The rules (L23-73) match round 1 line for line, shifted by +2/+4.

## Verification

1. **Calendar alignment 2010-01-04..2022-12-30.** All 7 files hold the same 3,272 dates, and all start 2010-01-04. So whenever SPY has a bar,
   all 7 symbols have one, and vice versa. The engine iterates the union of all dates, so the top-of-bar check cannot fire on real data.
2. **The engine's first bars and warmup.** `on_bar` runs only once SPY's cursor is at least 130 (L262). The first bar that can be processed is 2010-07-12.
   The first `on_bar` call per test is: build/slip2/strict 2017-01-03, unseen 2010-11-01, delay1m 2017-02-01. Each of these is the first bar of its month.
   SPY has at least 131 bars of history by then, so the silent `len(spy_dates) < n` return (L38) and the `len(h) < n` skip (L45) cannot be reached in any test.
3. **No false raise on real windows.** I ran the engine on build, unseen, slip2, strict and delay1m. None raised.
4. **Same results as round 1.** I rebuilt the round 1 logic (silent return/continue) in /tmp/claude-1000/s/752982250201/scratchpad/r1_strategy.py.
   Per window, the trades list and the equity curve have the same SHA-1 as round 2: identical in all 5 tests.
5. **Synthetic data faults.** Each one raises at the first bar where it matters:
   | Fault | Raised at |
   |---|---|
   | EFA bar dropped 2017-05-17 | 2017-05-17, "no bar for ['EFA']" |
   | IWM bar dropped 2017-02-15, while IWM is the HELD satellite | 2017-02-15, "no bar for ['IWM']" (this was the stale-close / >100% gross path, case c) |
   | SPY bar dropped 2017-05-17 | 2017-05-17, "no bar for ['SPY']" (this used to send the book to cash for about 6 months, case b) |
   | EEM bar dropped on a month-first bar, 2017-03-01 | 2017-03-01 |
   | GLD bar dropped 2016-10-12 (before the window, inside the lookback of 2017-01-03) | 2017-01-03, "GLD last 127 bar dates differ from SPY" |
   | QQQ bar dropped 2010-06-15 (inside the lookback of unseen 2010-11-01) | 2010-11-01, date mismatch |
   | VNQ extra bar on a Saturday | that bar, "no bar for [SPY, ...]" |
   | QQQ bar dropped 2010-03-01 (more than 127 bars before any processed month-first bar) | no raise. Correct: every 127-bar window stays aligned, so no decision is affected. |
6. **Trace check (2017 H1).** It is unchanged from round 1. Row 1: IWM, entry 2017-01-04 at 120.6015, exit 2017-04-04 at 120.7212, qty 241, P&L 28.86.
   Row 2: QQQ, entry 2017-04-04, qty 241.

## Known bugs checklist, round 2 (items #1-36 and the round-1 #37-#40 rows are unchanged from round 1 unless listed)

| # | Status | Reason (lines) |
|---|---|---|
| 13 | OK | L19-21: a missing symbol now raises. L42 `sym not in bars` can no longer be reached. All 7 have bars from 2010-01-04. |
| 37 (0094, plus the reviewer note from 0101) | OK | Fixed. A missing bar raises (L19-21) and a date mismatch raises (L47-48). The synthetic tests raise for cases (a), (b) and (c). |
| 37 (0095, latch before guard) | OK | L34 sets `last_month` before L38 `return`, but L38 cannot be reached once the engine's warmup has passed (at least 131 SPY bars ≥ 127). |
| 37 (0092, buffer on the residual) | OK | At most 2 buys go out on one bar, and only on the first bar: core, then satellite. On that bar the 0.29×PV cap binds (2017-01-03: 29,000 < 31,123), so committed = 0.68 + 0.29 = 97% of PV. On a switch there is one buy, and the 0.97 buffer applies to the total (cash + 0.97×old proceeds). This is the spec formula. |
| 38 (0092, once-per-period latch with per-symbol skips) | OK | The only per-symbol skips left (L42, L45) cannot be reached after warmup on aligned data. Anything else raises. The held-satellite sweep (L54-63) runs after the loop on every month-first bar, so a held symbol always gets checked. |
| 37 (0099, initial position swallows the first period) | OK | The core block (L24-28) does not return. The satellite evaluation runs on the same first bar in every test (2017-01-03 / 2010-11-01 / 2017-02-01; all are month-firsts). Core and satellite are separate sleeves, so they do not conflict. |
| 37 (0104, silent alignment return) | OK | It raises instead. Synthetic dropped bars raise, including a bar of a held symbol. |
| 39 (0097, warmup longer than the pre-start data) | OK | warmup 130 → the first bar that can be processed is 2010-07-12, before unseen's 2010-11-01. There is no forced-cash span in any test. |
| 38 (0105, short books) | N/A | Long only. |
| 18 / 21 | OK (unchanged) | Gap headroom is about 3% on the first bar and about 0.6 pt over the worst switch day 2010-2022 (see the round 1 table). Forward-tester: watch for it. |
| 19 / 22 / 29 / 38 (0096) / 39 (0102) | APPLIES (info, unchanged) | Count only satellite rows (Symbols != SPY). Keep the SPY mark-to-market row in the equity gates. Do not group by Entry Time. strict = build (#29). r126 is computed on adjusted closes (#39). |

## Spec rule-by-rule (round 2)

All rules are unchanged from round 1, and every one is OK: core (L23-28), month trigger (L30-34), 127-bar same-date eligibility (L36-48; a mismatch now raises
instead of excluding the symbol, and this fires only on bad data), r126 with list-order ties (L49-51), the > 0 filter (L52),
hold/switch (L54-65), the sizing formula with P limited to buys (L67-73). No extra rule. There is one deliberate deviation in data handling: the spec says
"each satellite X with a bar and a 127-bar history with same dates as SPY", which implies exclusion. The code raises instead, which is what known_bugs #37 requires.
On 2010-2022 data the two readings give the same result (identical trades, see verification 4).

## Notes for orchestrator / runner

- If the holdout data has any missing or extra bar in the 7 files, the `--final` run will stop with a RuntimeError. It will not finish with wrong results.
  A crash writes no results/holdout/stats.json, so it does not use up the one-time exam. Fix the data (`tools/data.py`) and rerun.
- Paper trading has the same rule: a missing quote for any of the 7 symbols on a month-first day means stop and check. Do not skip the symbol.

VERDICT: PASS
