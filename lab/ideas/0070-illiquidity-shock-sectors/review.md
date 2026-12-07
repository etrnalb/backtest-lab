# Review 0070 (round 2) — illiquidity shock sectors, amended spec (SMH dropped, 13 sectors)

The round-1 FAIL was the SMH volume break (known_bugs #26). It is fixed: SMH has been removed from `symbols` (l.11) and from the docstring (l.2-3).
The sector list is `symbols[1:]`, which is the 13 ETFs in spec order (l.33). "All valid" is checked against those 13 (l.55). The code matches the
amended spec rule by rule. No PROBLEM.

## Volume step-change scan (#26). Data: lab/data/1Day, rows ≤ 2022-12-31. Dollar volume = c·v. Compared the median of the 60 days before each date with the median of the 60 days from that date on.
| Sym | Largest step | Where | >3x? |
|---|---|---|---|
| SPY | 2.91x up | 2020-01/04 (COVID) | no |
| XLK 2.38, XLF 1.90, XLE 2.66, XLV 2.41, XLI 2.01, XLY 2.37, XLP 2.28, XLU 1.97, XLB 2.25, KRE 2.24, XHB 2.27, IYT 2.73 | | market events (2014 oil, 2018-Q4, 2020) | no |
| XBI | 4.21x up | 2011-03-28 | **yes, real** |

XBI: the monthly median dollar volume was $11-18M in early 2010, fell to $3-4M in 2011-01..03, then rose back to $11-15M from 2011-04 on.
This is a round trip to its earlier level, not a one-way break. Prices are continuous (no daily move > 2.5% in Mar-Apr 2011) and there was no
split or conversion. It is a real volume trough, so OK. The skeptic should know it pushes XBI's score down through about 2012-03.
All 14 symbols start on 2010-01-04, have no zero-volume days, and no dates missing vs SPY through 2022.

## Known-bugs checklist
| # | Status | Reason |
|---|---|---|
| 1 | OK | Uses only `ctx.history`, `ctx.cash`, `ctx.positions` and `bars` (l.36, 61, 76, 78). |
| 2 | OK | `at="close"` (l.66, 71, 80), and the spec says MOC. |
| 3 | OK | Daily bars. The month is taken from `t` (l.25). |
| 4 | OK | l.36-38 require all 254 bars. warmup_bars=0 per spec. |
| 5 | OK | l.39 drops the current bar. Recomputed on every signal, no caching. |
| 6 | OK | Every holding is re-checked on every signal bar (l.65-71). Rotation is the only exit (spec: no stop). |
| 7 | OK | MOC fills are immediate, so there are no pending orders. to_buy excludes held symbols (l.72). Max 4 positions, or 1 in the fallback. |
| 8 | N/A | No stop or limit orders. |
| 9 | N/A | No stop or target. |
| 10 | OK | Whole shares, qty > 0 (l.78-79). Sizing from cash is deliberate and per spec. |
| 11 | N/A | Long only. |
| 12 | OK | ETF list. |
| 13 | OK | An incomplete bar returns before any state changes (l.23-24). No gaps in the data. |
| 14 | OK | No price thresholds. c·v is split-invariant. |
| 15 | OK | Daily strategy with daily periods. |
| 16 | OK | No prints. |
| 17 | OK | Engine-side. The runner must confirm. |
| 18 | OK | Each buy is at most 0.998·cash/n·(1+slip), so cash stays > 0 at 5 and 10 bps. |
| 19 | N/A | No partial sells or adds. |
| 20 | OK* | The build, unseen, slip2, strict and delay1m tests end on non-signal bars. *Holdout: if its last bar is the first trading day of a month, drop the Entry==Exit rows.* |
| 21 | OK | Sizing and the fill use the same close, so there is no gap risk. |
| 22 | N/A | Not hedged. |
| 23 | N/A | No same-bar round trips. |
| 24 | OK | ETF list. Moves > 12% through 2022 are only the real Mar 2020 crash and the 2020-11-09 rally. |
| 25 | N/A | No calendar. |
| 26 | OK | SMH removed. The scan above finds no artifact steps in the remaining 14 symbols. |

## Spec rule-by-rule
Complete bars and state (l.23-31). Signal = first complete bar or a new month (l.26-27). 254→253 bars and 252 values, v=0 excluded, ≥250 and ≥20 usable days, L=0 invalid
(l.36-53). Any invalid → SPY (l.55-59). Rank by -score, ties by list order (l.56). Full reset on the first signal and on the first signal of each year (l.62-67).
Otherwise sell only unwanted holdings, keep held wanted ones, buy wanted symbols not held (l.69-72). B is measured once after the sells, floored,
qty 0 skipped, buys in rank order (l.76-80). All OK. No extra rules.

## Trace (scores recomputed from lab/data with the spec formula. The smoke run 2017-01-01..06-30 exited 0 with stdout sent to /dev/null; `run` writes no trades.csv)
1. 2017-01-03 is the first complete bar, so it is a signal and a reset. Ranks: XHB 1.14, XLU 1.04, XLV 0.92, XLY 0.90 (XBI 0.90 is 5th).
2. Nothing is held. B = 0.998·100000/4 = 24950. XHB qty = floor(24950/31.291) = 797, filled MOC at 31.291·1.0005. XLU, XLV and XLY are bought the same way.
3. 2017-01-04..01-31: same month, so no action.
4. 2017-02-01 signal: wanted = XHB, XLV, IYT, XLI. XLU and XLY are sold MOC at close·0.9995. Each sale is one trades row (Entry 2017-01-03 15:00 CT, Exit 2017-02-01 15:00 CT, P&L = (exit−entry)·qty).
5. B = 0.998·cash/2. IYT and XLI are bought at the 02-01 close. XHB and XLV are kept with no resize.
6. 2017-03-01: wanted = XLU, XHB, XLE, IYT. Sell XLV and XLI, buy XLU and XLE.

## Analyst notes
- One trades row = one full position. The January reset books every holding as a row, even if it is re-bought. "Without best trade" is valid per row.
- Gate 7 must be **recomputed for the 13-ETF list**. Do not reuse the 0063 14-ETF figures. Use a standalone script (not the engine) and
  delete rows after 2022-12-31 first. The calendar is SPY's dates. All 13 ETFs have a bar on every SPY date from 2010 to 2022, so all are always eligible.
  The unseen EW is fully invested from 2010-11-01, while the strategy holds SPY until about 2011-01 (fewer than 254 bars). That is a fair comparison per spec; note it.
- Holdout only: apply #20 to the Entry==Exit rows.
- Skeptic: the XBI 2011 volume trough is real (it holds XBI's score low through about 2012-03). Compare the picks with the worst 1-month-return picks (spec §7).

VERDICT: PASS
