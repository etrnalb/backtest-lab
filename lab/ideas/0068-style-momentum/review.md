# 0068 style-momentum: code review

Files reviewed: spec.md, strategy.py (63 lines), lab/known_bugs.md (1-25), FILL RULES and Ctx/Engine in tools/local_engine.py.
Smoke test: `run --start 2017-01-01 --end 2017-06-30 > /dev/null` exited 0. No performance was viewed. The `run` command
writes no trades.csv, so the trace below was worked out by hand from lab/data/1Day/*.csv.

## Known bugs checklist
| # | Status | Reason |
|---|---|---|
| 1 | OK | Only `ctx.closes`, `ctx.cash`, `ctx.position(s)` and `bars` are used (L22-63). No file reads. |
| 2 | OK | `at="close"` on L40 and L50. The spec (section 3 and section 5) says market-on-close. |
| 3 | OK | Daily bars with a month-change trigger. No clock-time rule. |
| 4 | OK | `len(c) != n` with n = 23 falls back to SPY (L57-59). The data starts on 2010-01-04 for all 7 symbols, so every test has full history. warmup_bars = 0 as the spec says. |
| 5 | OK | `closes()` includes bar t, so c[-2]/c[0] is the 21-day return ending at t-1, matching the spec's one-bar lag. It is recomputed on every signal bar, with no caching. |
| 6 | OK | Exits are monthly by design. Every held symbol is in `self.symbols` and is checked on every signal bar (L38-40). |
| 7 | OK | MOC orders fill at once inside `place()`, so no order is ever pending. `to_buy` is computed after the sells (L43). |
| 8 | OK | No second exits and no stop or target orders. `ctx.close` cancels. |
| 9 | N/A | No stops or targets. |
| 10 | OK | Sized from `ctx.cash` after the sells, as the spec requires. 0.998 x (1 + 10 bps slip) < 1, so the total is at most 100%. Whole shares, and qty > 0 is checked (L49). |
| 11 | N/A | Long only. |
| 12 | N/A | ETFs only. |
| 13 | OK | Complete-bar guard (L22). All six ETFs predate 2010. |
| 14 | OK | Relative returns only. |
| 15 | OK | Daily timeframe, so the daily gauntlet periods apply. |
| 16 | OK | No prints. |
| 17 | OK | The engine builds Params from the test dates and slippage. Runner: confirm it in each stats.json. |
| 18 | OK | Buys fill at the same close used for sizing, after the sells have filled, so there is no gap and cash cannot go negative. |
| 19 | N/A | No partial sells or adds (held wanted symbols are skipped, L43). |
| 20 | OK/flag | The last bars of build and unseen (2022-12-30, 2016-12-30) are not signal bars, so there are no zero-length rows. Holdout only: if the last data bar is the first trading day of a month, the analyst must drop rows with Entry Time == Exit Time. |
| 21 | OK | MOC entry with no overnight gap. |
| 22 | Note | Not hedged, but each of the 2 legs is its own row. See the analyst notes. |
| 23 | N/A | |
| 24 | OK | Data scan below. No artifacts. |
| 25 | N/A | No calendar list. |

## Spec vs code
| Rule | Status |
|---|---|
| symbols order SPY + 6 styles, 1Day, warmup 0 | OK (L7, L11-13) |
| complete bars only, no state change otherwise | OK (L22-23, state is updated only after the guard) |
| signal on the first complete bar and on each month change | OK (L26-29, prev_month starts as None) |
| score = c[-2]/c[0]-1 with len 23, else SPY | OK (L54-60) |
| top 2, sign ignored, ties to the earlier symbol | OK (stable sort on -score, L62) |
| full reset on the first signal bar and the first signal of each year | OK (L34-35, reset_year starts as None. delay1m starts 2017-02-01 and still resets) |
| other bars: sell not-wanted, keep wanted without resizing, buy missing | OK (L37-50) |
| B = 0.998*cash/n measured once after the sells; floor(B/close); rank order; skip if qty = 0 | OK (L43-50) |
| max 2 positions (1 in fallback), no stop or target | OK |
No missing or extra rules.

## Data scan (IWF, IWD, IWP, IWS, IWO, IWN, 2010-01-04..2022-12-30 only)
- Each file has 3272 bars, with no duplicate dates and no missing or extra dates compared with SPY. No bars with bad OHLC values. No repeated full bars. The few equal consecutive closes come from 4-decimal adjusted prices; their O/H/L/V differ.
- Every |close move| > 7%, |gap| > 5% and |difference vs SPY| > 3.5% falls on a real market date: 2010-05-10, 2011-08-08, 2011-10-04, 2015-08-24, Mar-Apr 2020, May-Jun 2020 (IWN), the 2020-11-04 election, the 2020-11-09 vaccine rotation, 2021-01-06 (IWN) and 2022-11-10 (IWF). None are adjustment artifacts.
- Price levels are split- and dividend-adjusted (IWF is about 25 in 2017). Only ratios are used, so this does not matter.

## Trade trace (hand-computed, build start)
1. 2017-01-03 is the first complete bar, so it is a signal and a full reset. Window: closes 2016-11-30 to 2016-12-30. Top 2: IWN +4.20%, IWD +2.63% (IWS 3rd, +1.76%).
2. Nothing is held. B = 0.998 x 100000 / 2 = 49900. IWN: floor(49900/99.8094) = 499 shares, MOC fill 99.8094 x 1.0005 = 99.8593. IWD: 543 shares @ 91.9406. Cash left is about 246.
3. 2017-02-01 is the next signal (month change). Window 2016-12-29 to 2017-01-31. Top 2: IWP +2.72%, IWF +2.63%. Not a reset (same year).
4. IWN and IWD are not wanted, so both are sold MOC. IWN @ 98.3499 x 0.9995 = 98.3007, row P&L = (98.3007-99.8593) x 499 = about -778. IWD @ 91.5068, P&L = about -236. Fees are 0 because slippage is in the price.
5. Cash is about 98987, so B is about 49394. Buy IWP floor(49394/47.4687) = 1040 shares, then IWF 1963 shares, in rank order.

## Analyst notes
- Each row is one ETF leg (2 legs per month). "Without best trade" removes a single leg, not a monthly decision. Judge mainly on the equity-curve gates (gate 6, CAGR and MaxDDPct vs SPY).
- The January full reset sells and rebuys holdings that are still wanted. These are real spec rows (and costs) and count toward Trades.
- The `strict` test is identical to `build` here (strict_fills affects only limit orders). Its gate 4 pass carries no information.
- The strategy is always invested at about 99.7%. PF mostly reflects market drift, as the spec's own risk note says.
- The SPY fallback cannot trigger in any gauntlet test, because every style has more than 23 bars before 2010-11-01.
- End-of-test rows on the final bar are mark-to-market closes, not signals. The holdout caveat from #20 applies only if the last bar starts a new month.

VERDICT: PASS
