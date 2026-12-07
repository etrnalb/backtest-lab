# 0073 review — overnight-return sectors

Reviewed: spec.md, strategy.py (62 lines), lab/known_bugs.md #1–27, FILL RULES in tools/local_engine.py.
Smoke test: `run --start 2017-01-01 --end 2017-06-30 > /dev/null` exited 0 (stdout not viewed). `run` writes no trades.csv,
so the trace below was done by hand from lab/data/1Day CSVs (pre-2023 only).

## Known bugs checklist
| # | Status | Reason |
|---|---|---|
| 1 | OK | Only `ctx.history`, `bars`, `ctx.cash`, `ctx.positions` (L19, 31, 50, 58, 60). |
| 2 | OK | `at="close"` on every order (L53, 62); spec 3 says all orders are MOC. |
| 3 | OK | Daily; no clock rule. Month/year taken from `t` (L21, 46). |
| 4 | OK | `len(h) != 254` → invalid (L32) → SPY fallback (L40-43). warmup_bars=0 as spec. |
| 5 | OK | Window recomputed each signal bar; current bar dropped (L34), so the current open is not used. |
| 6 | OK | Exits are monthly by spec; every held symbol is checked on every signal bar (L51-53). No stop/target in spec. |
| 7 | OK | MOC fills instantly (engine `place`), so there are no pending orders; to_buy excludes held (L55). |
| 8 | N/A | No stops/targets; one sell per symbol per bar. |
| 9 | N/A | No OCO. |
| 10 | OK | Whole shares, qty>0 checked (L60-61); sum of buys ≤ 0.998·cash·(1+slip) < cash for slip ≤ 10 bps. |
| 11 | N/A | Long only. |
| 12 | N/A | ETFs only. |
| 13 | OK | Incomplete bars return early with no state change (L19-20). All 15 have bars from 2010-01-04, no gaps vs SPY before 2023. |
| 14 | OK | Ratios only, no price levels. |
| 15 | OK | Daily, daily gauntlet periods. |
| 16 | OK | No prints. |
| 17 | OK | Engine-produced; runner to confirm. |
| 18 | OK | Sized from same-bar close and filled at that close; cash measured after the MOC sells have filled (L54-58). No gap risk. |
| 19 | OK | No partial sells or adds: sells are always the full position (L53), buys only for symbols not held. |
| 20 | OK | No test's last bar is a signal bar (build/slip2/strict/delay1m end 2022-12-30, unseen 2016-12-30), so no zero-length rows. |
| 21 | OK | MOC entry; the buffer covers slippage only, and there is no overnight gap. |
| 22 | N/A | Not hedged; one row per ETF is the right unit here. |
| 23 | N/A | Holds across days. |
| 24 | OK (note) | Spec 7 scan done (see Data). 3 opens with a gap over 15%, all March 2020 and inside the day's range. |
| 25 | N/A | No calendar. |
| 26 | N/A | No volume. SMH HOLDRS→ETF 2011 does not matter; prices are continuous. |
| 27 | N/A | No dollar volume. |

## Spec rules
| Spec rule | Code | Status |
|---|---|---|
| Complete bars only, no state change otherwise | L19-20 (before prev_month update) | OK |
| Signal = first complete bar, or month differs from previous complete bar | L21-25 | OK |
| history(254), must be 254, drop last → 253; Σ_{k=1..252} ln(o_k/c_{k-1}); invalid if any used price ≤ 0 | L31-38: indices 0..252 all used, check covers exactly those 253 bars | OK |
| All 14 valid → top 4 by score, ties by list order; else {SPY} | L39-43: sort on (-score, list index) | OK |
| Full reset on first signal of test and first signal of each calendar year | L46-53 (`last_reset_year` set only on signal bars) | OK |
| Non-reset: sell non-wanted, keep held wanted, buy missing | L51-55 | OK |
| B = 0.998·cash/len(to_buy), once after sells; floor(B/close); rank order; skip qty 0 | L58-62 (`to_buy` keeps wanted's rank order) | OK |
| Max 4 positions (1 in fallback); no stop/target | follows from the above | OK |
| Extra rules | none found | OK |

## Trace (hand-computed from CSVs, 5 bps slip)
1. 2017-01-03 (first complete bar, so signal + reset; book flat). Window 2015-12-31..2016-12-30. Scores: SMH .1387, XBI .1156, XLB .0414, KRE .0072 → wanted [SMH, XBI, XLB, KRE].
2. B = 0.998·100000/4 = 24950. XLB qty = floor(24950/20.6167) = 1210, filled at the 2017-01-03 close ×1.0005 = 20.6270.
3. 2017-02-01: the top 4 is the same set {SMH, XBI, KRE, XLB} and this is not a reset, so nothing happens.
4. 2017-03-01: wanted [XBI, SMH, KRE, XLF], so XLB is sold, 1210 shares at the close 21.9695 ×0.9995 = 21.9585.
5. trades.csv row: Entry 2017-01-03, Exit 2017-03-01, XLB, P&L ≈ (21.9585−20.6270)·1210 ≈ +1611, Fees 0 (slippage is in the price).
6. Then XLF is bought with B = 0.998·cash/1 after the XLB sale.

## Data scan (rows ≤ 2022-12-31)
- |o/c_prev − 1| > 15%: XLE 2020-03-09 (−17.5%, oil crash, close −20%), XLF 2020-03-16 (−16.1%, close −13.7%), XLB 2020-03-16 (−19.0%; open == day's low, close −11.0%; SPY's open that day was −10.4%). XLE and XLF look real. XLB is within the day's range and fits the chaotic, delayed opens of 3/16/2020, but I can't confirm it from here. **Skeptic:** if all three are replaced with SPY-like gaps, the top 4 changes on 9 of 14 signals from 2020-04 to 2021-03 (mostly XLE in for KRE or XLP). Their effect lasts the whole 12-month window, so the 2020-21 build results depend on how the crash opens were printed.
- Opens exactly equal to the prior close (2010–2022, of 3271 bars each): SPY 20, XLK 81, XLF 120, XLE 33, XLV 81, XLI 48, XLY 58, XLP 106, XLU 115, XLB 69, SMH 58, XBI 41, KRE 78, XHB 91, IYT 38 (1.0–3.7%). They do not look stale: no bar has H == L, there are almost no back-to-back streaks (≤7 per symbol), the rates roughly match what rounding to a 1-cent tick would give at these price levels, and they get rarer after 2019 as prices rise. Each one sets a typical ±0.3% overnight move to 0. That is noise of about ±0.03 per year against score gaps of about 0.02–0.10 between ranks 3–5, so it can sometimes flip the 4th pick. This looks like noise, not a bias.
- No prices ≤ 0, and no missing bars against SPY for any of the 15 symbols.

## Analyst notes
- One row per ETF per exit, with no scaling, so trade-level gates (#5 without best trade) are valid. The January reset creates sell+rebuy rows for holdings that are kept; those rows are mark-to-market, not signal exits. The rows at the end of each test are also mark-to-market. Rows with Entry Time == Exit Time should not occur.
- Unseen: the first valid 254-bar window is 2011-02-01 (2011-01-03 has only 253 bars), so Nov 2010–Jan 2011 is the SPY fallback, including an SPY sell+rebuy at the 2011-01-03 reset.
- Gate 7 EW (standalone): all 14 ETFs, SMH included, have bars on every SPY date from 2010-01-04 to 2022-12-31, so all 14 are always eligible and the untradeable-holding branch never fires. SMH's 2011 HOLDRS conversion only affects volume; prices are continuous, so it is fine for EW and for this strategy.

VERDICT: PASS
