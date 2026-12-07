# 0064 — Code review (earnings-season industry drift)

Reviewed: `spec.md`, `strategy.py` (76 lines), `lab/known_bugs.md` (1–25), FILL RULES + `Ctx`/`Engine` in `tools/local_engine.py`.

## Known-bugs checklist

| # | Item | Status | Reason (lines) |
|---|---|---|---|
| 1 | Data only via ctx | OK | Only `bars`, `ctx.history`, `ctx.cash`, `ctx.positions` (L23, 65, 48, 35, 74). No files, no globals. |
| 2 | MOC fills only if spec says so | OK | All orders `at="close"` (L36, 47, 52, 76); spec 3 and 5 say market-on-close. |
| 3 | Bar time labels | OK | Daily bars at 15:00 CT; MOC fills at the same bar's close; ranking uses `h[-2]` (previous bar, L69), so the signal is known before the close. |
| 4 | Enough history / warmup | OK | warmup 0 per spec. `base` must exist (L66–68), and then `h[-1]` is dated on/after the 1st, so `len(h) >= 2` and `h[-2]` exists. With day >= 25, 30 bars reach about 6 weeks back. |
| 5 | Window recomputed, no future bars | OK | `ctx.history` is recomputed on every event (L65) and ends at t; t's own close is not used for the score. |
| 6 | Live exit logic for every position | OK | The exit loops over all `ctx.positions()` (L35) and depends only on dates. SPY is the permanent core and is re-bought at exit (L38). Exits pause only on incomplete bars, as the spec requires. All 15 series have identical bar counts (3272 to 2022), so incomplete bars never happen in 2010–2022. |
| 7 | Pending buys vs slots | N/A | All fills are immediate MOC; no pending orders exist. Max 3 sectors from `scores[:3]` (L71). |
| 8 | Double exit while pending | N/A | MOC fills immediately; `ctx.close` cancels any orders. |
| 9 | Stop/target oco | N/A | No stops or targets (spec: none). |
| 10 | Sizing, whole shares, ≤100% | OK | Spec sizes from `ctx.cash` after the SPY sale (cash = equity), `int(budget // close)` with qty > 0 guard (L48–52, L74–76). Worst case: 0.998 × (1 + 0.001 at slip2) = 99.9% < 100%. Hand check: 515 SPY × 193.58 = $99.7k ≤ $100k. |
| 11 | Explicit reversals | N/A | Long only. |
| 12 | Survivorship (single stocks) | N/A | ETFs only. |
| 13 | Missing bars / late ETFs | OK | L23 returns early before any state change (`started` is set after the check, L26–27). All 15 symbols have data from 2010-01-04. |
| 14 | Adjusted price levels | OK | Only ratios (L69). |
| 15 | Data source / periods | OK | Daily; the daily gauntlet is used. |
| 16 | No printing | OK | None. |
| 17 | Params line | OK | Engine-generated. The runner must confirm dates and slippage in each stats.json. |
| 18 | Engine never checks cash | OK | Same-bar MOC: sells fill before buys on the same bar (L36→38, L47→52), so `ctx.cash` already includes the proceeds. No overnight gap. |
| 19 | Scaled positions | N/A | No partial sells or adds; every buy opens a fresh position. |
| 20 | MOC buy on last bar | OK (watch) | No entries or exits happen in December, so the last bar of build/unseen/slip2/strict/delay1m (Dec 30) cannot hold a new MOC buy. The final rows are the engine closing a SPY core held since the Nov exit. These are real mark-to-market rows, not zero-length. Analyst: flag any row with Entry Time == Exit Time; none are expected. |
| 21 | % buffer vs gap | N/A | No next-open fills, so the gap does not matter. |
| 22 | Multi-leg rows | APPLIES (analyst note) | Each event books 3 sector rows with the same Entry Time, plus SPY core rows. See analyst notes. |
| 23 | Same-bar round trips | N/A | Not this design. |
| 24 | Spin-off/adjustment jumps | OK | I scanned all 15 symbols from 2010 to 2022 for |daily return| > 12%. The only hits are in March 2020 and on 2020-11-09 (vaccine news), all real. XLF around the XLRE carve-out (Sep 2016) shows no jump, and Sep is outside every ranking/holding window anyway. |
| 25 | Hard-coded calendars | N/A | The calendar is computed from `t` (months 1/4/7/10, day ≥ 25); there is no list that can run out. |

## Spec rule-by-rule

