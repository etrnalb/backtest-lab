# Review 0057 — rate-regime sector rotation

Reviewed: spec.md, strategy.py (60 lines), lab/known_bugs.md (#1–#24), FILL RULES + Engine/Ctx code in tools/local_engine.py.
Smoke test: `run --start 2017-01-01 --end 2017-06-30`, stdout to /dev/null, exit 0 (no exception). `run` writes no trades.csv,
so the trace below was done by hand from lab/data/1Day CSVs (pre-2023 only). No performance numbers were viewed.

## Known-bugs checklist

| # | Item | Status | Reason (lines) |
|---|---|---|---|
| 1 | Data only via ctx | OK | Only `ctx.history`/`ctx.closes`/`bars` used (L27, L32, L38, L56); no file reads or globals with prices. |
| 2 | `at="close"` only if spec says MOC | OK | Spec 3 and 5 say all orders market-on-close; `fill="close"` (L17) used by close/buy (L52, L59). |
| 3 | Bar time labels | OK | Daily only; month test uses SPY bar dates (L33), unaffected by the 15:00 CT label. |
| 4 | Enough history / warmup | OK | `n=65` closes, checked `len(ief) < n` (L38–40); warmup_bars = 65 (L16) matches spec. |
| 5 | Window has no future bars, recomputed | OK | `ctx.closes` ends at t; `ief[-2]` = s = t-1, `ief[0]` = s-63 (L41), recomputed on every signal bar. |
| 6 | Live exit logic for every position | OK | Spec has no stop; every held position is re-evaluated each month-start signal bar (L42–52), and all holdings are sold on every trade (L51). Nothing can be orphaned: the universe is fixed. |
| 7 | Pending buys before opening slots | OK | MOC fills are immediate (engine `place` → `fill`), so there are never pending orders; at most 4 buys after selling everything. |
| 8 | Double exits | OK | No pending orders exist; `ctx.close` cancels anyway. |
| 9 | Stop/target OCO | N/A | No stops or targets (spec). |
| 10 | Sizing | OK | 0.25 × portfolio_value after sells, current close, floor, `qty > 0` (L54–58); 4 × 25% ≤ 100%. |
| 11 | Reversals | N/A | Long only. |
| 12 | Single-stock survivorship | N/A | ETFs only. |
| 13 | Missing bars / late ETFs | OK | L27 skips any bar where a symbol is missing; all 10 ETFs have bars from 2010-01-04. |
| 14 | Absolute price thresholds | OK | Only a relative IEF return. (Note: Yahoo series are split-adjusted, e.g. XLK ~22 in 2017; irrelevant to relative rules.) |
| 15 | Data/gauntlet periods | OK | Daily, uses daily gauntlet (unseen from 2010-11, warmup 65 bars is covered). |
| 16 | No prints | OK | None. |
| 17 | Params line in stats.json | OK (verify after run) | Engine builds it with dates + slippage; `run` writes no stats.json, so backtest-runner must confirm in results/*/stats.json. |
| 18 | Engine never checks cash | OK | Sells fill first at the same close, then each buy fills immediately and is capped at 0.998 × current cash (L57). Fill cost ≤ 0.998 × 1.001 × cash < cash even at slip2, so cash cannot go negative. |
| 19 | Scaled positions | N/A | No partial sells or adds: every trade sells all, then opens fresh positions. |
| 20 | MOC buy on last test bar | N/A for gauntlet | Buys happen only on a month's first bar; build/unseen end 2022-12-30 / 2016-12-30, not first-of-month bars. (See analyst notes for end-of-test rows.) |
| 21 | % buffer is not a cash cap | N/A | Sizing and fill are the same close; no overnight gap. |
| 22 | Multi-leg rows | APPLIES (analyst note) | Each rotation produces 4 rows (one per ETF) sharing Entry/Exit Time. Not a code bug. |
| 23 | Same-bar round trips | N/A | Holdings last at least one month; the only Entry==Exit rows could be the #20 artefact (not expected). |
| 24 | Spin-off/fake jumps | OK | Scanned all 10 symbols 2010–2022 for |daily return| > 15%: only XLE 2020-03-09 (−20.1%) and 2020-03-24 (+16.0%), both real (oil crash). |

## Spec rule by rule

| Spec rule | Code | Status |
|---|---|---|
| Symbols order SPY, IEF, XLF, XLE, XLI, XLB, XLK, XLV, XLP, XLU; daily; warmup 65 | L9–16 | OK |
| Act only when all 10 symbols have a bar | L27 | OK |
| Signal bar = first call, or SPY month differs from previous SPY bar | L31–34 (`history("SPY",2)` = [prev, t]) | OK |
| s = t-1; m = IEF close_s / close_(s-63) − 1 | L37–41 | OK (verified: 65 closes → index 0 is s-63) |
| m < 0 → XLF, XLE, XLI, XLB; m ≥ 0 → XLK, XLV, XLP, XLU | L9–10, L42 | OK |
| Trade only on first call / basket change / first signal bar of a new year | L45–48 (`signal_year` updated on every signal bar) | OK |
| Sell all, then buy in listed order, target 0.25 × PV after sells, qty = floor(max(0,min(target,0.998·cash))/close_t) | L51–59 | OK, exact formula |
| Max 4 positions, no stops/targets/resizing, matching signals ignored | L47–48 | OK |
| All orders MOC | L17, L52, L59 | OK |

No missing, different or extra rules. Edge case noted, harmless: if the very first call returned early (it cannot with warmup 65), the next bar would be treated as the "first call"; consistent with the spec's intent.

## Trade trace (build start, by hand from saved data)

1. 2017-01-03 (first call, all 10 bars present): s = 2016-12-30, IEF 82.8145 / 87.886 (2016-09-30, s-63) − 1 = −5.77% → RISING_RATES.
2. Orders: 4 MOC buys at the 2017-01-03 close. XLF: target 0.25 × 100,000 = 25,000; qty = floor(25,000 / 19.6504) = 1272; fill 19.6504 × 1.0005 = 19.6602.
3. 2017-02-01: m = −4.05%, same basket, not a new year → ignored (correct).
4. 2017-03-01: s = 2017-02-28, m = +0.71% → FALLING_RATES ≠ held → `ctx.close` XLF at the 2017-03-01 close 21.0964 × 0.9995 = 21.0859.
5. Recorded row: Entry 2017-01-03 15:00 CT, Exit 2017-03-01 15:00 CT, qty 1272, P&L = (21.0859 − 19.6602) × 1272 ≈ +1813.5, Fees 0 (slippage is in the prices).
6. Same bar, after the sells: target = 0.25 × PV (all cash), buys XLK (close 24.072), XLV, XLP, XLU at the close.
7. 2017-04-03 .. 06-01: m = +1.33%, +2.24%, +2.74% → same basket, ignored. Positions still open at 2017-06-30 are closed by the engine at the last close.

## Analyst notes

- **#22 multi-leg:** every rotation books 4 rows (one per ETF) sharing Entry Time and Exit Time. Trades, per-row PF, win rate
  and "without best trade" (gate 5) measure single legs. Gate 5 is pre-registered as "drop the one row", so apply it as written,
  but ALSO report the package version (sum P&L − Fees grouped by Entry Time) and say which one drives the verdict. Gate 6
  (equity-curve CAGR/MaxDD vs SPY) carries the weight, as the spec itself says.
- **Annual rebalance rows:** each January the strategy sells and rebuys the same basket at the same close. These rows are forced
  realizations of a continuing holding (calendar-year marks), not decisions; they cost 2× slippage each. Expect at least 4 such
  rows a year; PF and trade count include them.
- **End-of-test rows:** the 4 holdings open on the last bar are closed by the engine at the last close (mark-to-market, Entry ≠ Exit).
  These are not strategy exits; flag them, and note whether the "best trade" removed in gate 5 is one of them.
- **No #20 artefact expected:** rows with Entry Time == Exit Time should not occur in build/unseen/slip2/strict/delay1m. If any
  appear, report them: that would mean a buy on the final bar.
- **Always invested:** TimeInvested should be ~100%; low exposure would mean something is wrong.
- **Hindsight:** the baskets were chosen knowing 2022 (spec section 1). The skeptic should check results with 2022 removed.
- delay1m starts 2017-02-01; its first call trades immediately (first-call rule), as intended.

VERDICT: PASS
