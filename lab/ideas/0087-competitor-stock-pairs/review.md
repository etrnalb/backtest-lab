# 0087 competitor stock pairs: code review

Reviewed: spec.md, strategy.py (84 lines), lab/known_bugs.md #1-32, FILL RULES and the `Ctx`/`Engine.fill`/`run` code in
tools/local_engine.py. Data scans use lab/data/1Day through 2022-12-30 only. Engine run: 2017-01-01..2017-06-30 only; I looked
at order logs, exposure and a few trade rows, not at performance numbers.

## Known bugs checklist

| # | Item | Status | Reason (lines) |
|---|---|---|---|
| 1 | Data only via ctx | OK | Uses only `ctx.history/position/pending/portfolio_value` and `bars` (L29-44, 74-75). `PAIRS` holds tickers only. |
| 2 | Next-open fills | OK | Every order uses `at=p["fill"]` = `"next_open"` (L16, 57-58, 79-83). |
| 3 | Bar labels | OK | Daily bars; signal on the t close, fill at the t+1 open. No clock rule. |
| 4 | Enough history | OK | `len(ha) < w+1 or len(hb) < w+1` skip (L34). warmup_bars 65 >= 61. |
| 5 | Window recomputed, no future | OK | xs come from `ha[-w:]` / `hb[-w:]`, which end at t (L37). Recomputed on every bar. My independent z for MRK/PFE 2017-01-04 = -2.14 and 2017-01-12 = +0.22 matches the engine's entry and exit. |
| 6 | Live exit logic for every holding | OK (note) | Held pairs are checked on every processed bar (L44-60). A pair is skipped when a leg has no bar or the 61-bar dates differ (L29, L34), as the spec says. Scan: all 20 stocks have exactly SPY's 3,272 dates 2010-01-04..2022-12-30, with none missing and none extra. So in build and unseen a held pair is never skipped. A gap in the holdout would freeze exits for up to 61 bars (not checked, 2023+ is off limits). |
| 7 | Pending buys vs slots | OK | One slot per pair. An entry needs both legs flat (L45) and no pending order on either leg (L31). The 20 legs are distinct tickers, so there are at most 20 positions. |
| 8 | No double exit | OK | `pending` check (L31) comes before any `ctx.close`. Exits use `ctx.close`, which cancels the symbol's orders. |
| 9 | OCO | N/A | No stop or limit orders. |
| 10 | Sizing | OK | `floor(0.98*pv/20/close_t)` per leg, and neither leg opens if either qty is 0 (L74-77), matching the spec exactly. The allocation check is in "Cash / exposure" below. |
| 11 | Explicit reversal | OK | Exit and entry never happen on the same bar (L60). A position never crosses zero. |
| 12 | Survivorship | OK (stated) | Spec section 1 states it. Skeptic should discount: the pair list was picked with today's knowledge (spec section 7). |
| 13 | Missing symbols | OK | `a not in bars or b not in bars` (L29). All 20 have bars from 2010-01-04. |
| 14 | Adjusted prices | OK | Log ratio is relative. Adjusted ratios include dividend drift (total-return spread), which is fine for a 60-bar z. O/H/L/C are consistent (no o or c outside [l,h] in any of the 21 files). |
| 15 | Gauntlet periods | OK | Daily, 2010+ data, spec uses the daily periods. |
| 16 | No prints | OK | None. |
| 17 | Params line | OK | Written by the engine. Runner must confirm. |
| 18 | Cash never checked | OK | Each pair is roughly dollar-balanced and short proceeds go to cash, so cash/equity stays near 1.0. 2017 H1: min cash/equity 0.995, max abs(net)/equity 0.5%. No negative-cash free leverage. See the exposure note. |
| 19 | Scaled positions | N/A | One entry fill and one exit fill per leg. No adds or trims. |
| 20 | MOC last-bar artefact | N/A | Next-open only. Orders placed on the final bar are discarded for both legs together. |
| 21 | Buffer vs gap | OK (note) | Binding constraint is gross, not cash. One pair = 2 legs x 4.9%. A 10% gap on both legs adds about +1% gross. Gross reaches 98% only with all 10 pairs open. See the exposure note. |
| 22 | Multi-leg rows | ANALYST NOTE | One row per leg. Packages must be judged per pair. In 2017 H1 two Entry Times (2017-04-19, 2017-06-23) carry 4 rows from 2 different pairs, so the spec's literal "legs sharing an Entry Time" grouping merges pairs. Group by (Entry Time, pair). New item #35 added to known_bugs. |
| 23 | Same-bar round trips | N/A | Entry Time and Exit Time are always on different bars, except end-of-test closes. |
| 24 | Fake jumps > 25% | OK | Scan 2010..2022 of close/prev close and open/prev close: **no** move > 25% in any of the 20 stocks. The largest moves are all real: LOW -24.8% 2020-03-16, CVX +22.7% 2020-03-24, FDX -21.4% 2022-09-16 (profit warning), AMAT -20.4% / LRCX +20.3% (COVID), V +15.0% 2011-06-29 (Durbin final rule), PFE +15% open gap 2020-11-09 (vaccine), LOW +12.4% gap 2019-08-21 (earnings), MRK +10.4% 2016-08-05 (BMY Opdivo trial fail), PFE 2021-11-05 (Paxlovid). Spin-off dates checked: PFE/Viatris 2020-11-16/17 (-3.3%, +1.8%) and MRK/Organon 2021-06-03 (+2.1%) look smooth. **T/WarnerMedia 2022-04-11: +7.7% close, +3.6% open.** That is the spin ex-date. The move is plausible (the post-spin stub rallied), but the adjustment factor drives it. Skeptic: treat T/VZ trades held across or signalled within 60 bars of 2022-04-11 as uncertain (build only). |
| 25 | Hard-coded calendars | N/A | None. |
| 26 | Volume conversions | N/A | No volume. |
| 27 | Adjusted dollar volume | N/A | No volume. |
| 28 | Flash-crash ranges | N/A | No high/low used. |
| 29 | strict = build | NOTE | Market orders only. `strict` equals `build` and is not evidence. Only `delay1m` counts for gate 4 (the spec says this too). |
| 30 | Intraday after-hours | N/A | Daily. |
| 31 | Intraday extended hours | N/A | Daily. |
| 32 | Predecessor history | OK | No ticker carries another company's prices inside 2010-2022. Corporate events in the data are inherited from before 2010 or have the ticker as the acquirer: T = SBC renamed 2005; VZ = Bell Atlantic+GTE 2000; MRK/Schering-Plough reverse merger 2009-11 (before data start); JPM/Chase 2000; WFC/Norwest 1998; CVX/Texaco 2001; XOM 1999; MS/Dean Witter 1997; LRCX acquired Novellus 2012 (acquirer); AMAT: TEL merger abandoned 2015; T acquired DirecTV 2015 and Time Warner 2018 (acquirer); PEP bought its bottlers 2010-02 (acquirer); V IPO 2008, MA IPO 2006, UPS IPO 1999. Spin-offs that change the business mix but not the listing: PFE (Zoetis 2013, Viatris 2020), MRK (Organon 2021), T (WBD 2022), MS none. Skeptic: the pair relation can shift at these dates (e.g. PFE after 2020-11 is a smaller pure pharma), but the prices belong to the same company. |

