# 0058 code review: intraday-return-sectors

Reviewed: `strategy.py` (83 lines) against `spec.md`, including the 2026-12-05 pre-test clarification (SPY fallback buy uses the whole
account: `floor(0.998 * cash / close)`), `lab/known_bugs.md` #1-24, and the FILL RULES in `tools/local_engine.py`.
Smoke test: `local_engine.py run ... --start 2017-01-01 --end 2017-06-30 > /dev/null` exited 0. No performance was viewed.
`run` writes no trades.csv, so the trace below was worked out by hand from `lab/data/1Day/*.csv`. The engine was not re-run another way.

## Known-bugs checklist

| # | Item | Status | Reason (lines) |
|---|---|---|---|
| 1 | Data only via ctx | OK | Only `ctx.history` and `bars` are used. The only import is `math` (5, 26, 70). |
| 2 | Next-open default / MOC allowed only if the spec says so | OK | Spec sections 3 and 5 say market-on-close. All orders use `at="close"` (44, 52, 83). |
| 3 | Bar labels / clock | OK | Daily bars, no clock-time rule. The month change is taken from the SPY bar dates (26-27). |
| 4 | Enough history | OK | `len(hist) < 253` → not eligible (70-73). `history` uses pre-window bars, because the engine moves the cursor before `start`. warmup_bars = 0 as the spec says. |
| 5 | Window has no future bars and is recomputed | OK | `hist[:-1]` = the 252 bars ending at t-1 (75), recomputed on every signal. Nothing is cached. |
| 6 | Every position has live exit logic | OK | Every held ETF is checked on every monthly signal, and SPY is sold on the first ranked signal (43-55). Under the spec, exits are checked monthly only. A held ETF with no bar at t is kept and checked again next month (spec rule). |
| 7 | Count pending buys | OK | MOC orders fill immediately inside `place()`, so no order is ever pending. Slots = 4 − kept (57). |
| 8 | No duplicate exit | OK | One `ctx.close` per symbol per signal, and it fills immediately. |
| 9 | Stop/target OCO | N/A | No stops or targets. |
| 10 | Sizing / ≤100% | OK | Buy size = min(0.25·PV, 0.998·cash) / close (60-61, 81). Cash already includes the proceeds of same-bar sells (they fill first). Whole shares; qty 0 means no order. |
| 11 | Explicit reversal | N/A | Long only. |
| 12 | Single-stock survivorship | N/A | ETF list. Spec section 7 notes the hindsight in choosing SMH/XBI. |
| 13 | Missing symbols handled | OK | `sym not in bars` is skipped (68), sells need a bar (51), and buys come only from `ranked`, which needs a bar. All 15 files start 2010-01-04. |
| 14 | No absolute price levels | OK | Ratio score only. Adjusted o and c share the same factor, so c/o is unaffected. |
| 15 | Matching data / periods | OK | 1Day data uses the daily gauntlet. Unseen starts 2010-11-01, so the ETFs first become eligible on 2011-01-03 (252 bars since 2010-01-04). Until then the SPY fallback is active, as intended. |
| 16 | No prints | OK | None. |
| 17 | Params line in stats.json | N/A (runner) | Engine side. The runner must check it. |
| 18 | Cash never checked / free leverage | OK | MOC buys are sized at the fill price and capped at 0.998·cash. The 0.2% buffer is larger than slippage (5-10 bps). ETF buys are also capped by cash when kept positions have grown. |
| 19 | Partial sells / adds | N/A | Only full closes; no top-ups or trims (spec). Each row is one round trip. |
| 20 | MOC buy on the last bar → zero-length row | OK (watch) | Build/slip2/strict/delay1m end on 2022-12-30 and unseen ends on 2016-12-30. None of these is a month's first bar, so no such row is expected. Analyst: drop any row with Entry Time == Exit Time anyway. |
| 21 | % buffer vs overnight gap | N/A | The fill is at the same close used for sizing, so there is no gap exposure. |
| 22 | Multi-leg rows | N/A | No hedge legs. |
| 23 | Same-bar round trips | N/A | Holding periods are at least about one month. Entry Time == Exit Time can only be the #20 artifact. |
| 24 | Adjustment artifacts | OK | Scan of all 15 symbols before 2023: no bar with o ≤ 0, no open outside [l, h], no |c/o − 1| > 10%, and no |daily return| > 25%. The only moves above 15% are XLE, KRE and XHB in March 2020 and KRE on 2020-11-09. All are real. |

