# Review — 0062 quarter-end window dressing

Reviewed: spec.md, strategy.py (86 lines), lab/known_bugs.md (1–25), FILL RULES + Ctx/Engine in tools/local_engine.py.
Smoke test: `run ... --start 2017-01-01 --end 2017-06-30 > /dev/null` → exit 0 (no exceptions). No performance viewed.
Note: `local_engine.py run` does not write trades.csv (only `gauntlet` does, and that is gated on this review), so the
trace below was built by hand from the saved CSVs in lab/data/1Day (2016-12..2017-04 only), not from engine rows.

## Known bugs checklist

| # | Status | Reason (lines) |
|---|---|---|
| 1 | OK | Only `ctx.history`, `ctx.cash`, `bars` used (55, 58, 60, 75, 84). `last_weekday` is pure calendar math (14–19). |
| 2 | OK | All orders `at="close"`; spec 3/5 say market-on-close (45, 57, 62, 86). Engine fills MOC instantly at the bar's close. |
| 3 | OK | Daily bars labelled 15:00 CT; only `t.date()`/`t.day`/`t.month` used (43, 52–53). |
| 4 | OK | warmup_bars = 0 per spec; ranking needs ≤ ~55 bars back, history(80) suffices; missing base bar → skip (76–78). |
| 5 | OK | Scores recomputed per event from fresh history; h[-2] = previous bar because `history` includes t (Ctx.history). |
| 6 | OK | While `self.entry` is set, exit is checked on every complete bar (40–48); SPY is the permanent core, closed by engine at end. Incomplete bars skip exits by spec (all 15 symbols have identical dates 2010-08..2022-12, so never happens in build/unseen). |
| 7 | N/A | No pending orders: MOC fills synchronously in `Engine.place`. |
| 8 | OK | `ctx.close` cancels and only places if qty ≠ 0; no stops/targets. |
| 9 | N/A | No stop/target. |
| 10 | OK | Sized from `ctx.cash` after the MOC sell has already filled (cash = equity), per spec; floor, qty > 0 check (61, 85). Max cost = 0.998 × (1 + slip) × cash < cash even at 10 bps. |
| 11 | N/A | Long only. |
| 12 | OK | ETF list. |
| 13 | OK | Missing symbol → whole bar ignored (35–36). All 15 start before 2010-11-01 in the saved data. |
| 14 | OK | Relative scores only. |
| 15 | OK | Daily, 2010+ data, daily gauntlet periods. |
| 16 | OK | No prints. |
| 17 | OK | Engine-generated; runner to confirm in stats.json. |
| 18 | OK | Same-bar MOC sell-then-buy; no overnight gap; cash never negative (see #10). |
| 19 | N/A | No partial sells or adds. |
| 20 | APPLIES (not a code bug) | Build/slip2/strict/delay1m end 2022-12-30 and unseen ends 2016-12-30; both are LW of December, so the strategy exits sectors and buys SPY at the final close → one zero-length SPY row per test. Analyst note below. |
| 21 | OK | Same-bar sell/buy at close; no gap exposure. |
| 22 | APPLIES (reporting) | Each event = 3 rows sharing one Entry Time. Spec gates are defined per row (accepted, pre-registered); analyst should also report per-event packages. |
| 23 | N/A | Not same-bar round trips; only the final-bar row (#20) has Entry == Exit. |
| 24 | OK | ETFs; scanned all 15 for |1-day ret| > 15% in 2010-08..2022: only XLE/KRE/XHB in Mar 2020 and KRE 2020-11-09 (vaccine day) — real moves, not artefacts. |
| 25 | N/A | No hard-coded calendar; LW computed (14–19). Holidays ignored by spec. |

## Spec, rule by rule

| Rule | Status | Lines |
|---|---|---|
| Symbols/order, 1Day, warmup 0 | OK | 8, 23–25 |
| Complete bars only, no state change otherwise | OK | 35–38 (`started` set after the check) |
| LW = last Mon–Fri of month, holidays ignored | OK | 14–19 (Dec handled: year+1, month 1) |
| Entry: month in Q, day ≥ 15, date < LW, event unused | OK | 51–53 |
| Ranking: history 80, b = last bar before quarter start, s = h[-2], score = s.c/b.c − 1 | OK | 72–79 |
| Any sector without b → skip, stay SPY, mark used | OK | 54 (marked before ranking), 77–78, 56 |
| Top 3, ties to earlier symbol | OK | 81 (stable sort on −score over SECTORS order) |
| Entry: sell SPY, B = 0.998·cash/3 once, floor(B/close) in rank order | OK | 57–62 |
| Exit: date ≥ LW(entry) or month changed | OK | 43 |
| Exit: sell all three, buy floor(0.998·cash/SPY close) SPY | OK | 44–46, 83–86 |
| First call: entry true → buy sectors directly; else SPY | OK | 37, 57 (close on no position is a no-op), 67–68 |
| No resize/stop/target; qty 0 skipped; max 3 positions | OK | 61, 85 |

Coder's two interpretations (judged acceptable, neither changes the gauntlet runs):
1. "First call of the test" = first *complete* bar (`started` flips only after the completeness check, 35–38). Consistent with
   "otherwise change no state"; all 15 symbols have every date, so identical in practice.
2. First call when the entry condition is true but the ranking is skipped (a sector lacks a base bar) → buy SPY (falls through
   to 67–68). Consistent with "skip this event (stay in SPY)". Also, no gauntlet test starts inside an entry window
   (2010-11-01, 2017-01-01, 2017-02-01), so the direct-sector first-call branch is never exercised.

## Trace (Q1 2017, hand-computed from saved data)

1. 2017-01-03 (first complete bar): not in window → `buy_spy`: floor(0.998·100,000 / SPY close) at close × 1.0005.
2. 2017-03-15 (first bar with day ≥ 15; LW(2017,3) = Fri 03-31): event (2017,3) marked used; quarter_start 2017-01-01,
   b = 2016-12-30 bar, s = 2017-03-14 bar. Scores: XBI +19.68%, XLV +9.72%, XLK +9.68% (SMH +8.92% 4th).
3. Same bar: `ctx.close("SPY")` fills at 205.2649 × 0.9995 (SPY row recorded, entry 2017-01-03). B = 0.998·cash/3 measured
   once; buys XBI floor(B/71.3422), XLV floor(B/65.0723), XLK floor(B/24.2126) at close × 1.0005.
4. 2017-03-16..03-30: date < LW and month = 3 → hold, no orders.
5. 2017-03-31: date ≥ LW → close XBI (68.4216), XLV (63.4067), XLK (24.2649) at close × 0.9995. Three rows: Entry Time
   2017-03-15T15:00-05:00, Exit 2017-03-31T15:00-05:00, P&L = (exit px − entry px) × qty, Fees 0 (slippage is in the prices).
6. Same bar: buy floor(0.998·cash / 203.3885) SPY at close × 1.0005; held until the 2017-06-15 event.

## Analyst notes

- Rows: each event gives 3 overlay rows sharing an Entry Time plus 1 SPY core row (~16/year, matches spec). Gates 1–6 are
  per-row as pre-registered; also report per-event packages (sum of P&L − Fees by Entry Time) and say whether a single
  event dominates (spec risk: 2020, 2022).
- Drop or flag the final-bar SPY row with Entry Time == Exit Time (2022-12-30 in build/slip2/strict/delay1m, 2016-12-30 in
  unseen) — #20 artefact, P&L ≈ −2×slippage. Only that row; no other row should have Entry == Exit.
- SPY rows are long multi-month holdings; PF and gate 1 are mostly market drift. Gate 7 (mean excess of overlay rows) and
  gate 8 are the real test. Excess: use SPY closes on the overlay row's entry/exit dates; Entry Price already includes
  slippage, Fees = 0.
- Holiday LW: 2013-03-29 and 2018-03-30 were Good Friday, so those Q1 events exit on the first April bar (spec-acknowledged);
  their excess spans one extra day.
- Big real moves in Mar 2020 (XLE −20%, XHB −18%, KRE −16% days) and KRE +15% on 2020-11-09 are genuine, not data artefacts.
- Gate 8 headroom is thin: ~24 events in build (72 overlay rows) and ~25 in unseen (Dec 2010 + 2011–2016, 75 rows); fewer if
  any event is skipped or a leg has qty 0.

VERDICT: PASS
