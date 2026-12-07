# Review 0067 - bond-confirmed sector trend

Files: spec.md, strategy.py (60 lines), known_bugs.md (#1-25), FILL RULES in tools/local_engine.py.
Engine facts used: `ctx.closes` includes the current bar (l.123-129); `at="close"` fills immediately inside `place()`
(l.156-159), so `ctx.cash` / `ctx.portfolio_value` already reflect earlier orders on the same bar; `ctx.positions()` returns a
new dict (l.109-110), so closing inside the loop is safe.

## Known bugs checklist
| # | Status | Reason |
|---|---|---|
| 1 | OK | Data only via `ctx.closes` (l.23) and `bars` (l.58). |
| 2 | OK | `at="close"` (l.51, 60); the spec says market-on-close. |
| 3 | OK | Daily only; no clock times; month taken from `t` (l.34). |
| 4 | OK | `len(c) != 254 -> None` (l.24); warmup 0 per spec (invalid R = not eligible). |
| 5 | OK | Window is recomputed on every signal bar; c[-2] excludes the current bar (engine l.123-129). |
| 6 | OK | Every held symbol is a sector and is re-tested on every signal bar (l.49-51); spec exits are monthly only. |
| 7 | OK | MOC fills immediately, so no pending buys; slots are limited by the 14 sector list, and l.55 skips held symbols. |
| 8 | OK | No resting orders; `ctx.close` cancels. |
| 9 | N/A | No stop or target. |
| 10 | OK | Sized from `portfolio_value`, whole shares, qty > 0 check (l.59). |
| 11 | N/A | Long only. |
| 12 | N/A | ETFs only. |
| 13 | OK | All 16 symbols have 3272 bars, 2010-01-04 to 2022-12-30; incomplete bars are skipped anyway (l.30). |
| 14 | OK | Relative rule only. |
| 15 | OK | Daily gauntlet. |
| 16 | OK | No prints. |
| 17 | N/A | Runner checks it. |
| 18 | OK | MOC buys are capped by 0.998 x the cash left after earlier fills (incl. exit proceeds), so cash never goes negative; 0.2% > 10 bps slip2 slippage. |
| 19 | OK | No partial sells or adds (held sleeves are not resized). |
| 20 | OK | An MOC buy can happen on the last bar only if that bar is a month's first bar; build/unseen end 2022-12-30 / 2016-12-30 (not). Analyst: still check for rows with Entry Time == Exit Time. |
| 21 | OK | Fill is the same close used for sizing, so there is no overnight gap. |
| 22 | NOTE | Not hedged, but one IEF flip opens or closes up to 14 legs on the same bar (see analyst notes). |
| 23 | N/A | No same-bar round trips. |
| 24 | OK | No |daily return| > 25% in any of the 16 symbols before 2023. |
| 25 | N/A | No hard-coded calendar. |

## Spec rule by rule
| Rule | Code | Status |
|---|---|---|
| Symbols/order, SPY never traded, IEF signal only | l.7, 12; only SECTORS are bought | OK |
| Complete bars only, no state change otherwise | l.30-31 come before `prev_month` is set | OK |
| Signal = first complete bar or month change vs previous complete bar | l.34-38 (`prev_month=None` makes the first one a signal) | OK |
| R = c[-2]/c[0]-1 with len 254 | l.22-26 | OK |
| Eligible = both R valid and > 0 | l.45 | OK |
| Exits first: sell all non-eligible held | l.49-51 | OK |
| Entries in list order, T = pv/14, qty = floor(min(T, 0.998 cash)/close), using cash after earlier orders, skip qty<=0 | l.54-60; pv and cash are re-read for each symbol after immediate MOC fills | OK |
| No resize, no fallback, max 14, no stop/ranking | l.55-56; nothing extra | OK |

No missing, changed or extra rules.

Coder's "four readings": I found no written notes from the coder (strategy.py has spec references only; the idea folder held
only spec.md and strategy.py). The four points where the spec needs interpretation all follow the spec:
(1) `ctx.closes` includes bar t, so c[-2] = previous bar (the lag is correct);
(2) the first complete bar is a signal (`prev_month=None`);
(3) "ctx.cash after earlier orders" works because MOC fills update cash at once, exits first;
(4) `portfolio_value` is re-read for each entry (after slippage costs). Spec says T = ctx.portfolio_value / 14 per
entry, so OK.

## Trace (hand-computed from lab/data; the `run` command writes no trades.csv, and scratch engine scripts were not allowed)
1. 2017-01-03 (first complete bar of the 2017-H1 smoke window, so it is a signal): IEF R = +1.00% (c[i-1]/c[i-253]); 11 sectors eligible (not XLV, XBI, XHB).
2. Flat book: XLK T = 100,000/14 = 7,142.86; qty = floor(7,142.86/22.12) = 322 (adjusted close 22.12).
3. MOC fill on the same bar: 22.12 x 1.0005 = 22.131; cash -7,126; the next 10 entries see the reduced cash.
4. 2017-02-01 (new month): IEF R = -1.82%, so nothing is eligible and all 11 are closed at the close (XLK 22.88 x 0.9995 = 22.869).
5. Recorded row: Entry 2017-01-03T15:00-06:00, Exit 2017-02-01, qty 322, P&L ~ (22.869-22.131) x 322 ~ +238, Fees 0.
6. Mar-Jun 2017: IEF R < 0, so the strategy is all cash.
The smoke run (2017-01-01..2017-06-30, stdout to /dev/null) finished with exit code 0 and no stderr. I removed the
`__pycache__` it left behind.

## Analyst notes
- Rows cluster by signal bar: one IEF flip opens or closes up to 14 legs together (e.g. 11 legs 2017-01-03 -> 2017-02-01).
  Treat rows as packages (sum P&L - Fees by Entry Time / Exit Time) when judging Trades >= 30, PF and "without best trade";
  the real number of independent decisions is small (spec section 7).
- The fill is at the same close as the signal bar. This is honest because R uses only the previous bar's close.
- The unseen test is all cash until about Jan 2011 (254 bars needed from 2010-01-04). Long all-cash stretches (e.g. 2017 Feb-Jun)
  are by design. The engine pays no interest on cash.
- If a sleeve is still open at a test's end, its row is a mark-to-market close. Flag it if it is the "best trade".

VERDICT: PASS
