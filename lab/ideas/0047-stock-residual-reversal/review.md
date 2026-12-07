# Code review — 0047 stock residual reversal

Reviewed: `spec.md`, `strategy.py`, `lab/known_bugs.md` (1–22), FILL RULES and `Engine.run` in `tools/local_engine.py`.
Smoke checks run from a scratch folder through the engine API (no results/ written, no performance figures recorded).

## Universe / data load
- `symbols` = 102 unique: SPY + the 101 tickers of `lab/universes/sp100.txt` in file order with BK -> BNY (checked
  programmatically: exact match). `BK` is not in the list; `BNY` loads (`lab/data/1Day/BNY.csv`, first bar 2010-01-04).
- All 102 symbols load with bars (none empty). Late starters: META 2012-05-18, NOW 2012-06-29, ABBV 2013-01-02,
  UBER 2019-05-10, PLTR 2020-09-30, GEV 2024-03-27 (GEV never eligible before 2023). They become eligible only after 253
  bars that match SPY's dates (line 67), so no special handling is needed.

## Known-bugs checklist
| # | Status | Reason (lines) |
|---|---|---|
| 1 | OK | Only `ctx.history`/`bars` used (44, 57, 66); no file reads or globals with prices. |
| 2 | OK | All orders default next open (84, 96); spec 5 = next open. |
| 3 | OK | Daily bars only; month change from SPY bar dates (45). |
| 4 | OK | `len(spy) < n` guard (58); stocks require 253 dates equal to SPY's (67); `warmup_bars = 253` (31). Engine calls on_bar from SPY index 253, i.e. 254 bars available. |
| 5 | OK | Beta/residuals recomputed every signal from the 253 bars ending at t (`history` includes up to t only); nothing cached. Independent numpy OLS on 2017-01-03 gives the same 10 targets as the engine (UPS LMT SBUX CAT FDX LIN BNY GD CMCSA UNP). |
| 6 | OK | Exit logic is the monthly re-rank (spec): every held name is in `symbols`, re-scored each signal, and sold if not in target (81–84); ineligible = not in target = sold. Month skips (52) never occurred: 144/144 signal months 2011-01..2022-12 placed orders. |
| 7 | OK | Whole month skipped if any order pending (52); buys only for targets not held, max 10 (89–96). |
| 8 | OK | No second exits: month skipped while anything pends; `ctx.close` cancels. |
| 9 | N/A | No stops/targets. |
| 10 | OK | Sized from `portfolio_value` and close; whole shares, qty>0 only (93–96). |
| 11 | N/A | Long only. |
| 12 | OK | Fixed single-stock list; survivorship stated in spec 1/7 and file docstring. Skeptic must discount. |
| 13 | OK | `sym not in bars` skip (64) and date-equality check (67) handle missing/late symbols. |
| 14 | OK | Returns only, no price-level thresholds. |
| 15 | OK | Daily, Yahoo 2010+, daily gauntlet. |
| 16 | OK | No prints. |
| 17 | N/A | Engine-produced; runner checks. |
| 18 | OK | Buy budget = 0.88 x (cash + close value of positions sold this bar) (80–87), matches spec. Instrumented run 2010-11-01..2022-12-31: cash never negative (minimum about $10.9k), max gross exposure at close 0.898 of equity. |
| 19 | N/A | No partial sells or adds: held-and-in-target names untouched (90). One row per round trip. |
| 20 | N/A | No MOC orders. Orders placed on the last bar of a test are discarded by the engine (open positions close at last close as "end" rows). |
| 21 | OK | Checked on actual signal days 2011–2022 (above): 12% buffer + 8.8%-of-PV slot cap kept cash positive in every month, including March 2020. |
| 22 | N/A | Single-leg. |

## Spec rule by rule
| Rule | Status | Lines |
|---|---|---|
| No SPY bar -> nothing | OK | 40–41 |
| Signal: first call with SPY bar, then first SPY bar of a new month | OK | 44–48 (`started` set only after SPY present) |
| Skip month if pending or held stock has no bar | OK | 51–53 |
| Eligible: bar at t + last 253 dates equal SPY's | OK | 63–68 |
| OLS on 252 returns, residuals, score = sum last 21 / population sd; sd 0 ineligible | OK | 9–18 (`pstdev`, closed-form OLS), 69–71 |
| < 50 eligible -> skip | OK | 72–73 |
| Lowest first, ties alphabetical, first 10 | OK | 76 (tuple sort (score, sym)) |
| Sell held not in target; keep others; sells placed before buys | OK | 81–84 before 89–96; instrumented: in all 144 months every sell was placed before the first buy. (Engine fills per symbol in list order at the same open; with no cash check this has no effect on results.) |
| Sizing PV / P / S / qty / S -= | OK | 79–94, exact match |
| Max 10, no stop/target/trim | OK | |
| Parameters 21 / 252 / 10 | OK | 32 |

No missing, different or extra rules.

## Warm-up effect on the unseen period (note for runner/analyst, not a code bug)
SPY's data starts 2010-01-04, so with `warmup_bars = 253` the first on_bar call (and first signal) is **2011-01-04**.
The unseen test starts 2010-11-01 and the engine's equity/benchmark curve starts on that date, so the strategy sits in cash for
about 2 months (Nov–Dec 2010) while the SPY benchmark accrues. CAGR, BenchCAGR and BenchMaxDD for `unseen` cover 2010-11-01..2016-12-31.
This biases gates 6/7 slightly AGAINST the strategy (conservative). Analyst: state it; do not re-run with a different start
(that would be a new idea id). Build/delay1m are unaffected (signals on 2017-01-03 / 2017-02-01).

## Trace (2017-01-01..2017-06-30 scratch run)
1. Signal bar 2017-01-03 (first on_bar call of the test, SPY bar present); 98 stocks eligible.
2. CAT ranks among the 10 lowest scores (confirmed by an independent numpy OLS); not held -> buy.
3. Sizing: PV = 100,000, slot = 0.88 x 100,000 / 10 = 8,800; close_t = 75.9612 -> qty = floor(8,800 / 75.9612) = 115.
4. Fill 2017-01-04 open 76.3411 x 1.0005 slippage = 76.3793 (trades.csv Entry Price 76.3793, qty 115).
5. Next signal 2017-02-01 (first February SPY bar): CAT not in target -> `ctx.close` next open.
6. Exit fill 2017-02-02 open 77.2271 x 0.9995 = 77.1885 (Exit Price 77.1885).
7. P&L = (77.1885 − 76.3793) x 115 = 93.06 = recorded P&L; Fees 0. Correct.

## Notes for the analyst
- Expect one row per round trip; open positions at test end appear as end-of-test rows closed at the last close.
- Survivorship bias is severe for a loser-buying stock strategy (bug 12); gate 7 haircut already in the spec.

VERDICT: PASS
