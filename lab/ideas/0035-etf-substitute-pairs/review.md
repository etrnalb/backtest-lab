# Review — 0035 substitute-ETF pairs

Reviewed: spec.md, strategy.py (76 lines), lab/known_bugs.md (1–19), FILL RULES + Engine/Ctx in tools/local_engine.py.
Smoke run 2017-01-01..2017-06-30 (behaviour only, no performance looked at). Data: all 13 symbols saved
(EWA/EWC are now in lab/data/1Day, so the spec note "not yet saved" is out of date). All 12 traded symbols have
exactly the same 4257 dates as SPY (2010-01-04..2026-12-04). Not one date is missing from either leg of any pair.

## Known bugs checklist

| # | Item | Status | Reason (lines) |
|---|---|---|---|
| 1 | Data only via ctx | OK | Only `ctx.history` (L24) and `bars` (L36,41,67). No file or global price data. |
| 2 | Next-open fills | OK | `buy/sell/close` default `at="next_open"` (L53-54, 71-75). Spec §5 next open. |
| 3 | Bar timestamps | OK | Daily rules only. No clock-time logic. |
| 4 | Enough history | OK | L26 requires `len == 60` for both legs. warmup_bars=65 (L14) on SPY cursor. |
| 5 | Window recomputed, no future | OK | z is recomputed every processed bar from `history(…,60)` ending at t (L24-32). Nothing is cached. |
| 6 | Live exit logic for every holding | OK | Each held pair is checked on every processed bar (L47-56). Latent risk: if one leg ever loses a date, the identical-dates rule (L26, spec §3) freezes that pair, including its exits, for up to 60 bars. Current data has 0 mismatches, so this never happens now. Re-check after `data.py update`. |
| 7 | Pending orders vs slots | OK | One slot per pair. L41 skips a pair with any pending order, so it can't double-enter. Symbols don't overlap between pairs. |
| 8 | No second exit while pending | OK | L41 skips pairs with pending orders. `ctx.close` cancels first. |
| 9 | Stop/target OCO | N/A | No stop or target orders (spec §3). |
| 10 | Sizing | OK | L66-69: `0.98*PV/12/close_t`, floor, both legs or neither. This matches the spec. Max gross/equity in the smoke run was **0.665**. Max \|net\|/equity was 0.010. Gross is ≤98% of PV at each entry but can drift above that later (spec §7 accepts drift; no cap by design). |
| 11 | Explicit reversals | OK | An entry needs `position(a)==0` (L47). Positions are closed with `ctx.close`. Nothing ever crosses zero in one order. |
| 12 | Survivorship (stocks) | N/A | ETFs only. Spec §7 notes the pairs were chosen with hindsight. |
| 13 | Missing bars / late ETFs | OK | L41 checks that both legs are in `bars`. L36 checks SPY. All symbols start in 2010. |
| 14 | Absolute price levels | OK | Uses only the log ratio z-score. No price thresholds. |
| 15 | Data period | OK | Daily, so the daily gauntlet periods apply. |
| 16 | No prints | OK | No print statements. |
| 17 | Params line | N/A | Engine side. The runner checks it. |
| 18 | Engine never checks cash | OK | Book is market-neutral: net exposure is about 0, so cash ≈ equity (min cash/equity in smoke run was 0.997). Shorts never push cash negative. Long legs are at most about 49% of PV. |
| 19 | Scaled positions | N/A | No adds or trims. Each leg is one entry and one exit, so it gets exactly one trades.csv row. |

## Spec rules vs code

| Rule | Status | Lines |
|---|---|---|
| No SPY bar → do nothing | OK | L36 |
| Pair processed only with both bars, identical 60 dates, no pending; else no counter advance | OK | L41, L26 (`continue` before age/blocked change) |
| x = ln(A/B), population sd, sd=0 skip | OK | L28-32 (`pstdev`, `fmean`) |
| Entry z≤-2 buy A/short B; z≥+2 short A/buy B; age=0 | OK | L63, L70-76 |
| Age: +1 per processed bar after signal; fill bar = age 1 | OK | L50. Smoke run: EWA/EWC signal 02-22, fill 02-23, time exit signalled 03-22 = processed bar 20 |
| Exit long A & z≥0 / short A & z≤0 / age≥20, both legs | OK | L51-54 (held>0 ⇔ long A) |
| Age-only exit blocks; z exit (even if age≥20 too) doesn't | OK | L55 `blocked = not reverted` |
| Block clears on first processed bar with \|z\|<2; entry only from following bar | OK | L58-61. Clearing starts on the bar after the exit signal. In the smoke run, all 6 blocks cleared on the exit fill bar and none re-entered that bar. |
| No re-entry on exit bar (read as the exit SIGNAL bar) | OK | L56 `continue`. A pair that exits on z can re-enter from the exit fill bar onward, which is consistent with this reading. |
| Sizing floor(0.98·PV/12/close_t), either qty 0 → neither | OK | L66-69 |
| Max 6 pairs, one slot each, no stop/target/resize | OK | Structural. Held pairs `continue` at L56. |
| Params window 60 / entry 2 / exit 0 / hold 20 | OK | L15 |
| Extra rules | None | — |

## Short accounting (engine check)
`sell` opens qty<0 at open·(1−slip). `close` buys back at open·(1+slip). Both slippage directions are against us.
`record` P&L = (exit − avg)·(−qty) is correct for shorts. Direction is "Sell" and Quantity is abs. Equity marks shorts at
−qty·last close. Verified on XLU below.

## Gate 7 grouping (note for the analyst, not a code problem)
- The legs of a pair always fill on the same bar, because the calendars are identical and the L41 pending guard exists.
  Entry Times always match within a pair. Exits match too.
- **Different pairs can share an Entry Time.** This happened twice in the 6-month smoke run (2017-02-23 EWA/EWC + XLI/IYT;
  2017-03-03 XLK/SMH + XLF/KRE). Gate 7 must group by **(pair, Entry Time)**, mapping each symbol to its pair. Grouping by
  Entry Time alone would merge 4 legs into one "pair trade".

## Trace (XLP/XLU, smoke run)
1. 2017-01-12 (signal bar): z = −2.019 (it was −1.942 the day before). Pair flat, not blocked → buy XLP, short XLU. age=0.
2. Qty: 0.98·100000/12 = 8166.7 → XLP 8166.7/39.6467 → 205; XLU 8166.7/17.8936 → 456.
3. 2017-01-13 open fills: XLP 39.6467·1.0005 = 39.6665; XLU short 17.8567·0.9995 = 17.8478. age=1 (z −1.73, hold).
4. 2017-01-20: age 6, z = +0.097 ≥ 0 with long A → "z exit" both legs. Not blocked.
5. 2017-01-23 open fills: XLP sold 40.486·0.9995 = 40.4658; XLU covered 17.9415·1.0005 = 17.9505.
6. Rows: XLP Buy 205, P&L (40.4658−39.6665)·205 = 163.84 ✓; XLU Sell 456, P&L (17.8478−17.9505)·456 = −46.83 ✓.
   Both rows have Entry Time 2017-01-13 and Exit Time 2017-01-23.

## Fixes required
None.

VERDICT: PASS
