# 0105 Code review: bear-rally fade short (SPY/QQQ/IWM)

Reviewed: `strategy.py` (78 lines), `spec.md`, `lab/known_bugs.md` #1-37, FILL RULES and short handling in `tools/local_engine.py`.
Mechanical checks used only data through 2022-12-31. No P&L or performance numbers were looked at or recorded here.
Scripts are in the session scratchpad. These checks were run: calendar alignment, signal-day gaps, an instrumented exposure run
(build, unseen, slip2) that records gross/PV per bar plus stop-reference disagreements, and synthetic-data traces.

## Engine short mechanics (local_engine.py)
| Item | Finding | Lines |
|---|---|---|
| Cash credit | `cash -= qty*px` with qty < 0 credits the short proceeds. Covering debits cash. Cash is never checked, but this book is short-only, so cash never goes negative. | 169 |
| Mark-to-market | `equity = cash + qty*last_close`. A short is marked at -qty x close, so PV falls when prices rise. Correct. | 230 |
| Slippage | `px*(1+side*slip)`: the short sale fills at open x (1-s) and the cover at open x (1+s), so both legs pay. Commission is 0, so the Fees column is 0 and all costs are already inside Entry/Exit Price. | 166-169 |
| Borrow / margin | Not modelled: no borrow fee, margin interest, margin call, or locate. The spec accepts this (~0.3%/yr, and the book is short only a few days at a time). SPY/QQQ/IWM are always easy to borrow. | - |
| Dividends | Adjusted closes include dividends, so a short across an ex-date implicitly pays the dividend. This is the correct sign. | - |
| P&L / row | `(exit - avg) * close_q` with close_q < 0, so P&L is positive when the price fell. Direction = "Sell". MAE/MFE signs are correct for shorts. One row per round trip, because the strategy never adds to a position. | 179-181, 194-200 |
| Entry notional | `Entry Price` = slipped fill (avg, 4 dp) and `Quantity` = abs(shares). So **Entry Price x Quantity is the entry notional** that gate 6S(a) needs, and `(P&L - Fees)/(Entry Price x Quantity)` is the net short return after both slippage legs (Fees = 0). Confirmed on synthetic rows: 82.0356 = 82.077 x (1 - 0.0005). | 197-198 |

