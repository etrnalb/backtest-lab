# Review — 0039 stock momentum 12-1 (S&P 100, top 10, monthly)

Reviewed: spec.md, strategy.py (71 lines), lab/known_bugs.md (1–22), FILL RULES in tools/local_engine.py.
Smoke run: `local_engine.py run ... --start 2017-01-01 --end 2017-06-30` (output to /dev/null) and a behaviour probe over
2010-11-01..2022-12-31 (scratch folder only; no performance figures looked at or recorded).

## Data / universe
- All 102 symbols load (SPY + 101). The list matches lab/universes/sp100.txt in file order with **BK replaced by BNY**
  (BNY.csv present, bars 2010-01-04 onward). BRK.B loads (data.py converts to BRK-B for Yahoo).
- Late listings (no bars before): TSLA 2010-06-29, GM 2010-11-18, META 2012-05-18, NOW 2012-06-29, ABBV 2013-01-02,
  UBER 2019-05-10, PLTR 2020-09-30, GEV 2024-03-27. Handled: skipped when not in `bars` (l.44) and ineligible until
  253 own bars exist (l.46-47).
- No missing bars vs the SPY calendar for any symbol 2010–2022; no non-positive/NaN prices.

## Known-bugs checklist
| # | Status | Reason (lines) |
|---|---|---|
| 1 | OK | Only `ctx.history/closes`, `bars`, `ctx.cash/portfolio_value`; tickers hardcoded, no file reads (l.9-16). |
| 2 | OK | All orders default next open (l.59, l.70); spec 5 says next open. |
| 3 | OK | Daily only; month taken from SPY bar dates (l.31), no clock-time rule. |
| 4 | OK | `len(c) == need` with need = 253 (l.41, l.47); warmup_bars = 253 (l.18). |
| 5 | OK | Momentum recomputed from fresh closes on every signal bar (l.43-48); nothing cached. |
| 6 | OK | Every held stock is in the universe and is re-ranked every month (l.43-59); a held stock always has 253 bars so it is always eligible. Skips (pending / held stock without bar / <50 eligible) are spec rules; probe: longest stretch with pending orders = 1 bar, no gaps in data, so no stuck positions. |
| 7 | OK | Signal skipped if any order pending (l.37); only non-held targets bought; max positions observed = 10. |
| 8 | OK | No second exit possible (pending check l.37); `ctx.close` cancels per symbol. |
| 9 | N/A | No stops/targets. |
| 10 | OK | Per-buy cap 0.88·PV/10 and cumulative cap 0.88·(cash + sale proceeds) (l.54-71); whole shares, qty>0 only. |
| 11 | N/A | Long only. |
| 12 | OK (risk) | Single stocks chosen today = survivorship; stated in spec 1 and 7 and in docstring (l.3). Skeptic must discount. |
| 13 | OK | Missing symbols skipped (l.44); held stock without bar → month skipped (l.37). |
| 14 | OK | Only ratios of closes; no absolute price thresholds. |
| 15 | OK | Daily data, daily gauntlet periods. |
| 16 | OK | No prints. |
| 17 | N/A | Engine-produced; runner checks Params line. |
| 18 | OK | Buys capped by cash + same-open sale proceeds with 12% buffer. Probe 2010-11..2022-12: cash never negative at any bar close; max gross exposure 99.6% (2021-08, held winners drifting, no new buys over cash). |
| 19 | OK (note) | No partial sells or adds: held targets untouched, buys only for non-held names, so each row is one round trip. Note for analyst: long-held winners end as large end-of-test rows (spec 7 already flags this; without-best gate matters). |
| 20 | N/A | No market-on-close orders. |
| 21 | OK | Checked empirically over every 2010–2022 signal day (141 days with orders): 12% buffer never let cash go below zero. |
| 22 | N/A | Single-leg positions. |

## Spec rule by rule
| Rule | Status | Lines |
|---|---|---|
| Symbols: SPY first, sp100 order, BK→BNY, 101 tickers, hardcoded | OK | 9-16 (verified equal to file list programmatically) |
| SPY never traded | OK | loop starts at `symbols[1:]` (l.43) |
| Daily, warmup 253 | OK | 17-18 |
| No SPY bar → nothing | OK | 26-27 |
| Signal: first SPY on_bar call, then SPY month change vs previous SPY bar | OK | 30-34 (`started` set only after a SPY-bar call) |
| Skip month if any pending order or held stock lacks bar | OK | 36-38 |
| Eligible: bar at t and 253 own bars | OK | 44-47 |
| mom = c[-22]/c[0] - 1 over 253 own closes (12-1: skips latest 21 bars) | OK | 48 (skip=21 → index -22) |
| <50 eligible → skip | OK | 49-50 |
| Rank desc, ties alphabetical, top 10 | OK | 51 |
| Sell held not in target at next open; keep held targets untouched | OK | 56-59, 65-66 |
| All sells placed before any buy | OK | 56-59 then 64-71; probe: sells-before-buys on all 141 order days |
| PV = portfolio_value; P = cash + Σ qty·close_t of sold; S = 0.88·P | OK | 54-58, 62-63 |
| qty = floor(max(0, min(0.88·PV/10, S))/close_t); S -= qty·close_t; qty 0 = no order | OK | 67-71 |
| Max 10 positions, no stop/target/trim | OK | structural; probe max = 10 |
| Extra rules not in spec | none | `min_eligible` param = spec's 50 |

Note (no action): the engine fills next-open orders in symbol order, not placement order, so a buy may fill before a sell
within the same open; final cash is identical, and cash at every bar close stayed non-negative.

## Trade trace (smoke run 2017 H1, scratch output)
1. Signal bar 2017-01-03 (first SPY on_bar call of the test → signal). DE eligible; window c[0] = 2016-01-04 close,
   c[-22] = 2016-12-01 close (21 bars before t, i.e. December skipped; nothing after t used). DE ranked in top 10.
2. Sizing: 0.88·100,000/10 = 8,800 < S; qty = floor(8,800 / 89.8886) = 97 → `ctx.buy("DE", 97)` at next open.
3. Fill 2017-01-04 at open 90.1391 × 1.0005 slippage = 90.1842 (trades.csv Entry Price matches).
4. Signal bar 2017-02-01 (month change): DE no longer in top 10 → `ctx.close("DE")`.
5. Fill 2017-02-02 at open 92.5667 × 0.9995 = 92.5204 (Exit Price matches).
6. Recorded P&L equals (Exit − Entry) × 97 to the cent; Fees 0 (no commission). One row per round trip.

## Notes for downstream
- Analyst/skeptic: survivorship is severe (spec 1, 7); compare with equal-weight hold of the list. End-of-test rows of
  long-held winners can dominate (bug 19 note).
- No new bug class found; known_bugs.md unchanged.

VERDICT: PASS
