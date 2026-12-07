# Review: 0049 SPY core, switch to SSO (2x) during oversold bounces

Reviewed: spec.md, strategy.py (54 lines), lab/known_bugs.md (#1-#24), FILL RULES in tools/local_engine.py (lines 14-26)
and the engine code they describe (place/fill/run, lines 152-270).
Smoke test: `local_engine.py run ... --start 2017-01-01 --end 2017-06-30 > /dev/null` ran with no error. I did not look at
any performance figures or any data from 2023 on.

## Known-bugs checklist

| # | Item | Status | Reason (lines) |
|---|---|---|---|
| 1 | Data only via ctx | OK | Only `ctx.closes`, `ctx.positions`, `ctx.cash`, `bars` are used (L27-53). No file or global price access. |
| 2 | `at="close"` only if the spec says MOC | OK | Spec sec. 3 and 5 say market-on-close. All orders use `at="close"` (L44, 47, 54). |
| 3 | Bar time labels | OK | Daily bars, no clock-time rule. MOC at the 3:00 pm CT bar close matches the engine (L58-59). |
| 4 | Enough history and warmup | OK | `warmup_bars=200` (L22). Engine calls on_bar only when SPY cursor >= 200. L32 also returns if fewer than 200 closes. RSI window of 60 fits inside the 200 closes. |
| 5 | Window indicator has no future data and is recomputed each bar | OK | L31-37 recompute every bar from `ctx.closes` (data up to and including t). No caching. `closes[-60:]` includes today, as the spec says. |
| 6 | Every held position has live exit logic | OK | SPY is checked for ENTRY (L43) and SSO for EXIT (L46) on every bar where both have a bar. SPY and SSO have identical dates before 2023 (3272 bars each, checked), so no bar is skipped. |
| 7 | Count pending buys before opening | N/A | MOC fills are immediate (engine L156-160), so no orders are ever pending. Only one symbol is held. |
| 8 | No duplicate exit while one is pending | OK | Nothing is ever pending. `ctx.close` cancels any order for that symbol anyway. |
| 9 | Stop and target share an oco | N/A | No stop or target, as the spec says. |
| 10 | Sizing: whole shares, <= 100% | OK | L52 `int(0.998*cash // close)` uses cash after the MOC sell has filled (spec sec. 3). Fill cost = qty x close x (1+slip) <= 0.998 x 1.001 x cash < cash, even at 10 bps. `qty > 0` is checked (L53). |
| 11 | Explicit reversal | N/A | Long only. Every switch fully closes one symbol and then buys the other. |
| 12 | Single-stock survivorship | N/A | ETFs only. |
| 13 | Symbol missing from bars | OK | L27 returns unless both SPY and SSO have a bar, so `bars[sym]` (L52) is always defined. SSO has data from 2010-01-04. |
| 14 | No absolute price thresholds | OK | Only relative rules are used (RSI, close vs SMA). |
| 15 | Matching data and gauntlet periods | OK | Daily strategy, daily gauntlet. Warmup ends about Oct 2010, before the unseen start (2010-11-01). |
| 16 | No prints | OK | None. |
| 17 | Params line | N/A here | Applies to the runner's outputs. The runner must check stats.json. |
| 18 | Engine does not check cash | OK | Buys are sized from post-sell cash at the same close they fill at, so there is no gap risk. The hand trace below leaves cash at +157.98 after the switch. |
| 19 | Scaled positions | OK / note | No adds or trims. Each holding period is one row. The core SPY rows are long holds, though (see analyst notes). |
| 20 | MOC buy on the last bar becomes a zero-length row | NOTE (not a code bug) | A switch on the final bar of a test (L44-45 or L47-48) creates a row with Entry Time == Exit Time and P&L = -2 x slippage. The spec flags this already. See analyst notes. |
| 21 | % buffer is not a cash cap | OK | Fills happen at the close the size was computed from, so there is no overnight gap. The 0.2% buffer only has to cover slippage (5-10 bps). |
| 22 | Multi-leg rows | N/A | One leg at a time. |
| 23 | Same-bar round trips | N/A | Holding periods are 1+ days. Only the #20 artefact can have Entry == Exit. |
| 24 | Spin-off / adjustment jumps | OK | ETFs. Pre-2023 scan for \|daily return\| > 20%: SPY none. SSO only 2020-03-16 at -23.4%, which is real (SPY fell about -11% that day, x2). |

## Spec rule-by-rule

| Spec rule | Code | Status |
|---|---|---|
| symbols SPY, SSO in that order; 1Day; warmup 200 | L20-22 | OK |
| Evaluate only when both have a bar | L27 | OK |
| RSI2 Wilder on last 60 SPY closes, seed = simple mean of first 2 | L7-16, L35 (`rsi_window=60`) | OK. I recomputed it independently from the raw CSV and got the same signals. |
| SMA200 and SMA5 include today | L36, L37 | OK |
| ENTRY: RSI2 < 10 AND close > SMA200; EXIT: close > SMA5 | L36-37 | OK. Comparisons are strict, as in the spec. |
| FLAT: ENTRY true buys SSO, otherwise SPY | L41-42 | OK |
| CORE + ENTRY: sell SPY, buy SSO | L43-45 | OK |
| OVERLAY + EXIT: sell SSO, buy SPY | L46-48 | OK |
| One switch per bar; ENTRY ignored in OVERLAY; no stop/target/time limit | if/elif chain L41-48 | OK |
| qty = floor(0.998 x cash / today's close of the symbol bought), after the sell fills | L52 (sell fills synchronously first) | OK |
| Max 1 position | Only one symbol is ever held | OK |
| No extra rules | None found | OK |

## Trade trace (2017 H1, slippage 5 bps; values recomputed by hand from lab/data/1Day CSVs)

1. 2017-01-03 (first bar in window): FLAT. SPY RSI2 = 72.5, so ENTRY is false. Buy SPY MOC: qty = floor(0.998 x 100000 / 193.4877) = 515, fill 193.4877 x 1.0005 = 193.5844. Cash = 304.03.
2. 2017-03-21: CORE. RSI2 = 3.92 < 10 and close 201.6543 > SMA200 188.23, so ENTRY is true.
3. Same bar: `ctx.close("SPY")` fills at 201.6543 x 0.9995 = 201.5535. Row: SPY, 515 shares, P&L (201.5535 - 193.5844) x 515 = +4104.05. Cash = 104104.08.
4. Same bar: buy SSO qty = floor(0.998 x 104104.08 / 9.9164) = 10477, fill 9.9214. Cash left = +157.98, so there is no leverage beyond the 2x ETF itself.
5. 03-22 to 03-27: close stays <= SMA5, so the position is held (ENTRY is ignored while in OVERLAY).
6. 2017-03-28: SPY close 203.0261 > SMA5 202.0788, so EXIT is true. SSO is sold MOC at 10.0434 x 0.9995 = 10.0384. Row: SSO, 10477 shares, P&L = +1226.02. SPY is bought the same bar.
7. The other overlay episodes in 2017 H1 that I checked by hand: 04-12 entry, exit 04-17; 05-17 entry, exit 05-19; 06-27 entry, exit 06-28. All follow the rules.

## Notes for the analyst / backtest-runner

- **Rows alternate SPY (core) and SSO (overlay).** Whole-book PF, Trades and "without best trade" (gates 1, 5) are mostly
  about SPY drift. The best row will almost certainly be a long SPY core holding (often months long, and in 2020-2021 the
  final core leg). Removing it removes market beta, not edge. Use the spec's overlay-only gates 7-9 (symbol == SSO) and the
  equity-curve gates 6, 10, 11 as the real tests.
- **End-of-test row:** the position held on the last bar is closed by the engine at the last close. That row is a
  mark-to-market, not a strategy exit. It is usually SPY, and can be the largest row.
- **known_bugs #20:** if a switch happens on a test's final bar, the newly bought symbol gets a row with Entry Time ==
  Exit Time and P&L = -2 x slippage. Drop or flag only rows where Entry Time == Exit Time **and** Exit Time is the final
  bar. Normal rows are never zero-length here (#23 does not apply). The SSO row closed on that bar is a real exit and stays.
- **First row:** each test starts by buying SPY (or SSO if ENTRY is true on day 1) on the first bar. delay1m starts
  2017-02-01, so its first leg differs from build.
- **Row return (gate 8)** = (P&L - Fees) / (Entry Price x Quantity). Entry Price already includes slippage, and Fees = 0
  (commission $0), so slippage is counted only through the prices.
- **Leverage confound (spec sec. 7):** the SSO tracking cost and volatility drag are in the adjusted SSO prices. The skeptic
  should run the random-date SSO window comparison from the spec.
- **Data:** SPY and SSO have identical trading dates before 2023. The only |daily move| > 20% is SSO on 2020-03-16
  (-23.4%), which is real.
- Gate 4 (strict) will give the same result as build: strict_fills only affects limit orders, and this strategy uses none.
  That is expected and is not a reason for suspicion.

VERDICT: PASS
