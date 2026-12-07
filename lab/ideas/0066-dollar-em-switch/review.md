# Review 0066 — dollar-em-switch

Reviewed: spec.md, strategy.py (45 lines), lab/known_bugs.md (1–25), FILL RULES + Ctx/Engine in tools/local_engine.py.
Smoke test: `run --start 2017-01-01 --end 2017-06-30`, stdout to /dev/null, rc=0, no errors. `run` writes no trades.csv,
so the trace below is hand-computed from lab/data/1Day/{UUP,EEM,SPY}.csv (raw data only, no engine output, no performance).

## Known bugs checklist

| # | Status | Reason |
|---|---|---|
| 1 | OK | Only `ctx.closes`, `ctx.positions`, `ctx.cash`, `bars` used (L30, L36, L43). |
| 2 | OK | `at="close"` on L42/L45; spec 3 and 5 say market-on-close. |
| 3 | OK | Daily bars; `t.date()` of the 15:00 CT label is the correct trading day for the ISO week (L22). |
| 4 | OK | `len(c) == n` checked (L32); short history gives SPY as the spec says. warmup_bars = 0 per spec. |
| 5 | OK | Window recomputed every signal bar. `closes` includes bar t, so c[-2]/c[0] = 21-day return ending t-1 (L32). |
| 6 | OK | The held symbol is re-evaluated on every weekly signal bar; exit = switch, as specified. No universe drop-out. |
| 7 | OK | MOC orders fill immediately inside `place()`; nothing is ever pending. |
| 8 | OK | One `ctx.close` per held symbol; no stops or targets. |
| 9 | N/A | No stop or target. |
| 10 | OK | Sized from cash after the sell; since the book is then flat, cash = equity. Whole shares, `qty > 0` (L43–44). |
| 11 | N/A | Long only. |
| 12 | N/A | ETFs only. |
| 13 | OK | Incomplete bars return early before any state change (L18–19); `prev_week` is not touched. |
| 14 | OK | Relative rule only (sign of a return). |
| 15 | OK | Daily data; UUP/EEM/SPY all start 2010-01-04, so the unseen test (Nov 2010) has enough history. |
| 16 | OK | No prints. |
| 17 | N/A here | For the runner to check on gauntlet output. |
| 18 | OK | MOC entry fills at the close it was sized on. 0.998 × (1 + 10 bps slip2) = 0.999 < 1, so exposure stays ≤ 100%. Trace: 99.82%. |
| 19 | N/A | No partial sells or adds (`wanted in held` → return, L37). |
| 20 | APPLIES (analyst) | A switch on the test's last bar makes a zero-length row (Entry Time == Exit Time, P&L ≈ −2×slip). See notes. |
| 21 | N/A | No overnight gap between sizing and fill. |
| 22 | N/A | One leg at a time. |
| 23 | N/A | No same-bar round trips except the #20 artefact. |
| 24 | N/A | ETFs only. |
| 25 | N/A | No hard-coded calendar. |

## Spec rules

| Rule | Status | Code |
|---|---|---|
| Symbols SPY, EEM, UUP; 1Day; warmup 0; UUP not traded | OK | L8–10; only SPY/EEM can be `wanted`. |
| Complete bars only, no state change otherwise | OK | L18–19 |
| Signal = first complete bar, or ISO (year, week) differs from previous complete bar | OK | L22–24 (`prev_week=None` at start). Week with Monday holiday: 2017-01-17 correctly signals. |
| c = closes(UUP, 23); m = c[-2]/c[0] − 1; EEM if m < 0, else SPY; short → SPY | OK | L29–33 (lookback 21 + 2 = 23). |
| Switch: sell all held, then buy floor(0.998 × cash / close) of wanted, cash after the sell; skip qty 0 | OK | L41–45. `int(x // y)` = floor for positive values. |
| Already held → nothing; max 1 position; no stop/target/ranking | OK | L36–38 |
| No extra rules | OK | None found. |

## Trade trace (hand-computed from data, 5 bps slippage)

1. 2017-01-03 (first complete bar, ISO 2017-W1): UUP 2016-11-30 → 2016-12-30 = +0.80% → SPY. Buy floor(0.998 × 100000 / 193.4877) = 515 SPY MOC, fill 193.5844.
2. 2017-01-09, 01-17 (Tue, MLK week): m = +1.66%, +0.15% → SPY already held → nothing.
3. 2017-01-23 (W4): m = −2.33% → EEM. `ctx.close` SPY MOC at 194.2694 × 0.9995 = 194.1723 → row SPY, P&L +302.73. Cash 100,302.73.
4. Same bar: buy floor(0.998 × 100302.73 / 30.0253) = 3333 EEM, fill 30.0403 (exposure 99.82%).
5. Weeks to 2017-02-21: m stays < 0 → hold EEM.
6. 2017-02-27: m = +1.24% → SPY. Sell 3333 EEM at 31.1626 × 0.9995 = 31.1470 → row EEM, P&L ≈ +3,688.65, then buy SPY.
7. 2017-03-20: m = −0.80% → switch back to EEM. Matches the code path exactly.

## Analyst notes

- One trades.csv row per holding period (SPY or EEM); no scaling, so Trades = switches (+ the end-of-test close).
- Gate 7: filter on `Symbols == EEM`.
- #20: if the final bar of any test is a switching signal bar, drop or flag the row with Entry Time == Exit Time (only that row; not the #23 case).
- The end-of-test row is a mark-to-market of the last open position, not a finished switch; take care if it is the "best trade" for gate 5.
- SPY rows hold the benchmark itself; per-row PF is mostly US drift (spec risk 3). The equity-curve gate (6) and gate 7 matter most.

VERDICT: PASS
