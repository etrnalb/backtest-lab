# Review — 0033 country-ETF overreaction, hedged with SPY

Reviewed: `strategy.py` (54 lines) against `spec.md`, `lab/known_bugs.md` (1–19), and the FILL RULES in `tools/local_engine.py`.
Checks run: smoke run 2017-01-01..2017-06-30 (behaviour only), a run ending on a signal day (2017-03-01), and two synthetic
fake-data runs (a held country missing a bar; back-to-back signal days). No performance figures were looked at or recorded.

## Known-bugs checklist

| # | Item | Status | Reason (lines) |
|---|------|--------|----------------|
| 1 | Data only via ctx | OK | Only `bars`, `ctx.closes`, `ctx.positions`, `ctx.portfolio_value` (19–45). |
| 2 | at="close" only if spec says MOC | OK | Spec 5 says market-on-close for entry and exit; every order uses at="close" (25, 49–54). The signal (SPY close_t vs close_t-1) is computed from the same close, which spec 5 justifies (order by about 2:50 pm CT). |
| 3 | Bar time labels | OK | Daily only; no clock-time rules. Rows are stamped 15:00 CT. |
| 4 | Enough history / warmup | OK | `len(spy) < 2` guard (31), countries need `len(closes(s,2)) == 2` (38); warmup_bars = 5 (13). |
| 5 | Window indicators recomputed | OK | Nothing cached; the SPY move is recomputed every bar (30–33). |
| 6 | Every position has live exit logic | OK | Every held symbol is checked every bar where SPY has a bar (23–25). A symbol with no bar waits until it has one (spec 3); confirmed with fake data: the EWJ leg entered 01-08 with no bar on 01-09 exited 01-10, and no new entry happened while it was still held. |
| 7 | Pending buys before opening slots | OK | MOC orders fill inside `place()`, so no order is ever pending; entry only when `ctx.positions()` is empty (28). |
| 8 | Second exit while one is pending | OK | Nothing is ever pending; `ctx.close` also cancels. |
| 9 | Stop and target share an oco | N/A | No stops or targets (spec: none). |
| 10 | Sizing from portfolio_value, whole shares, at most 100% | OK | `value` read once after exits and before entries (43); `math.floor` (44–45). Gross is at most 7×7% + the same again for the hedge = 98% of pre-entry value at close_t. Smoke max gross/equity was 97.9%. In a fake-data worst case (no rounding loss) gross/post-slippage equity was 98.008%, because the entry slippage lowers equity after sizing. That is within the spec's "read once before placing entry orders" definition, so not a problem. |
| 11 | Reversal explicit | OK | All positions are closed (filled at once) before any new entry, so an order never crosses zero. Back-to-back signals (fake data, 01-08 short countries, 01-09 long countries) gave a clean close and a fresh entry at the same close, with separate rows. |
| 12 | Survivorship (single stocks) | N/A | Country ETFs only. |
| 13 | Symbol missing from bars | OK | `sym in bars` before closing (24); `s in bars` for eligibility (38). The engine would raise on an at="close" order with no bar, and the code never places one. |
| 14 | Absolute price thresholds | OK | Only a relative SPY move and sizing from price. |
| 15 | Data source / periods | OK | Daily, Yahoo 2010+. All 8 symbols are now saved in `lab/data/1Day` (spec 2's "not yet saved" note is out of date). The ETFs all launched before 2010. |
| 16 | No prints | OK | None. |
| 17 | Params line in stats.json | N/A at review | The runner must check this per test. |
| 18 | Engine never checks cash | OK | Entries are sized from the same close they fill at, with no gap. Longs take about 49% of equity and the hedge short brings in cash, so cash never goes negative (smoke minimum cash/equity was above 99%). Leverage is not needed. |
| 19 | Scaled positions | N/A | No partial sells or adds. Every row is one full round trip of one leg. |

## Spec rules vs code

| Spec rule | Code | Status |
|---|---|---|
| No SPY bar: do nothing | 19–20 | OK |
| Exit first: close every held position at this close; a symbol without a bar waits for the first later bar where it and SPY both trade | 23–25 (SPY check at 19 covers "and SPY") | OK |
| Entry only if all positions are now zero | 28–29 | OK |
| s = SPY close_t/close_t-1 − 1; act only if abs(s) ≥ 0.01 | 30–35 (`abs(move) < 0.01` returns) | OK |
| Eligible = bar at t and at least 2 bars; none means do nothing | 38–40 | OK |
| n = floor(0.07·PV/close_t), PV read once before entries | 43–44 | OK |
| H = floor(Σ n·close_t / SPY close_t) | 45 | OK |
| s ≤ −1%: buy countries, short SPY; s ≥ +1%: short countries, buy SPY; all at close | 47–54 | OK |
| Gross at most 98%, at most 8 positions | at most 7 countries + SPY = 8; gross see #10 | OK |
| No ranking, stop or target; consecutive signals close and reopen at the same close | none present; fake-data check OK | OK |
| Params: 1%, 7% | `params` (14) | OK |
| Extra rules not in the spec | none | OK |

Short accounting (engine `fill`/`record`): `ctx.sell` from flat opens qty < 0 at close·(1 − slip). `ctx.close` buys −qty, and
P&L = (exit − avg)·close_q with close_q < 0, so a short gains when price falls. Direction = "Sell". Slippage is built into the
fill prices, so the `Fees` column is 0 (commission $0), and P&L is already net of slippage.

## Trace (2017-03-01 signal, from the smoke run)

1. 2017-03-01 bar (15:00 CT). SPY close 203.1346 → 205.9779 = +1.40%, which is ≥ 1%. So: short the countries, buy SPY.
2. Flat at the start of the bar, all 7 countries eligible. PV read once = 100,000. EWJ n = floor(7000/42.9723) = 162.
3. H = floor(Σ n·close / 205.9779) = 237 SPY. Orders fill at once inside `place()` at this bar's close.
4. EWJ fill: sell 162 at 42.9723·(1−0.0005) = 42.9508. SPY fill: buy 237 at 205.9779·1.0005 = 206.0809.
5. 2017-03-02 bar: SPY has a bar, so the loop at line 23 closes all 8. EWJ is bought back at 42.566·1.0005 = 42.5873.
6. Row: `2017-03-01T15:00-06:00, EWJ, 2017-03-02T15:00-06:00, Sell, 42.9508, 42.5873, 162`, P&L = (42.5873−42.9508)·(−162),
   Fees 0, ids `1,9`. The SPY leg is its own row: `..., SPY, ..., Buy, 206.0809, 204.5785, 237`, ids `8,16`.
7. All rows in the smoke run were held 1 day, with 8 rows per Entry Time. Gross was always at most 98% and net exposure stayed within ±0.2% of equity.

## Notes for runner / analyst (not defects)

- **Hedge legs are separate trades.csv rows.** One signal day gives up to 8 rows (7 country legs + 1 SPY leg) sharing the
  same `Entry Time`. The SPY row has the opposite Direction to the country rows. So `Trades` counts legs, not signals: the
  ≥30-trade gate is met by about 4 signal days. Per-row PF and win rate show each leg's direct exposure, not the hedged edge.
  Gate 5 ("without best trade") drops a single leg, often the SPY hedge on a big reversal day. That is not a package, so
  gate 7 (package PF, grouped by `Entry Time`) is the meaningful one. Grouping by Entry Time is reliable here: at most one
  entry per day, and a leg that exits late (a country with a missing bar) keeps its original Entry Time.
- **Positions opened on the last bar of a test** are closed by the engine's end-of-test fill at the same close. This gives up
  to 8 rows with Entry Time = Exit Time and P&L = minus the slippage only (confirmed with a run ending 2017-03-01). The effect
  is small and pessimistic. The analyst may drop rows where Entry Time = Exit Time, but should say so if they do.
- MAE/MFE are recorded per leg from intraday high/low, which an MOC 1-day hold never sees. Ignore them.
- Borrow fees and short availability are not modelled (spec 7 already says this).
- Exposure can briefly reach about 98.01% of post-slippage equity at entry (see #10). It is within the spec's definition.

VERDICT: PASS
