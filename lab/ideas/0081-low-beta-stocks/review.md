# Review — 0081 low-beta stocks (code-reviewer)

Files: spec.md, strategy.py (93 lines), lab/known_bugs.md #1-29, FILL RULES in tools/local_engine.py.
Smoke run 2017-01-01..2017-06-30 (trades rows only; no performance numbers read). Data scans cover 2010..2022 prices only;
the 2023+ check looked at bar DATES only (no prices), so the holdout vault is intact.

## known_bugs checklist

| # | Status | Reason (strategy.py lines) |
|---|---|---|
| 1 | OK | Only `ctx.history` and `bars` are used (L26, L39, L91). `STOCKS` is a ticker list, not prices. |
| 2 | OK | `at="close"` (L81, L93) is allowed: spec 3/5 say market-on-close. The signal uses only bars before the current bar (`h[:-1]`, `spy_h[:-1]`, L29-30, L42). Sizing uses today's close = fill price, as spec 5 says. |
| 3 | OK | Daily bars (15:00 CT). Month change is detected on `t` (L58-61). |
| 4 | OK | `len(spy_h) < n` and `len(h) < n` with n = 254 (L25-28, L40). warmup_bars = 0 as spec says; short history -> {} -> SPY fallback. |
| 5 | OK | Betas recomputed from fresh history on every signal bar (L67); nothing cached. |
| 6 | OK | Monthly rebalance is the spec's only exit; every held symbol is checked on every signal bar (L77-81). A held symbol with no bar is skipped and retried next month (see adjudication). |
| 7 | OK | No pending orders: MOC fills immediately in `Engine.place`, so `ctx.positions()` (L82, L89) is always current. |
| 8 | N/A | No stops/targets; `ctx.close` cancels anything anyway. |
| 9 | N/A | No stop/target. |
| 10 | OK | Sized from cash after sells, as spec says (L87): 0.998 x cash split evenly, floor shares (L91), qty > 0 check (L92). The fill is the same close plus 5-10 bps, so the total is at most about 0.999 x cash. No leverage. |
| 11 | N/A | Long only. |
| 12 | OK (risk) | Single-stock survivor list: spec 1 and 7 say so and raise the bar. Skeptic must discount. |
| 13 | OK | `sym not in bars` handled (L37, L78, L83). Late starters are present (ABBV 2013-01-02, META 2012-05-18, NOW 2012-06-29, GM 2010-11-18, TSLA 2010-06-29). They become eligible only after 254 bars. |
| 14 | OK | No price thresholds. |
| 15 | OK | Daily data and daily gauntlet periods. |
| 16 | OK | No prints. |
| 17 | OK | Engine-generated Params; the smoke stats.json was written normally. |
| 18 | OK | MOC buys are sized and filled at the same close, after the sells (L82-87). No next-open gap, so cash cannot go negative. |
| 19 | OK (analyst note) | No adds or partial sells (`to_buy` excludes held symbols, L83). But the spec's annual full reset sells and rebuys every holding at the first close of each year. About half the rows are yearly mark-to-market closes, not decisions, so per-row PF is a weak measure. Judge on equity gates 6/7. |
| 20 | OK | The final bar of each test is not a signal bar (2016-12-30, 2022-12-30; holdout data ends 2026-12-04, Dec signal was 12-01). No zero-length rows. Each test ends with about 20 end-of-test closes (smoke: 20 rows on 2017-06-30), which are mark-to-market. |
| 21 | OK | No overnight gap: sized and filled on the same close. |
| 22 | N/A | Not hedged; one row per stock is natural. |
| 23 | N/A | No same-bar round trips except reset sell+rebuy, which opens a new row and does not close one at the same bar. |
| 24 | OK | DHR excluded (list check below). Scan for jumps over 25% through 2022 below: all 13 are real moves. Signal side: spec 3 makes any stock with a jump over 25% in its 252-day window ineligible (L47), so a fake jump cannot reach the beta ranking. P&L side: no artifact over 25% exists 2010-2022 in these 95 names. |
| 25 | N/A | No calendar. |
| 26 | N/A | No volume. |
| 27 | N/A | No dollar volume. |
| 28 | N/A | Close-to-close returns only, no high/low. |
| 29 | NOTE | Market orders only (MOC). The `strict` test equals `build` and is not evidence. Only `delay1m` tests anything in gate 4. |

