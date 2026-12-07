# Review — 0021 sector weekly reversal

Reviewed: spec.md, strategy.py (90 lines), lab/known_bugs.md (#1–#18), FILL RULES in tools/local_engine.py.
Smoke run: 2017-01-01..2017-06-30, in-process engine, trade rows only inspected (no performance numbers used).

## Orchestrator ruling (made before any results existed)
Spec line 23 (7-bar safety exit) is a guard against stuck positions (#6). Spec line 20 says "a pick already held is kept".
Counting age from the FIRST buy force-closes a sector that is picked two weeks running in the middle of week 2, which
contradicts line 20. Correct reading: **the age counter restarts on each signal day where the held sector is re-selected
as a pick.**

## Known bugs checklist
| # | Status | Reason |
|---|---|---|
| 1 | OK | Only ctx data used (L23, L44, L49, L59). |
| 2 | OK | All orders `at=p["fill"]` = next_open (L14, L38, L68, L88); spec 5 says next open. |
| 3 | N/A | Daily bars, no clock-time rule. |
| 4 | OK | `warmup_bars=200` (L13); SPY length check L50; sector lookback length check L60. |
| 5 | OK | Filter and scores recomputed every signal day from windows ending at t (L49–62). |
| 6 | OK (mechanism) / see spec row "Safety" | Age check runs every bar for every held symbol before any early return (L33–39). Behaviour conflicts with ruling, see below. |
| 7 | OK | Slots subtract pending buys (L78); `ctx.pending(sym)` skip (L83). |
| 8 | OK | `ctx.pending(sym)` guard before every exit (L35, L66); `exiting` dict prevents double close (L66). |
| 9 | N/A | No stops/targets. |
| 10 | OK | Size from `ctx.portfolio_value/2` (L79), whole shares, qty>0 check (L86–87). |
| 11 | N/A | Long only. |
| 12 | OK | ETF list only. |
| 13 | OK | Missing sector bar skipped in scoring (L57); proceeds use `if s in bars` (L73); picks always have bars. |
| 14 | OK | Relative rules only. |
| 15 | OK | Daily strategy, daily gauntlet. |
| 16 | OK | No prints. |
| 17 | N/A here | Engine-generated; check at gauntlet time. |
| 18 | OK | available = cash + exit proceeds×0.995 − pending buys (L72–76); buys priced close×1.005 (L85); `available` decremented (L89). Residual: an overnight gap > 0.5% can still overdraw slightly — accepted as the "small buffer" #18 asks for. Pending buys valued at close without buffer (L74) — negligible on daily bars (pending buys never survive to a later bar). |

## Spec vs code
| Spec rule | Status | Notes |
|---|---|---|
| Symbols; SPY filter only, never traded | OK | SPY first for warmup gate (L11; engine gates on `symbols[0]`); picks drawn only from SECTORS (L56); SPY never bought. |
| Signal day = ISO week differs from previous bar | OK | L44–46 compares (iso year, iso week) of t vs SPY's previous bar; SPY trades every session so it is the calendar's previous bar. Holiday Mondays correctly shift to Tuesday (seen 2017-01-03, 2017-01-17, 2017-02-21). |
| Filter SPY close > mean of last 200 closes; false if < 200 closes | OK | L49–50 (window includes today, as spec's "last 200 closes"). |
| Score = close_t/close_(t-5) − 1, 2 lowest, ties alphabetical | OK | L59–62; `sorted((score, sym))` breaks ties alphabetically. |
| Sell held not in picks (all if filter off); buy picks not held; held pick kept | OK | L65–69, L83. |
| Sizing pv/2, whole shares, cash cap incl. same-open exit proceeds minus pending buys, 0.5% buffer, max 2 | OK | L72–90. |
| **Safety: >7 bars closed at next open, age restarts when re-picked (ruling)** | **PROBLEM** | L29–30 `setdefault` sets age once at first fill and never resets. A pick re-selected the following week reaches age 8 on Friday of week 2 and is force-closed at Monday's open (L37–38). Confirmed in smoke run: XLF filled 2017-03-21, re-picked Mon 2017-03-27, then closed 2017-04-03 by the age exit placed Fri 2017-03-31 (order ids 35,39). Similar 8–9-bar holds: XLF/XLV 01-18→01-31, XLE 02-14→02-28, XLB 02-22→03-07, XLE 04-18→05-01, XLU 04-25→05-08, XLF 05-16→05-30, XLE/XLF 05-31→06-13. |
| No stop | OK | none. |

## Trade trace (smoke run)
1. Tue 2017-01-03 on_bar: SPY previous bar 2016-12-30 is ISO week 52, now week 1 -> signal day; filter on.
2. 5-bar scores: XLI and XLY lowest -> picks; nothing held; slots 2; size = pv/2, cash cap OK.
3. `ctx.buy` XLI 935 sh and XLY 1338 sh, next_open (order ids 2 and 1).
4. Filled Wed 2017-01-04 at the open + 5 bps slip (XLI 53.3373, XLY 37.3573); entry_bar set on that bar (age 0).
5. Mon 2017-01-09 signal: new picks XLE, XLU; XLI/XLY not in picks -> `ctx.close` "rotate exit" (ids 3, 4).
6. Filled Tue 2017-01-10 open (XLI 53.2839, XLY 37.7692); XLE/XLU buys fill the same open, funded by the exit proceeds.
7. Recorded P&L = (exit − avg entry) × qty, e.g. XLI (53.2839 − 53.3373) × 935 ≈ −49.9; rows match the engine's fill rules.

## Must-fix
- **L26–39 (age counter):** on a signal day, after `picks` is computed, set `self.entry_bar[sym] = self.bar_no` for every
  held `sym` in `picks` (age restarts on re-selection, per the ruling). Because the age check at L33–39 currently runs
  before the picks are known, move the age-exit block after the pick computation (or skip the age exit for held
  re-selected picks on signal days) so the reset takes effect on the same bar. Keep the age check running on every bar,
  including non-signal days and bars where SPY is missing (#6). Add a comment citing spec line 20 + the ruling.

VERDICT: FAIL

## Changes (coder, fix round 1)
- Signal-day detection and pick computation moved before the age-exit block (no early return before it).
- On signal days, every held sector that is in `picks` gets `self.entry_bar[sym] = self.bar_no` (spec line 20 + ruling),
  so the age check (still run every bar, #6) cannot close a re-picked holding on that bar. Non-signal days return after the age check.
- Nothing else changed.

---

# Re-review — round 2 (after coder fix round 1)

Reviewed strategy.py (98 lines). Smoke run 2017-01-01..2017-06-30 in-process, order/trade rows only (no performance figures).

## Known bugs checklist (current line numbers)
| # | Status | Reason |
|---|---|---|
| 1 | OK | Only ctx data (L23, L35, L41, L50, L82). |
| 2 | OK | Every order `at=p["fill"]`=next_open (L14, L66, L76, L96). |
| 3 | N/A | Daily, no clock-time rule. |
| 4 | OK | warmup 200 (L13); SPY length check L42; sector length check L51. |
| 5 | OK | Filter/scores recomputed each signal day from windows ending at t (L41–53). |
| 6 | OK | Age exit runs every bar for every held symbol, now after picks, no early return before it (L60–67; return at L69). Smoke: forced no-signal window -> age exit fires. |
| 7 | OK | Slots subtract pending buys (L86); pending skip (L91). |
| 8 | OK | `ctx.pending` guard + `exiting` dict (L63, L74). |
| 9 | N/A | No stops/targets. |
| 10 | OK | pv/2, whole shares, qty>0 (L87–96). Max positions seen in smoke = 2. |
| 11 | N/A | Long only. |
| 12 | OK | ETF list. |
| 13 | OK | Missing bars skipped (L48, L65, L81, L83). |
| 14 | OK | Relative rules only. |
| 15 | OK | Daily strategy, daily gauntlet. |
| 16 | OK | No prints. |
| 17 | N/A here | Check at gauntlet time. |
| 18 | OK | Unchanged cash cap logic (L80–97). |

## Fix check
| Item | Status | Notes |
|---|---|---|
| Picks computed before age exit | OK | L32–58 precede L60–67. |
| Age restarts for held re-picked sector (spec line 20 + ruling) | OK | L56–58, signal days only; reset to signal bar (age 0), so next signal (≤6 bars later, holiday weeks included) always comes before age 8. |
| Filter off -> picks empty -> no reset, all held rotated out | OK | L45 / L73–77. |
| New-buy age still starts at fill bar | OK | `setdefault` at L29–30 on the first bar the position is seen. |
| Nothing else changed / no new rules | OK | Diff limited to block order + reset. SPY never ordered in smoke. |

## Behaviour smoke test
- Normal run: zero `max age exit` orders in 2017 H1. XLF filled 2017-03-21, re-picked Mon 03-27 and kept; closed only by
  `rotate exit` placed at the 04-03 signal (filled 04-04). Previously it was force-closed by an age exit placed Fri 03-31.
  All holds >7 bars (e.g. XLF 05-16→06-13, XLE 02-14→03-07) are consecutive re-pick chains ending in rotate exit or end-of-run.
- Stuck test (SPY hidden from the strategy 2017-03-28..04-21, so no signal fires): XLF (age reset 03-27) gets `max age exit`
  placed 04-06 = signal bar + 8; XLE (filled 03-28) placed 04-07 = fill bar + 8. Age exit still works for stuck positions.

## Trade trace (re-picked holding)
1. Mon 2017-03-20 signal: XLF among 2 lowest 5-bar scores, not held -> `laggard buy` 2516 sh next_open (id 35).
2. Filled Tue 03-21 open (20.4436 incl. slippage); entry_bar = that bar.
3. Mon 03-27 signal: XLF picked again -> kept (no order), entry_bar reset to 03-27 (L56–58); age check sees age 0.
4. Fri 03-31: age 4 -> no exit (before fix: age 8 -> forced exit).
5. Mon 04-03 signal: XLF not in picks -> `rotate exit` (id 40), filled Tue 04-04 open 19.7692.
6. Recorded trade: entry 03-21 / exit 04-04, qty 2516, P&L = (19.7692 − 20.4436) × 2516, matches fill rules.

No PROBLEM items remain.

VERDICT: PASS
