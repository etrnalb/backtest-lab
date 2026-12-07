# 0085 — Code review (bond-proxy residual reversal)

Reviewed: `spec.md`, `strategy.py`, `lab/known_bugs.md` (#1-28), FILL RULES and the `Ctx`/`Engine` code in `tools/local_engine.py`.

## known_bugs.md checklist

| # | Status | Reason (lines) |
|---|---|---|
| 1 | OK | Data comes only from `ctx.history` (L49). No file reads, no global price lists. |
| 2 | OK | `at="close"` everywhere (L82, L98, L108). Spec §3/§5 ask for market-on-close, and the signal drops the current bar (L54), so it is known before the close. |
| 3 | OK | Daily bars only. No clock-time rules. |
| 4 | OK | Needs exactly 133 bars per symbol with the same timestamps (L48-53), otherwise None. `warmup_bars=0` as the spec says. The engine fills `history` from before `--start`. First valid z is 2010-07-14; every None in 2010-2022 falls in that warmup. |
| 5 | OK | z is recomputed from a fresh `ctx.history` on every call. Nothing is cached. |
| 6 | OK | While an overlay is held, the exit is checked on every complete bar (L102-111). The hold cap still applies when z is None. SPY is always the fallback holding. |
| 7 | OK | MOC orders fill right away (`Engine.place`), so no buy orders sit pending. Max one overlay at a time (`self.holding`). |
| 8 | OK | No resting orders. `ctx.close` cancels any orders on the symbol. |
| 9 | N/A | No stop or target. |
| 10 | OK | Sized from `ctx.cash` after the MOC sell has already credited the proceeds, so cash = equity. qty = floor(0.998·cash/close) > 0, and the cost with slippage is ≤ 0.998·1.001·cash < cash. |
| 11 | N/A | Long only. |
| 12 | N/A | ETFs only. |
| 13 | OK | Acts only when all 5 symbols have a bar (L74). Over 2010-2022 all 5 share the same timestamps (0 missing days each). |
| 14 | OK | Uses returns only. No price-level thresholds. |
| 15 | OK | Daily data, daily gauntlet periods. |
| 16 | OK | No prints. |
| 17 | N/A at review | Runner checks the `Params` line. |
| 18 | OK | Same-bar MOC: the sell credits cash before the buy is sized. Smallest cash after any fill over 2010-2022 with 10 bps slippage was +$106. It never went negative. |
| 19 | N/A | No partial sells or adds. Every swap closes the whole position. |
| 20 | NOTE (analyst) | A swap on a test's last bar creates a zero-length row (Entry Time == Exit Time). The last SPY row of every test is the end-of-test mark-to-market of the core. |
| 21 | N/A | Fills happen at the same close the order is sized on, so there is no overnight gap. |
| 22 | NOTE (analyst) | trades.csv mixes SPY core segments and overlay rows (XLU/XLP/VNQ). Gates 7-8 use only overlay rows. For gate 5 ("without best trade") and per-row PF, the best row is often a long SPY core segment, not an edge trade. Report it both ways. Judge with equity-curve gates (gate 6) and overlay mean excess. |
| 23 | N/A | No same-bar round trips. Entry and exit are on different bars. |
| 24 | N/A | No single stocks. |
| 25 | N/A | No calendars. |
| 26 | N/A | No volume. |
| 27 | N/A | No dollar volume. |
| 28 | N/A | No high/low ranges. |

## Spec rule-by-rule

| Spec rule | Status | Code |
|---|---|---|
| Symbols SPY, IEF, XLU, XLP, VNQ, daily, warmup 0 | OK | L34-36 |
| Act only on complete bars | OK | L74-75. `bar_no` counts complete bars only. |
| First complete bar: buy SPY, floor(0.998·cash/close) | OK | L84-86 |
| 133 bars, drop current → 132 closes → 131 returns | OK | L48, L54, L56. The engine run below confirmed 131 returns and that the last close used is the prior bar (2017-04-28 for a 2017-05-01 signal). |
| OLS with intercept on the FIRST 126 returns only | OK | L59 `rs[:f]` etc. `ols3` matches numpy `lstsq` (allclose, atol 1e-12) on 3 random tests and on the real 2017-05-01 VNQ fit. The 5 evaluation returns `e[126:131]` never enter the fit. |
| Residual excludes alpha, sd = sample sd of 126 fit residuals | OK | L63-66: ddof=1, centred on the fit-residual mean, which equals the alpha. |
| E = sum of last 5 residuals, z = E/(sd·√5) | OK | L69-70. The independent numpy recompute gives z = -2.288225780136292, an exact match. |
| Invalid → no signal | OK | Returns None if lengths are short, timestamps differ, the fit is singular or sd ≤ 0. |
| Entry: core in SPY, no overlay, min z ≤ -2 → sell SPY, buy pick | OK | L88-101. Requires `position("SPY") > 0`. |
| Exit: z ≥ 0 or 10 complete bars after entry → sell, buy SPY | OK | L106. `bar_no - entry_bar >= 10` exits on the 10th complete bar after the entry bar. |
| Max 1 position, no stop or target | OK | |
| Extra `ctx.position(sym) <= 0` exit (L107) | OK (harmless) | This only fires if the overlay buy came out as 0 shares. It cannot happen at these account sizes, and if it did it would just put the cash back into SPY. It does not change any rule. |

### Coder's ambiguities, both accepted
- **Min over valid z only (L90-96).** This is consistent with "Invalid = no signal": an invalid symbol is just left out. If two z values tie exactly, the first in the list (XLU, XLP, VNQ) wins. This has no practical effect.
- **No re-entry on the exit bar.** On an exit bar the `else` branch runs and entry is not checked, because the spec says entry happens only with "core in SPY, no overlay", and an overlay is held when the bar starts. This is the conservative reading. Skeptic: the other reading (re-enter the same bar) would add a few trades. It is not a bug.

## Trade trace (2017-01-01 → 2017-06-30, 5 bps; I only looked at trade rows)
1. 2017-01-03 (first complete bar): MOC buy 515 SPY @ 193.5844 (close·1.0005).
2. Signal on 2017-05-01: z uses closes up to 2017-04-28. XLU -0.349, XLP -0.443, VNQ **-2.288**, so the minimum is VNQ, and it is ≤ -2.
3. Same bar, MOC: sell 515 SPY @ 205.822. SPY row P&L 6302.36. Cash ≈ 106,301. Buy floor(0.998·106,301/57.514) = 1844 VNQ @ 57.5425.
4. Daily VNQ z after entry: 5/2 -0.72 … 5/10 -0.89, 5/11 **+0.136 ≥ 0**. Exit on bar 8 after entry, before the cap.
5. 2017-05-11 MOC: sell 1844 VNQ @ 56.3322. P&L = (56.3322-57.5425)·1844 = -2231.68 ✓. Buy 502 SPY @ 206.6322 the same close.
6. 2017-06-23: swap into XLP (2446 @ 43.3042). It is still open on 2017-06-30 and closed at the last price by the engine (end-of-test mark).

Rows have no same-timestamp pairs, cash stays positive, and the sequence matches the spec.

Disclosure: to check cash and data alignment (#13, #18), I ran the engine over 2010-2022 at 10 bps. I printed only the row count, the smallest cash balance, the count of invalid z and the timestamp alignment. I did not look at P&L, PF or returns. `local_engine.py run` prints a one-line summary, and I saw it for the 2017 H1 smoke window only. No new class of bug was found.

VERDICT: PASS
