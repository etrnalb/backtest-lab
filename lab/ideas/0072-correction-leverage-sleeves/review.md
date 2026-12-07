# Review — 0072 correction-leverage-sleeves

Reviewed: spec.md, strategy.py, lab/known_bugs.md (1-27), FILL RULES and Engine.place/fill/run in tools/local_engine.py.

## Known bugs checklist

| # | Result | Reason (lines) |
|---|---|---|
| 1 | OK | Uses only `ctx.closes`, `ctx.positions`, `ctx.cash`, `bars` (L22-62). |
| 2 | OK | Every order is `at="close"` (L43, 48, 58, 62). The spec requires market-on-close. |
| 3 | OK | Daily bars are labelled 15:00 CT. No clock-time rules. |
| 4 | OK | L27-29: needs 253 closes, otherwise `continue`. History only grows, so a sleeve with short history has never left NORMAL. This matches "state stays NORMAL". warmup_bars=0 as the spec says. |
| 5 | OK | L27-31: the window is rebuilt every bar from `ctx.closes`. L30 drops the current close. dd = prior[-1]/max(prior)-1 over 252 closes. Thresholds `<= -0.10` and `>= -0.02` (L32-35). |
| 6 | OK | Every complete bar, every sleeve's held symbol is compared with its wanted symbol (L52-62). Reset bars sell everything (L42-43). Incomplete bars do nothing, as the spec says, and none occur before 2023 (see Data). |
| 7 | OK | MOC orders fill inside `place()` right away. No pending orders exist. Max 5 positions: one per sleeve, and both legs of a sleeve are never held at the same time. |
| 8 | OK | There are no pending orders. `ctx.close` cancels orders before selling. |
| 9 | N/A | No stop or target orders. |
| 10/18 | OK | Reset: cost <= 0.998*(1+slip)*cash/5 per sleeve, so 99.85% of cash at 5 bps and 99.90% at 10 bps. Switch: cost <= 0.998*(1+slip)*P < P (L57-60). Cash after a sell is >= P, so min(P, cash) = P. Cash never goes below 0 and exposure never exceeds 100%, at either 5 or 10 bps. Python evaluates L60 as `(0.998*min(...)) // close`, which is correct. |
| 11 | N/A | Long only. |
| 12 | N/A | All 10 symbols are ETFs. |
| 13 | OK | L22 returns early if any symbol is missing. All 10 symbols have bars from 2010-01-04. |
| 14 | OK | Only relative drawdown thresholds. |
| 15 | OK | Daily data, daily gauntlet periods. |
| 16 | OK | No prints. |
| 17 | N/A here | The runner must check `Params` in stats.json. |
| 19 | NOTE | There are no partial sells, so every row is a full round trip. But the annual reset forces 5 calendar round trips a year. Most rows are a year of 1x drift, so Trades, PF and "without best trade" (gate 5) mostly measure index drift. The best row is likely a reset row such as QQQ 2019/2021. Judge the idea on gates 6-8. |
| 20/22 | NOTE | A switch on a test's final bar (2016-12-30 or 2022-12-30) would create a zero-length row (Entry Time == Exit Time). Drop or flag only rows on the final bar. Rows are per sleeve: each reset makes 5 correlated rows that share one Entry Time. |
| 21 | N/A | Orders are sized and filled at the same close, so there is no overnight gap. |
| 23 | N/A | No same-bar round trips except the #20 artefact. |
| 24 | OK | Split and spin-off scan, below: no artifacts. |
| 25 | N/A | No hard-coded calendar. Year detection uses `t.year`. |
| 26/27 | N/A | Volume is not used. |

## Spec rule by rule