## Spec vs code, rule by rule

| Rule | Status | Notes |
|---|---|---|
| Act only on SPY bar days | OK | L24. |
| Both legs have a bar, identical 61-bar dates, no pending order. Otherwise counters do not advance | OK | L29-35. `age` increments only after these checks (L47). |
| x = ln(A/B), 60 bars including t, population sd, sd = 0 skip | OK | L37-42 (divides by w). |
| Entry z <= -2: buy A, short B. z >= +2: short A, buy B. age = 0 | OK | L67-84. age is reset at the signal bar, so the fill bar is age 1 and the time exit fires on the 30th processed bar after the signal. This is the literal spec reading ("Fill next open. age = 0."). |
| Exits: convergence, time 30, abs(z) >= 4. Time and divergence set blocked | OK | L49-59. For a long-A pair, abs(z) >= 4 is reached only when z < 0 (convergence was checked first), i.e. z <= -4. So the stop fires only on adverse divergence. |
| Blocked clears on the first processed bar with abs(z) < 2. Re-entry from the next bar. No re-entry on the exit bar | OK | L63-66 clears and `continue`s. L60 `continue` on exit bars. A convergence exit leaves the pair unblocked, so entry is possible from the bar the exit fills. |
| Sizing floor(0.98*pv/20/close), skip if either is 0 | OK | L74-77. |
| Max 10 pairs, one slot each, ignore signals while held, no stops or resizing | OK | Structural. |
| Fills next open | OK | |
| Extra rules not in spec | None found | |

## Adjudications requested

