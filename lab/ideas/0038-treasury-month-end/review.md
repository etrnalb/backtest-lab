# Review — 0038 treasury-month-end

Reviewed: spec.md, strategy.py (58 lines), lab/known_bugs.md (1–19), FILL RULES in tools/local_engine.py.
Smoke run 2017-01-01..2017-06-30 (trade rows inspected for behaviour only; no performance figures looked at or recorded),
plus a synthetic-bar run (fake flat prices, holidays removed) to exercise month-end holidays.

## Known bugs checklist

| # | Status | Reason |
|---|---|---|
| 1 | OK | Only `ctx`/`bars` used; `weekdays_left` (l.9-12) is pure calendar arithmetic, no data reads. |
| 2 | OK | `at="close"` (l.40, l.57) is allowed: spec 5 says market-on-close for entry and exit; signal is calendar-only. |
| 3 | OK | Daily bars; `t.date()` (l.32) is the correct trading date of the 3:00 pm CT label. |
| 4 | OK | Only needs prev SPY bar; `len(history) < 2` guard (l.47); warmup_bars = 5 matches spec 2. |
| 5 | OK | No windowed indicator; R(t)/R(prev) recomputed every bar from dates only, never from future bars. |
| 6 | OK | Exit check runs every bar on every held symbol (l.38-41); a holiday on the last weekday is covered by the month-change exit (verified synthetically). |
| 7 | OK | MOC orders fill immediately inside `place` (no pending orders); entry only when nothing held (l.44). Max 2 positions. |
| 8 | OK | `ctx.close` cancels and fills immediately at close; no duplicate exits possible. |
| 9 | N/A | No stops/targets. |
| 10 | OK | l.53-55: value read once, `int(0.49*value // close)` = floor, whole shares, `qty > 0` check; total ≈ 98% + slippage. |
| 11 | N/A | Long only. |
| 12 | N/A | ETFs only. |
| 13 | OK | l.30: returns if any of SPY/TLT/IEF missing from `bars` (also prevents the engine's MOC RuntimeError). TLT/IEF exist from 2002. |
| 14 | OK | No absolute price thresholds. |
| 15 | OK | Daily strategy, daily gauntlet periods. |
| 16 | OK | No prints. |
| 17 | N/A | Engine-generated; checked by runner. |
| 18 | OK | Sized from same-bar close and filled at that close (MOC), from cash only (flat at entry): max ≈ 98.05% at 5 bps, ≈ 98.1% at 10 bps. No free leverage. |
| 19 | N/A | No partial sells or adds; one row per symbol per round trip. |

## Spec rules

| Spec rule | Code | Status |
|---|---|---|
| R(t) = Mon–Fri dates strictly after t in same month, holidays not removed | l.9-12 (`range(d.day+1, last_day+1)`, `weekday()<5`) | OK |
| Entry bar: R(t)<=4 AND (prev SPY bar in another month OR R(prev)>4) | l.46-52, prev = `ctx.history("SPY",2)[0]` = previous SPY bar | OK |
| Missing SPY/TLT/IEF bar → do nothing | l.30-31 | OK |
| Exit first: held and (R==0 or month != entry month) → sell all at close | l.36-41 | OK |
| Entry only if nothing held and nothing sold this bar ("held" judged at start of bar) | l.34 snapshot taken before any order; l.44 `if held or sold: return` | OK |
| Buy TLT and IEF at close, qty = floor(0.49*PV/close), PV read once | l.53-57 | OK |
| Max 2 positions, no ranking/stop/target | — | OK |
| Params: 4 weekdays, 0.49 | l.23 | OK |

No missing, different or extra rules. Note (not a problem): `entry_month` is a class attribute default but is assigned on the
instance (l.58), and the engine builds a fresh Strategy per run, so no state leaks between gauntlet tests.

## Holiday checks (synthetic flat bars, holidays removed)

- Last weekday is a holiday (2018-03-30 Good Friday; 2021-05-31 Memorial Day): position entered in March/May exits at the
  first bar of the next month (2018-04-02, 2021-06-01) via the month-change rule; the next month's entry still happens normally (2018-04-24).
- R=4 day is a holiday (synthetic 2021-05-25; real 2019-12-25 case): entry moves to the next bar (R=3, prev R=5) — 2021-05-26, 2019-12-26. Correct.

## Trade trace (smoke run 2017 H1)

1. Signal bar 2017-01-25 (Wed): weekdays after it in Jan = 26, 27, 30, 31 → R=4; prev bar 2017-01-24 has R=5 → entry bar; nothing held.
2. PV = 100,000 (flat). TLT close 89.3556 → qty = floor(49,000/89.3556) = 548; IEF close 82.5222 → floor(49,000/82.5222) = 593.
3. MOC fill same bar: TLT 89.3556 × 1.0005 = 89.4003 (matches Entry Price); IEF 82.5635 (matches).
4. Bars 01-26..01-30: held, R>0, same month → no action, no new entry.
5. Exit bar 2017-01-31: R=0 → `ctx.close` at close: TLT 90.3334 × 0.9995 = 90.2882 (matches Exit Price).
6. Recorded P&L TLT = (90.2882 − 89.4003) × 548 = 486.6 (matches the row); fees 0. Next entries 2017-02-22 and 2017-03-27 also have R=4 with prev R=5.
7. 12 rows in 6 months = 2 per month, consistent with spec's expected 24/yr.

VERDICT: PASS
