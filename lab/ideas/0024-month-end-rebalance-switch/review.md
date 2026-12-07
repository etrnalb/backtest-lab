# Review — 0024 month-end rebalancing-flow switch

Reviewed: spec.md, strategy.py (85 lines), lab/known_bugs.md (#1–#18), FILL RULES in tools/local_engine.py.
Smoke run: 2017-01-01 → 2017-06-30 only, through the Engine class with logging. Behaviour checked; no performance figures looked at or recorded.

## Known bugs checklist

| # | Item | Status | Reason (lines) |
|---|---|---|---|
| 1 | Data only via ctx | OK | Imports only datetime/math (6–7); prices from `bars`/`ctx.history` (41, 64, 70, 77, 83). |
| 2 | Next-open fills | OK | All `ctx.buy`/`ctx.close` use the default `next_open` (50, 59, 79, 85). Spec says market at next open. |
| 3 | Bar time labels | OK | Daily bars are labelled 15:00 CT of their own day; `t.date()`/`t.month` (19, 21) give the trading date. |
| 4 | Enough history | OK | `warmup_bars = 30` (30); `history(sym, 30)` (64) always holds 7+ bars of the previous month (a month has at most 23 sessions). |
| 5 | No stale/future window | OK | `mtd` recomputed every call from bars up to t; `history[-1]` is the bar at t because rule 3.1 (37) ensures the symbol has a bar at t. |
| 6 | Live exit logic for every position | OK | Every bar: IEF checked by 3.3 (47–51), equities by 3.4 (52–60). Only paused when a symbol lacks a bar (spec 3.1); all 5 ETFs trade every session 2010+. |
| 7 | Count pending buys | OK | Any pending order blocks all action (37); max one switch in flight. |
| 8 | No second exit while pending | OK | Same guard (37); `ctx.close` cancels per symbol. |
| 9 | Stop/target OCO | N/A | No stops or targets. |
| 10 | Sizing / whole shares / ≤100% | OK | Sized from cash + proceeds at close_t × 0.99 (68–71), `floor`, `qty > 0` (77–79, 83–84). Equivalent to portfolio value at the switch. |
| 11 | Explicit reversal | N/A | Long only. |
| 12 | Survivorship (single stocks) | N/A | ETFs only. |
| 13 | Missing symbol in bars | OK | Line 37 returns if any of the 5 is missing; no KeyError possible. |
| 14 | Absolute price thresholds | OK | Only relative returns (MTD spread). |
| 15 | Data source / periods | OK | Daily, 1Day, daily gauntlet set. |
| 16 | No prints | OK | None. |
| 17 | Params line in stats.json | OK | Engine writes it in run_one; no strategy involvement. Runner must still confirm on each result. |
| 18 | Cash never checked | OK | Budget = 0.99 × (cash + sold qty × close_t), exactly spec sizing. Negative cash carried forward is included in the next budget, so leverage cannot compound. Smoke: lowest cash at bar end +579 (99.45% invested). Note: a relative gap of more than ~0.9% between the sold and bought legs at the next open (e.g. equities gap down on an equity→IEF day) can leave cash slightly negative until the next switch; this is the spec-registered buffer, not a code defect. |

## Spec rules vs code

| Spec | Code | Status |
|---|---|---|
| prev = `ctx.history("SPY", 2)[0]` | line 41; month compare via `(year, month)` (13–14, 42) | OK — year included, so Dec→Jan handled (smoke: 2017-01-03 prev = 2016-12-30). |
| R(t): Mon–Fri dates strictly after t, same month, holidays not removed | `weekdays_left` (17–24): starts at t+1, stops at month change, counts weekday() < 5 | OK — calendar arithmetic only, no future bars. Smoke: 2017-02-21 (after Presidents' Day) R=5, prev 02-17 R=7. |
| MTD = close_t / sym's last close of previous month − 1 | `mtd` (62–66): last bar in sym's own 30-bar history whose (year, month) ≠ t's | OK — smoke: code spread matched an independent raw-data calculation on all 6 window bars; bases were the previous month's last session for both SPY and IEF. (Only diverges if a symbol had no bar at all in the previous month; impossible for these ETFs.) |
| 3.1 pending or missing bar → nothing | line 37 | OK |
| 3.2 FLAT → buy core | 44–46 | OK — after the first call a position always exists (sells and buys fill at the same open). |
| 3.3 BOND exit: R ≤ 1 or new month → sell IEF, buy core | 47–51; budget includes IEF proceeds | OK |
| 3.4 first bar with R ≤ 5 (R(prev) > 5 or new month) AND spread > 0 → sell 4, buy IEF | 52–60 (`> spread_min`, 0.0) | OK — strict `>`; spread ≤ 0 stays (smoke: Mar/Apr 2017 negative → no switch). |
| Sizing: budget/4 per ETF, IEF = budget, qty 0 → no order | 73–85 | OK |
| No stop/target/age counter; no adds or trims | none present | OK |
| Symbols order SPY, QQQ, IWM, MDY, IEF; 1Day; warmup 30 | 9–10, 28–30 | OK |

No missing, different or extra rules found.

## Trade trace (IEF switch, Jan 2017)

1. Signal bar 2017-01-24 (Tue, 15:00 CT): no pending, holding the 4 equities; R(t)=5, prev 01-23 has R=6 → first window bar.
2. Spread: SPY MTD − IEF MTD vs 2016-12-30 bases = +0.0168 > 0 → `ctx.close` on SPY/QQQ/IWM/MDY, buy IEF qty = floor(0.99 × (cash + proceeds at close) / IEF close) = 1210.
3. Fill 2017-01-25 at the open: raw IEF open 82.6012 × 1.0005 slippage = 82.6425 (matches engine entry price); equities sold at the same open.
4. 2017-01-30 (Mon): R=1 (only 01-31 left) → rule 3.3 → close IEF and buy core with IEF proceeds.
5. Fill 2017-01-31 open: raw 82.7908 × 0.9995 = 82.7494.
6. Recorded row: IEF, entry 01-25, exit 01-31, qty 1210, P&L = (82.7494 − 82.6425) × 1210 = 129.35 (matches). The equity rows' Exit Time (01-25) equals the IEF Entry Time, and the new equity rows' Entry Time (01-31) equals the IEF Exit Time, so the gate 7 row matching will work.

## Notes for later stages (not defects)
- Each switch writes 5 trade rows; independent bets are about 7 a year (spec §7 already says so).
- `run` in local_engine.py does not write trades.csv; the reviewer used the Engine class directly for the smoke run.

VERDICT: PASS