1. **Entry when abs(z) >= 4 on the entry bar.** The spec has no upper bound on entry, so the code enters (correct to spec; adding a cap would be an extra rule). The next processed bar is the fill bar. If abs(z) is still >= 4 at its close, the divergence stop fires and the pair exits at the following open (a 1-day round trip costing about 0.2% plus the move) and is blocked. Example in 2017 H1: UPS/FDX entered on z = -3.83 (2017-01-31, UPS earnings), z = -4.34 on the fill bar, exit next open. Frequency 2010-11..2022: only 18 of about 1,150 flat-to-abs(z)>=2 crossings jump straight to abs(z) >= 4 (HD/LOW 6, KO/PEP 3, others 0-2). Not a PROBLEM. Skeptic should know these near-instant stop-outs exist and are a by-design cost.
2. **Convergence precedence.** The only true overlap is an overshoot: long A and z >= +4 (or short A and z <= -4). Both "convergence" and literal "abs(z) >= 4" hold. The code calls it convergence and does not block (L49-54). That is the sensible reading: the spec labels the 4-sd rule "[divergence stop]", which means adverse movement, and the overshoot is a profitable exit. The time-vs-convergence overlap at age 30 also resolves to convergence (unblocked), consistent with the spec's purpose. Time vs divergence both block, so only the tag differs. Accepted. The ambiguity is recorded here so nobody re-reads it later as a rule change.
3. **One leg filling alone.** Both legs are placed on the same bar as next-open market orders. The engine fills each symbol on its next bar. All 20 stocks share SPY's calendar exactly through 2022, so both legs always fill at the same timestamp. 2017 H1 check: 0 bars with an odd number of open legs. If a leg ever missed a bar (holdout only), the other leg would sit alone for a day. The pending check (L31) freezes the pair until the late leg fills, and `ctx.close` on a flat leg is a no-op, so the pair cannot get stuck in a broken state. At test end the engine closes both legs at the last close and discards any unfilled entry orders for both legs. OK.
4. **Short-selling mechanics.** `ctx.sell` with no position opens a negative position (Engine.fill "new position" branch). Slippage is applied against the short (sell px x (1 - slip)). `equity()` uses qty x last price, which is correct for negative qty. `ctx.close` buys back -qty. The P&L row is (exit - avg) x signed qty, verified on the PFE row below. Direction "Sell" marks shorts. Not modelled: borrow fees, hard-to-borrow, dividends owed on shorts. Adjusted prices treat the short as paying the dividend through the adjusted ratio, so that is roughly handled. Borrow and locates are a stated spec risk.
5. **Cash and exposure at next-open fills.** Cash is not the constraint: short proceeds roughly fund the long leg, and cash/equity stayed between 0.995 and 1.001 in 2017 H1. Gross is sized at 98% of equity only when all 10 pairs are open. 2017 H1 max gross was 50% (5 pairs). Gross can exceed 100% in two ways. (a) Opening gaps: a uniform +6% gap on all entry legs entered on one day. Only a few pairs enter per day, so this is about +0.6% per pair. (b) Drift of held legs (no resizing, per spec): a pair whose legs both rise 15% over 30 bars goes from 9.8% to 11.3% gross. Both need all 10 pairs open at once. This is not free cash leverage (net exposure stays near 0%). Reg-T would carry about 100% gross on about 50% margin. It follows the spec's sizing formula and the "no resizing" rule. Not a PROBLEM. **Risk-sizer:** treat the book as up to about 105-110% gross in a strong broad rally with all pairs open, and add borrow costs.

## Trade trace (2017 H1 run, MRK/PFE)

1. Signal bar 2017-01-04 (15:00 CT close): MRK 42.6035, PFE 19.9605, window 60, z = -2.14 (independently recomputed), pair flat and not blocked, so long A / short B. age = 0.
2. Size: 0.98 x 100,000 / 20 = 4,900 per leg. MRK floor(4900/42.6035) = 115, PFE floor(4900/19.9605) = 245. Orders `buy MRK 115`, `sell PFE 245`, next_open.
3. Fill bar 2017-01-05 open: MRK entry 42.6885 (open x 1.0005), PFE short 19.9985 (open x 0.9995). Both legs fill at the same timestamp.
4. Held bars: age 1..6. On 2017-01-12, z = +0.22 >= 0 with long A, so convergence: `ctx.close` on both, tag "convergence", not blocked.
5. Exit fill 2017-01-13 open: MRK 44.1401 (sell, open x 0.9995), PFE 19.5986 (buy back, open x 1.0005).
6. Rows: MRK Buy (44.1401 - 42.6885) x 115 = +166.93. PFE Sell (19.5986 - 19.9985) x -245 = +97.98. Fees 0 (slippage is in the prices). Same Entry Time and Exit Time, so they form one pair package. Matches trades.

## Notes for the analyst / skeptic / risk-sizer

- Judge per **pair package** (#22): group rows by (Entry Time, pair). Entry Time alone merges different pairs that enter on the same bar (seen twice in 2017 H1). Gross entry notional for gate 7 = abs(Entry Price x Quantity) summed over the two legs.
- Gate 5 "without best trade": drop the best **pair package**, not the best row (the best row is often one leg of a flat pair).
- Rows with Exit Time = the test's final bar are end-of-test mark-to-market closes, not strategy exits.
- `strict` = `build` (#29). Only `delay1m` is evidence for gate 4.
- #24: no artefacts above 25%. T 2022-04-11 (WBD spin ex-date, +7.7%) is the one adjustment-sensitive date in build.
- #32: no predecessor histories inside 2010-2022. Several spin-offs (PFE 2013/2020, MRK 2021, T 2022) change what a leg represents.
- About 18 entries in 2010-2022 are at abs(z) >= 4 and usually stop out the next day by design.
- Not modelled: borrow fees and short availability. Gross can drift slightly above 98% with all pairs open.

VERDICT: PASS
