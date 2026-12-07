# Review — 0056 correlation-spike gate

Reviewer read: spec.md, strategy.py (62 lines), lab/known_bugs.md (items 1-24), FILL RULES and the Ctx/Engine code in
tools/local_engine.py. Smoke test: `local_engine.py run ... --start 2017-01-01 --end 2017-06-30 > /dev/null` exited 0 (no
exceptions). No performance output was viewed. No 2023+ data was used.

## Known-bugs checklist

| # | Item | Status | Reason (lines) |
|---|---|---|---|
| 1 | Data only via ctx | OK | Only `ctx.history` / `ctx.closes` / `bars` (L34, L42, L60). No file reads or globals with prices. |
| 2 | `at="close"` only if spec says MOC | OK | Spec sec. 3/5 say market-on-close. L52, L55, L62 use `at="close"`. |
| 3 | Bar time labels | OK | Daily bars are labelled 15:00 CT on their own date. `isocalendar()` on that timestamp gives the correct trading-day week (L35). |
| 4 | Enough history / warmup | OK | warmup_bars=202 (L21). L42-44 asks for 202 closes, drops today's close, and returns if it gets fewer than 201. All 11 symbols start 2010-01-04, so on 2010-11-01 (unseen start) SPY's index is about 208. |
| 5 | Window has no future bars and is recomputed | OK | `[:-1]` drops close_t (L42), so returns end at s=t-1. Recomputed on every signal bar with no caching. |
| 6 | Every held symbol has live exit logic | OK | Only SPY or IEF is ever held. Both are checked on every signal bar (L51, L54). Checking weekly is the spec's rule. |
| 7 | Count pending buys | OK | All orders are MOC and fill inside `place()`, so no order is ever pending. Max 1 position. |
| 8 | No double exit | OK | `ctx.close` cancels first. Nothing is pending. There are no stops or targets. |
| 9 | Stop/target OCO | N/A | No stop and no target (spec). |
| 10 | Sizing, whole shares, <= 100% | OK | `int(0.998*cash // close)` (L60), with `*` and `//` evaluated left to right. qty>0 is guarded (L61). Spec sec. 3 specifies cash after the sell fills, which equals equity because the book is flat. |
| 11 | Explicit reversal | N/A | Long only. |
| 12 | Single-stock survivorship | N/A | ETFs only. |
| 13 | Symbol missing from `bars` | OK | L29 returns unless all 11 symbols have a bar. All symbols have data from 2010. |
| 14 | Absolute price thresholds | OK | Rules use only returns and correlations. |
| 15 | Matching gauntlet periods | OK | Daily strategy uses the daily gauntlet set (build 2017-2022, unseen 2010-11 to 2016). |
| 16 | No prints | OK | No print calls. |
| 17 | Params line in stats.json | OK (runner to confirm) | The engine writes Params from the test dates and slippage. The backtest-runner must check it in each results/<test>/stats.json. |
| 18 | Cash cap / free leverage | OK | The sell and the buy both fill at the same close, so there is no gap. Cost = qty*c*(1+slip) <= 0.998*cash*1.001 < cash, including slip2 at 10 bps. |
| 19 | Scaled positions | N/A | There are no partial sells or adds. Each row is one complete SPY or IEF holding. |
| 20 | MOC buy on last bar = zero-length row | NOTE (not a code bug) | A switch on a test's final bar would create a row with Entry==Exit and P&L of about -slippage. See analyst notes. |
| 21 | % buffer is not a cash cap | OK | The fill happens at the same close as the sizing price, so there is no overnight gap. The 0.2% buffer only has to cover slippage (0.05-0.10%). |
| 22 | Multi-leg rows | N/A | Single leg. SPY and IEF rows alternate, one row per holding period. |
| 23 | Same-bar round trips | N/A | Holdings last weeks. Only the #20 end-of-test artefact can have Entry==Exit. |
| 24 | Adjustment artefacts | OK | I scanned all 11 symbols, pre-2023 only, for daily moves above 8%. Every hit is a real market move: 2011-08-08, the Mar-Apr 2020 crash, 2020-06-11, 2020-11-09, 2022-05-09, 2022-11-10. XLF around the XLRE carve-out (Sep 2016) shows no jump, with a largest move of -1.9%. |

## Spec vs code, rule by rule

