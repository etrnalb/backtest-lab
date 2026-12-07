# 0090 code review: Treasury rate-spike reversal

Files reviewed: spec.md, strategy.py, lab/known_bugs.md (#1-32), FILL RULES + Engine/Ctx in tools/local_engine.py.
Data looked at: only bars up to 2022-12-31 (signal-day gap scan and exposure at fills). Nothing from 2023 or later.
No performance numbers were read; the 2017 H1 run's summary line went to /dev/null.

## Requested checks

| Check | Result | Detail |
|---|---|---|
| sd60 = population sd of the last 60 returns ending at t | OK | L51 builds 60 returns from closes[5..65] (the last is close_t/close_(t-1)). L53 divides by `len(rets)` (population). Checked independently for IEF 2017-02-15: sd = 0.00339. |
| z5 arithmetic | OK | L56 r5 = close_t/close_(t-5) - 1; L57 z5 = r5/(sd*sqrt(5)); L58 `<= -1.75`. Independent check for IEF 2017-02-15: r5 = -1.359%, z5 = -1.796 (signal); 02-14 z5 = -1.003 (no signal). |
| Age counting vs spec | OK | L29-32: age is 0 on the first on_bar where the position exists. That is the fill bar, because process_orders runs before on_bar. +1 on each later bar where the ETF has a bar. L33 exits at age 4, so the order is sent on the 4th bar after the fill bar and fills at the open of fill bar + 5 (5 bars open-to-open). This matches the explicit rule "age = 4 after the update", "hold 5 bars" and gate 6B's "5-bar open-to-open" baseline. The trace below confirms it across the 2017-02-20 holiday. *Spec wording note (not a code problem):* the parenthetical "(i.e. the fifth bar after the fill bar)" is off by one; it is the 5th bar counting the fill bar. The idea-agent should fix the parenthetical so the analyst/skeptic don't misread it. |
| Warmup 65 | OK | The engine calls on_bar once SPY's cursor is >= 65, so history(66) has 66 bars. L40/L48 also check length 66 explicitly (#4). 61 closes are needed (60 returns; r5 needs 6), so 66 covers it. The unseen start, 2010-11-01, is far past 65 bars from 2010-01-04. |
| Next-open sizing / gap risk, 2% buffer (#18/#21) | **PROBLEM** | See #18/#21 below: actual exposure reaches 101.13% (build) and 100.42% (unseen). |

## known_bugs.md checklist

| # | Status | Reason (lines) |
|---|---|---|
| 1 | OK | Uses only ctx.history / ctx.positions / ctx.pending / ctx.portfolio_value (L20, L39, L47). No file reads or globals. |
| 2 | OK | `fill="next_open"` for both buy (L61) and exit (L34). Matches spec section 5. |
| 3 | OK | Daily bars only; signal uses bar t's close, fill at t+1 open. No clock-time rules. |
| 4 | OK | L40 and L48 check len == 66; warmup_bars = 65 (L12). |
| 5 | OK | Returns, sd and r5 are recomputed from history every bar (L47-57); nothing is cached. |
| 6 | OK | L23-34 run for every traded symbol on every bar, before the SPY gate at L37, so a held ETF always reaches its exit. A missed bar (sym not in bars) only delays the count, as the spec intends. |
| 7 | OK | One slot per ETF. L45 skips the ETF if it is held or has a pending order, so at most 2 positions/orders. The two slots are sized independently at 49% each, so a pending buy in the other ETF does not change the target (gross 98% by design). |
| 8 | OK | L33 `not ctx.pending(sym)` blocks a second exit. ctx.close cancels other orders. No stops or targets. |
| 9 | N/A | No stop/target orders. |
| 10 | OK* | Sized from ctx.portfolio_value and close_t, whole shares, qty > 0 (L59-60). The nominal allocation is 98%, but the real allocation can exceed 100% (see #18/#21). |
| 11 | N/A | Long only; no reversals. |
| 12 | N/A | ETFs only (TLT, IEF). |
| 13 | OK | L45 `sym not in bars` and L27 handle missing bars. TLT/IEF have bars for the whole 2010+ data. |
| 14 | OK | Only relative rules (returns, z-score). No price levels. |
| 15 | OK | Daily strategy. Spec uses daily periods: build 2017-2022, unseen 2010-11..2016. |
| 16 | OK | No prints. |
| 17 | OK (runner) | The engine writes the Params line; the runner must confirm it per test. |
| 18 | **PROBLEM** | L59 sizes 0.98*equity/2 from close_t, fills at the next open, and has no cash cap. The engine allows negative cash. Measured by hooking Engine.fill (exposure only) through 2022: **build 2020-03-16 IEF fill = 101.13% gross** (TLT + IEF both bought after the 2020-03-13 signal; TLT gapped +4.18%, IEF +2.28%). **Unseen 2016-06-24 IEF fill = 100.42%** (Brexit: TLT +3.31%, IEF +1.62%). One negative-cash fill in each period, so free leverage on exactly the dash-for-cash and Brexit trades. |
| 19 | N/A | No partial sells or adds; one round trip per row. |
| 20 | N/A / note | No MOC orders. An entry still pending on the last bar is discarded. A position held at the end is closed at the last close (end-of-test row, normal). |
| 21 | **PROBLEM** | The 2% buffer is smaller than the gaps that actually happen. Next-open/close gaps on signal days through 2022: TLT 2020-03-13 +4.18%, TLT 2016-06-23 +3.31%, TLT 2022-10-24 +2.36%, IEF 2020-03-13 +2.28%, TLT 2022-09-27 +2.16%. 70 of the 142 signal days have both ETFs signalling at once, so both slots take the gap together. |
| 22 | N/A | Single-leg trades. Two ETFs can share an Entry Time, but they are independent slots, not a hedge package. |
| 23 | N/A | Not same-bar round trips. Entry Time is never equal to Exit Time except a possible end-of-test artefact. |
| 24 | N/A | ETFs, no spin-offs. |
| 25 | N/A | No hard-coded calendar. |
| 26 | N/A | No volume rules. |
| 27 | N/A | No dollar volume. |
| 28 | N/A | Close-only indicators; no high/low ranges. |
| 29 | Note | Market orders only, so `strict` = `build` exactly. Gate 4 "strict" passes automatically and is not evidence; only delay1m tests anything (and the spec counts delay1m only as evidence). Analyst/skeptic: do not count strict. |
| 30 | N/A | Daily. |
| 31 | N/A | Daily. |
| 32 | N/A | ETFs. |

## Spec vs code, rule by rule

| Spec rule | Code | Status |
|---|---|---|
| Symbols SPY (never traded), TLT, IEF; daily; warmup 65 | L9-12. SPY is never in `traded` | OK |
| Act only if SPY has a bar, ETF has a bar, last 66 dates equal SPY's | L37, L45, L48 | OK |
| r5, population sd60, z5, signal <= -1.75, flat, no pending | L45, L51-58 | OK |
| Entry next open, qty = floor(0.98*PV/2/close_t) | L59-61 | Matches the spec literally. The rule itself produces >100% exposure (#18/#21) |
| Exit: age rule, exit order at age 4, next open, no stop, no early exit | L23-34 | OK |
| New signal allowed from the bar after the exit order is sent; no pyramiding | Exit fills at the open of the next bar. On that bar `held` no longer has the ETF (L20 runs after process_orders), so L45 lets it signal again. Pyramiding is blocked by `sym in held` | OK |
| Max 2 positions, held ETF checked every bar | L23-34, L45 | OK |
| No extra rules | None found (`sd <= 0` guard L54 is only a divide-by-zero guard) | OK |

## Trade trace (2017 H1 run, trades.csv row 1)

1. Signal bar 2017-02-15 (IEF): close 82.6789, r5 = -1.359%, population sd60 = 0.339%, z5 = -1.796 <= -1.75. Flat, no pending order, dates match SPY.
2. Order: qty = floor(0.98*100000/2/82.6789) = 592, buy at next_open.
3. Fill bar 2017-02-16: open 82.766 * 1.0005 slippage = 82.8074 = trades.csv Entry Price. Age 0.
4. Age 1 on 02-17, (02-20 holiday, no bar), age 2 on 02-21, 3 on 02-22, 4 on 02-23. At age 4 the code sends ctx.close at next_open.
5. Exit fill 2017-02-24 open 83.8262 * 0.9995 = 83.7843 = trades.csv Exit Price.
6. P&L = (83.7843 - 82.8074) * 592 = 578.3 = recorded 578.33 (rounding). Fees 0. The 5-bar open-to-open hold is confirmed.

## Required fix

- **L59 (#18/#21):** the buy must survive the overnight gaps that actually happen. Two ways to do it:
  - Lower the gross target so that two simultaneous 49%-style slots survive a ~5% gap. For example gross 0.95: 0.475 * (1.0418 + 1.0228) = 98.1% on 2020-03-13.
  - Better: also cap by available cash: `qty = min(qty, floor((ctx.cash - notional of pending buys) * (1 - buffer) / close_t))` with buffer >= 5%, because a held slot that has risen also pushes the gross up.

  The pending-buy term matters because both ETFs usually signal on the same bar (70 of 142 signal days). This changes the spec's sizing line, so the idea-agent must update spec.md section 3 first. No results exist yet, so this is a pre-registration edit, not a new id. Then re-review.
- Optional (spec only): fix the "fifth bar after the fill bar" parenthetical (it should be the 4th bar after the fill bar / 5th counting it).

Round 1 verdict: FAIL

## Changes (coder, round 2)
- strategy.py sizing now follows amended spec section 3: qty = min(A, B), A = floor(0.95*PV/2/close_t), B = floor(0.95*(cash - P)/close_t), P = other ETF's pending buy qty * its signal-bar close. No order if B <= 0 or qty < 1. Param gross 0.98 -> 0.95. Added self.sized to remember (qty, signal close) of the last buy order.
- Exit/age logic unchanged (already matched the clarified wording). Not run (no shell).

---

# Round 2 re-review (amended spec: qty = min(A, B), 0.95 factors, P = other ETF's pending BUY)

Files: spec.md (amended), strategy.py (round 2), lab/known_bugs.md #1-35, engine FILL RULES / Ctx / Engine.
Data used: fills up to 2022-12-31 only, exposure only. No performance numbers were read, and nothing from 2023 or later.
Audit script: /tmp/claude-1000/s/752982250201/scratchpad/audit0090.py. It hooks Engine.fill (gross exposure at each buy fill)
and on_bar (it recomputes the spec's z5 and min(A, B) sizing on its own and compares the result with the orders the code sent).

## Round 1 problem (#18/#21): fixed for 2010-2022

| Run | Buy fills | Max gross after a buy fill | Negative-cash fills | Orders that differ from the spec reference |
|---|---|---|---|---|
| 2010-11-01..2022-12-31, 5 bps | 115 | 98.00% (2020-03-16 IEF) | 0 | 0 |
| 2017-01-01..2022-12-31, 5 bps (build) | 66 | 97.93% (2020-03-16 IEF) | 0 | 0 |
| build, 10 bps (slip2) | 66 | 97.99% | 0 | 0 |
| 2017-02-01 start (delay1m) | 66 | 97.93% | 0 | 0 |
| 2010-11-01.., 10 bps | 115 | 98.07% | 0 | 0 |

- 2020-03-16: TLT fill 49.45%, IEF fill 98.00% (was 101.13%). 2016-06-24: TLT 49.04%, IEF 97.25% (was 100.42%). Cash stays >= 0.
- Both ETFs on the same bar works: 28 bars (17 in build) where both ETFs signalled. TLT is processed first, then IEF's B
  subtracts TLT's pending qty times TLT's close at the signal (L62-64 with self.sized set at L70). Each of these matches the
  independent reference exactly, e.g. 2017-12-20 TLT 503 / IEF 569.
- The cash cap uses ctx.cash, so a held, risen ETF is already accounted for (cash >= 0 means gross <= 100% for a long-only book).

## New finding: L62-64 counts the other ETF's pending EXIT (sell) as a pending buy (PROBLEM)

```python
for other in self.traded:
    if other != sym and ctx.pending(other) and other in self.sized:
        pend += self.sized[other][0] * self.sized[other][1]
```
`ctx.pending(other)` is true for any order, including the 5-bar exit sell. `self.sized` is never cleared. So when ETF Y sends
its age-4 exit on bar t and ETF X signals on the same bar t, P = Y's OLD buy notional. The spec says P = 0 here (Y has no
pending buy), so B is cut by about 47.5% of equity. Synthetic test
(/tmp/claude-1000/s/752982250201/scratchpad/latent.py): cash 52,704, PV 100,043, X close 96. The spec gives qty =
min(494, 521) = 494. The code sends **48 shares**, a silent ~10x under-sizing with no error. This happened 0 times in
2010-2022 (checked), so build and unseen results would not change. Nothing stops it in later data (paper trading, holdout),
where it would quietly shrink a real trade. It is a different rule from the spec, so it is a PROBLEM.
**Fix (L63):** count only pending BUY orders, e.g.
`if other != sym and any(o.qty > 0 for o in ctx.pending(other)) and other in self.sized:`
(optionally also `self.sized.pop(sym, None)` when the buy fills/at exit). Spec stays as is.

## known_bugs.md, round 2 (the code changed only at L13, L17, L60-70)

| # | Status | Reason |
|---|---|---|
| 1-9, 11-17, 19-20, 22-32 | Unchanged from round 1 | Signal, exit and order logic are byte-identical to round 1 (L19-59). Round-1 statuses still hold. |
| 7 | OK / see new finding | The other ETF's pending buy is counted (L62-64). It over-counts pending sells (above). |
| 10 | OK | Sizing uses PV and the close at the signal, whole shares, qty >= 1 and B > 0 checked (L65-68). Max gross 98.07%. |
| 18 | OK (2010-2022) | Cash cap B with P. 0 negative-cash fills in any of the 5 runs above. |
| 21 | OK | 0.95 factor vs largest signal-day gaps (TLT +4.18% 2020-03-13): worst exposure 98.07% at 10 bps. |
| 33 | N/A | No calendar rule. "Next bar" is the engine's next bar. |
| 34 | OK | Unlevered ETFs. Fills run in symbols order (SPY, TLT, IEF). An exit and a buy at the same open do not matter, because B ignores exit proceeds. First flat fills of unseen/build are inside the table (no negative cash). |
| 35 | Note for analyst | TLT and IEF often enter on the same bar (17 build bars). They are independent single-leg slots: do NOT group rows by Entry Time. Treat each row (Entry Time, Symbol) as one trade. |

## Spec vs code, round 2

| Spec rule | Code | Status |
|---|---|---|
| A = floor(0.95*PV/2/close_t) | L65 (gross 0.95, slots 2, closes[-1] = close at signal) | OK |
| B = floor(0.95*(cash - P)/close_t) | L66 | OK |
| P = other ETF's pending BUY qty * its close at the signal | L62-64: any pending order | **PROBLEM** (see above) |
| No order if B <= 0 or qty < 1; held positions not resized | L68; held ETFs skipped at L46 | OK |
| Exit: age 0 on fill bar, exit order at age 4, fill next open (F+5); no stop | L24-35 unchanged | OK (trace below) |
| Signal, z5, date alignment, warmup | Unchanged | OK |

## Trace (2017 H1, scratch run, first row)
1. Signal 2017-02-15 IEF close 82.6789, z5 = -1.796. Flat, no pending order, P = 0.
2. A = floor(0.95*100000/2/82.6789) = 574; B = floor(0.95*100000/82.6789) = 1149; qty = 574 (trades.csv Quantity 574).
3. Fill 2017-02-16 open * 1.0005 = 82.8074 (age 0). Age 4 on 02-23 (02-20 holiday skipped). Exit order at next_open.
4. Exit 2017-02-24 open * 0.9995 = 83.7843. P&L = (83.7843 - 82.8074) * 574 = 560.74, as recorded. Same dates and prices as round 1, so exit timing is unchanged.

Required fix: L63 as above (only pending buys count toward P). Then a round 3 can be a quick check.

Round 2 verdict: FAIL (superseded by round 3 below).

## Changes (coder, round 3)
- strategy.py: P now counts only a pending BUY of the other ETF (`other in self.sized and any(o.qty > 0 for o in ctx.pending(other))`). Sells have qty < 0 in the engine, so a pending exit adds nothing.
- Added at the top of on_bar: for each traded ETF with no pending buy order, `self.sized.pop(sym, None)`, so a stale record is never used.
- No other rule changed. Not run (no shell).

# Round 3 (final) re-review

Code changed only at L16-17 (comment), L23-26 (stale-record clear) and L66-69 (P counts only pending BUYs). Signal, exit
and order logic (L28-64, L70-75) are unchanged from round 2.

## Round 2 findings, rechecked

| Item | Status | Reason |
|---|---|---|
| P counted the other ETF's pending exit SELL | OK (fixed) | L68 now requires `any(o.qty > 0 for o in ctx.pending(other))`; engine sells are `-abs(qty)` / `-q` (local_engine.py L87, L100), so a pending exit adds 0. |
| self.sized never cleared | OK (fixed) | L24-26 pop a record only when the ETF has no pending buy. Buys are placed only at L74, which also sets the record at L75, so a live pending buy always has a current record. |
| Stale-clear could drop a record whose buy is still pending | OK | The engine removes an order only when it fills (L226) or on ctx.close/cancel; the strategy only calls close() on held ETFs. A buy that does not fill (no bar for that ETF) stays in `orders`, so L25 keeps its record. Tested below. |

Synthetic tests (scratch scripts, synthetic 2030 dates, no real P&L):
- /tmp/claude-1000/s/752982250201/scratchpad/latent3.py: TLT held, age-4 exit sell sent on bar 74, and IEF signals on the same bar
  (close 96, cash 52,703.98, PV 100,042.58). `self.sized` is already empty before the bar (the TLT record was cleared after its
  fill). Spec: P = 0, qty = min(floor(0.95*100042.58/2/96), floor(0.95*52703.98/96)) = min(495, 521) = **495**. Code sends
  **IEF 495** (round 2 sent 48). Note: round 2's text said "494" for this case; the exact value is 495 (arithmetic slip in
  round 2, the conclusion was the same).
- /tmp/claude-1000/s/752982250201/scratchpad/pendkeep3b.py: TLT buy of 600 placed on bar 69, and TLT has NO bar on bar 70, so the buy is still
  pending when IEF signals on bar 70. The record survives the clear (`sized` still has TLT (600, 100.058)). Spec: P =
  600*100.058 = 60,034.77, qty = min(500, floor(0.95*(100000-60034.77)/95)) = min(500, 399) = **399**. Code sends **IEF 399**.
  On bar 71 the TLT buy fills and both records are cleared.

## Real-data checks (2010-11-01..2022-12-31 fills only, no P&L, no 2023+ data)

/tmp/claude-1000/s/752982250201/scratchpad/audit0090.py rebuilds the spec sizing independently (P from the engine's pending
buy orders and the close on the bar each was placed) and compares every new order on every bar:

| Run | Buy fills | Order-size differences vs spec rebuild | Max gross at a buy fill | Negative-cash fills |
|---|---|---|---|---|
| 2010-11 start, 5 bps | 115 | 0 | 98.00% (2020-03-16 IEF) | 0 |
| 2010-11 start, 10 bps | 115 | 0 | 98.07% (2020-03-16 IEF) | 0 |
| 2017-01 start, 5 bps | 66 | 0 | 97.93% (2020-03-16 IEF) | 0 |
| 2017-01 start, 10 bps | 66 | 0 | 97.99% (2020-03-16 IEF) | 0 |
| 2017-02 start (delay), 5 bps | 66 | 0 | 97.93% (2020-03-16 IEF) | 0 |

Same-bar both-ETF signals unchanged: 2017-12-20 TLT 503 / IEF 569 (5 bps; 501 / 567 at 10 bps is a different path because
equity differs), 17 such bars in build, 28 in 2010-2022. Signals while the other ETF had a pending exit: 0 in 2010-2022, so
the fix does not change any build or unseen result. It only protects later data.

## known_bugs.md #1-36, round 3

| # | Status | Reason |
|---|---|---|
| 1-6, 8-9, 11-17, 19-20, 22-33, 36 | Unchanged from round 1/2 | The lines these checks cover (L28-64, L70-75 order calls) are byte-identical to round 2. The statuses recorded above still hold. |
| 7 | OK | Only the other ETF's pending BUYs count (L66-69). The same-bar case is handled because L75 sets the record before the second ETF is checked. |
| 10 | OK | A/B use PV, cash and the close at the signal (L70-71). Whole shares, `b > 0 and qty >= 1` (L73). |
| 18 | OK | 0 negative-cash fills in all 5 runs. |
| 21 | OK | Max gross 98.07% at 10 bps (<= 100%). |
| 34 | OK | Unchanged. B ignores exit proceeds, so the fill order at the same open does not matter. |
| 35 | Note for analyst | Unchanged: TLT and IEF can enter on the same bar. Treat each (Entry Time, Symbol) row as its own trade. |

## Spec vs code, round 3

| Spec rule | Code | Status |
|---|---|---|
| Signal: SPY bar, ETF bar, 66 bars with the same dates as SPY; z5 <= -1.75 with population sd60; flat, nothing pending | L43-64 | OK |
| qty = min(A, B), A = floor(0.95*PV/2/close_t), B = floor(0.95*(cash - P)/close_t) | L70-72 | OK |
| P = sum over OTHER ETFs with a pending BUY of qty * close at the signal | L66-69 (record from L75, cleared at L24-26 only when there is no pending buy) | OK |
| No order if B <= 0 or qty < 1; held positions not resized | L73, L51 | OK |
| Exit order at age 4, fills at the next open (F+5); no stop or early exit | L28-40 | OK |

## Trace (2017 H1 scratch run, first row, unchanged from round 2)
1. Signal 2017-02-15 IEF close 82.6789, z5 = -1.796. Flat, no pending orders, `sized` empty, so P = 0.
2. A = floor(0.95*100000/2/82.6789) = 574; B = floor(0.95*100000/82.6789) = 1149; qty = 574 (trades.csv Quantity 574).
3. Order sent at next_open. It fills 2017-02-16 at open*1.0005 = 82.8074 (age 0). The IEF record is cleared at the top of on_bar that same day (the fill happens before on_bar, so no buy is pending).
4. Age 1-4 on 02-17, 02-21, 02-22, 02-23 (02-20 is a holiday). The exit order is sent on 02-23.
5. Exit fills 2017-02-24 at open*0.9995 = 83.7843. P&L = (83.7843 - 82.8074) * 574 = 560.74, matching the recorded row.

No PROBLEM items remain.

VERDICT: PASS
