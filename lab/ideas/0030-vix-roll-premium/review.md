# 0030 — Code review (vix-roll-premium)

Reviewed: `strategy.py` (34 lines) against `spec.md`, `lab/known_bugs.md` (1–19) and the FILL RULES in `tools/local_engine.py`.
Smoke run: 2017-01-01 → 2017-06-30 only, behaviour checked, no performance figures read or recorded.

## Known bugs checklist

| # | Item | Status | Reason (lines) |
|---|---|---|---|
| 1 | Data only via ctx | OK | Only `bars`, `ctx.closes`, `ctx.position/pending/cash/portfolio_value` (L16–32). No file reads, no globals. |
| 2 | Next-open fills | OK | `at="next_open"` on both orders (L28, L34); spec §5 = next open. Verified fill at next bar's open ± 5 bps. |
| 3 | Bar time labels | OK | Daily strategy, no clock-time rules. |
| 4 | Enough history | OK | L20–22: `len(vixy) < 10` → return; warmup_bars = 30 (L10). |
| 5 | Window recomputed, no future | OK | `ctx.closes("VIXY", 10)` recomputed each bar; L16 requires VIXY in `bars`, so the VIXY cursor is at t and the window is VIXY's own last 10 bars ending at t (verified: 2016-12-19 … 2017-01-03 for the 2017-01-03 signal). |
| 6 | Live exit every bar | OK | Exit check runs every bar while held (L26–28). Spec §3 skips bars when any of SPY/SVXY/VIXY lacks a bar or an SVXY order is pending. Counted: **0** dates from 2011-10-04 (SVXY start) to the end of the saved data where any of the three is missing (also 0 VIXY gaps 2011-01 → 2011-10). A pending SVXY order lives only to the next SVXY bar. So no exit is ever skipped in practice. |
| 7 | Pending buys vs slots | OK | Max 1 position; L16 returns while any SVXY order is pending, so no double buy. |
| 8 | No second exit while pending | OK | L16 pending guard; `ctx.close` cancels other SVXY orders. |
| 9 | Stop/target OCO | N/A | No stops or targets (spec §3). |
| 10 | Sizing | OK | L31–32: `int(min(0.5*pv // price, 0.98*cash // price))` — `*` and `//` bind left to right, so each term is floor(x / price) as spec'd; min of the two floored sizes; `qty > 0` guard (L33). Allocation ≤ 100%. |
| 11 | Explicit reversal | N/A | Long only. |
| 12 | Survivorship | N/A | ETFs only. |
| 13 | Late-launch ETFs | OK | SVXY missing before 2011-10-04 → L16 returns (cash). Warm-up counts SPY bars (from 2010-01), passes long before Nov 2010; first eligible bar is SVXY's first bar, level-based entry as spec'd. VIXY has ~190 bars by then. |
| 14 | Adjusted prices / no absolute levels | OK | Only v vs m (relative). VIXY adjusted levels are huge in 2011 (≈633,000) but are only compared to their own mean. SVXY adjusted close ranges 9.81 → 276.42, so a 50% slice of $100k buys ~180–5,000 shares: qty never rounds to 0 and granularity is < 0.6%. Adjustment is applied once at download, so no split occurs mid-position; sizing price and fill price are on the same basis. Scan for split artifacts (open/prev close outside 0.6–1.5): only SVXY 2018-02-06 (143.64 → 23.40 open), which is the real Feb 2018 collapse, not a split error. |
| 15 | Data/gauntlet match | OK | 1Day → daily gauntlet (build 2017–2022, unseen Nov 2010–2016). |
| 16 | No prints | OK | None. |
| 17 | Params line | OK | Smoke stats.json: `2017-01-01..2017-06-30|slip 5bps|strict False|1Day|SPY,SVXY,VIXY`. |
| 18 | Cash never checked | OK | When flat, cash = equity, so the 50% term binds; the 0.98·cash cap would only bite after a >90% overnight gap. Smoke: min cash stayed positive, no negative cash. Exposure drifts above 50% while held (position grows) — spec forbids trims, so correct. |
| 19 | Scaled positions | N/A | No partial sells or adds; one trades.csv row = one round trip. |

## Spec rules vs code

| Spec rule | Code | Status |
|---|---|---|
| symbols SPY, SVXY, VIXY in that order; 1Day; warmup 30 | L8–10 | OK |
| No bar for any of the three, or SVXY pending → nothing | L16 | OK |
| 10 VIXY closes incl. t, arithmetic mean; v = close t | L20–23 | OK |
| Held and v > m → sell all at next open | L26–28 (`ctx.close`) | OK |
| Flat and v < m → buy, qty = min(floor(0.5·pv/c), floor(0.98·cash/c)); 0 → no order | L29–34 | OK |
| v == m keeps state; level-based entry incl. first eligible bar | strict `>` / `<`, no first-bar special case | OK |
| Max 1 position; no stop/target/ranking/top-ups; signal while holding ignored | only SVXY traded, buy only when flat | OK |
| VIXY never traded | no orders on VIXY | OK |

No missing, different or extra rules.

## Trade trace (smoke run, first trade)

1. Signal bar 2017-01-03 (15:00 CT): flat; VIXY last 10 closes 2016-12-19…2017-01-03, v = 6316.80 < m = 6504.32 → entry.
2. Size: pv = cash = 100,000, SVXY close 97.45 → floor(50,000/97.45) = 513; cash cap floor(98,000/97.45) = 1005; qty = 513.
3. Fill 2017-01-04 at SVXY open 98.55 × 1.0005 = 98.5993 (matches trades.csv Entry Price, qty 513).
4. Held, bars checked daily; 2017-02-21: v 4732.80 < m 4784.00 → hold.
5. Exit signal 2017-02-22: v = 4761.60 > m = 4753.92 → `ctx.close` at next open.
6. Fill 2017-02-23 at open 126.66 × 0.9995 = 126.5967 (matches Exit Price).
7. Recorded P&L = (126.5967 − 98.5993) × 513 to the cent, fees 0, one row. Next entry sized from the then-current equity (443 sh).

## Notes for later stages (not defects)
- Backtest share counts are on adjusted prices; paper trading must size from real quotes (forward-tester).
- Product changed from −1x to −0.5x in Feb 2018 (spec §7): the unseen and build periods trade different products (analyst/skeptic).

VERDICT: PASS
