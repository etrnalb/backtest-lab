# Review — 0052 stacked trend diversifiers

Reviewed: spec.md, strategy.py (61 lines), lab/known_bugs.md (#1–#24), FILL RULES + Engine/Ctx code in tools/local_engine.py.
Data: all 8 symbols (SPY, SSO, TLT, IEF, LQD, GLD, DBC, UUP) saved in lab/data/1Day, all start 2010-01-04 with identical row counts (4258).
Smoke test: `local_engine.py run ... --start 2017-01-01 --end 2017-06-30` with stdout to /dev/null: exit code 0, no stderr.
No performance numbers viewed; nothing from 2023 on was read.

## Known-bugs checklist

| # | Item | Status | Reason (lines) |
|---|---|---|---|
| 1 | Only ctx for data | OK | Only `ctx.history`, `ctx.positions/position/cash/portfolio_value`, `bars` (L26, 36, 44, 51, 53, 60). No file or global prices. |
| 2 | MOC only if spec says so | OK | Spec 3 and 5 say market-on-close; `at="close"` on L41, L55. |
| 3 | Bar timestamps | OK | Daily only; month and year logic uses the dates of SPY bars (L27, 30, 33). No clock-time rules. |
| 4 | Enough history / warmup | OK | `warmup_bars=201` (L14) gates on SPY (symbols[0]); L61 needs exactly 200 closes before t, otherwise not UP. |
| 5 | Window has no future bars, recomputed | OK | L60 keeps only `b.t < t`, so s = the symbol's bar before t (the 1-bar lag the spec asks for); recomputed on every signal bar, no caching. |
| 6 | Every position has live exit logic | OK | Diversifiers are checked on every signal bar (L39–41, monthly as the spec says); every holding, SSO included, is sold at each annual reset. A position is only skipped when its symbol has no bar at t, as the spec requires, and it is checked again next month. |
| 7 | Count pending buys | N/A | MOC orders fill at once (engine `place` → `fill`). There are never pending orders, and the 7 possible symbols are fixed (SSO + 6). |
| 8 | Double exits | N/A | Exits are MOC and fill at once; `ctx.close` cancels any orders. |
| 9 | Stop/target OCO | N/A | No stops or targets. |
| 10 | Sizing / ≤100% | OK | Targets come from `portfolio_value` after the sells (L44). Sizes use the close at t, whole shares, `qty>0` (L53–54). Planned total is 0.50 + 6×0.081 = 98.6%. |
| 11 | Reversals | N/A | Long only; positions are always fully closed. |
| 12 | Survivorship (single stocks) | N/A | ETFs only. The spec admits the asset list was picked with hindsight (spec 7). |
| 13 | Symbols missing from bars | OK | L21 (SPY), L40 and L51 (`sym in bars`). L60–61 handle missing history (an empty list means not UP). |
| 14 | Absolute price levels | OK | Rules are relative (close vs its own 200-day average). |
| 15 | Matching gauntlet periods | OK | Daily strategy uses the daily gauntlet. The unseen test's first call (2010-11-01) is about bar 209, so all symbols have 200+ prior closes. |
| 16 | No printing | OK | No prints. |
| 17 | Params line | OK | Engine `run_one` writes dates, slippage and strict into Params. |
| 18 | Engine never checks cash | OK | MOC fills at the close used for sizing, and every buy is capped at 0.998 × current cash (re-read after each fill, L53). Fill = qty·c·(1+slip) ≤ 0.998·cash·1.001 < cash at both 5 and 10 bps. Long only, so exposure can't go above 100%. |
| 19 | Scaled positions | N/A | No adds or partial sells: buys happen only when the symbol isn't held (L51), and exits are full closes. Each row is one full round trip. See analyst notes on reset rows. |
| 20 | MOC buy on last bar | OK (watch) | Standard test ends (2016-12-30, 2022-12-30) are not month-start signal bars, so no zero-length rows are expected. If a custom end date lands on a signal bar, drop the rows where Entry Time == Exit Time. |
| 21 | % buffer vs gap | N/A | No overnight gap: sized and filled at the same close. |
| 22 | Multi-leg rows | APPLIES (analyst note) | Portfolio of up to 7 legs, one row per leg. See analyst notes. |
| 23 | Same-bar round trips | N/A | Positions are held for months; any Entry Time == Exit Time row would be the #20 artefact only. |
| 24 | Spin-off artifacts | OK | ETFs only. Pre-2023 scan for daily moves over 12%: none in SPY or the 6 diversifiers. SSO has 8 (2011-08-05 and March–April 2020), all real 2× SPY moves. |

## Spec vs code, rule by rule

| Spec rule | Code | Status |
|---|---|---|
| Symbols and order SPY, SSO, TLT, IEF, LQD, GLD, DBC, UUP; 1Day; warmup 201 | L8, L12–14 | OK |
| Act only on SPY bars | L21 | OK |
| Signal = first call, or SPY month differs from the previous SPY bar | L24–31 (`history("SPY",2)[0]` = previous SPY bar) | OK |
| UP: close_s > SMA200 ending at s (s = symbol's previous bar; needs 200 closes) | L57–61 | OK |
| Reset = first call, or first signal bar of a new year → sell all, buy SSO, then UP diversifiers | L33, L39–41, L46–55 (after the sells nothing is held, so everything is bought fresh) | OK |
| Other signal bars: sell held diversifiers that are not UP; buy UP ones not held; SSO only if not held | L40, L51 | OK |
| Targets 0.50 / 0.081 × portfolio_value after the sells | L44–47 | OK |
| qty = floor(max(0, min(target, 0.998·cash)) / close_t); order SSO, then list order; qty 0 = no order | L46–55 (`up` keeps DIVERSIFIERS order) | OK |
| Max 7 positions; no stops or resizing | Fixed list of 7 tradeable symbols; SPY never bought; no resizing code | OK |
| Orders only for symbols with a bar at t | L40, L51 | OK |

No missing, changed or extra rules found. `started` is a class attribute that is set on the instance, and the engine builds a new Strategy for every test, so state does not leak between gauntlet tests.

## Trade trace (hand-computed from the saved daily data, 2017 H1 window)

1. 2017-01-03 is the first call, so it is a reset bar. Nothing is held, value = 100,000. Trend check on s = 2016-12-30: TLT, IEF, LQD and GLD are below their SMA200; DBC (13.392 vs 12.445) and UUP (22.105 vs 20.885) are UP.
2. SSO: floor(50,000 / 9.1720) = 5451 shares, MOC fill 9.1720 × 1.0005 = 9.1766 (≈50,022). Cash left ≈ 49,978.
3. DBC: target 8,100 < 0.998 × cash, so floor(8,100 / 13.2311) = 612 shares, MOC fill 13.2311 × 1.0005 = 13.2377. UUP is bought the same way next.
4. The signal bars 02-01, 03-01 and 04-03 still show DBC as UP, so nothing happens (held, no resizing).
5. 2017-05-01 signal bar (s = 2017-04-28): DBC and UUP are no longer UP, so both get a "trend exit" MOC. DBC fills at 12.5378 × 0.9995 = 12.5315. GLD and LQD turn UP and are bought at 0.081 × the value after the sells.
6. Expected DBC row: Entry 2017-01-03T15:00-06:00, Exit 2017-05-01T15:00-05:00, qty 612, Entry 13.2377, Exit 12.5315, P&L ≈ (12.5315 − 13.2377) × 612 = −432.19, Fees 0.
7. 2017-06-01: IEF and TLT turn UP and are bought. SSO stays untouched until the 2018-01-02 reset.

Limitation: I wanted to confirm this trace against the engine's own fills with a small script in the scratchpad that imports the engine and logs fills. The permission system denied it, and I did not work around that. `run` does not write trades.csv, so the trace above is hand-computed from lab/data, following the code paths line by line. The smoke run finished without errors.

## Notes for the analyst / skeptic

- **#22 multi-leg:** each leg (SSO + up to 6 diversifiers) is its own row. Per-row PF, win rate and Trades count describe legs, not a strategy decision. Weight the equity-curve gates most (6 vs SPY CAGR/MaxDD, 8 MaxDDPct).
- **Annual reset rows:** every January, all holdings are sold and bought back at the same close, including SSO and any diversifier that is still UP. Those rows are year-end marks, not exits, and they inflate Trades and PF (spec 7 admits this). Count them separately: a row tagged as a reset exit is one whose Exit Time is the first bar of January and where the same symbol has a new Entry Time at that same bar.
- **Gate 5 (without best trade):** the best row will very likely be a yearly SSO mark (for example 2017, 2019 or 2021). Dropping it removes a year of levered beta, not a lucky trade. Report which row was dropped.
- **Gate 7 (sleeve rows, symbol ≠ SSO):** this is the real test of the idea's thesis, which is whether the trend-filtered diversifiers add anything. Many sleeve rows are also reset marks, so report the sleeve PF with and without the January reset rows.
- **#20:** the standard test ends are not signal bars, so no rows with Entry Time == Exit Time are expected. If any appear, drop them and say so.
- **Data:** the SSO moves over 12% in 2011 and 2020 are real. DBC and UUP are futures funds whose roll costs are inside the price. LQD and UUP history starts 2010-01-04, the same as the others.
- **SSO drift:** SSO is resized only at the annual reset, so its weight can drift well above 50% within a year (cash caps buys, so exposure still never exceeds 100%). This is in the spec, not a bug, but it affects MaxDD in 2020 and 2022.
- **Independence:** this idea shares its SSO core with 0051, so the journal should not count them as independent tries.

VERDICT: PASS