| Spec rule | Result | Lines |
|---|---|---|
| Symbols order, 1Day, warmup 0, sleeves | OK | L6, L10-12 |
| Complete bars only, otherwise no state change | OK | L22-23 (returns before the state update) |
| State update first, from the 1x ETF, 253 closes with the current one dropped, skipped on short history | OK | L26-35 |
| Wanted: NORMAL -> 1x, DIP -> 2x | OK | L37 |
| Reset on the first complete bar of the test and of each calendar year, after the state update | OK | L39-41. `last_year` starts as None, so the delay1m start (2017-02-01) also resets. `last_year` changes only on complete bars. |
| Reset: sell all, then B = 0.998*cash/5 measured once, buy floor(B/close) per sleeve in order | OK | L42-48. Sells fill at once (MOC), so cash already includes them. |
| No switch logic on reset bars | OK | L49 `return` |
| Switch: cash_before, sell, P = proceeds, buy floor(0.998*min(P,cash)/close) | OK | L57-62 |
| Held-symbol detection | OK | L52-55: snapshot taken once; sleeves use disjoint symbols, so later switches don't change it. 1x is checked first, and both legs are never held at once. |
| Sleeve holding nothing waits for reset; skip qty = 0 | OK | L55, L47/L61 |
| No other trades | OK | |

No missing rules, no changed rules, no extra rules.

## Data checks (rows dated 2022-12-31 or earlier only)

- All 10 symbols run from 2010-01-04 to 2022-12-30 with 3272 bars each. No date is missing compared with SPY, and none has extra dates. So every bar before 2023 is complete.
- Split scan on SSO, QLD, UWM, MVV, DDM. Checks: |close-to-close| > 25%, |open gap| > 25%, and |r_2x - 2*r_1x| > 3%.
  - Only real moves appear: UWM -26.6% and MVV -29.1% on 2020-03-16, both consistent with 2x their index.
  - DDM tracked oddly on 2020-03-16/17: -23.2% then +7.6%, against DIA -12.8% then +5.4%. The 2-day total of -17.3% matches 2x daily compounding (-17.5%). This is a stale or illiquid closing print, not a split.
  - No split-adjustment artifacts.

## Smoke test

`run` was used for 2017-01-01..2017-06-30 at 5 bps and 2010-11-01..2011-03-31 at 10 bps (short-history path), with stdout discarded. Both exited with rc=0 and no errors. `run` does not write trades.csv, so the trace below was worked out by hand from lab/data.

## Trade trace (SPY sleeve, build)

1. 2017-01-03 15:00 CT is the first complete bar. The state update uses SPY's 252 prior closes (history from 2010): dd is near 0, so the state is NORMAL and the wanted symbol is SPY.
2. `last_year` is None, so a reset runs. There is nothing to sell, cash = 100000, and B = 0.998*100000/5 = 19960.
3. qty = 19960 // 193.4877 = 103. The MOC fill is at 193.4877*1.0005 = 193.5844, a cost of 19939.2.
4. SPY never closed 10% below its 252-day high in 2017, so the sleeve stays NORMAL and no switch happens.
5. 2018-01-02 is the first complete bar of 2018. The reset sells at 235.3698*0.9995 = 235.2521.
6. The row is Entry 2017-01-03, Exit 2018-01-02, 103 shares, P&L = (235.2521-193.5844)*103 = +4291.77, Fees 0. Proceeds go into cash, and B is recomputed from the total cash.

## Analyst / skeptic notes

- **Gate 7 (CM):** compute f_k from the 2x symbol's rows using Entry date <= d < Exit date. Reset rows split a year-end-spanning DIP hold into back-to-back rows (exit and entry on the same date), so coverage stays continuous. A zero-length final-bar row (#20) adds no days, which is correct. Use SPY's dates inside each period, with rows after 2022-12-31 deleted as the spec says.
- **Gate 8:** MaxDDPct and BenchMaxDD are on the same per-bar close basis in the engine. Compare them per period.
- **Gate 5 (#19):** the best row is probably an annual 1x reset row, not a DIP episode. Count episodes instead (spec section 7).
- Unseen starts 2010-11-01 with only about 210 bars of history. All sleeves are forced NORMAL until about early January 2011 (253 closes). They reset on 2010-11-01 and again on the first bar of 2011.
- DDM's March 2020 closing prints are noisy. Its fills are realistic MOC-quality at best.

VERDICT: PASS
