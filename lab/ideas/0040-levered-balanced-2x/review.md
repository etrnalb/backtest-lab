# Review — 0040 levered balanced 2x (SSO 60% / UBT 40%, monthly)

Reviewed: spec.md, strategy.py (38 lines), lab/known_bugs.md (1–22), FILL RULES + Engine/Ctx code in tools/local_engine.py.
Smoke run `run --start 2017-01-01 --end 2017-06-30` (summary sent to /dev/null, exit 0). Trace and exposure check used
a scratch harness around `Engine` (no performance figures read or recorded).

## Known bugs checklist

| # | Item | Status | Reason (lines) |
|---|------|--------|----------------|
| 1 | Data only via ctx | OK | Only `bars`, `ctx.history`, `ctx.portfolio_value`, `ctx.positions`, `ctx.pending` (L13–38). |
| 2 | Next-open fills | OK | `ctx.close` / `ctx.buy` with default `at="next_open"` (L35, L38); spec 5 = next open. |
| 3 | Bar labels / clock | N/A | Daily, no clock-time rule; month taken from bar date (L20). |
| 4 | Indicator history | OK | No indicators; `len(spy) == 2` guard (L20); warmup_bars = 5 per spec (L8). |
| 5 | Window recomputed / no future | OK | `ctx.history("SPY", 2)` re-read each bar, ends at t (L19). |
| 6 | Live exit logic | OK | Every held symbol is closed on every executed signal (L34–35); held into next month only on a spec-mandated skip. |
| 7 | Pending buys vs slots | OK | Any pending order → skip (L26); only 2 symbols can ever be bought; max 2 positions. |
| 8 | No double exit | OK | `ctx.pending()` check (L26) before `ctx.close` (which also cancels). |
| 9 | Stop/target oco | N/A | No stops or targets (spec 3). |
| 10 | Sizing | OK | `floor(0.82 * PV * w / close_t)` from `ctx.portfolio_value` (L30–31); `q > 0` guard (L37). Verified: 2017-01-03 PV 100,000, SSO close 9.172 → 5364; UBT 61.3577 → 534. |
| 11 | Reversals | N/A | Long only. |
| 12 | Survivorship | N/A | ETFs only. |
| 13 | Late-launch ETFs | OK | UBT first bar 2010-01-21; missing-bar check (L26). In the data, SSO/UBT have no missing days vs SPY from launch to 2022, so the skip path fires only in Jan 2010 (outside every gauntlet window). |
| 14 | Absolute price levels | N/A | Relative sizing only. |
| 15 | Matching periods | OK | Daily → daily gauntlet (unseen starts 2010-11-01, after UBT launch). |
| 16 | No prints | OK | None. |
| 17 | Params line | OK | Engine-generated (run_one); nothing in the strategy affects it. |
| 18 | Cash never checked | OK | Checked on all 2010–2022 buy days (155 months from a 2010-01-01 start, plus runs starting 2010-11-01, 2017-01-01, 2017-02-01) at 10 bps slippage: max exposure at the fill open 83.3% (2010-11-02); cash never below +$16.6k. Sells fill before buys for each symbol (stable sort of market orders by placement, L34–38), so no negative cash appears even temporarily within a symbol. |
| 19 | Scaled positions | N/A | No partial sells/adds: each month is a full close then a fresh buy, so each row is a real one-month round trip (the trace confirms the IDs pair up 1,3 / 2,4). |
| 20 | MOC on last bar | N/A | No `at="close"`. On a last-bar signal the engine drops the next-open orders and closes at the last close; harmless. |
| 21 | % buffer vs gap | OK | 18% buffer against an observed max of 83.3% exposure; the worst gap would need to be ~+20% on the weighted book. |
| 22 | Multi-leg rows | OK (analyst note) | Code is correct, but each monthly signal books 2 rows (SSO + UBT) with the same `Entry Time`. Trades ≈ 24/yr are legs, not independent bets (the spec says so). **Analyst:** the spec's gate 5 drops one row (= one leg-month). Report it as written, and also report package P&L (sum P&L − Fees by `Entry Time`) and equity-curve gates (6, 7) as the main evidence. |

## Spec rule-by-rule

| Spec rule | Code | Status |
|---|---|---|
| Symbols SPY, SSO, UBT; 1Day; warmup 5 | L6–8 | OK |
| No SPY bar → do nothing | L13–14 | OK |
| Signal = first on_bar call with a SPY bar, or month ≠ previous SPY bar's | L17–22. `started` is set before the skip check, so a skipped first call still uses up the "first" signal. That matches the spec: the first call **is** the signal bar, and "skip this month" then applies. | OK |
| Missing SSO/UBT bar or any pending order → skip month | L26 (pending order on any symbol) | OK |
| Sell all held at next open, then buy both at next open | L34–38. Sells are placed first. The engine fills per symbol (SPY, SSO, UBT order) with a stable kind sort, so the SSO sell fills before the SSO buy, and the same holds for UBT. | OK |
| Sizing 0.82·PV·w / close_t, PV = ctx.portfolio_value before orders | L30–31 | OK |
| Max 2 positions; no stop/target/ranking/partial resizing | Only SSO/UBT bought; no other order types | OK |
| Extra rules | None found | OK |

Info only: spec §2 says UBT is "not yet saved". It is now in lab/data/1Day/UBT.csv (2010-01-21 onward).

## Trace (2017 H1 smoke)

1. Signal bar 2017-01-03 (first call of the test). PV 100,000; closes SSO 9.172, UBT 61.3577 → buy SSO 5364, UBT 534 (next open).
2. Fill 2017-01-04 at open: SSO 9.2041 → 9.2087 after +5 bps; UBT 61.233 → 61.2636.
3. Next signal 2017-02-01 (Feb ≠ Jan): close SSO 5364 and UBT 534, then buy SSO 5295, UBT 540, all at the next open.
4. Fill 2017-02-02: SSO sell at 9.3169 → 9.3122 after −5 bps, then the SSO buy at 9.3216. UBT is the same: sell, then buy.
5. Recorded row: SSO, Entry 2017-01-04, Exit 2017-02-02, qty 5364, (9.3122 − 9.2087)·5364 = 555.39, Order Ids 1,3. P&L matches.
6. Signals in H1: 01-03, 02-01, 03-01, 04-03, 05-01, 06-01. This is one per month on the first SPY bar of each month, with no skips.

No problems found.

VERDICT: PASS
