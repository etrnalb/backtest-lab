# 0086 curve-bank-tilt: code review

Reviewed: `strategy.py` (76 lines) against `spec.md`, `lab/known_bugs.md` #1-28, and the FILL RULES in `tools/local_engine.py`
(`place()` fills `at="close"` market orders immediately at the current bar's close +/- slippage, so `ctx.cash` already includes the proceeds of earlier
MOC sells on the same bar; `ctx.history(sym, n)` includes the current bar).

## Known bugs checklist

| # | Item | Status | Reason (lines) |
|---|---|---|---|
| 1 | Only ctx for data | OK | All prices come from `bars` / `ctx.history` (L24, L44, L64, L74). No file or global data. |
| 2 | Next-open default; MOC only if spec says so | OK | Spec 3/5 say market-on-close; every order uses `at="close"` (L46, 61, 66, 73, 76). |
| 3 | Bar time labels | OK | Daily bars only; no clock-time rules. ISO week from `t` (L38) uses the CT date label, which is the trading date. |
| 4 | Enough history | OK | `len(h) < w + 2` → None (L25-26) → no change (L53-54), as the spec requires. History comes from the full file (2010-01-04), so unseen (starts 2010-11-01) has about 210 bars before the first signal. `warmup_bars = 0` as in spec 2. |
| 5 | Window excludes future, recomputed each bar | OK | `history(sym, 64)` then `h[:-1]` drops the current bar (L24, L27): 63 closes, 62 returns, ending at the previous bar. Recomputed on every signal bar, nothing cached. Trace shows the window ends on the prior trading day (2017-01-06 for the 2017-01-09 signal). |
| 6 | Every position has live exit logic | OK | Only SPY or XLF+KRE are ever held. Each signal bar checks the state, and both branches sell every held leg (L59-61, L70-73). Hysteresis means a position can be held for a long time, but its exit logic is always live. |
| 7 | Count pending buys | N/A | No pending orders ever exist: all fills happen immediately at the close. Max 2 positions by construction. |
| 8 | No double exits / cancel stops | N/A | No stops, targets or next-open orders. |
| 9 | OCO stop + target | N/A | None used. |
| 10 | Sizing, whole shares, <= 100% | OK | Sized from cash at the fill bar's close, `floor`, `qty > 0` guards. Entry: 2 x 0.5 x 0.998 x V. Exit/initial: 0.998 x cash. |
| 11 | Explicit reversal | N/A | Long only. |
| 12 | Survivorship (single stocks) | N/A | ETFs only. |
| 13 | Symbol missing from bars | OK | L36-37 skip incomplete bars. All 5 files have identical dates, 2010-01-04..2026-12-04, with no gaps (checked). |
| 14 | Adjusted prices, absolute thresholds | OK | Only relative rules (log ratio of returns). Adjusted TLT/SHY closes include distributions, so S measures total return, which is consistent with the thesis. |
| 15 | Matching gauntlet periods | OK | Daily idea, daily set. Spec 6 periods match. |
| 16 | No prints | OK | None. |
| 17 | Params line | OK | Written by the engine (`run_one`), not touched by the strategy. |
| 18 | Engine never checks cash | OK | MOC fill is at the same close used for sizing, so there is no overnight gap. Worst case at 2x slippage (10 bps): entry spends 0.998 x 1.001 x V = 0.998998 V < V; SPY buy likewise. Trace: cash after entry +168.12, after exit +158.69. |
| 19 | Scaled positions | N/A | No partial sells or adds. Each leg opens and closes in full. |
| 20 | MOC buy on last bar → zero-length row | NOTE (not a code bug) | If the state flips on the final bar of a test, the new legs are closed at that same close (Entry Time == Exit Time, P&L = -slippage). **Analyst: drop/flag only such final-bar rows.** |
| 21 | % buffer vs gap | OK | Not applicable to the gap: there is no overnight gap with MOC sizing. The 0.2% buffer only has to cover slippage (<= 0.1%), and it does. |
| 22 | Multi-leg rows | NOTE (not a code bug) | Each STEEP episode gives 2 rows (XLF, KRE) with the same Entry Time, and each SPY holding period gives 1 row. **Analyst: `Trades` counts legs and SPY core rows, not signals. Judge the overlay per episode (sum XLF+KRE P&L − Fees by Entry Time). "Without best trade" removes one leg or one long SPY core holding. Spec gate 8 counts XLF/KRE sell rows, which is consistent with this layout.** |
| 23 | Same-bar round trips | N/A | Not a same-bar strategy. Only #20-type final-bar rows can have Entry == Exit. |
| 24 | Spin-off / adjustment jumps | OK | Spec 7 scan run: SHY has **no** daily close-to-close move with abs > 1% (2010-2026). TLT moves with abs > 4%: 2011-08-11 (−5.0%), 2016-11-09 (−4.2%), and 2020-03-06/10/16/17/18/20/23 (±4-7.5%). Each has an open/high/low consistent with an intraday move, matching known events (US downgrade week, election, COVID Treasury dislocation). These are real moves, not artifacts. No non-positive or missing closes. |
| 25 | Hard-coded calendars | N/A | None. The ISO week comes from bar dates. |
| 26 | Instrument conversions / volume | N/A | No volume used. |
| 27 | Dollar volume from adjusted closes | N/A | No volume used. |
| 28 | Flash-crash high/low prints | N/A | Close-only rules. KRE's 2010-05-06 print is before every test start and does not affect closes. |

