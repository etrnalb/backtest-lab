# 0097 review: index drawdown stop with rebound re-entry (round 1)

Reviewed: spec.md, strategy.py (70 lines), all of lab/known_bugs.md (#1-38, including every item numbered 37, some added by other reviewers during this review), and the FILL RULES in tools/local_engine.py.
All instrumented runs used data cut at 2022-12-31. No 2023+ data was loaded, and no P&L, PF or CAGR was looked at. The checks measured only fills, cash, gross exposure and gaps.

## Known-bugs checklist

| # | Status | Reason (lines) |
|---|---|---|
| 1 | OK | Only `ctx.history` and `ctx.closes` are used (L23, 29, 64). No file or global data. |
| 2 | OK | `fill="next_open"` for every order (L13, 50, 69). The spec says next open both ways. |
| 3 | OK | Daily bars only. No clock-time rules. |
| 4 | OK | Requires 255 bars for SPY and S (L24, 31). warmup_bars=255 is at least the 252-bar window. |
| 5 | OK | H is recomputed every bar from the last 252 closes, including t (L34). L is a tracked state, updated only with the close at t (L38). |
| 6 | **PROBLEM** | See #37. A held sleeve skipped by L27/L31 has no exit check. |
| 7 | OK | Pending BUY notional is subtracted before sizing (L61-66). There are at most 3 positions because there are only 3 sleeves. |
| 8 | OK | Any pending order on the symbol skips it (L39), so a second exit is never placed. `ctx.close` cancels first. |
| 9 | N/A | No stops or targets. |
| 10 | OK | Size = min(0.31 x PV, 0.97 x (cash - pending buys)) / close, floored, and an order is sent only if qty > 0 (L66-69). |
| 11 | N/A | Long only. |
| 12 | N/A | ETFs only. |
| 13 | OK | Handles a missing bar (L21, 27). SPY, QQQ and IWM all have data from 2010-01-04. |
| 14 | OK | All thresholds are relative (0.92 x H, 1.06 x L). |
| 15 | OK | Daily strategy with the daily gauntlet periods. |
| 16 | OK | No prints. |
| 17 | OK | Engine-side. The runner must check the Params line. |
| 18 | OK | Measured through 2022 (build, slip2, delay1m, unseen): **0 bars with negative cash**. Minimum cash after any fill was $1,155-1,429. Maximum end-of-bar gross/equity was 0.992, and that comes from held sleeves drifting up, not from buys. |
| 19 | N/A | No partial sells or adds. Each sleeve round trip is one row. |
| 20 | N/A | No MOC. On the last bar, pending next-open orders are dropped and open sleeves are closed at the last close ("end" rows = mark-to-market). |
| 21 | OK (note) | Gap check below. The largest gap on a buy-fill open through 2022 was +2.31% (QQQ 2020-11-05). The tightest cash headroom was 3.31% (IWM 2021-08-30, when 3 sleeves were held and the buy was capped by cash). No buy came close. |
| 22 | N/A | Single-leg sleeves. |
| 23 | N/A | |
| 24 | N/A | Broad ETFs. |
| 25 | N/A | No calendars. |
| 26-28 | N/A | No volume or range rules. |
| 29 | Note | Market orders only, so **`strict` == `build`**. Gate 4 "strict" passes automatically and is not evidence. Only delay1m tests anything. |
| 30-31 | N/A | Daily only. |
| 32-33 | N/A | |
| 34 | OK | Not leveraged. Same-open fills run in SPY, QQQ, IWM order, but sizing never counts exit proceeds that fill at the same open, so the order of fills cannot matter. |
| 35 | Note | Sleeves often fill on the same open (2017-01-04: all three; 2018-02-09: three exits). Each row is its own trade. **Analyst: do NOT group rows by Entry Time or Exit Time.** Gate 5 drops one row. |
| 36 | OK | `o.qty > 0` filter (L63). Synthetic case: QQQ exit sell of 500 shares pending and an IWM signal on the same bar, with cash $40k and PV $100k. Result: IWM 310 shares, as expected (min(31000, 38800)/100). Adding a pending SPY buy of 100 x $100 gives 291, as expected. |
| 37 (alignment) | **PROBLEM** | L31 `[b.t for b in hist] != spy_dates` -> `continue` comes before the exit check (L47-52). A single missing QQQ or IWM bar (or an extra SPY bar) would freeze that sleeve for ~255 bars. If it is held, it has no stop for about a year. If it is OUT, L stops updating and re-entry stops being checked. L27 has the same effect for one bar and then triggers L31 for the next 254 bars. Scan 2010-2022: SPY, QQQ and IWM have identical date sets (3272 bars each, 0 mismatches), so build and unseen are unaffected. The risk is only in holdout/paper data, which has not been scanned. |
| 37 (alignment, 0095/0101/0104 variants) | **PROBLEM** | Same finding as above. The exit/held sweep sits below the alignment `continue`. |
| 37 (residual cash buffer, 0092) | **PROBLEM** | L66 `avail = 0.97 * (ctx.cash - pend)` puts the buffer on the residual, so every later buy on the same bar takes 97% of what is left. Synthetic case: SPY held and grown to 50% of PV, cash $50k, QQQ and IWM re-enter on one bar. Orders: QQQ 310 + IWM 184 = $49,400 committed = 98.8% of cash, leaving **1.16% gap headroom** (vs 3% intended). This never happened 2010-2022 (tightest real headroom 3.31%), so it is latent. The spec text itself says `0.97 x (ctx.cash - P)`, so the spec has to change along with the code (see fixes). |
| 37 (initial position, 0099) | OK | No periodic marker and no early `return` after the start buy. On the first processed bar of every non-holdout test, close/H was 0.981-1.000 for all three sleeves (2011-01-06, 2017-01-03, 2017-02-01), well above 0.92. Start-IN never disagrees with the exit rule. |
| 38 (once-per-period latch) | N/A | No period latch. |
| 38 (group by Exit Time) | N/A | Not a rebalancing book. |
| 37 (adjusted vs unadjusted) | Note for forward-tester | H is the 252-day high of ADJUSTED closes. Raw quotes put older highs higher by the dividends paid since then (about 1.3-1.5%/yr SPY/IWM, about 0.6% QQQ). Live, the -8% line would be hit earlier than in the backtest. Compute H and L from adjusted closes in paper trading. |
| 37 (after-hours / named tail) | Note for skeptic | The spec names the "March 2020 gap-down" tail. All three sleeves had exited by 2020-02-26/27/28, and QQQ also exited at the 2020-03-06 open. **No sleeve was held at the 2020-03-09, 03-12 or 03-16 opens** (SPY -7.5%, -6.7%, -10.5% gaps). Through 2022, the worst gap at an exit fill was QQQ 2015-08-24, -7.98% (unseen). Build: QQQ 2020-03-06, -3.27%. The large March 2020 gaps through a stop were avoided, so this backtest does not measure them. |

## Spec rule by rule

| Spec rule | Code | Status |
|---|---|---|
| Processed bar: SPY and S both have a bar, last 255 dates equal | L21-32 | OK as a filter, but the skip is silent while held (#37 above) |
| H = max of last 252 closes including t | L34 | OK |
| L = lowest close from the exit-order bar through t, uses closes up to t only | L52 sets L = c on the exit-signal bar. L38 takes the min on each later processed bar, before the pending check, so the fill bar's close is included | OK (only processed bars; covered by the #37 guard) |
| Start IN: buy at the first processed bar's signal, fill next open | L53-54 (state None). Build: signal 2017-01-03, fill 2017-01-04 open (the second processed bar), as the spec says. delay1m: 2017-02-01 / 02-02. Unseen: first processed bar 2011-01-06, fill 2011-01-07 | OK |
| EXIT when held, no pending sell, close <= 0.92 H | L39, 47-52 (`<=`) | OK |
| RE-ENTER when OUT, no pending order, close >= 1.06 L AND close > 0.92 H | L39, 55-57 (`>=` and `>`) | OK |
| Sizing qty = floor(min(0.31 PV, 0.97 (cash - P)) / close), P = pending buys only | L61-69 | Matches the spec text, but that formula is the residual-buffer bug (#37, 0092). PROBLEM |
| Signal while holding ignored; held checked every bar | L47 is checked whenever processed | OK except for the #37 path |

Adjudications requested:
- **Pending-order skip (L39):** it skips on ANY pending order, but this is equivalent to the spec. A held sleeve can only have a pending sell (it never adds), and an OUT sleeve's pending buy is "a pending order". With next-open fills, orders fill in `process_orders` before the next `on_bar`, so L39 only fires if the symbol has no bar on the next date, which L27 already catches. OK.
- **L tracking while OUT (L38 before L39):** correct. It includes the close of the bar where the sell fills. Trace: SPY L = 225.6142 (the 2018-02-08 exit-signal close, the low of that dip). OK.
- **Re-entry condition (L56):** this is exactly the spec, and both clauses are evaluated on close_t. OK.
- **Zero-share retry (L68-70):** if qty == 0, state stays None or OUT and the rule is re-evaluated on the next bar. For OUT this is the same as the spec (the condition is rechecked). For start it buys one bar later. This cannot happen at $100k (31% sleeve vs ETF prices of about $100-400). OK.
- **L43-45 "IN but not held -> restart":** dead code here, with 0 occurrences in build and unseen, because market orders always fill. If it ever ran, it would buy without the re-entry condition. That is acceptable because it is unreachable, but the coder may delete it.
- **Start-IN fill at the second processed bar:** this matches the spec ("buy at the first processed bar's close signal, fill next open"). OK. See the warm-up note below for unseen.
- **Gap risk (3 sleeves x 31%, next-open fills):** buys are capped at 0.97 x (cash - pending buys). Headroom is the gap that would take cash to zero on a buy-fill open. The tightest cases were 3.31% (IWM 2021-08-30), 3.44% (IWM 2022-01-04) and 3.77% (IWM 2014-06-09, unseen). The actual gaps on those days were +0.37%, +0.30% and 0.00%. The largest gaps on buy-fill days were +2.31% (QQQ 2020-11-05), +0.91% (IWM 2020-10-06) and +1.40% (IWM 2016-11-10, unseen). The largest index up-gaps on any day 2010-2022 were IWM +8.15% (2020-11-09) and SPY +6.04% (2020-03-13). For a single cash-capped buy, the overshoot on such a day would be about (gap - 3.3%) x sleeve, at most about 1.6% of equity. The re-entry clause (close > 0.92 H) keeps buys out of crash-rebound days, and no fill came close through 2022. **But** when two or three sleeves re-enter on one bar with low cash, the residual buffer leaves only ~1.2% headroom (synthetic case above). A +1.2% gap is routine, so this part is not accepted. Fix below.

## Trade trace (SPY, build)
1. 2017-01-03 (first processed bar): state None, so `_buy` runs. Close 193.4877; qty = floor(min(31000, 97000)/193.49) = 160 shares; order placed next_open.
2. 2017-01-04 open 193.8141, plus 5 bps slippage, gives fill 193.911 (trades row entry price 193.911). State IN.
3. 2018-02-08 close 225.6142 <= 0.92 x H (H = 250.9666, line = 230.8893). `ctx.close` places a sell of 160; state OUT; L = 225.6142.
4. 2018-02-09 open 228.3902, minus 5 bps slippage, gives exit 228.276. The row has qty 160 and P&L = (228.276 - 193.911) x 160 (verified equal, formula only).
5. 2018-02-16 close 239.1705 >= 1.06 x 225.6142 (= 239.151) and > 230.8893. Re-entry buys 153 shares (sleeve sized from PV and the cash cap).
6. 2018-02-20 open 238.2247 fill (02-19 holiday). State IN again.

## Note for the analyst and skeptic (unseen warm-up)
warmup_bars=255 with data starting 2010-01-04 means the first processed bar is **2011-01-06**. In the unseen test the strategy sits in forced cash for 47 bars (2010-11-01 to 2011-01-06), while SPY moved **+8.2%** over that span and the engine measures BenchCAGR/BenchMaxDD from 2010-11-01. This biases unseen gate 6 (vs SPY) and gate 7 (constant-mix: the invested fraction includes 47 forced-cash bars) AGAINST the strategy. The bias is conservative and pre-registered, so it does not change the verdict. Report it next to the gate, and optionally show a secondary comparison from 2011-01-07. Added to known_bugs.md as #39.

## Required fix (round 2)
- **L27 and L31 (#6/#37):** replace the silent `continue` with a fail-loud guard after warmup. For example, before the per-symbol checks:
  `if sym not in bars or len(hist) < 255 or [b.t for b in hist] != spy_dates: raise RuntimeError(f"0097: {sym} bars not aligned with SPY at {t}")`
  At minimum, raise whenever `ctx.position(sym) > 0 or self.state.get(sym) == "OUT"`. The scan found 0 mismatches in 2010-2022, so build and unseen results will not change.
- **L66 (#18/#37-0092):** put the buffer on total cash: `avail = p["cash_use"] * ctx.cash - pend`, and skip the buy if `avail <= 0`. The spec section 3 sizing line must be amended the same way (`0.97 x ctx.cash - P`). Nothing has run yet, so this is a pre-test amendment by the idea-agent, not a post-result change. The orchestrator should record it in spec.md with a dated note. Re-test with the synthetic case above. Expected: QQQ 310 + IWM 175 = $48,500 = 97.0% of cash.
- Optional: delete the unreachable L43-45 restart branch.
Everything else passes.

Round 1 verdict: FAIL

## Changes (coder, round 2)
- strategy.py `on_bar`: after warmup (SPY has 255 bars), a missing bar for a sleeve or a date mismatch vs SPY now raises RuntimeError (with symbol and date) instead of `continue`, for all sleeves (held, OUT or not started). Warmup skip is unchanged (silent).
- strategy.py `_buy`: `avail = 0.97 * ctx.cash - pend` (pend = pending BUY notional only); the buy is skipped if `avail <= 0`.
- The optional "IN but not held" branch was left in place (reviewer calls it unreachable and harmless).
- Not run (no shell); no rule change.

# Round 2 re-review

Reviewed: strategy.py (73 lines), the amended spec.md section 3 sizing (`min(0.31 x PV, 0.97 x ctx.cash - P)`, a pre-test amendment), all of lab/known_bugs.md including #39-41, and the engine FILL RULES / warmup logic (`run()` calls on_bar once SPY cursor >= 255).
All runs used a loader that cuts data at 2022-12-31. No 2023+ data was loaded. No P&L, PF or CAGR was looked at.

## Round 1 problems
| Item | Status | Evidence (lines) |
|---|---|---|
| #6 / #37 alignment (silent skip) | OK | L28-33: after SPY has 255 bars, a missing sleeve bar or <255 sleeve bars or a date mismatch raises RuntimeError for every sleeve, including flat/not-started ones. This also closes #41 (silent "when flat" hole). The exit check (L48-53) can no longer be skipped silently. |
| #18 / #37-0092 residual buffer | OK | L67-69: `avail = 0.97 * ctx.cash - pend`, return if `avail <= 0`. It matches the amended spec. |
| #36 pending side filter | OK | L64 `o.qty > 0` unchanged. |
| Dead "IN but not held" branch (L44-46) | OK (note) | Unreachable: a next-open market order always fills when the symbol has a bar, and a missing bar now raises first. It is harmless. |

## Checks run
- **No false raise on real windows.** SPY, QQQ and IWM have identical date sets for 2010-01-04..2022-12-30 (3272 bars each). The first processed bar is SPY index 255 = 2011-01-06. On that bar every sleeve has 255 bars with dates matching SPY's, so the "<255 bars" branch cannot fire on real data. build, unseen (2010-11-01), slip2, strict and delay1m (2017-02-01) all ran to the end with no exception. The CLI `run` for 2017-01-01..2017-06-30 also ran.
- **Trades identical to round 1.** I rebuilt the round-1 logic (`continue` guards, `0.97 x (cash - P)`) and compared trade rows (entry/exit time, symbol, side, prices, qty). They are identical in all 5 tests: 43/42/43/43/43 rows. The sizing change never mattered in 2010-2022 because no buy was placed while another buy was pending and cash was the binding cap.
- **Synthetic missing bars (round 2 raises, round 1 was silent in every case):**
  - QQQ held, bar 2019-08-15 dropped -> raises at 2019-08-15 ("no bar for QQQ").
  - QQQ with a pending exit sell, 2019-06-03 dropped -> raises the same day.
  - IWM OUT (exited 2020-02-27), 2020-04-01 dropped -> raises the same day.
  - SPY bar 2019-06-03 dropped -> that bar is skipped silently (the calendar has no bar), then it raises at 2019-06-04 ("QQQ bars not aligned"). The gap is one bar.
  - IWM 2016-11-15 dropped before the build start (#41 case) -> raises at the first processed bar 2017-01-03. No silent forced cash.
  - QQQ 2010-06-01 dropped inside the unseen warmup -> raises at 2011-01-06.
- **Synthetic sizing:**
  - SPY held at 50% of PV, cash $50k, QQQ and IWM re-enter on one bar at $100: QQQ 310 + IWM 175 = $48,500 = **0.970 x cash** (round 1 gave 0.988).
  - Three sleeves signal with cash $40k: SPY 310 + QQQ 78, then IWM is skipped (avail = 0). $38,800 = 0.970 x cash.
  - A pending QQQ sell of 500 shares plus an IWM signal: IWM gets 310 shares (#36 OK).
  - Cash $1k with a $1k pending buy: avail <= 0, so no order and the state stays unset.

## Residual notes (not problems)
- A missing **SPY** bar is skipped silently for that one bar, and raises on the next bar. A missing SPY bar on the very last bar of the data would not raise. Forward-tester: assert all three symbols have today's bar before acting.
- Strict raising means a single bad bar in holdout/paper data stops the run instead of trading through it. That is the intended fail-loud behaviour. If it fires, fix the data. Do not loosen the guard.
- Round 1 notes still apply: strict == build (#29), do not group rows by time (#35), adjusted-vs-raw H for paper trading (#39-adjusted), the March 2020 gaps were dodged (#40), and the unseen warm-up forced cash 2010-11-01..2011-01-06 (#39-warmup).

## Spec rule by rule (round 2)
Every rule is the same as in round 1 and OK. The only exceptions are the two items fixed above. The "processed bar" filter is now enforced as a raise instead of a skip. That is stricter than the spec, but it can only change a run by stopping it on bad data, and it never fires on 2010-2022.

## Trade trace (unchanged, re-confirmed from round 2 build rows)
1. 2017-01-03: first processed bar, state None -> `_buy`, close 193.4877, qty floor(min(31,000, 0.97 x 100,000)/193.49) = 160, next_open.
2. 2017-01-04 open 193.8141 + 5 bps -> entry 193.911 (row: 193.911, qty 160).
3. 2018-02-08 close 225.6142 <= 0.92 x 250.9666 = 230.8893 -> `ctx.close`, state OUT, L = 225.6142.
4. 2018-02-09 open 228.3902 - 5 bps -> exit 228.276. The row records P&L = (228.276 - 193.911) x 160.
5. 2018-02-16 close 239.1705 >= 1.06 x L = 239.151 and > 230.8893 -> buy 153, which fills 2018-02-20 (row entry 238.3438 incl. slippage).

VERDICT: PASS
