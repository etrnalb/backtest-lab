# 0048 — Code review (country long-term reversal)

Reviewed: `strategy.py` (60 lines) against `spec.md`, `lab/known_bugs.md` (1–22) and the FILL RULES in `tools/local_engine.py`.
Smoke run 2017-01-01..2017-06-30 (engine `run` output sent to /dev/null; trades written to a scratch folder; no performance
figures read). Exposure check 2010-11-01..2022-12-31 instrumented on fills only (cash and exposure, no P&L).

## Known bugs checklist

| # | Item | Status | Reason (lines) |
|---|---|---|---|
| 1 | Data only via ctx | OK | only `ctx.history`/`ctx.closes`/`bars` (L26, L42, L52, L58) |
| 2 | Next-open fills | OK | `ctx.close`/`ctx.buy` default `at="next_open"` (L56, L60); spec 5 = next open |
| 3 | Bar labels / clock | OK | only calendar month of SPY bars used (L27); no clock times |
| 4 | Enough history | OK | `len(closes) == need` with need = 757 (L37, L43); `warmup_bars = 757` (L12) |
| 5 | Window recomputed, no future | OK | closes fetched fresh each signal bar, ending at t (L42); no caching |
| 6 | Live exit logic for every holding | OK | every holding is sold on each executed monthly refresh (L55–56); skipped months only delay it; all 19 files have identical dates so a pending order can't stall forever |
| 7 | Pending buys before new positions | OK | any pending order skips the month (L33) |
| 8 | No double exit | OK | pending check (L33); `ctx.close` cancels the symbol's orders first |
| 9 | Stop/target OCO | N/A | no stops or targets |
| 10 | Sizing, whole shares, ≤100% | OK | P = cash + held qty × close (L52) = equity at close; qty = floor(0.9·P/5/close) (L58, `*`,`/`,`//` evaluate left to right); qty > 0 check (L59) |
| 11 | Explicit reversal | N/A | long only |
| 12 | Survivorship | N/A | ETF list |
| 13 | Missing bars / late ETFs | OK | `sym not in bars` skipped (L40); held-without-bar skips the month (L33); all files start 2010-01-04 |
| 14 | Absolute price levels | OK | only relative return (L44) |
| 15 | Matching gauntlet periods | OK | daily data, daily gauntlet |
| 16 | No printing | OK | none |
| 17 | Params line | OK | engine-generated; nothing in strategy affects it |
| 18 | Engine never checks cash | OK | 10% buffer; instrumented 2010-11..2022: 120 refresh fill days, max exposure at the fill open 90.4% (2022-09-02), cash never negative after a day's fills |
| 19 | Scaled positions | N/A | no partial sells/adds; a holding kept across months is sold and re-bought, giving a fresh row each month |
| 20 | MOC on last bar | N/A | no `at="close"`; open orders at test end are discarded, positions closed at last close |
| 21 | % buffer vs gap | OK | checked on actual signal days (see 18): worst 90.4% vs 100% |
| 22 | Multi-leg rows | N/A (note) | not hedged, but 5 rows per month share one Entry Time; see analyst notes |

## Spec rules

| Spec rule | Code | Status |
|---|---|---|
| Symbols/order, 1Day, warmup 757 | L9–12 | OK |
| No SPY bar → do nothing | L21–22 | OK |
| Signal = first call of test, then SPY month change vs previous SPY bar | L25–29: `ctx.history("SPY", 2)` = previous SPY bar from SPY's own history; flag set on first call even if later skipped (coder reading accepted: spec says the first call IS the signal bar, skip rules then apply) | OK |
| Skip if any pending or held ETF without bar | L32–34 | OK |
| Eligible: bar at t, ≥757 own bars; ret = close_t / close 756 bars back − 1 | L39–44 (`closes[0]` is 756 bars before t) | OK |
| < 12 eligible → skip | L45–46 | OK |
| Rank lowest first, tie alphabetical, first 5 | L49 sorted `(ret, sym)` | OK |
| Sell all held at next open, buys placed after sells | L55–60; same-symbol sell then buy keep placement order in the engine's stable sort → one closed row per holding per month | OK |
| P = cash + Σ qty·close_t of sold; qty = floor(0.90·P/5/close_t); 0 → no order | L52, L58–59 | OK |
| Max 5, no stop/target/resizing | L49 slice of 5; none | OK |
| No extra rules | — | OK |

## Trade trace (smoke run 2017 H1, independently recomputed from the raw files)
1. Signal bar 2017-01-03 (first call of the test; SPY idx 1762). 756-bar returns, lowest five: EWW, EWP, EWU, EWI, EWZ.
2. Book flat → P = 100,000; EWI close 17.7859 → qty = floor(90,000/5/17.7859) = 1012. Buy placed next open.
3. Fill 2017-01-04 open 17.7568 × 1.0005 = 17.7657 = trades.csv Entry Price, Qty 1012, order ids 4,6.
4. Next signal: 2017-02-01 (SPY month differs from 2017-01-31). EWI no longer in the bottom five (EWG in) → `ctx.close` placed.
5. Sell fill 2017-02-02 open 17.4954 × 0.9995 = 17.4867 = Exit Price; P&L = (exit − entry) × 1012, booked as one row.
6. Holdings kept (EWP, EWU, EWW) are also sold and re-bought at the same open → new rows each month (30 rows in 6 months = 5/month, matches spec's "60 a year").

## Warm-up and the unseen period
The engine calls `on_bar` once SPY's cursor ≥ 757 → first call 2013-01-07 (SPY bar #758), first fills 2013-01-08.
Unseen (2010-11-01..2016-12-31) therefore trades only ~4.0 of its ~6.2 years; ~2.2 years (≈35%) are idle cash but count in
CAGR, and BenchCAGR is measured from 2010-11. This handicaps gate 6 on unseen exactly as the spec's risk section accepts.
Build/strict/slip2/delay1m are fully warmed (delay1m's first call 2017-02-01 is also a month start).

## Notes for analyst / skeptic (not defects)
- Rows are per holding per month, including sell-and-rebuy of unchanged holdings: Trades counts monthly slices, not
  decisions; slices of one holding are correlated. Without-best-trade drops one monthly slice. Judge also on packages
  (sum P&L − Fees by Entry Time) and the equity-curve gates.
- The re-buy of unchanged holdings pays 2 × slippage per month by design (spec mandates full refresh); this is real cost.
- Engine fills orders per symbol in list order, so cash goes briefly negative mid-bar; final cash after each refresh is
  positive (checked), so no free leverage.

VERDICT: PASS
