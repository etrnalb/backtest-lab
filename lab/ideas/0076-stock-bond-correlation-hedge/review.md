# 0076 review — stock-bond correlation hedge

Files reviewed: spec.md, strategy.py (85 lines), lab/known_bugs.md #1-28, FILL RULES in tools/local_engine.py
(and `Ctx.close/history/cash`, `Engine.place/fill/run`).

## Known-bugs checklist

| # | Status | Reason (strategy.py lines) |
|---|---|---|
| 1 | OK | Only `ctx.history`, `bars`, `ctx.cash/portfolio_value/position(s)` used (L43, 61-84). No file/global data. |
| 2 | OK | All orders `at="close"` (params L22, used L62/66/70/78/84); spec 3 and 5 require market-on-close. |
| 3 | OK | Daily bars, labelled 3:00 pm CT by the engine; only the month/date of `t` is used (L34, 59). |
| 4 | OK | Needs 128 bars, `len < n` → return (L42-45). warmup_bars = 0 per spec 2. Data starts 2010-01-04, so it is valid from about July 2010; the first signal bar of every gauntlet test (earliest 2010-11-01, index 209) is valid. |
| 5 | OK | Window recomputed on every signal bar; current bar dropped (`[:-1]`, L48-49) → 127 closes → 126 returns (L50-51). I recomputed it with numpy: corr on 2017-01-03 = -0.0161, 2017-04-03 = -0.245, 2010-11-01 = -0.671; strategy regimes match (NEG). |
| 6 | OK | Positions change only on signal bars, and the spec says so: no stop or target, TLT leaves only on NEG→POS or a reset, SPY only on a reset. Both are checked every month. |
| 7 | OK / N/A | MOC orders fill immediately inside `place()`, so nothing is ever pending. Max 2 symbols by construction. |
| 8 | N/A | No stops or targets. `ctx.close` cancels any pending order (there are none). |
| 9 | N/A | No stop/target pair. |
| 10 | OK | Reset: 0.70·0.998·V + 0.30·0.998·V = 0.998·V at close·(1+slip). With slip 10 bps that is 0.999·V ≤ V. POS→NEG: min(0.30·PV, 0.998·cash)·1.001 < cash. Whole shares, qty>0 checked. Measured 2017 H1: min cash $225 (5 bps), $175 (10 bps), max exposure 99.79% / 99.83%. |
| 11 | N/A | Long only. |
| 12 | N/A | ETFs only. |
| 13 | OK | SPY/TLT both exist from 2010. Incomplete bars → return (L32-33). |
| 14 | OK | Only returns and correlation; no price levels. |
| 15 | OK | Daily idea, daily gauntlet periods (build 2017-22, unseen 2010-11..2016). |
| 16 | OK | No prints. |
| 17 | OK (runner) | Engine-written; runner to confirm Params line in stats.json. |
| 18 | OK | MOC: sells fill before `V = ctx.cash` is read (L61-63), and buys fill at the same close used for sizing. No gap exposure. Cash never went negative in the smoke run. |
| 19 | NOTE for analyst | No partial sells. But every quarterly reset sells and re-buys SPY (and TLT), so trades.csv rows are calendar-quarter holding legs (often ended by a reset, not a decision). Trades counts legs, not decisions. |
| 20 | OK | No test ends on a signal bar: build/strict/slip2/delay1m end 2022-12-30, unseen 2016-12-30, holdout end 2026-12-31 (last Dec trading day). Not the first bar of a month. |
| 21 | OK | Buffer only has to cover slippage (no overnight gap with MOC sizing at the fill bar's close); 0.998 covers 10 bps. |
| 22 | NOTE for analyst | Two legs per reset share an `Entry Time`. Per-row PF, win rate and "without best trade" measure single legs (the best row is usually a quarterly SPY leg). Judge on packages (sum P&L − Fees by Entry Time) and on the equity-curve gates 6-8. |
| 23 | N/A | No same-bar round trips (except a #20-style end bar, which does not occur). |
| 24 | N/A | No single stocks. Both are ETFs. |
| 25 | N/A | No hard-coded calendar. Quarter months come from `t.month`. |
| 26 | N/A | No volume. |
| 27 | N/A | No dollar volume. Adjusted closes are correct for return correlation. |
| 28 | N/A | No high/low ranges. |

## Spec rule by rule

| Spec rule | Code | Status |
|---|---|---|
| Symbols SPY, TLT; 1Day; warmup 0 | L19-21 | OK |
| Act only on complete bars | L32-33; `prev_month` updated only on complete bars (L37) | OK |
| Signal bar = first complete bar of test, or month ≠ previous complete bar's month | L34-39 | OK |
| h = history(128), valid only with 128; drop current; 126 returns; Pearson | L42-53 (population Pearson; n-normalisation cancels) | OK |
| Invalid → do nothing | L44-45, 53-54 return before any order | OK |
| NEG if corr < 0 else POS | L55 | OK |
| Full reset on first signal bar of test + Jan/Apr/Jul/Oct signal bars: sell all, V = cash after sells, SPY floor(0.70·0.998·V/close), TLT floor(0.30·0.998·V/close) if NEG | L59-71 | OK (delay1m starts 2017-02-01: the first-of-test reset fires in a non-quarter month, as the spec says) |
| Other signal bars, only on regime change vs previous signal bar: NEG→POS sell all TLT; POS→NEG buy floor(min(0.30·PV, 0.998·cash)/close) | L74-84 | OK |
| No other trading, max 2 positions, no stop/target | nothing else | OK |
| Gate 7 CM benchmark (standalone script) | not part of strategy.py | Not reviewed here: whoever writes the CM script must follow spec 6.7 exactly. |

### Adjudication of the coder's ambiguities

1. **First reset is held until the first VALID signal bar (`did_first_reset`, L27/59).** The literal reading is "the first signal bar is invalid → do nothing, and no first reset". The coder's reading is the only one that does not leave 30-100% of the book in cash until the next quarter month. It does not matter in practice: the first signal bar of every gauntlet test, including holdout and delay1m, has ≥128 bars. Accepted.
2. **`prev_regime` is updated only on valid signal bars (L56).** "Regime at the previous signal bar" has no meaning when that bar is invalid, so using the last valid regime is the natural reading. It cannot be reached here: once valid, history only grows, and alignment never fails (see 3). Accepted.
3. **Misaligned timestamps → invalid (L46).** This is technically a rule the spec does not have. I checked lab/data/1Day: SPY and TLT have identical date sets (4257 bars each, 2010-01-04..2026-12-04, 0 mismatches), so the guard never fires and does not change behaviour. Accepted. Optional improvement for later versions: `raise` instead of `return`, so it fails loudly.
4. **Reset takes precedence over regime change (return at L71).** The spec says "Other signal bars ..." for the switch rule, so reset bars are excluded by the spec itself. The reset already sets TLT according to the current regime, and `prev_regime` is still updated on reset bars (L56, before the branch), which is what "regime at the previous signal bar" requires. Correct per spec.

Redundant but harmless: `ctx.position("TLT") == 0` guard (L80) and `if ctx.position("TLT")` (L77). TLT is held exactly when the last regime was NEG, so neither guard can change an outcome.

## Trade trace (2017-01-01..2017-06-30, 5 bps; trades inspected, no performance numbers)

1. 2017-01-03 (first complete bar, so a signal bar and the first-of-test reset). History is the 128 bars to 2017-01-03; the current bar is dropped, so returns use closes through 2016-12-30. corr = -0.0161 → NEG.
2. Nothing held, so no sells. V = cash = 100000. SPY close 193.4877 → qty floor(69860/193.4877) = 361. TLT close 89.9875 → floor(29940/89.9875) = 332.
3. Both fill at="close" on 2017-01-03: SPY 193.5844, TLT 90.0325 (close +5 bps). Cash left $225.23.
4. 2017-02-01 and 2017-03-01: signal bars, regime NEG = previous → no orders (positions unchanged in the log).
5. 2017-04-03 (April, so a reset). corr = -0.245 (NEG). Sell 361 SPY @ 202.9332 and 332 TLT @ 92.0373 (close −5 bps), then rebuy SPY 357 @ 203.1362 and TLT 338 @ 92.1293 from the new V.
6. trades.csv rows: SPY 2017-01-03 → 2017-04-03, 361 sh, P&L 3374.89 = (202.9332−193.5844)·361. TLT 332 sh, P&L 665.58 = (92.0373−90.0325)·332. Both check out.
7. The 2017-04-03 legs are closed by the engine at the last bar, 2017-06-30 (end of test). That makes 4 rows in H1, consistent with the coder's 8 rows for full-year 2017.

## Notes for the runner and analyst
- `strict` will give the same result as `build`: strict_fills only affects limit orders, and this strategy has none. Gate 4 is then informative only through `delay1m`.
- Use #19/#22. Rows are quarterly legs, and each reset also books a forced SPY sell-and-rebuy. Judge on packages by Entry Time and on equity-curve gates 6-8. "Without best trade" removes one quarterly SPY leg, not an edge.
- Gate 7 needs a separate CM script written to spec 6.7. It is not covered by this review.
- The 2017-01-03 regime (corr -0.016) sits right at the threshold. Skeptic may want to check how often |corr| < 0.05 at signal bars.

No PROBLEM found.

VERDICT: PASS
