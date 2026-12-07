# Review — 0060 linked-industry lead-lag

Reviewed: spec.md, strategy.py (59 lines), lab/known_bugs.md (#1–#25), FILL RULES and the Ctx/Engine code in
tools/local_engine.py. Smoke run `run --start 2017-01-01 --end 2017-06-30` with stdout to /dev/null: exit 0, no exception.
I did not view any performance output or anything from 2023 on.

## Known-bugs checklist

| # | Item | Status | Reason (line numbers refer to strategy.py) |
|---|---|---|---|
| 1 | Data only via ctx | OK | Only `ctx.closes`, `ctx.positions`, `ctx.cash` and `bars` are used (L21, 32, 41, 43, 52). No file I/O, no globals except the fixed PAIRS list. |
| 2 | MOC only if the spec says so | OK | `fill="close"` (L15) is used for every order (L35, L45). Spec 3 and 5 require market-on-close. |
| 3 | Bar time labels | OK | Daily bars are stamped 15:00 CT on their own date, so `t.year`/`t.month` (L23, L30) are the trading date. No clock-time rule. |
| 4 | Enough history / warmup | OK | L53 checks `len(c) != 23` and falls back to SPY as the spec says. warmup_bars = 0 matches the spec. All 12 symbols have data from 2010-01-04, and the engine moves the cursor through bars before the start date, so every test (earliest start 2010-11-01) has 23 bars. |
| 5 | Window excludes the future, recomputed | OK | `ctx.history` ends at t. c[-1] = close of t (not used in the score). c[-2] = close of t-1, c[0] = close of t-22, so the score is the 21-day return ending the previous bar (L55). Scores are recomputed on every signal bar, with no cache. |
| 6 | Live exit logic for every holding | OK | Every signal bar loops over all `ctx.positions()` (L32–35). Anything not wanted is closed, and January closes everything. Holding between signal bars is the rule. Nothing can be stranded, because followers are a fixed list and SPY is sold as soon as scores are valid. |
| 7 | Pending buys vs slots | N/A | All fills happen immediately at the close, so no orders are ever pending. There are at most 3 distinct followers (all 7 followers are unique). |
| 8 | Double exits | N/A | No stops or targets. `ctx.close` runs once per held symbol per signal bar. |
| 9 | OCO | N/A | No stop or target. |
| 10 | Sizing / ≤100% | OK | Sized from `ctx.cash` after the MOC sells (spec 3 says this, not portfolio_value). The 0.998 buffer covers slippage of up to 20 bps, so cost ≤ 0.998·cash·(1+slip) < cash. `int(budget // close)` (L43) and `qty > 0` (L44) keep shares whole. Held symbols are not topped up. |
| 11 | Reversals | N/A | Long only. |
| 12 | Survivorship | N/A | ETFs only. |
| 13 | Missing symbols | OK | L21 skips bars where any symbol is missing, without changing state (`last_month` is updated only after the check, on L23), as the spec says. |
| 14 | Absolute price thresholds | N/A | Rules use returns only. Price is used only to size orders. |
| 15 | Data source / periods | OK | Daily data from Yahoo, so the daily gauntlet periods apply. |
| 16 | No printing | OK | No print statements. |
| 17 | Params line | N/A (runner) | Backtest-runner must check stats.json Params for each test. |
| 18 | Engine never checks cash | OK | Sizing and fill use the same close, sells are booked first (both MOC), and the budget is measured once after them (L41). No gap exposure. |
| 19 | Scaled positions | N/A | No partial sells and no adds, so every row is a full round trip. |
| 20 | MOC buy on last bar | OK / note | A buy happens only on the first complete bar of a month. Build/slip2/strict/delay1m end 2022-12-30 and unseen ends 2016-12-30, neither of which is a signal bar, so no zero-length rows. Holdout: if the data ends on the first trading day of a month, the final MOC buys become Entry==Exit rows (see analyst notes). |
| 21 | % buffer vs gap | N/A | Sizing and fill use the same close, so there is no overnight gap. |
| 22 | Multi-leg rows | N/A | Not hedged. Each follower is an independent long. |
| 23 | Same-bar round trips | N/A | Not an open-to-close strategy. The only Entry==Exit rows possible are the #20 end-of-test kind. |
| 24 | Data artefacts | OK | Scanned all 12 ETFs 2010–2022 for |1-day return| > 12%. All hits are real: March 2020 crash/rebound days and XLE on 2020-11-09 (vaccine news). XLF around the 2016-09 XLRE spin-off is clean (max move 0.95%). |
| 25 | Hard-coded calendars | N/A | No calendar. |

## Spec, rule by rule

| Spec rule | Code | Status |
|---|---|---|
| Symbols, order, 1Day, warmup 0 | L12–14 | OK |
| 7 pairs in fixed order | L7–8 match spec 2 exactly | OK |
| Complete bars only; otherwise no state change | L21–22 | OK |
| Signal = first complete bar of the test, or month differs from the previous complete bar | L23–26: `(year, month)` tuple compared with the previous complete bar | OK |
| Score = c[-2]/c[0] − 1 with c = closes(L, 23), valid iff len = 23 | L49–55 (n = 21 + 2 = 23) | OK |
| Any invalid → wanted = {SPY} | L54 | OK |
| Top 3 by leader score, ties to the earlier pair | L57: stable `sorted` on −score keeps pair order on ties; L58 takes 3 | OK |
| "sign ignored" | Coder: rank by signed score, with no positive filter. **I agree.** The title ("industries whose … industry just did best"), the thesis (rank by the leader's return) and the same author's identical wording in 0068 ("the 2 highest scores (sign ignored)") all mean "negative scores can still be picked". Ranking by abs(score) would buy followers of crashing leaders, which contradicts "did best". | OK |
| Full reset on the first signal bar of the test / of each calendar year | L30: `prev is None or prev[0] != t.year`. A new year implies a new month, so it is always a signal bar. | OK |
| Reset: sell all, then buy all wanted | L33–37 (`full_reset` → close everything, `to_buy` = wanted) | OK |
| Other signal bars: sell unwanted, keep wanted without resizing, buy new | L34, L37 (`held` is a snapshot taken before the sells) | OK |
| B = 0.998·cash/n after all sells, measured once; qty = floor(B/close_t); pair order; skip qty 0; leftover cash stays | L38–45; L59 returns wanted in pair order | OK |
| Max 3 positions (1 in fallback); no stop/target | Structural | OK |
| Extra rules | None found | OK |

Minor, harmless: `last_month` is a class attribute (L17), but L23 assigns to the instance and the engine builds a fresh
Strategy per test, so no state leaks between gauntlet tests.

## Trade trace (from the code and engine; trades.csv could not be inspected, see below)
1. Build test, first bar 2017-01-03 15:00 CT. All 12 symbols have bars, `prev` is None, so this is a signal bar and a full reset.
2. For each leader, c = 23 closes ending 2017-01-03. Score = close(2016-12-30) / close(22 bars before 2017-01-03) − 1, so the
   2017-01-03 price is not used.
3. Followers are ranked by their leader's signed score. The top 3 are bought in pair order, each with budget
   0.998·100,000/3 ≈ 33,267, qty = floor(33,267 / close(2017-01-03)).
4. `place()` fills immediately at close(2017-01-03)·(1+0.0005) and opens a position with Entry Time 2017-01-03.
5. Next signal bar is 2017-02-01. If a follower is no longer in the top 3, `ctx.close` sells it at close(2017-02-01)·(1−0.0005).
6. `record()` writes one row: Entry 2017-01-03, Exit 2017-02-01, P&L = (exit_px − entry_px)·qty, both prices including
   slippage, Fees 0. With that cash, the budget is 0.998·cash/(new symbols), and the new follower is bought at the same close.
7. Followers still in the top 3 are kept unchanged until they drop out or until the January 2018 reset.

**Blocked, not worked around:** `local_engine.py run` writes no trades.csv (it passes `out_dir=None` and only prints the
summary line I am told not to view), so I could not inspect trade rows for the smoke run. I did not write a script to get
them. The trace above comes from reading the code. The runner/analyst can confirm it on the first rows of
`results/build/trades.csv`.

## Analyst notes
- Each row is one complete round trip per follower ETF (no trims or adds; #19 does not apply), so per-row PF, win rate and
  holding time are meaningful.
- **January reset rows:** every first January signal bar closes all holdings and rebuys the wanted set at the same close.
  If a symbol stays wanted, this gives an exit row plus a new entry for the same symbol on the same bar. These are real
  round trips under the spec (they cost 2× slippage) but are not rotation decisions. Holding periods are capped at the
  calendar year.
- **End-of-test rows** (closed by the engine at the last close) are mark-to-market positions, not signal exits. The final
  bars of build and unseen are not signal bars, so there are no zero-length rows there. For holdout only, drop or flag
  any Entry Time == Exit Time rows (#20) if the data ends on the first trading day of a month.
- The SPY fallback should never fire in any gauntlet test, because all leaders have 23+ bars at every start date. Any SPY
  row in trades.csv would be unexpected and should be reported.
- Expect ≤ 3 exits per month plus the annual reset (spec expects about 20–28 rows a year). Several trades are usually
  open at the same time, so judge drawdown and SPY comparison on the equity curve (gate 6, from stats.json), not on
  summed rows.
- Positions overlap: SMH is largely inside XLK, and XLE/IYT/XLK are both leaders and followers. Holding SMH and XLK
  together is close to one concentrated tech bet. Check how often that pair is held together.
- The links were chosen in hindsight (spec 7). The skeptic should compare against a random-link or own-momentum control.

VERDICT: PASS
