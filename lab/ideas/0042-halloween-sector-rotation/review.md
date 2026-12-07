# Review — 0042 halloween-sector-rotation

Reviewed: spec.md, strategy.py (44 lines), lab/known_bugs.md (1–22), FILL RULES in tools/local_engine.py.
Smoke run: `run --start 2017-01-01 --end 2017-06-30` (output sent to /dev/null) plus an instrumented copy of the engine loop
in the reviewer scratch folder (behaviour only: orders, fills, qty, exposure; no performance figures recorded).

## Known bugs checklist

| # | Item | Status | Reason (lines) |
|---|---|---|---|
| 1 | Data only via ctx | OK | Only `bars`, `ctx.history`, `ctx.positions/pending/portfolio_value` (L18–44). WINTER/SUMMER are symbol lists, not prices. |
| 2 | Next-open fills | OK | `ctx.close`/`ctx.buy` use the default `next_open` (L40, L44); spec 5 = next open. |
| 3 | Bar time labels | OK | Only the calendar month of daily bars is used (L25, L28); 15:00 CT label is always the same date. |
| 4 | Enough history / warmup | OK | Only 2 SPY bars needed; `warmup_bars = 5` (L12); `len(spy) == 2` checked (L25). |
| 5 | Indicator windows | N/A | No indicators. Month test recomputed every bar from `ctx.history` (L22–25). |
| 6 | Live exit logic | OK | Every held symbol is closed on every executed signal (L39–40); a skipped month keeps positions until next month's signal, as the spec says. |
| 7 | Pending buys vs slots | OK | Signal skipped if anything is pending (L32); at most 4 buys placed (L41–44). Verified: never >4 buys per signal. |
| 8 | Double exit | OK | Skipped while any order is pending (L32); `ctx.close` cancels the symbol's orders. |
| 9 | Stop/target oco | N/A | No stops or targets (spec 3). |
| 10 | Sizing | OK | `0.92 * portfolio_value / n` read once (L36), `int(size // close)` and `qty > 0` (L42–43). |
| 11 | Reversals | N/A | Long only. |
| 12 | Survivorship | N/A | Sector ETFs only. |
| 13 | Missing symbols | OK | Skip if any target/held symbol lacks a bar (L32); all 7 SPDR sectors exist since 1998. |
| 14 | Absolute price levels | N/A | No price thresholds. |
| 15 | Data period | OK | Daily, standard daily gauntlet. |
| 16 | No printing | OK | No print. |
| 17 | Params line | OK | Engine-generated; nothing in the strategy affects it. |
| 18 | Engine never checks cash | OK | Exits and entries fill at the same open; sells are ordered before buys per symbol (L39–44, the engine's stable sort). Measured on all 146 fill days, Nov 2010–Dec 2022: max gross exposure at the fill open is 92.81% (2010-11-02); cash stays ≥ 7.19% of equity. |
| 19 | Scaled positions | OK / note | No partial sells. Each monthly refresh is a full close + new entry, so each row is one sector-month (see analyst note). |
| 20 | MOC on last bar | N/A | No `at="close"`. End-of-test positions are closed by the engine at the last close (normal). |
| 21 | % buffer is not a cash cap | OK | Checked on real signal days as requested: worst exposure 92.81%, well below 100%. The 8% buffer covers the gaps seen 2010–2022, including the 2020 months. |
| 22 | Multi-leg rows | Note | Not hedged, but each month books 3–4 rows with the same Entry Time. See analyst note. |

## Spec rule by rule

| Spec rule | Code | Status |
|---|---|---|
| No SPY bar → do nothing | L18–19 | OK |
| Signal = first call with a SPY bar, or SPY month differs from previous SPY bar | L22–26 (`started` set only after the SPY check) | OK. Coder's reading (first call signals even mid-month) is the literal spec. In the gauntlet every start date falls on the first trading day of a month anyway (2017-01-03, 2010-11-01, 2017-02-01). |
| Target set by month of t | L5–6, L28 | OK (11,12,1–4 → XLI, XLB, XLY, XLK; 5–10 → XLP, XLU, XLV) |
| Skip month if a target/held symbol has no bar or any order is pending | L32 | OK. Coder's reading (not retried until next month) matches "skip this month". Observed 0 skipped months in 2010-11..2022. |
| Sell all held at next open, then buy all targets at next open, equal weight | L39–44 | OK. Sells placed first. A held symbol that is also a target gets a sell then a buy (both fill at the same open; the engine books the sell row first). |
| qty = floor(0.92 * PV / n / close_t), PV read once | L36, L42 | OK. Checked: XLI 2017-01-03 close 53.1662 → floor(23000/53.1662) = 432 = filled qty. |
| Max positions 4; no stop/target/ranking/resizing | — | OK. No extra rules. |
| SPY calendar/benchmark only | L10; never traded | OK |
| warmup_bars 5, daily, symbols in spec order | L10–12 | OK |

No missing, different or extra rules.

## Trade trace (smoke run 2017 H1)

1. Signal bar 2017-01-03 15:00 CT: first call with a SPY bar (also first bar of January). Month 1 → WINTER; nothing held, nothing pending.
2. PV read once; size = 0.92 × PV / 4. XLI close 53.1662 → qty 432. Market buys placed for XLI 432, XLB 1115, XLY 618, XLK 1039 (next open).
3. Fill bar 2017-01-04: XLI filled at open × 1.0005 = 53.3373 (matches the engine's slippage rule).
4. Next signal 2017-02-01 (SPY month changed from Jan to Feb): 4 `monthly sell` (ctx.close) placed first, then 4 `monthly buy`.
5. Fill 2017-02-02 open: XLI −432 at open × 0.9995 = 53.6321, then +438 new.
6. trades.csv row: Entry 2017-01-04, XLI, Exit 2017-02-02, qty 432, 53.3373 → 53.6321; P&L = (exit − entry) × 432, matches the engine formula.
7. Season switch 2017-05-01: 4 winter sells + 3 summer buys (XLP, XLU, XLV) placed, filled 2017-05-02 open.

## Notes for the analyst (not code problems)

- Trade rows are sector-months: ~42 rows/yr sharing one Entry Time per month, but only 2 real decisions a year (spec 6 says so).
  Per-row PF and win rate mostly measure the market's monthly drift. "Without best trade" removes one sector-month, as the spec's gate 5
  defines. Also show per-month packages (sum P&L − Fees by Entry Time) and per-season results, and lean on the equity-curve / vs-SPY gates.
- Monthly sell-then-rebuy of the same ETF pays 2 × slippage on the whole book every month. That is conservative and is what the spec asks for.

VERDICT: PASS