## Spec vs code, rule by rule

| Spec rule | Code | Status |
|---|---|---|
| Symbols: SPY then 95 stocks, alphabetical; DHR, GOOG, GEV, PLTR, UBER excluded | L6-9, L13. A parsed comparison with the spec list gives 95 = 95, identical, sorted, no duplicates, none of the 5 excluded tickers present, all 95 files exist. | OK |
| Act only when SPY has a bar; signal = first bar of test + first bar of each new month | L56-61 (on_bar is first called on the first in-window bar) | OK |
| 254 bars, drop current, 253 closes, 252 returns, same dates as SPY, missing dates -> not eligible | L25-31, L39-46 (`[b.t for b in h] != spy_dates`) | OK |
| beta = sample cov / sample var | L33-34, L49-51 (both /(m-1)) | OK |
| Exclude if any \|return\| > 25% in the 252 returns | L47 | OK |
| Lowest 20 betas, ties to earlier symbol; fewer than 20 eligible -> {SPY} | L68-73 | OK |
| Full reset on first signal bar of test and of each year; otherwise sell non-wanted, keep wanted, buy new | L62-64, L77-83 | OK |
| B = 0.998 x cash / n_buy after all sells, measured once; qty = floor(B/close); skip qty 0; max 20 | L82-93 | OK |
| No stop/target | none | OK |
| Benchmark SPY | engine default | OK |

No missing, different or extra rules.

## Adjudications requested