## known_bugs.md checklist
| # | Status | Reason (lines) |
|---|---|---|
| 1 | OK | Only `ctx` is used; imports `math` only. |
| 2 | OK | Every order is `at="next_open"` (params `fill`, L42, L44, L76). |
| 3 | OK | Daily bars; no clock-time rules. |
| 4 | OK | `warmup_bars=205`; `len(hist) < 205` guard (L57, L66); SMA over the last 200 of 205 closes. |
| 5 | OK | SMA and 3-day rise are recomputed from `ctx.history` every bar (L65-71). |
| 6 | OK | Every symbol in `ctx.positions()` is aged and checked each bar (L29-44), before any alignment or warmup return. The only early return is SPY having no bar (L20, one bar). |
| 7 | OK | Pending entries (`qty<0`, not held) are counted in slots and gross (L48-53), and `n_open`/`gross_frac` are updated inside the loop (L77-78). |
| 8 | OK | A cover is skipped if a buy is already pending (L39). `ctx.close` cancels other orders. |
| 9 | N/A | No stop/limit orders. The stop is close-based and exits with a market order. |
| 10 | OK | Sized from `ctx.portfolio_value` and close_t, `floor`, `qty>0` (L73-75). Exact spec formula. |
| 11 | OK | The cover is exactly `-position` via `ctx.close`, so it cannot flip to long. |
| 12 | N/A | Index ETFs. |
| 13 | OK | All three start 2010-01-04. `sym not in bars` is handled (L30, L61). |
| 14 | OK | Only relative rules. |
| 15 | OK | Spec uses the daily gauntlet periods. |
| 16 | OK | No prints. |
| 17 | OK | The engine writes Params via `run_one`. |
| 18 | OK (measured) | A short-only book's cash only grows, so the risk becomes gross exposure. Max gross/PV at the open after fills: 98.0% (unseen, 2011-08-31), 98.1% (build, 2020-04-09), 98.3% (slip2). At the close, one bar is over 100%: **2020-03-26, 101.36% (build) / 101.23% (slip2)**. The book had 3 shorts filled 03-25/03-26, and the index rallied ~6% during the day. This is a held-book intraday move, not an entry-sizing gap. The spec forbids repairing it with a cover, so the code follows the spec's only mechanism (the 0.95 cap). **Skeptic: note that gross exposure was over 100% for one close.** |
| 19 | N/A | No adds or partial exits. |
| 20 | OK / note | Not MOC. A short that fills on the test's final bar open is closed by `run()` at that bar's close. This makes one row with Entry Time == Exit Time and a real open-to-close move (reproduced synthetically). Any position still open at the end is also truncated at the last close. In build/unseen/slip2 the last exits are 2022-12-09 and 2016-04-06, so **there are no truncated or zero-length rows in these tests**. Analyst: if a row's Exit Time equals the test's last bar, flag it as truncated (holdout). |
| 21 | OK (measured) | 237 symbol-signal days (rule only, 2010-11..2022). Largest next-open gaps: IWM 2020-06-04 +4.34%, IWM 2011-11-29 +4.16%, IWM 2020-05-22 +3.85%, SPY 2020-04-06 +3.53%. The largest March 2020 signal-day gap was QQQ 2020-03-19 +2.30% (the +6% gap on 2020-03-13 was not a signal day). A full 90% book only goes over 100% after a uniform rise of about 5.6%. A new entry adds at most 0.95x the remaining room. Measured entry-bar gross never went over 98.3%. |
| 22 | N/A | Single-leg rows. |
| 23 | N/A | Not same-bar trades (see #20 for the only Entry==Exit case). |
| 24 | N/A | No single stocks. |
| 25 | N/A | No calendars. |
| 26-28 | N/A | No volume or range rules. |
| 29 | NOTE | Market orders only, so **`strict` = `build` by construction and is not evidence**. Only `delay1m` tests anything for gate 4. |
| 30-31 | N/A | Daily. |
| 32 | N/A | ETFs. |
| 33 | N/A | Bar-count exits, no calendar rule. |
| 34 | N/A | Not leveraged. |
| 36 | OK | Slots and gross use `o.qty < 0` entries only, so covers (qty>0) are excluded (L48). Synthetic case: on the bar where QQQ sent its age-4 cover, IWM signalled and got 367 sh = floor(0.30 x 100045 / 81.767). That is full size; the cover did not shrink it. |
| 37 | OK | The 205-date alignment check (L66) gates ENTRIES only. Exits and ageing run before it (L29-44), so a missing bar cannot freeze a held short. SPY/QQQ/IWM dates are identical, 3272 bars each, 2010-01-04..2022-12-30. Optional hardening: raise on a date mismatch after warmup, so holdout can't silently skip entries for 205 bars. |

## Spec vs code, rule by rule
| Spec rule | Code | Status |
|---|---|---|
| Processed bar: SPY and X have bars, last 205 dates shared | L20, L61, L66 (entries) | OK. Exit ageing counts any bar where SPY and X both exist, not "aligned" bars. Identical here, and safer (#37). |
| close < SMA200 AND close_t/close_{t-3} - 1 >= 3% | L70-72 (`closes[-4]` = t-3) | OK |
| X flat, no pending order for X; no pyramiding | L61 | OK |
| SELL SHORT next open, qty = floor(min(0.30 PV, 0.95(1-gross)PV)/close_t) | L73-76 | OK. Gross counts held shorts at current closes plus queued entries (L52-54, L78), including held positions that already have a pending cover. This is conservative and is literally "gross at the signal bar". |
| Max 3 positions | L49, L63 | OK. It can never bind with 3 symbols and one position each. When the gross cap binds, the symbols order SPY, QQQ, IWM decides who gets full size. The spec is silent on this; the deviation is minor. |
| No cover to repair gross > 100% | none | OK (see #18: 1 close at 101.4%). |
| Age 0 on fill bar, +1 per later bar, cover at age 4 for next open (5 bars open-to-open) | L33-42 | OK. Traced: fill 11-24 (age 0) -> age 4 on 11-30 -> cover fills 12-01 open. |
| Stop: close >= 1.05 x entry fill price, any bar before age 4, cover next open | L43-44 (`elif`, so ages 0-3) | OK (accepted deviation, below) |
| Held positions checked every bar | L29 | OK |

**Stop reference (fill-bar open vs "entry fill price").** The code uses `bar.o` of the fill bar (L35). The engine's fill is open x (1 - s).
So the code stops at close >= 1.05 x open, while the literal spec stops at close >= 1.05 x open x (1 - s). The code's trigger is
5.25 bps higher at 5 bps slippage (10.5 bps at slip2), which makes it very slightly looser. Through the public `ctx`, the strategy cannot
see the engine's modelled slippage. The raw open is the market fill price before the cost model; in paper trading, use the real fill price.
Instrumented check: **0 stop decisions differ between the two references** in unseen, build and slip2 (2010-11..2022).
Verdict: acceptable and documented, not a PROBLEM. The forward-tester should use the actual broker fill price.

## Trace (synthetic data via `DATA_LOADER`; 2017 H1 has no signals, so the real-data run gives 0 rows)
1. 2016-11-23 (signal bar t): QQQ close 83.156 < SMA200 and 3-day rise >= 3%. Book flat, PV 100,000, so qty = floor(30,000/83.156) = 360. `ctx.sell(QQQ, 360, next_open)`.
2. 2016-11-24 (fill bar): the engine fills at open 83.323 x (1 - 0.0005) = 83.2809. Cash is credited. In on_bar the state is set to age 0, entry 83.323.
3. 11-25, 11-28, 11-29: ages 1-3. Each close is < 1.05 x 83.323 = 87.49, so no stop.
4. 2016-11-30: age 4, so `ctx.close` sends a +360 market buy for the next open. On the same bar, IWM signals and gets a full 367 sh (#36 OK).
5. 2016-12-01: the cover fills at open x 1.0005 = 83.3642. Row: Entry 11-24, Exit 12-01, Sell, 83.2809 -> 83.3642, 360, P&L = (83.2809 - 83.3642) x 360 = -30.00, Fees 0.
6. Stop path (SPY): fill 12-07 at open 82.077 (entry px 82.0356). Age-1 close 85.22 < 86.18. Age-2 close 86.927 >= 86.18, so a stop cover is sent and fills 12-12 at 87.144. P&L = (82.0356 - 87.144) x 366 = -1869.65. Matches the row.
7. End of test: a signal on the second-to-last bar fills at the last open and is closed at the last close. This gives one row with Entry==Exit (#20 note).

## Notes for analyst / skeptic
- Gate 6S(a): net return per trade = `(P&L - Fees) / (Entry Price x Quantity)`. Fees = 0 and both slippage legs are already in the prices.
- Gate 6S(b): the standalone unconditional script must deduct the same 2 x slippage (5 bps per fill) on the 5-bar open-to-open short return.
- Gate 6S(d): `Entry Time` is the fill-bar date, so "2020-03" means fills in March 2020 (signals 2020-02-28 fill in March, etc.).
- Gate 4: `strict` == `build` (#29). Judge gate 4 on delay1m only.
- Gross exposure went over 100% on one close (2020-03-26, 101.4%). This is allowed by the spec's no-repair rule. No borrow or margin cost is modelled.

VERDICT: PASS
