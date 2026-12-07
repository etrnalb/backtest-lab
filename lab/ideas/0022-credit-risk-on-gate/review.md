# 0022 — Code review (credit risk-on gate)

Reviewed: `strategy.py` (74 lines) against `spec.md`, `lab/known_bugs.md` (#1–#18) and the FILL RULES in `tools/local_engine.py`.
Smoke run: 2017-01-01 → 2017-06-30 only (runs clean, 18 trades, SPY/QQQ/IWM only, minimum cash after any fill +$693).

## Known bugs checklist

| # | Item | Status | Reason (lines) |
|---|---|---|---|
| 1 | Data only via ctx | OK | Only `ctx.history`, `ctx.pending/position/cash/portfolio_value`, `bars` (L20-21, 59-68). No files, no globals with prices. |
| 2 | Next-open fills | OK | `fill="next_open"` (L13) used for every buy/close (L53, 73). Spec 5 = next open. |
| 3 | Bar labels / clock | N/A | Daily close-to-close signal, no clock-time rule. |
| 4 | Enough history | OK | `len(r) == n + k - 1` (51) before computing (L32); `warmup_bars=60` (L12). |
| 5 | Window has no future bars, recomputed each bar | OK | `ctx.history` ends at cursor t; ratio and both means recomputed every bar both HYG and IEF print (L30-37). Checked windows: j=0 → r[1:51] vs r[50] (bar t); j=1 → r[0:50] vs r[49] (bar t-1). |
| 6 | Live exit logic for every held position | OK | Reconcile block runs every bar the state is not "on" and closes any holding (L48-55); state is re-evaluated each bar both signal symbols print. |
| 7 | Count pending buys before opening | OK | `buy_all` skips symbols with a position or a pending order (L68) and subtracts pending buys from available cash (L62-65). |
| 8 | No second exit while one pending | OK | `close` only if no pending sell (L52); `ctx.close` cancels other orders. |
| 9 | Stop/target OCO | N/A | No stop or target (spec: no stop). |
| 10 | Sizing | OK | slot = `portfolio_value/3`, whole shares via `int(slot // px)`, `qty > 0` check (L59, 71-72). |
| 11 | Explicit reversals | N/A | Long only. |
| 12 | Survivorship (single stocks) | N/A | ETFs only. |
| 13 | Symbol missing from bars | OK | Signal only when both HYG and IEF in `bars` (L30); traded symbol missing → skipped (L68), consistent with spec "no retries until the next transition". |
| 14 | Absolute price thresholds | OK | Ratio vs its own mean only — relative. |
| 15 | Data period | OK | Daily, 2010+ data, daily gauntlet. |
| 16 | No prints | OK | None. |
| 17 | Params line | N/A | Engine-generated; check at run time (runner). |
| 18 | Cash cap | OK | avail = cash − Σ(pending market qty × close) (sells add, buys subtract) × 0.99 (L61-66); each buy `min(slot, avail)`, avail reduced after each (L71-74). Smoke run: cash never negative. Residual: an opening gap > ~1% on a buy day can still push cash slightly negative (bounded, same tolerance #18 accepts). |

## Spec vs code, rule by rule

| Spec rule | Code | Status |
|---|---|---|
| R = HYG/IEF adjusted closes | L18-23, common dates only | OK (no date mismatches exist in the saved data: 0 HYG-only, 0 IEF-only days) |
| Risk-on: R > 50-bar mean (incl. t) on t and t-1 | L33-40, strict `>` | OK |
| Risk-off: R < mean on t and t-1, else keep state | L41-42; equality keeps state | OK (strict inequalities as written) |
| Initial state = first test that applies | `state=None` until first test (L16) | OK |
| Transition to on → buy 3 × PV/3 at next open, whole shares, cash-capped | L44-45, L57-74 | OK. First state "on" (from None) counts as a transition — reasonable reading of "initial state"; otherwise the first regime would be skipped. Also true at the start of every test window (incl. 1-month delay test) — intended. |
| Transition to off → sell all at next open | L48-53 | OK |
| Reconcile every bar; holdings in risk-off closed | L48-55 (also closes in state None, harmless) and cancels pending buys | OK |
| Missed buy (cash cap) → no retry until next transition | buy_all only on transition | OK |
| No stop; cash earns 0 | none; engine pays no interest | OK |
| Params: 50 MA, 2-bar confirm, 3 slots | L13 | OK. `cash_buffer=0.01` is an extra number, but it implements the spec-mandated #18 cap and is not tuned; skeptic should not count it as a free parameter but must not let it be changed. |
| Judgment: IWM trimmed first | order SPY, QQQ, IWM (L6, L67) | OK — smoke run shows IWM absorbing the ~1% buffer (e.g. 270 sh vs ~276 slot). |

## Trade trace (smoke run, 2017 H1)

1. Signal 2017-01-03 (first window bar): R − mean = +0.01909 (t) and +0.01691 (t-1, 2016-12-30), state None → on; verified independently from raw HYG/IEF files.
2. Orders: SPY 172, QQQ 297, IWM 270 market at next_open (PV 100,000; IWM trimmed by cash cap).
3. Fill 2017-01-04 open: SPY raw open 193.8141 × 1.0005 slippage = 193.911 (recorded entry 193.911). Cash after all three fills: +756.
4. Exit signal 2017-03-21: R − mean = −0.00822 (t) and −0.00180 (t-1, 03-20) → state off → `ctx.close` on all three.
5. Fill 2017-03-22 open: SPY raw open 201.6888 × 0.9995 = 201.588 (recorded exit 201.588).
6. Recorded P&L: (201.588 − 193.911) × 172 = 1320.44 = trades row. Fees 0.
7. Next on-transition 2017-03-31 (+0.00057 / +0.00212 on 03-30) → buys at 2017-04-03 open, cash +865 after fills.

## Notes for later stages (not code bugs)
- Whipsaw is visible already in the smoke run (e.g. on 03-31, off 04-04): risk flagged in spec 7, for the analyst/skeptic.

VERDICT: PASS