1. **Held symbol with no bar on a signal day is skipped and retried (L78-79). ACCEPTED.** The engine raises on an
   `at="close"` order for a symbol with no bar, so skipping is the only MOC-consistent choice. The position stays in
   `ctx.positions()`, so it is re-checked on the next signal bar and is never orphaned (#6). It also counts toward the
   20-position cap. Not reachable in practice: every one of the 95 stocks has a bar on every SPY date from its first
   bar onward, in both 2010-2022 and 2023-2026-12-04 (dates-only check). The list is all survivors, so there are no
   delistings. Spec is silent on this case; the code's choice is the reasonable one.
2. **SPY fallback. ACCEPTED.** `wanted = {"SPY"}` when fewer than 20 are eligible (L68-69), as spec 3 says.
   - It is reachable only at the start of `unseen`. SPY needs 254 bars from 2010-01-04, so 2010-11, 2010-12 and 2011-01 are SPY-only.
   - From 2011-02, 93+ stocks are eligible, so SPY is sold as "not in wanted" (L80).
   - The 2011-01 reset sells and rebuys SPY (one extra row).
   - In `build`, 93 of 95 are eligible on 2017-01-03; AMD and NVDA are excluded by the jump scan.
   - The `sym != "SPY"` exemption in the cap (L89) can only matter if 20 symbols were stuck without bars, which never happens. Harmless.
3. **20-position cap (L89-90). ACCEPTED.** `wanted` has at most 20 names and every held non-wanted name with a bar is sold
   first, so held + to_buy <= 20 always and the cap never binds in the data. If it ever bound (only via stuck positions),
   it would stop buying in alphabetical order and leave cash idle. That is conservative and matches spec "Max positions 20".
   The budget is divided by len(to_buy) before the cap, so nothing can over-spend.

## Jump scan (known_bugs #24), all 95 stocks, 2010-01-04..2022-12-30, |daily close return| > 25%

| Symbol | Date | Return | Verdict |
|---|---|---|---|
| AMD | 2016-04-22 | +52.3% | Real (Q1 earnings + China JV licensing deal) |
| COP | 2020-03-24 | +25.2% | Real (COVID oil rebound day) |
| CRM | 2020-08-26 | +26.0% | Real (Q2 earnings) |
| META | 2013-07-25 | +29.6% | Real (mobile-ad earnings) |
| META | 2022-02-03 | -26.4% | Real (Q4 earnings, user decline) |
| NFLX | 2011-10-25 | -34.9% | Real (Qwikster/subscriber loss earnings) |
| NFLX | 2012-07-25 | -25.0% | Real (earnings) |
| NFLX | 2013-01-24 | +42.2% | Real (earnings) |
| NFLX | 2022-04-20 | -35.1% | Real (subscriber loss earnings) |
| NVDA | 2016-11-11 | +29.8% | Real (Q3 earnings) |
| SPG | 2020-03-16 | -26.7% | Real (COVID crash) |
| SPG | 2020-11-09 | +27.9% | Real (vaccine-news day) |
| TMUS | 2011-08-02 | -36.6% | Real move, but of MetroPCS (see below) |
| TMUS | 2012-07-26 | +36.8% | Real move, but of MetroPCS (see below) |

There are no artifacts over 25%. The rule only excludes these stocks from eligibility for 252 trading days, which is what
the spec says. None of them is a low-beta name, so ranking impact is nil to tiny.

Notes for the skeptic:
- **TMUS before 2013-05-01 is MetroPCS's price history.** T-Mobile US took over the MetroPCS listing in a reverse merger
  with a 1-for-2 reverse split plus a cash distribution. The -15.8% close on 2013-05-01 (below the 25% scan) may be
  partly a corporate-action artifact. It affects only the `unseen` period, and TMUS is a high-beta name there, so the
  impact on a low-beta ranking is likely nil.
- **Holdout spin-offs.** Known 2023+ events in this list include GE/GEHC (2023-01) and GE/GEV (2024-04), MMM/SOLV (2024-04)
  and the JNJ/Kenvue exchange (2023-08). Holdout prices were not scanned (vault). Before `--final`, someone allowed to
  should run the same over-25% scan on 2023+ for these names, prices only, no results. The signal side is already
  protected by L47. A held position across a fake jump would book fake P&L.
- The 15-25% band 2010-2022 holds only real moves (COVID March 2020, earnings) apart from the TMUS note above.

## Trade trace (PFE, smoke run 2017-01-01..2017-06-30, 5 bps)

1. Signal bar 2017-01-03 15:00 CT: the first SPY bar of the test, so the reset branch runs (L62). Nothing is held yet.
2. Betas use the 253 closes from 2016-01-04..2016-12-30. 93 of 95 stocks are eligible (AMD and NVDA are excluded by
   the 25% scan). An independent recomputation gives the same 20 names that were bought: CL COST CVS DUK JNJ KO LMT
   MCD MO NEE PEP PFE PG PM SO SPG T UPS VZ WMT. The cut falls between SPG (0.727) and MDT (0.738).
3. Budget B = 0.998 x 100000 / 20 = 4990. PFE close 19.7866, so qty = floor(252.19) = 252. The MOC fill is at
   19.7866 x 1.0005 = 19.7965 (row matches); cost 4988.7 < B.
4. 2017-02-01 signal: the recomputed wanted set drops PFE and SPG and adds BMY and CMCSA. The log shows exactly
   PFE/SPG sold and BMY/CMCSA bought that day. 2017-03-01 drops CMCSA/UPS and adds LLY/MDT, which also matches.
5. PFE exit fill: close 19.1826 x 0.9995 = 19.173. Recorded P&L = (19.173 - 19.7965) x 252 = -157.12, fees 0 (row matches).

Smoke: 29 rows in H1 2017 (20 of them are end-of-test closes on 06-30). The full year 2017 gave 41 rows, so about
20 rotation sells a year plus the 20 annual-reset rows. That is about 40 rows a year, below the spec's own "Expected 80-150"
estimate. This is not a code fault: the rules as written produce it, and the spec does not make it a gate. Build will
still easily clear 30 trades. Analyst should note the shortfall.

## Notes for analyst / skeptic

- #19: about half the rows are annual-reset mark-to-market closes plus about 20 end-of-test closes per test. Rely on equity gates 6/7.
- #29: `strict` duplicates `build` (market orders only). Only `delay1m` is informative for gate 4.
- Survivorship (#12) and the TMUS/MetroPCS history are data caveats, not code faults.

## Findings summary

No PROBLEM items. Every known_bugs item is OK or N/A. The code matches spec rules 2, 3 and 5 exactly, and all three
adjudications are accepted.

VERDICT: PASS
