# 0102 — Code review (round 1)

Reviewed: `strategy.py` (50 lines) against `spec.md`, `lab/known_bugs.md` #1–36 and the FILL RULES in `tools/local_engine.py`.
Data checks used SPY/HYG daily bars 2010-01-04..2022-12-30 only (nothing from 2023+). No performance numbers looked at.

## Known-bugs checklist

| # | Status | Reason (line numbers refer to strategy.py) |
|---|---|---|
| 1 | OK | Only `ctx.history`, `ctx.position/pending/cash/portfolio_value` and `bars` are used (L23, L36, L47–48). No file reads or globals. |
| 2 | OK | Both legs use `at="next_open"` (L12, L28, L50); spec §5 says next open both ways. |
| 3 | OK | Daily bars only; no clock-time rules. |
| 4 | OK | `len(hs) < n or len(hh) < n` guard (L37), n = 6; `warmup_bars = 10`. |
| 5 | OK | rs/rh recomputed every bar from a fresh 6-bar window ending at t (L36, L43–44); nothing cached. |
| 6 | OK | The exit block (L23–29) runs on every bar that has an HYG bar, before any signal logic, and does not depend on SPY. With no HYG bar no fill is possible anyway, so nothing is lost. See adjudication A. |
| 7 | OK | One slot; entries only when `pos == 0` and `not ctx.pending("HYG")` (L24, L33). |
| 8 | OK | `not ctx.pending("HYG")` before `ctx.close` (L27); `ctx.close` cancels and places only when qty ≠ 0. |
| 9 | N/A | No stops or targets. |
| 10 | OK | `floor(min(0.95·PV, 0.97·cash) / close_t)` (L48), `qty > 0` (L49). Matches spec exactly. |
| 11 | N/A | Long-only, no reversal. |
| 12 | N/A | ETFs only. |
| 13 | OK | `if "HYG" not in bars: return` (L19); `"SPY" not in bars` (L33). HYG and SPY both start 2010-01-04. |
| 14 | OK | Only relative returns; no price-level thresholds. |
| 15 | OK | Daily strategy and daily gauntlet periods (build 2017–2022, unseen 2010-11..2016). |
| 16 | OK | No prints. |
| 17 | N/A | Runner's job (Params line in stats.json). |
| 18 | OK | Cash is checked: the 0.97·cash term caps it, and the gap allowance is wide enough (see #21). |
| 19 | N/A | One full buy and one full sell per trade; no adds or trims. |
| 20 | N/A | Next-open entries; a buy placed on the final bar is dropped by `run()`, so no zero-length round trip. |
| 21 | OK | When flat, cash = PV, so 0.95·PV is the cap that applies: a 5.0% gap allowance. The largest HYG next-open/close up-gap on ANY raw signal day 2010-11..2022 (155 days, ignoring position state) is +1.01% (2011-08-30), then +0.87% (2020-07-01) and +0.82% (2020-04-07). Worst case ≈ 0.95 × 1.0101 × 1.001 ≈ 96.1% invested. The biggest HYG gaps of the whole series (+6.04% 2020-04-09, +3.25% 2020-03-13) were not signal-day next opens. |
| 22 | N/A | Single leg. |
| 23 | N/A | No same-bar round trips. |
| 24 | OK | Scan of HYG for \|close-to-close\| or \|open gap\| > 3% (much tighter than the 25% rule) for 2010–2022 finds 12 days, all real market events: 2011-08-08/09 (US downgrade), 2020-03-09..04-09 (COVID crash; 04-09 = Fed buys HY ETFs, +6.55%), 2022-06-13 and 2022-11-10 (CPI). No spin-off-type artifacts. No malformed bars (h/l bracket o/c, v > 0). |
| 25 | N/A | No hard-coded calendar. |
| 26 | N/A | No volume rules. |
| 27 | N/A | No dollar volume. |
| 28 | N/A | No range rules. |
| 29 | NOTE | Market orders only → `strict` gives the same result as `build`. Gate 4 "strict" passes automatically and is NOT evidence; only `delay1m` tests anything. |
| 30 | N/A | Daily. |
| 31 | N/A | Daily. |
| 32 | N/A | ETFs. |
| 33 | N/A | No calendar rule replaces "next bar". |
| 34 | N/A | No leveraged blends; single symbol traded. |
| 35 | N/A | One leg per trade. |
| 36 | OK | `ctx.pending("HYG")` feeds only the "no pending order" condition (L27, L33), not sizing. It is reached on the entry path only when flat (L33 after the `pos > 0` branch returns). When flat, the only possible pending HYG order is a buy, so the side-agnostic check is correct. On the bar where the exit fills, the order is already removed and pos = 0, so a same-bar new signal is allowed and sized from cash that already includes the proceeds. This matches spec §3 ("allowed once flat with no pending order"). |

## Spec rules vs code

| Spec rule | Code | Status |
|---|---|---|
| Processed bar: SPY and HYG both present, last 6 bars share dates | L33 (SPY present), L19 (HYG present), L39 (date lists equal) | OK for the signal |
| rs, rh = 5-bar close returns | L43–44 (`hs[0]` = t−5 since n = 6) | OK |
| rs ≥ 0.02 AND rh ≤ 0.25·rs; rh negative qualifies | L45. Since rs ≥ 0.02 > 0, any rh < 0 satisfies rh ≤ 0.25·rs | OK (adjudication C) |
| HYG flat AND no pending | L24–30 return while held; L33 pending check | OK |
| Market buy next open, qty = floor(min(0.95 PV, 0.97 cash)/close_t) | L47–50 | OK |
| age = 0 on fill bar, +1 per later bar, sell at age 4, fill next open | L25, L27–28 | OK (adjudications A, B) |
| No stop, no early exit, no pyramiding, max 1 position | No stop/limit calls; entry path unreachable while held | OK |
| Benchmark SPY | Engine default; SPY in `symbols` (not traded) | OK |
| No extra rules | None found | OK |

## Adjudications requested

**A. Exit logic runs when the SPY bar is missing (deviation from "processed bar"). Status: OK, no fix needed.**
L19–29 increment `age` on any bar with an HYG bar, including a bar where SPY is missing. Read literally, spec §3 says "age += 1 each later
processed bar", which would not count such a bar. But the same sentence defines the result as "(5 bars open-to-open)", and #6
requires exit logic on every bar. The literal reading would make the hold 6 HYG bars and contradict that parenthesis. The code follows
the stated hold length and #6, which is the safer reading.
Impact in the tests: none. SPY and HYG have identical calendars for 2010-01-04..2022-12-30 (3272 bars each, 0 dates in only one of
them), so the branch never fires in build, unseen, slip2, strict or delay1m. Synthetic check: I removed SPY 2017-02-17 (inside the first 2017
hold). The exit still filled 2017-02-23, the same as with real data (5 HYG bars). Skeptic and forward-tester: if a SPY bar is ever missing in
holdout or paper data, the hold stays 5 HYG bars, not 5 processed bars.

**B. Age counting (5 bars open-to-open). Status: OK.** Verified in the trace below: fill 02-15 (age 0) → 02-16 (1) → 02-17 (2) → 02-21 (3)
→ 02-22 (4, sell placed) → sell fills at the 02-23 open = 5 bars open-to-open. `age >= hold_bars − 1` plus the pending guard means that
if the sell cannot fill (HYG bar missing), it stays queued and is not duplicated. `self.age` is reset to None whenever flat (L30).

**C. Negative rh qualifies. Status: OK.** Spec §3 says so explicitly. 38 of the 155 raw signal days in 2010-11..2022 have rh < 0
(count of signal days only; no outcomes looked at). Skeptic: part of the signal is "HYG fell during an SPY rally", which is a different
situation from "HYG rose but lagged". The analyst could split trades by the sign of rh as a diagnostic (no rule change).

**D. HYG data artifacts through 2022 (ex-dividend / adjustment). Status: OK.** See #24: no artifacts above 3%. The ex-dividend check:
HYG pays monthly, with ex-dates around the first trading day of the month. In the adjusted series the mean overnight gap on
the first bar of each month is +0.059% (n = 155) vs +0.016% on other bars. There is no negative ex-div step, so the adjustment is applied
consistently to o and c and does not mechanically lower rh. **Forward-tester warning:** live/broker quotes are UNADJUSTED. An HYG
ex-dividend date (~0.4–0.5% per month) inside the 5-day window lowers the real-quote rh by about that much. That is comparable to the
0.25·rs threshold (0.5% at rs = 2%) and would create signals that the backtest never had. Paper tracking must compute rh on dividend-adjusted
closes (or add the dividend back).

**E. Largest HYG gaps on signal days vs the 0.95/0.97 buffer. Status: OK.** See #21: max +1.01% vs a 5% allowance. Worst-case exposure ≈ 96%.

## Trade trace (2017-01-01..2017-06-30 run, first trade)

1. Signal bar 2017-02-14 (label 15:00 CT): SPY close 200.7551 vs 196.6661 on 02-07 → rs = +2.08%. HYG 52.2092 vs 51.9533 → rh = +0.49%
   ≤ 0.25·rs = 0.52% → signal. 6-bar dates match, HYG flat, nothing pending.
2. Size: flat, PV = cash = 100,000 → floor(95,000 / 52.2092) = 1819 shares; `ctx.buy(..., at="next_open")`.
3. Fill 2017-02-15 at HYG open 52.1557 × 1.0005 (5 bps) = 52.1818, which matches trades.csv Entry Price 52.1818. On_bar that bar: age = 0.
4. Ages 1/2/3/4 on 02-16, 02-17, 02-21 (02-20 holiday, no bars for either symbol), 02-22. At age 4 `ctx.close` places a −1819 next-open sell.
5. Exit fill 2017-02-23 at open 52.5485 × 0.9995 = 52.5222, which matches Exit Price 52.5222.
6. Recorded P&L = (52.5222 − 52.1818) × 1819 = 619.27, Fees 0 (slippage is inside the prices). Matches trades.csv.

## Notes for the next agents
- #29: `strict` = `build` for this market-only strategy; don't count it.
- HYG and SPY calendars are identical through 2022; the SPY-missing exit path is untested by real data (verified synthetically).
- Forward-tester: use dividend-adjusted HYG closes for rh (adjudication D).

No PROBLEM items.

VERDICT: PASS
