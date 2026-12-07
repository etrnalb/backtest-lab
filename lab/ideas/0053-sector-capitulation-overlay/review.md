# Code review — 0053 sector capitulation overlay

Reviewed: `strategy.py` (102 lines) against `spec.md`, `lab/known_bugs.md` (#1–#24), and the FILL RULES in `tools/local_engine.py`.
Smoke test: `local_engine.py run ... --start 2017-01-01 --end 2017-06-30 > /dev/null` → exit 0, no errors.
I did not view any performance output. A trace script that would have printed engine trade rows was **blocked by the permission
system**. I did not try to get around this. The trace below was worked out by hand from the saved price data (2017 closes) and
the fill rules. A separate data-only scan (no engine run, no P&L, dates up to 2022) found the 2017 H1 signal days and any data gaps.

## Known-bugs checklist

| # | Item | Status | Reason (lines) |
|---|---|---|---|
| 1 | Data only via ctx | OK | Only `ctx.history`/`bars`/`ctx.cash`/`ctx.position(s)` (62, 77–100); no file/global data. |
| 2 | Default next-open; `at="close"` only if MOC | OK | Spec §3/§5 make every order market-on-close; all orders use `at="close"` (30, 78, 83, 85, 93, 102). Signal uses s=t-1 only, so the MOC fill at t is honest. |
| 3 | Bar time labels | OK | Daily bars only; no clock-time rules. |
| 4 | Enough history / warmup | OK | `need=63` (57) = t + 62 prior bars; `len(hist) < need` skip (63); warmup_bars=65 (16). |
| 5 | Window excludes future, recomputed each bar | OK | `past=hist[:-2]` ends at s-1 (65); 60 returns s-60…s-1 (66); vol s-50…s-1 (68); r_s from s vs s-1 (70); recomputed every call, nothing cached. |
| 6 | Every position has live exit logic | OK | Episode exit sells all `ctx.positions()` (91–95); a pick with no bar goes to `late_exits`, which is checked every bar, before the SPY-bar check (28–31). SPY core is closed at each entry/exit by design. |
| 7 | Count pending buys before opening slots | OK/N/A | All fills are immediate (MOC); no pending orders exist. Picks capped at 4 (47). |
| 8 | No double exits | OK | No pending orders; `ctx.close` cancels; `late_exits.discard` after close (31). |
| 9 | Stop/target OCO | N/A | No stops or targets (spec: none). |
| 10 | Sizing / ≤100% | OK | B = 0.998·cash after the SPY sale is credited (78–79; `fill` updates cash at once). n≥2: n·(1/n)·B; n=1: 0.5B pick + 0.5B SPY (81–85). With MOC fills there is no gap risk, and 0.2% buffer > 5 bps (and 10 bps slip2) slippage. Hand trace: 99.76–99.7% used. |
| 11 | Explicit reversals | N/A | Long only. |
| 12 | Survivorship (single stocks) | N/A | ETFs only. Spec §7 notes the mild hindsight in picking the industry list. |
| 13 | Symbols missing from bars | OK | `sym not in bars` skip in signals (60); exit handles missing (92–95); `bars[CORE]` used only after the SPY-bar check (33). Data: all 15 symbols start 2010-01-04 and have **zero** missing days vs SPY through 2022. |
| 14 | Absolute price thresholds | OK | Only relative rules (returns, sd, volume ratio). |
| 15 | Data source / periods | OK | Daily, Yahoo 2010+, daily gauntlet. |
| 16 | No printing | OK | No prints. |
| 17 | Params line in stats.json | N/A for code | Runner must check it. |
| 18 | Engine never checks cash | OK | MOC buys are sized from the same close they fill at, using cash that already includes same-bar sale proceeds (79, 100). Cash cannot go negative (see #10). |
| 19 | Scaled positions | OK | No partial sells or adds. SPY is always fully closed before it is re-bought (78 then 85; 93 then 102), so each SPY holding is a clean row. |
| 20 | MOC buy on last bar → zero-length row | FLAG (analyst) | Possible if an entry, exit re-buy, or first-call buy falls on the test's final bar. |
| 21 | % buffer vs gap | OK/N/A | Sizing price = fill price (MOC). No overnight gap is involved. |
| 22 | Multi-leg rows | FLAG (analyst) | Every episode books 1–4 pick rows (+1 SPY half row if n=1) with the same Entry Time, plus one long SPY core row between episodes. See notes. |
| 23 | Same-bar round trips | N/A | Not this design. Only the #20/#22 final-bar artefact applies. |
| 24 | Spin-off / fake jumps | OK | ETF universe. Scan for |1-day return| > 12% up to 2022 found only Mar 2020 and 2020-11-09 (real moves). No 6x volume artefact around SMH's Dec-2011 HOLDRS→VanEck change. |

## Spec rule by rule

| Spec rule | Code | Status |
|---|---|---|
| Act only on SPY bars | 33–34 (late exits run before the check, as §3 "sell on its next bar" requires) | OK |
| s = candidate's previous bar; bar at t; ≥62 bars before t | 60, 63–65 | OK |
| r_s, population sd of 60 returns s-60…s-1, avgvol of 50 bars s-50…s-1 | 66–70, `pstdev` | OK |
| Signal r_s ≤ -2sd AND vol_s ≥ 2·avgvol | 72 (`sd > 0` guard only avoids /0; a flat 60-day series cannot happen for these ETFs) | OK |
| SPY never a candidate | 60 | OK |
| First call: signal → episode, else buy SPY | 36–37, 48–51 | OK, see note |
| Rank most negative r_s/sd, tie alphabetical, n=min(4, count) | 73–74 (tuple sort ascending), 47 | OK |
| Entry: sell all SPY, B=0.998·cash, w=1/max(n,2), qty floor(B·w/close_t), n=1 → SPY floor(B·0.5/close) | 77–85 | OK |
| Exit on 10th SPY bar after entry: sell everything, buy SPY floor(0.998·cash/close) | 42–44 (counter +1 per SPY bar, entry bar = 0), 89–102 | OK |
| Signals ignored in episode; no entry on exit bar | 39–45 (`return` after exit) | OK |
| Pick with no bar on exit bar → sell on its next bar; SPY buy uses exit-bar cash | 94–96, 28–31 | OK |
| Max 4 positions, no stop/target | 47 | OK (note below) |
| Extra rules not in spec | none found | OK |

**First-call sizing interpretation (checked as asked).** The spec gives no qty for the first-call SPY buy. The coder reuses the
exit formula `floor(0.998·cash/close_t)` (100). This is the only consistent reading and matches the core sizing everywhere else.
If the first call has a signal, `ctx.position(SPY)=0`, so nothing is sold and B = 0.998 × starting cash. This is the same as the
normal entry formula. `started` is set only on a SPY bar (33–37), so "first call" means the first SPY bar in the test window
(warmup is already met: 1,762 SPY bars before 2017). Accepted.

**Late-exit case (checked as asked).** The logic is correct. The loop runs on every bar, including bars without SPY. It runs
before entry logic, so a late pick that is chosen again on the same bar is sold first and then bought again. Its proceeds stay
in cash until the next entry, which is what the spec says ("SPY buy uses the cash available on the exit bar"). One edge case:
a late pick that still has no bar when a new 4-pick episode starts would make 5 positions for a moment. This comes from the
spec's own late-exit rule, not from a coding error. **In practice this path never runs 2010–2022:** no candidate is missing any
SPY trading day. It is dead code in build/unseen and can only matter in the holdout.

## Trade trace (2017 H1, $100k, 5 bps, hand-computed from saved closes)

1. 2017-01-03 (first SPY bar in window): no signal → buy SPY 515 @ 193.4877·1.0005 = 193.5844 (cash left $304).
2. Signal day s = 2017-03-08: XLE r_s/sd = −3.17, volume 2.18× its 50-day average. Only signal → n = 1.
3. t = 2017-03-09 close: sell 515 SPY @ 203.3679 (SPY row: P&L +5,038.46). B = 0.998 × 105,038.46 = 104,828.39.
   Buy XLE floor(52,414.20/23.4792) = 2232 @ 23.4909, and SPY floor(52,414.20/203.4696) = 257 @ 203.5713. Cash left $289.
4. Signals at t = 2017-03-22 (KRE, XLK, XLF, XBI, SMH) are ignored because the episode is active.
5. Exit = 10th SPY bar after 03-09 → 2017-03-23 close: sell XLE 2232 @ 23.1772 (row P&L −700.25) and SPY 257 @ 201.8121
   (row P&L −452.11). Both rows have Entry Time 2017-03-09 15:00 CT. No new entry on 03-23.
6. Re-buy SPY floor(0.998 × 103,886.10/201.9131) = 513 (99.76% of cash).
7. Next episodes: t = 2017-05-01 (SMH alone, n=1). t = 2017-05-18 (XLK, SMH, IYT, XLY chosen; KRE is 5th and dropped; w = 0.25).
   This matches the ranking code.

The engine smoke test over the same window ran without errors. The blocked script means the row-level numbers above are not
compared with the engine's trades.csv. The backtest-runner may want to compare the first rows of `results/build` against this trace.

## Notes for the analyst / skeptic

- **#22 packages:** judge the overlay per episode (sum P&L − Fees by Entry Time over non-SPY rows, plus the SPY half row when
  n=1). Gates 7/8 already restrict to overlay rows, as pre-registered.
- **Mixed row types:** SPY core rows are long holds between episodes. They count toward `Trades` (gate 1) and toward per-row PF.
  The "without best trade" gate (5, pre-registered per row) will probably drop a SPY core row, not an overlay trade.
  Report which row it removed.
- **#20/#22:** any row with Entry Time == Exit Time on the test's final bar is an end-of-test artefact. Drop or flag it.
  No other row can have zero length.
- Exits/entries pay round-trip slippage on SPY at every episode boundary (sell core, re-buy). This is spec behaviour, and the
  slip2 test (gate 3) is where it bites.
- Path dependence: signal clusters (e.g. 2017-03-22) are skipped while an episode is active, so the delay1m test can change
  which episodes happen. A drop under that test may come from this effect, not from fragility in the signal itself.
- The late-exit path never runs on 2010–2022 data (see above).

## Findings
No PROBLEM items. Two FLAGs for the analyst (#20, #22), and one process note: the engine-row trace was blocked by permissions
and replaced by a hand trace.

VERDICT: PASS