## Spec rule by rule

| Spec rule | Code | Status |
|---|---|---|
| Symbols/order, SPY never a candidate | 10-11, 68 | OK |
| Act only when SPY has a bar; orders only for symbols with a bar at t | 22, 51, ranked needs a bar | OK |
| Signal = first call, or SPY bar in a new calendar month | 26-29 (the previous SPY bar can be before the window) | OK |
| Eligible = bar at t and ≥252 bars before t | 68, 72 | OK |
| Score = Π(c/o) over the 252 bars ending t-1, minus 1; highest first; ties alphabetical | 75-77 (`sorted((-score, sym))`) | OK |
| <10 eligible → buy SPY with the whole account if nothing is held, then stop | 37-40: `0.998*ctx.cash/close`, matches the clarification | OK |
| Otherwise sell SPY if held | 43-44 | OK |
| Sell held ETFs ranked ≥7 or not eligible; keep held ETFs that have no bar | 50-54 (the no-bar case counts as kept) | OK |
| Free slots = 4 − ETFs still held; best-ranked not held; nothing sold is rebought | 57-58 (excludes every ETF held at the start of the bar) | OK |
| Each buy: min(0.25·PV, 0.998·cash) / close, in rank order, qty 0 = no order | 59-61, 81-83 (PV is read fresh before each buy) | OK |
| No top-up/trim, max 4, no stop/target | Nothing extra in the code | OK |
| Params 252 / 4 / 6 / monthly | 14 | OK |

No missing, different or extra rules.

## Trade trace (worked by hand from the data files, 5 bps slippage)
1. 2017-01-03 is the first call and the first SPY bar of the test, so it is a signal. All 14 ETFs are eligible. Top 4: XLU 0.369, KRE 0.340, IYT 0.336, XLI 0.303 (XLE is also 0.303 and ranks 5th).
2. Book is empty with cash = PV = 100,000. XLU target 25,000, qty = floor(25,000 / 17.8457) = 1400. MOC fill at 17.8457 × 1.0005 = 17.8546. KRE, IYT and XLI are then bought in that order.
3. 2017-02-01 is the first SPY bar of February, so it is a signal. Ranks: KRE, IYT, XLI, XLE, XHB, XLF, **XLU 7th (0.294)**, XLB 0.289.
4. XLU rank 7 > keep_rank 6, so `ctx.close("XLU", at="close")` fills at 17.8015 × 0.9995 = 17.7926. KRE, IYT and XLI are kept (ranks 1-3), so kept = 3 and free = 1.
5. Best-ranked ETF not held = XLE (rank 4). It is bought at close with min(0.25·PV, 0.998·cash). XLU is not rebought.
6. Recorded row: XLU, entry 2017-01-03, exit 2017-02-01, qty 1400, P&L = (17.7926 − 17.8546) × 1400 ≈ −86.8. Fees are 0 because commission is $0; slippage is already in the prices.

## Notes for the analyst / skeptic
- **SPY fallback row (unseen only):** the SPY bought on 2010-11-01 is the whole account, about 4 times the size of a normal row. It is sold on 2011-01-03 and becomes one trades.csv row. It is not a ranking trade, and it may be the "best trade" that gate 5 removes. Report gate 5 for unseen both with and without that row (the pre-registered rule is still literal: drop the single highest row).
- **End-of-test rows:** up to 4 open positions are closed by the engine at the last close. These are mark-to-market rows, not exits by rank.
- **`strict` test is uninformative:** strict_fills only affects limit orders. Everything here is a market order, so `strict` should match `build` exactly. Gate 4 then really rests on delay1m.
- **Entry Time == Exit Time:** none expected (#20). If any appear, they are artifacts on the final bar.
- **Stale opens:** before 2023, opens exactly equal to the prior close appear on 20 (SPY) to 120 (XLF) days per symbol (XLU 115, XLP 106, XHB 91). Each one moves the overnight return into the open-to-close score. Skeptic: compare against a total-return ranking (spec section 7) and judge whether XLF/XLU/XLP are favoured by stale opens.
- Spec ties: none are likely with float scores. In the 2017-01-03 trace XLI (0.30291) and XLE (0.30275) are close but not tied.
- Holdout: if its last bar is the first bar of a month, an artifact row from #20 is possible.

VERDICT: PASS
