# 0034 — Code review

Files: `strategy.py` (39 lines), `spec.md`, `lab/known_bugs.md`, `tools/local_engine.py` (FILL RULES + `place`, `fill`,
`process_orders`, `run`). Smoke run 2017-01-01..2017-06-30, used for behaviour only (no performance figures looked at or recorded).

## Known bugs checklist

| # | Status | Reason |
|---|---|---|
| 1 | OK | Only `ctx`/`bars` are used (l.23-32). No file reads, no globals. |
| 2 | OK | `at="close"` (l.38) is allowed: spec §3/§5 say market-on-close. The exit uses `next_open` (l.39). |
| 3 | OK | Daily bars only. The engine labels them 15:00 CT. No clock-time rule. |
| 4 | OK | l.25-27 requires 2 closes. `warmup_bars=5` (l.10) as the spec says. |
| 5 | OK | Nothing is cached. IBS and the prior close are recomputed each bar from `ctx.closes(sym,2)`. `history` includes t, so `closes[0]` = close(t-1). |
| 6 | OK | Every buy is followed straight away by its own `next_open` sell (l.39). The engine fills it at the symbol's next bar (`placed < bar.t`, engine l.220). No position can be left without an exit. |
| 7 | OK | The MOC buy fills inside `place()` (engine l.156-160), so no pending buys exist. Slots = 5 symbols and each holds at most one position (l.23). |
| 8 | OK | Only one exit per position. The `ctx.pending(sym)` guard (l.23) blocks re-entry while a sell is pending. |
| 9 | N/A | No stop or target. |
| 10 | OK | l.19: 0.98·equity/5, read once before the first order. l.36-37: whole shares > 0. Total is 98% plus slippage, which stays below 100%. |
| 11 | N/A | Long only. |
| 12 | N/A | ETFs only. |
| 13 | OK | l.23 skips any symbol missing from `bars`. All 5 ETFs predate 2010. |
| 14 | OK | Only relative rules (IBS, close vs prior close). |
| 15 | OK | Daily data, so the daily gauntlet applies. |
| 16 | OK | No prints. |
| 17 | N/A here | The runner must check `Params` in stats.json. |
| 18 | OK | Sized from close t and filled at close t, so there is no gap between sizing and fill. Exits fill at the open before `on_bar` (engine l.247-249 then l.258), so all cash is free when the next sizing happens. Instrumented smoke: minimum cash fraction 0.0218 and maximum exposure 0.9782 after `on_bar`. Cash never went negative and no leverage was used. |
| 19 | N/A | No scaling. Each buy is closed in full by one sell (1 row = 1 round trip). |

## Spec rules vs code

| Spec rule | Code | Status |
|---|---|---|
| No SPY bar: do nothing | l.15-16 | OK |
| Eligible: bar at t, at least 2 bars, flat, nothing pending | l.23-27 | OK |
| high == low: no signal | l.30-31 (checked before dividing, so no ZeroDivision). Smoke: 0 such bars in the window. The guard is in place. | OK |
| IBS <= 0.2 AND close_t < close_(t-1) | l.32-34 (skip if ibs > 0.2 or c >= prev). This is the exact complement. | OK |
| qty = floor(0.98·PV/5/close_t), PV read once | l.19, l.36 (`int(size // c)` = floor for positive values) | OK |
| Buy MOC, then sell the same qty at next open | l.38-39 | OK |
| Max 5, no ranking, no stop/target | 5 symbols, at most one position each | OK |
| Can re-signal on the day it was sold at the open | Sell fills in `process_orders` before `on_bar`, so the symbol is flat and nothing is pending. | OK |

No missing, different or extra rules.

## Engine timing: MOC buy then next-open sell
- `ctx.buy(at="close")` fills immediately in `place()` at `bar.c` × (1 + slip), with entry time t (15:00 CT).
- `ctx.sell(at="next_open")` is queued with `placed=t`. It can only fill on a bar with `t' > t`, at `bar.o` × (1 − slip).
  It cannot fill on the same bar.
- trades.csv convention: `Exit Time` shows the exit DAY's 15:00 CT label even though the fill is at that day's open. The analyst
  should read holding time as overnight, not one full day.

## Same-close note (requested)
**Yes. The MOC signal uses exactly the close it fills at** (l.32-33 read `bar.c`; l.38 fills at `bar.c`). This is
look-ahead of a few minutes. Known bug #2 allows it only because spec §5 pre-registers MOC and acknowledges the
error near the threshold (in live trading, IBS and the down-close are known only about 10 min early, from a 2:50 pm CT price).
The skeptic should test this, e.g. by computing the signal from a pre-close price or by measuring how many signals sit within a few bps
of the IBS = 0.2 or close = prior-close boundaries.

## Final-bar buy (requested)
If the signal fires on the test's last bar, the MOC buy fills, and then `run()` drops the pending next-open sell (engine l.265)
and closes the position at `last_px`, which is the **same close**. The result is a zero-length round trip with P&L = −2×slippage
and no overnight move. Seen in the smoke run: 1 row, IWM 2017-06-30 entry = exit time, order ids `151,153`.
Impact: at most 5 rows per test. The bias is conservative (a small loss), so it cannot help pass a gate and cannot be the
"best trade". This is engine behaviour, not a strategy deviation, so it is **not a PROBLEM**. The strategy cannot see the test end, so it cannot fix this itself.
**Analyst/runner:** drop or flag rows with `Entry Time == Exit Time` when counting trades and computing PF. Added to known_bugs.md (#20).

## Trace (IWM, 2017-01-06 → 2017-01-09)
1. Bar t = 2017-01-06 15:00 CT: o 120.8601, h 121.1259, l 120.2133, c 120.2222. Prior close (01-05) is 120.6652.
2. IBS = (120.2222−120.2133)/(121.1259−120.2133) = 0.0098 ≤ 0.2, and c < prev. The signal fires.
3. size = 0.98·PV/5 ≈ 19,600 (PV = 100,000 at the start). qty = floor(19,600/120.2222) = 163.
4. MOC buy fills immediately at 120.2222 × 1.0005 = **120.2823** (trades.csv entry price, Entry Time 01-06 15:00). Order id 1.
5. Sell of 163 is queued at next_open (id 2). On 2017-01-09 (the next IWM bar, after the weekend) it fills at open 120.0893 × 0.9995 = **120.0293**.
6. Recorded row: Entry 120.2823, Exit 120.0293, qty 163, P&L = (120.0293−120.2823)·163 ≈ −41.2, ids `1,2`. This matches the engine's arithmetic.
   IWM was eligible again on 01-09 after the open fill, as the spec allows.

## Fixes required
None.

VERDICT: PASS