| Spec rule | Code | Status |
|---|---|---|
| Symbols / order / 1Day / warmup 0 / SPY benchmark | L10–13 (engine default benchmark SPY) | OK |
| Complete bars only, no state change otherwise | L23–24 | OK |
| All MOC | L36, 47, 52, 76 | OK |
| Entry: month ∈ {1,4,7,10}, day ≥ 25, (year, month) not used | L41–42 | OK |
| Ranking: h = history(30); b = last bar before the 1st; s = h[-2]; s.c/b.c − 1 | L62–69 | OK |
| No b for any of the 14 → skip, stay in SPY, mark used | L43 (marked before ranking), L67–68 returns None; falls through to L57 (SPY on first call, otherwise already in SPY) | OK |
| Top 3, ties to the earlier symbol | L70: stable sort on −score, appended in list order | OK |
| Entry: sell SPY, B = 0.998·cash/3 measured once, floor(B/close) in rank order, skip qty 0 | L47–52 | OK |
| Exit: (month = E and day ≥ 25) or a later month/year, E = entry month + 1 | L31–34: tuple comparison `(y, m) > (y, m+1)`; m+1 ≤ 11, so it never wraps | OK |
| Exit action: sell all three, then floor(0.998·cash/SPY close) SPY | L35–38 | OK |
| First call: entry condition → sectors, otherwise SPY | L26, L42–58 (a skipped event on the first call also buys SPY, as the "stay in SPY" rule implies) | OK |
| No resize/stop/target; max 3 positions | No extra logic present | OK |
| Extra rules not in the spec | None found | OK |

**The coder's three judgment calls (all match the spec):**
1. **`used_event` is set before ranking (L43).** A skipped event is marked used, as spec 3 requires. Without this, a failed ranking would retry every day from the 25th to month end.
2. **The exit bar returns without checking entry (L39).** This can only matter if an exit fell inside an entry window. It cannot, because exits are in months 2/5/8/11, or later only if bars were incomplete, which never happens in this data. No effect.
3. **Sizing from `ctx.cash` after the SPY sale, and SPY on a first-call skip (L48, L57–58).** This is the literal spec formula. Cash = equity at that moment, so it is equivalent to sizing from portfolio value.

## Trade trace (January 2017 event; hand-computed from `lab/data/1Day`, 5 bps slippage)

1. 2017-01-03 (first call; Jan 3 < 25): buy SPY MOC, qty = floor(0.998·100000/193.4877) = 515, fill 193.5844. Cash ≈ $305.
2. 2017-01-25 (first bar with day ≥ 25 in Jan): entry. Sell 515 SPY at 197.2073·(1−0.0005). SPY row P&L ≈ +$1,815. Cash = $101,814.99.
3. Ranking: s = 2017-01-24 close, b = 2016-12-30 close. Top 3: XLB +5.65%, XBI +5.49%, XHB +4.37% (next: SMH +4.06%, XLY +4.03%).
4. B = 0.998·101814.99/3 = $33,870. Buys at the 01-25 close: XLB 1553 @ 21.8004, XBI 546 @ 61.9312, XHB 1034 @ 32.7291 (+5 bps).
5. Exit: E = (2017, 2). Feb 25 is a Saturday, so the first bar with day ≥ 25 is 2017-02-27. Sell all three at the close: XLB ≈ −$392, XBI ≈ +$4,111, XHB ≈ +$581 (each with Entry Time 2017-01-25).
6. Same bar: buy floor(0.998·cash/203.6844) SPY. This position is held until the April 25 event.

I could not compare this trace with engine output. `local_engine.py run` writes no trades.csv, and the brief forbids scratch scripts that drive the engine. The smoke run (2017-01-01..2017-06-30, stdout to /dev/null) finished with exit code 0 and no exceptions. The runner/analyst should check that the first build rows match steps 2–5.

## Analyst notes

- **Two kinds of rows (#22).** trades.csv mixes SPY core rows with sector rows. Each event produces 3 sector rows sharing one Entry Time. Gates 7 and 8 use the spec's "overlay rows" (symbol ≠ SPY). Judge the overlay per event too: sum (P&L − Fees) by Entry Time over the sector rows.
- **PF, Trades and gate 5 are dominated by SPY.** SPY core rows are long holds (~2 months) and usually the largest rows. "Without best trade" will most likely drop a SPY row, not an overlay leg. As spec 7 says, gate 7 (mean excess) is the real test. Also report gate 5 on overlay rows only, for information.
- **Expected counts:** build 2017–2022 = 24 events → ≤ 72 overlay rows. Unseen (starts 2010-11-01; first event Jan 2011) = 24 events → ≤ 72. delay1m starts 2017-02-01, so it misses the Jan 2017 event and starts with SPY.
- **The `strict` gate is a no-op here.** strict_fills affects only limit orders, and this strategy uses none, so strict will equal build exactly. Passing gate 4 on strict is not evidence.
- **Gate 7 excess:** use SPY closes from `lab/data/1Day/SPY.csv` on the Entry/Exit dates. Entry/Exit Price in trades.csv include slippage, which is fine because P&L already includes it.
- **End-of-test rows:** the final row(s) are the engine closing the SPY core held since the November exit. These are real, not #20 artefacts. No Entry == Exit rows are expected; flag any that appear.
- **Data:** all 15 symbols are complete from 2010-01-04 with no adjustment artefacts (#24 scan). The large moves in March 2020 and on 2020-11-09 are real and affect the Feb–Mar 2020 holding period.
- **Live feasibility:** the signal uses the previous close, which is fine. Share counts use close_t (the spec's rule). Live, these would be computed from a price a few minutes before the close, which is a small difference and acceptable.
- **Correlation:** this idea shares its sector list and swap shape with 0062. Count them as correlated tries (spec 7).

VERDICT: PASS