## Spec rule by rule

| Spec rule | Code | Status |
|---|---|---|
| Symbols SPY, XLF, KRE, TLT, SHY; daily; warmup 0 | L9-11 | OK |
| Act only on complete bars (all 5) | L36-37 | OK |
| First complete bar: buy SPY floor(0.998 x cash / close) | L42-47 | OK |
| Signal bar = ISO week differs from previous *complete* bar's | L38-39, L50-51. `prev_week` is only updated after the completeness check | OK |
| S = ln((TLT_last/TLT_first)/(SHY_last/SHY_first)) on 63 closes before the current bar | L19-31 | OK |
| Invalid = no change | L25-29, L53-54 | OK |
| Enter STEEP at S <= -0.03, leave at S >= 0, hysteresis | L56, L67. `if/elif` on current state | OK |
| Entry: sell all SPY; V = cash; XLF and KRE each floor(0.5 x 0.998 x V / close) | L58-66. The sell fills first at close, so `v = ctx.cash` includes the proceeds | OK |
| Exit: sell XLF and KRE, then buy SPY with 0.998 x cash | L69-76 | OK |
| Max 2 positions, no stop or target | By construction | OK |
| TLT/SHY never bought | Only SPY/XLF/KRE are traded | OK |
| Params: window 62, enter −0.03, leave 0, buffer 0.998 | L12 | OK |

Interpretation note (not a problem): the first complete bar only buys SPY and is not treated as a signal bar (L47 `return`). The spec defines a
signal bar relative to "the previous complete bar", and the first bar has none, so this is the literal reading. As a result, a test that
starts while S <= −0.03 enters the banks at the next week's first bar (seen in the 2017 trace: SPY bought 01-03, rotated 01-09).
This costs one extra SPY round trip per test start and should be kept in mind for the delay1m comparison.

## Trade trace (smoke run 2017-01-01..2017-06-30, slippage 5 bps; 4 rows)

1. 2017-01-03 (first complete bar, 01-02 holiday): buy 515 SPY MOC at 193.5844 (= close × 1.0005).
2. 2017-01-09 (Monday, new ISO week): S = −0.0921. The window is TLT/SHY closes 2016-10-07..2017-01-06, aligned on both symbols and excluding 01-09. S <= −0.03, so the state becomes STEEP.
3. Same bar: sell 515 SPY at 194.4384 (close 194.5357 × 0.9995), recorded P&L 515 × (194.4384 − 193.5844) = +439.8 ✓.
4. Same bar: V = cash; buy 2564 XLF at 19.5515 (close 19.5417 × 1.0005) and 1161 KRE at 43.1884 (43.1668 × 1.0005); cash left +168.12 (no overdraw).
5. 2017-02-27 (new week): S = +0.0144 >= 0, so the state leaves STEEP. Sell 2564 XLF at 20.5094 (20.5197 × 0.9995): P&L 2564 × 0.9579 = +2456.2 ✓. Sell 1161 KRE at 45.2697: +2416.35 ✓.
6. Same bar: buy 516 SPY at 203.7862 (203.6844 × 1.0005); cash left +158.69.
7. 2017-06-30: the engine closes SPY at the last close (end-of-test row). 4 rows total, which matches the smoke test count.

## Messages for analyst / skeptic

- #22: rows are legs. Count STEEP episodes as distinct XLF/KRE Entry Times and judge the overlay per episode.
- #20: drop only XLF/KRE/SPY rows opened on a test's final bar with Entry Time == Exit Time.
- The final SPY row of each test is an end-of-test mark-to-market and often the largest row. "Without best trade" may just remove the SPY core.
- TLT March 2020 moves are real but extreme. S around 2020-03/06 is driven by them (see spec risk "level vs slope").

VERDICT: PASS