| Spec rule | Code | Status |
|---|---|---|
| Symbols order SPY, IEF, 9 sectors; daily; warmup 202 | L10, L19-21 | OK |
| Act only when all 11 have a bar | L29 | OK |
| Signal = first call, or SPY ISO (year, week) differs from previous SPY bar | L33-36. `history("SPY",2)` = [prev, today]. Today's SPY bar is guaranteed by L29. | OK. If a week's first bar lacks a symbol, that week is skipped. This follows the spec literally and should not happen with this data. |
| Close-to-close returns through s=t-1 | L39-45 (201 closes -> 200 returns) | OK |
| C20/C200 = mean of 36 pairwise Pearson correlations, D = C20 - C200 | L13-15 (`combinations` of 9 = 36; `statistics.correlation` = Pearson), L46 | OK |
| First call: IEF if D>0.10 else SPY | L49-50 | OK |
| SPY and D>0.10 -> sell all, buy IEF | L51-53 | OK (strict `>`) |
| IEF and D<0.00 -> sell all, buy SPY; otherwise keep | L54-56 | OK (strict `<`, hysteresis band kept) |
| qty = floor(0.998*cash/close_t) after the sell fills | L58-62. MOC sell fills inside `place()` before `buy_all` reads `ctx.cash`. | OK |
| Max 1 position, no stop/target | Structure | OK |
| Params 4 tunable | L22 | OK |

No missing, changed or extra rules found. `started` is a class attribute, but L47 assigns it on the instance, and each Engine
creates a fresh `Strategy()`. Gauntlet tests therefore do not leak state into each other.

## Trade trace (from code + engine semantics)

My scratch script was going to log position changes, print the first 4 trades.csv rows and recompute D independently.
The permission system denied it, and I did not work around the denial. The smoke run confirms only that the code executes.
The trace below follows the code and the engine and was not checked against real rows:
1. On the first in-window bar (build: 2017-01-03, a Tuesday), all 11 bars are present and `first=True`. Each sector loads 202 closes ending at t, drops close_t, and builds 200 returns ending 2016-12-30. D = C20 - C200.
2. With D <= 0.10, `buy_all` sizes qty = floor(0.998*100000 / SPY close_t). `ctx.buy(at="close")` fills immediately at close_t*(1+5bps). The position opens with Entry Time = 2017-01-03 15:00 CT, and cash becomes about 200 + 0.05% of 100k.
3. On each later Monday (or the week's first trading day), D is recomputed with data through the prior Friday. Nothing happens while D <= 0.10.
4. On a week's first bar with D > 0.10, `ctx.close("SPY", at="close")` fills at close_t*(1-5bps). Engine.record writes a row with Entry Time = original entry, Exit Time = t, and P&L = (exit - avg)*qty, where both prices include slippage. Fees are 0 because commission is 0.
5. In the same call, `buy_all` reads cash (which now includes the proceeds) and buys floor(0.998*cash/IEF close_t) at IEF close_t*(1+5bps).
6. IEF is held until a week-start bar with D < 0; then it is sold at that close (one IEF row) and SPY is bought at the same close.
7. At the test end, the engine closes the open holding at the last close, which adds one mark-to-market row.

## Analyst / skeptic notes

- **Row meaning:** one row per holding period, alternating SPY and IEF. Trades = number of switches + 1 (the end-of-test row). The account is 100% invested at all times, so TimeInvested is about 1.00 by construction.
- **#20 artefact:** if a switch fires on a test's final bar, drop the resulting row with Entry Time == Exit Time (P&L about -slippage) before gates 1 and 5. Report it if found.
- **End-of-test row:** the last row is a mark-to-market close, not a signal exit. If it is the "best trade" in gate 5, say so, and also report PF without it.
- **PF is a weak judge here:** SPY rows mostly capture equity drift, as the spec itself notes. Gates 6 and 7 (CAGR and MaxDDPct against SPY, computed on the equity curve) are what matter. Gate 1's 30-trade minimum is likely tight at about 6-10 rows a year (spec sec. 6).
- **Skeptic:** sector composition changed in Sep 2018 when the GICS reshuffle moved names from XLK/XLY into XLC. That changes the sector correlation structure inside the build window, though it is not a price artefact. In 2020 most sector ETFs moved 8-20% a day, so C20 there is dominated by a few days. Check the timing of the switches, i.e. whether it exited after the drop.

VERDICT: PASS
