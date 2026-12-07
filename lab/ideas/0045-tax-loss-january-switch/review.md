# Review — 0045 tax-loss January switch

Reviewed: `strategy.py` (84 lines) against `spec.md`, `lab/known_bugs.md` (1–22) and the FILL RULES of `tools/local_engine.py`.
Behaviour-only checks; no performance figures were looked at or recorded. Scratch work in
`/tmp/claude-1000/s/545912598171/scratchpad/r0045/`.

## Known bugs checklist

| # | Status | Reason (lines) |
|---|---|---|
| 1 | OK | Only `ctx`/`bars` used; `history()` is cut at the engine cursor (L59–64). Ticker list is hardcoded, holds no prices. |
| 2 | OK | All orders are default `next_open` (L53, 72, 76, 81, 83); no `at="close"`. |
| 3 | OK | Daily bars labelled 15:00 CT of the same date; `t.month/t.day` (L40, 43) are the trading date. |
| 4 | OK | No moving-window indicators. ytd needs a prior-year bar, checked by `if prior` (L62). warmup_bars = 5 per spec. |
| 5 | OK | ytd recomputed on the decision bar from `history(sym, 300)`; nothing cached. |
| 6 | OK | Every held stock is closed by rule B (L47–48, 78–81) on the first bar outside the window; SPY only leaves through A. No orphan path: the L35 guard could block trading only if a held symbol misses a bar, and the data has none (see below). |
| 7 | OK | Whole-bar `ctx.pending()` guard (L32); at most 20 buys placed at once from a flat or SPY-only book. |
| 8 | OK | No second exit possible: pending guard; `ctx.close` cancels per symbol. |
| 9 | N/A | No stops/targets. |
| 10 | OK | Sizing matches spec (L70, 74, 79, 82, 51); whole shares, `qty > 0` checked. |
| 11 | N/A | Long only. |
| 12 | OK (flag) | Today's S&P 100 single stocks: survivorship bias, stated in spec §1 and §7. The skeptic must discount. |
| 13 | OK | `sym not in bars` skipped (L59); stocks with no prior-year bar are ineligible (L62). Late listers (ABBV, META, UBER, PLTR, GEV…) are handled. |
| 14 | OK | Relative rule (ytd return) only. |
| 15 | OK | Daily strategy, so daily gauntlet periods apply. |
| 16 | OK | No prints. |
| 17 | N/A here | Runner must check `Params` in stats.json. |
| 18 | OK | Measured over 2010-11 → 2022-12 at 5 and 10 bps: cash never below 6.4% of equity at any bar's open-after-fills. On every switch day: loser-fill days 11.5–12.4% cash, SPY-fill days 7.3–8.7% cash. Exposure is never above 100%. |
| 19 | N/A | No partial sells or adds. |
| 20 | N/A | No market-on-close orders. |
| 21 | OK | 12% / 8% buffers checked against actual switch-day gaps (row 18): the worst loser-entry day still had 11.5% cash. |
| 22 | OK (flag) | Each December entry is 20 legs that share one `Entry Time`, plus SPY rows held about 11 months. **Analyst:** the spec's gate 5 is per row (pre-registered, keep it). Also report the package view (sum of P&L − Fees by Entry Time) and say whether the best row dropped is a stock leg, a long SPY hold or the end-of-test SPY row. |

## Spec, rule by rule

| Spec rule | Status | Lines / note |
|---|---|---|
| §2 symbols: SPY first, then sp100.txt in file order with BK→BNY, 101 tickers | OK | L10–21. Checked by script: equal to the file list (comment line dropped, BK→BNY), 101 unique. |
| All tickers load; BNY replaces BK | OK | All 102 symbols load. **BK is not requested; BNY loads with 4257 bars from 2010-01-04.** Every stock's last bar = SPY's last bar (2026-12-04). |
| §3 no SPY bar / pending order / held symbol without bar → nothing | OK | L32–36. **Coder reading "a held stock with no data would block all trading":** this cannot happen in the saved data. No symbol has a missing date against SPY between its first and last bar, and no listing ends early. A buy cannot get stuck pending either. If a future data update adds a gap, it would freeze trading for that day only, until the bar exists. |
| Loser window | OK | L40 matches exactly (`day >= 15` Dec, `day < 24` Jan). |
| A trigger + mark processed on first such bar, even if it fails | OK | L43–45. **Coder reading "<50 eligible still marks December processed" is correct** and literal to the spec. It actually happens only in Dec 2010 (0 eligible: data starts 2010, so there is no 2009 bar). The book stays in SPY. The unseen period therefore has 6 events (2011–2016), not 7. 2011–2022 have 95–100 eligible. |
| A eligibility (bar at t + prior-year bar via history(sym,300)) | OK | L59–62; 300 bars from mid-Dec always reach the prior year. |
| A ytd vs last prior-year close; <50 → stop | OK | L64–66. |
| A 20 lowest, tie alphabetical | OK | `sorted` on (ytd, sym) tuples, L69. Independent recompute for 2017-12-15 picked the same 20. |
| A sell SPY first, buy 20; P and qty formula | OK | L70–76. |
| B outside window with stocks held → sell all, buy SPY, P formula, 0.92 | OK | L47–48, 78–84. |
| C nothing held and A did not fire → buy SPY with 0.92·PV | OK | L50–53. `elif` stops C on the A bar (even if A bailed out). C runs on the next bar. |
| Max 20 positions; no stops/trims/other trades | OK | No extra rules found. |
| §5 fills next open | OK | — |

Note (not a problem): "placed first" makes no difference to the engine. On a fill bar, orders are processed in `symbols` order, so SPY first. In rule B the SPY buy fills a moment before the stock sells at the same open. All fills use that day's opens, so there is no price advantage and no leverage at the end of the bar (row 18).

## Trade trace (smoke run 2017-12-01 → 2018-02-28; `run` output sent to /dev/null; trades checked in scratch)
1. 2017-12-01 (first bar, nothing held) → C: buy SPY, filled 2017-12-04 open: 399 sh @ 232.1455.
2. 2017-12-15 15:00 CT (first bar with Dec day ≥ 15) → A fires: 98 eligible. AMD ytd = 10.29 / 11.34 (last 2016 close) − 1 = −9.3%, inside the lowest 20 (21st = TMUS).
3. P = cash 7,374.0 + 399 × SPY close → 100,496.83; AMD qty = floor(0.88 × P / 20 / 10.29) = 429 ✔ (trades.csv: 429).
4. Fill 2017-12-18 open: SPY sold at 234.6657. AMD bought @ 10.6053 = open × 1.0005 ✔.
5. 2018-01-24 (Jan day 24, outside window) → B: close all 20 and buy SPY. Fill 2018-01-25 open: AMD exit 12.7736 = open × 0.9995 ✔. SPY 392 sh @ 248.9717.
6. trades.csv: 22 rows = SPY core, 20 loser legs (Entry 12-18, Exit 01-25), and the end-of-test SPY row. Matches the spec (about 21 rows a year).

## Findings
No PROBLEM items. Flags for downstream: survivorship (12), per-leg rows and long SPY rows in gate 5 (22), and only 6 unseen events because Dec 2010 is skipped.

VERDICT: PASS
