# Review — 0051 stacked-donchian (SSO core + 0023 Donchian sleeve)

Reviewed: `spec.md`, `strategy.py` (68 lines), `lab/known_bugs.md` (#1–#24), FILL RULES in `tools/local_engine.py`.
Smoke test: `local_engine.py run ... --start 2017-01-01 --end 2017-06-30 > /dev/null` (exit 0). Trades checked with a scratch
harness over the same window (rows and invariants only; no performance numbers looked at). Synthetic-data test (fake random
walks, 2014–2016, one late-listed symbol) used to exercise the annual reset, slot cap and cash cap.

## Known-bugs checklist

| # | Item | Status | Reason (lines) |
|---|---|---|---|
| 1 | Data only via ctx | OK | Only `ctx.history` / `ctx.closes` / `bars` used (26, 35, 56, 66). |
| 2 | `at="close"` only if spec says MOC | OK | Spec §3/§5 require market-on-close; `fill="close"` (15, 37, 43, 68). |
| 3 | Bar time labels | OK | Daily bars only; reset uses `.t.year` of the 3 pm CT label (27). |
| 4 | Enough history / warmup | OK | `len == n_out+2` (36) and `len == n_in+2` (57); warmup_bars 102 = 101 closes before t + t (13). |
| 5 | Window has no future bars / not stale | OK | Windows end at t, signal uses `[-2]` = s, `[:-2]` = bars before s; t's close excluded from signal (36, 57-58). Recomputed every bar. |
| 6 | Every held symbol has live exit logic | OK | Loop over all `ctx.positions()` every bar (32-38); SSO exits through the annual reset (42-43). Held symbol without a bar today is checked on its next bar. |
| 7 | Count pending buys before opening slots | OK | All orders are MOC and fill immediately in `place()`, so no pending buys exist; `free` computed after exits (48-49), list cut to `[:free]` (60). Max 10 sleeve slots confirmed (real 2017 H1 run and synthetic run). |
| 8 | No duplicate exits | OK | MOC fills immediately; no resting orders; `ctx.close` cancels. |
| 9 | Stop/target OCO | N/A | No stops or targets. |
| 10 | Size from equity and current price; ≤100% | OK | `min(w*PV, 0.998*cash) // close_t` (65-66); cash re-read after each immediate fill. Peak exposure 99.85%, min cash > 0 (2017 H1); synthetic min cash > 0. |
| 11 | Explicit reversals | N/A | Long only; `ctx.close` sells exact held qty. |
| 12 | Survivorship (single stocks) | N/A | ETF list; the spec already names the hindsight risk (SMH, XBI). |
| 13 | Symbol missing from bars | OK | `sym not in bars` guards (33, 41, 54); `len` checks handle short history. Synthetic late listing ran without error. |
| 14 | Absolute price thresholds | OK | Only relative rules (Donchian comparisons, return ranking). |
| 15 | Data source / periods | OK | Daily, Yahoo 2010+; first bar in data 2010-01-04 for all 31 symbols, warmup done well before 2010-11-01. |
| 16 | No printing | OK | None. |
| 17 | Params line in stats.json | OK | Engine writes `start..end|slip|strict` in `run_one`; runner must confirm in each stats.json. |
| 18 | Engine never checks cash | OK | Sized at the same close it fills at, capped at 0.998×cash; 5 or 10 bps slippage fits inside the 0.2% buffer. |
| 19 | Scaled positions | N/A (note) | No partial sells or adds. SSO is fully sold and rebought each year: one SSO row per calendar year plus the end-of-test row. These are market-drift rows (see analyst notes). |
| 20 | MOC buy on last bar → zero-length row | APPLIES (analyst) | Any sleeve entry (or SSO buy, if not held) on the test's last bar creates an Entry Time == Exit Time row with P&L ≈ −2×slippage. Not a code bug. |
| 21 | % buffer vs overnight gap | N/A | Fills at the same close used for sizing; there is no gap between sizing and fill. |
| 22 | Multi-leg rows | N/A (note) | Not hedged. Core and sleeve are separate rows; the spec's gate 7 already splits them. |
| 23 | Same-bar round trips | N/A | Holds for days or months; only the #20 last-bar rows have Entry == Exit. |
| 24 | Adjustment-artifact jumps | OK | Scanned all 31 symbols 2010-2022 for \|1-day return\| > 15%: SSO/XLE/KRE/XHB/EWZ/VNQ in Mar 2020, KRE 2020-11-09 (vaccine news), EWZ 2017-05-18 (Brazil tape scandal), FXI 2022-03-16 (China policy rally). All real; none > 25%; SMH shows no break around its 2011 relaunch. |

## Spec vs code, rule by rule

| Spec rule | Code | Status |
|---|---|---|
| §2 symbols, order, SSO core, SPY in sleeve, 1Day, warmup 102 | 9-13; SPY not excluded from sleeve (54 only skips core) | OK |
| Act only on SPY bars | 19-20 | OK |
| Orders only for symbols with a bar at t, MOC | 33, 41, 54; `at="close"` | OK |
| Signals from s = t-1 (symbol's own previous bar) | `closes[-2]`, windows `[:-2]` | OK |
| Exit: close_s < min of 50 closes before s | 35-36 | OK (checked by hand on XLF, below) |
| Entry: close_s > max of 100 closes before s, needs 101 closes before t | 56-57 | OK |
| Reset bar: first call, or SPY year ≠ previous SPY bar's year | 26-28 | OK (synthetic: SSO rows break exactly at each new year) |
| Order (1) exits, (2) reset sell SSO, (3) buy SSO on reset or while none held, (4) entries | 31-38, 42-43, 44-45, 48-61 | OK |
| Core 0.50×PV, sleeve 0.049×PV, qty = floor(max(0,min(target,0.998×cash))/close_t), qty 0 = no order | 14, 65-68 | OK |
| Max 10 sleeve slots, SSO not counted; sold today not rebought today | 49, 54 (`sold`) | OK |
| Ranking: highest close_s/close_(s-100) − 1; ties alphabetical | 58-60: `closes[0]` = s-100; sort on `(-ret, sym)` | OK |
| Signal while holding ignored; no resizing; SSO reset only on reset bars | `sym in held` skip (54); no adds; SSO sold only when `reset` (42) | OK |

No missing, different or extra rules.

Minor observations (not problems): (a) if SSO ever lacked a bar on a reset day the reset would be skipped for that year. SSO
trades on every SPY day 2010-2022, so this cannot happen. (b) If a top-ranked candidate sizes to qty 0, the slot is not passed
to the next candidate. This matches the spec ("qty 0 = no order") and cannot happen at 4.9% of about $100k.

## Trade trace (XLF, 2017 H1 run; checked against raw bars)

1. Signal bar s = 2017-01-04: XLF close 19.8092 > max of the 100 closes before it, 19.7758. On 2017-01-04 itself
   (s = 01-03, close 19.6504) there is no signal, so no look-ahead.
2. Order on t = 2017-01-05: MOC buy, qty 251 = floor(0.049×PV / 19.6086). 252 shares would cost 4,941, above 0.049×PV; within the cash cap.
3. Fill on 2017-01-05 close: 19.6086 × 1.0005 = 19.6184 (trade row entry price 19.6184).
4. Exit signal s = 2017-04-13: close 19.2087 < min of the 50 closes before it, 19.4331 (2017-04-12 close 19.4604 was not below it).
5. Exit order on t = 2017-04-17 (the next bar; 04-14 was Good Friday): MOC sell at 19.5443 × 0.9995 = 19.5345 (row exit price 19.5345).
6. Recorded P&L = (19.5345 − 19.6184) × 251 = −21.05, the same as the engine. Order ids 3, 12.
7. Core: SSO bought on the first call (2017-01-03, id 1, 5,451 shares ≈ 50% of PV); in the synthetic run it is sold and rebought on
   the first bar of each year.

## Analyst notes

- **Core rows:** SSO books one row per calendar year (reset on the first bar of the year) plus an end-of-test row. Build has
  about 6 SSO rows, unseen about 7 (Nov-Dec 2010 stub first). They are leveraged market drift and should dominate the top of
  the P&L list. Gates 1-5 count them as the spec says. **Gate 7 (sleeve rows only = symbol ≠ SSO) is the real test of the
  sleeve's edge.** Report sleeve and core P&L separately.
- **Gate 5 (without best trade):** the best row by P&L − Fees will very likely be an SSO year row (e.g. a strong year for stocks).
  Apply the gate exactly as pre-registered, but name the dropped row, and also report sleeve PF without the best sleeve row
  for information.
- **#20 last-bar rows:** any row with Entry Time == Exit Time == the test's final bar is an end-of-test artefact (MOC buy on the last
  bar, P&L ≈ −2×slippage). Drop or flag them, and say how many there were. Rows with Entry == Exit on other bars should not exist.
  If you find any, report them as a bug.
- **End-of-test rows:** positions still open at the end (SSO plus up to 10 sleeve ETFs) are closed at the last close. These are
  mark-to-market rows, not exit signals.
- **strict test:** there are no limit orders, so `strict` should match `build` exactly. That gate passes trivially and shows nothing
  about fill quality. Do not count it as evidence. `delay1m` starts 2017-02-01; its first bar is a reset bar (SSO bought then).
- **Exposure:** the book runs at about 99-99.85% invested once the sleeve is full; TimeInvested will be ~100% because of the core.
  Holding/MAE/MFE stats are valid per row (no scaling), but SSO rows are about one year long by construction. Exclude them from
  holding-time stats for the sleeve.
- **Real large moves:** Mar 2020 (SSO −23% on 2020-03-16, several sector/country ETFs ±15-20%), KRE 2020-11-09, EWZ 2017-05-18,
  FXI 2022-03-16 are genuine. No data artefacts to remove.
- **Hindsight:** the spec says the rules were copied from 0023 after its results were seen. The skeptic should weigh gate 7 against
  0023's own sleeve PF rather than treat it as fresh evidence.

VERDICT: PASS
