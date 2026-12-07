# Review — 0080 breadth washout swap

Reviewed: `strategy.py` (68 lines) against `spec.md`, `lab/known_bugs.md` #1-28 and the FILL RULES in `tools/local_engine.py`.
Engine facts used: `at="close"` market orders fill immediately inside `place()` at this bar's close ± slippage, so `ctx.cash`
and `ctx.position()` are already updated on the next line. `ctx.closes()` also returns bars from BEFORE `--start`, because the
cursor advances on out-of-window bars.

## Known bugs checklist

| # | Item | Status | Reason (lines) |
|---|---|---|---|
| 1 | Data only via ctx | OK | Only `bars` and `ctx.closes` are used (L22-25, L53). No file reads and no globals. |
| 2 | `at="close"` only if spec says MOC | OK | Spec §3/§5 say all orders are market-on-close. Every order uses `at="close"` (L32, 40, 44, 62, 67). |
| 3 | Bar time labels | OK | Daily bars at 3:00 pm CT. The signal uses only the prior two closes (L56). The current close is used only to size at the fill price, as spec §5 says. |
| 4 | Enough history | OK | `len(h) < 3` guard (L54-55). `warmup_bars = 0` as the spec says (L11). |
| 5 | Window without future bars, recomputed each bar | OK | `closes(s, 3)` ends at the current bar. Only h[0] and h[1] (d-1 and d) are used, and they are recomputed every bar (L52-57). |
| 6 | Live exit logic for every position | OK | The exit check runs on every complete bar while `entry_n` is set (L36-45). SPY is the permanent core, so it is not a stale position. QQQ and IWM exist only between entry and exit. |
| 7 | Pending buys vs slots | OK | All fills are immediate (MOC), so no orders are ever pending. Holdings are always either SPY alone or QQQ+IWM. |
| 8 | Double exits / cancel | OK | `ctx.close` cancels and fills immediately. A second exit is impossible because `entry_n` is reset at L41. |
| 9 | OCO stop/target | N/A | Spec has no stop or target. |
| 10 | Sizing, whole shares, ≤100% | OK | `int(x // px)` is floor (L30, 42, 65). Each guard is qty > 0. The split is 0.5+0.5 of 0.998·V. The spec says size from cash, and cash equals equity at every sizing point. |
| 11 | Explicit reversal | N/A | Long only. |
| 12 | Survivorship (single stocks) | N/A | All 12 symbols are ETFs. |
| 13 | Missing symbols / late launches | OK | `return` if any symbol is missing (L22). All 12 symbols have data from 2010-01-04 with identical dates (4257 bars each, 0 incomplete bars ≤ 2022, checked). |
| 14 | Absolute price thresholds | N/A | Only relative returns are used. |
| 15 | Matching gauntlet periods | OK | Daily strategy, so the daily set applies (Yahoo 2010+). |
| 16 | No prints | OK | None. |
| 17 | Params line in stats.json | N/A (runner) | Set by the engine. The runner must verify it. |
| 18 | Engine never checks cash | OK | MOC sizing uses the same price as the fill, so there is no gap risk. The 0.998 buffer covers slippage up to 20 bps per fill, and slip2 is 10 bps. Synthetic trace: cash after each buy was +150, +295 and +238, never negative. |
| 19 | Scaled positions | N/A | There are no partial sells or adds. Every position is opened and closed in full. |
| 20 | MOC buy on the last bar | NOTE (analyst) | An overlay entered on a test's final bar gives QQQ/IWM rows with Entry Time == Exit Time and P&L = −slippage. Drop or flag them. The core SPY rebuy at an exit on the last bar does the same. |
| 21 | % buffer vs overnight gap | N/A / OK | There is no overnight gap: entry and sizing use the same close. |
| 22 | Multi-leg rows | NOTE (analyst) | One overlay trip = 2 rows (QQQ, IWM) sharing one Entry Time. In addition, every swap-out books an SPY core row, and the final SPY hold books an end-of-test row. See analyst notes below. |
| 23 | Same-bar round trips | N/A | Legitimate positions are held for ≥ 5 bars. Rows with Entry == Exit appear only as the #20 artefact on the final bar. |
| 24 | Spin-off artefacts | N/A | Sector ETFs, not single stocks. |
| 25 | Hard-coded calendars | N/A | None. |
| 26 | Volume conversions | N/A | Volume is not used. |
| 27 | Adjusted dollar volume | N/A | Volume is not used. |
| 28 | Flash-crash high/low prints | N/A | Uses closes only, no range indicators. |

## Spec rule-by-rule

| Spec rule | Code | Status |
|---|---|---|
| Symbols order, 1Day, SPY benchmark, warmup 0 | L8-11 | OK |
| Act only on complete bars (all 12) | L22-24. Incomplete bars return before `n += 1`. | OK |
| First complete bar: buy SPY floor(0.998·cash/close) | L28-32 | OK |
| Signal: prior complete bar d vs d-1, r ≤ -1.5% per sector, W ≥ 8 | L52-59 (`h[1]/h[0]-1 <= -0.015`, `min_count=8`) | OK |
| Entry only if core in SPY and no overlay held | L36-45 (overlay → return), L47 (SPY held) | OK |
| Entry: sell all SPY, V = cash, QQQ/IWM qty = floor(0.5·0.998·V/close) | L62-67 | OK |
| Signals during an overlay ignored | L45 | OK |
| Exit at close of 5th complete bar after entry | L37 `n - entry_n >= 5` | OK (synthetic: entry bar 6, exit at complete bar 6+5 with an incomplete bar skipped) |
| Exit: sell QQQ+IWM, buy SPY with 0.998·cash | L38-44 | OK |
| Max 2 positions, no stop/target | Structure | OK |
| Tunables: 3 | `drop`, `min_count`, `hold` (+ `buffer`, which is not a strategy parameter). The 0.5 split is hard-coded as the spec fixes it. | OK |

### Adjudications (requested)
1. **No signal on the exit bar: OK.** On the exit bar the overlay is still held until that close, so the spec's "signals
   during an overlay are ignored" and "core in SPY, no overlay held" both rule out entry. An entry there would also need a
   sell-SPY/buy-overlay right after the rebuy, which the spec does not describe. Effect: only a washout on bar E+4 (seen on
   exit bar E+5) is lost. A washout on the exit day itself is evaluated on the next bar and can trigger (L47 passes because SPY
   is held again). This is consistent with the spec.
2. **Incomplete bars not counted: OK.** The spec defines the clock as "complete bars" ("5th complete bar after the entry
   bar"), and L22-24 count only those. This is moot in practice: the data has 0 incomplete bars (all 12 symbols have identical
   dates 2010-01-04 → 2026-12-04). Latent note: `ctx.closes` is per-symbol history, not complete-bar history. If bars were ever
   misaligned, h[0]/h[1] could refer to different days for different sectors. This is not reachable with the current data.
3. **First signal at complete bar 3: OK (conservative reading, zero measured impact).** The engine exposes pre-start bars,
   so without the `self.n < 3` guard a signal could fire on complete bar 1 or 2 using pre-window closes. With the guard, both
   d and d-1 must be complete bars the strategy itself has seen, which matches "warmup_bars = 0" and "needs 2 bars of history".
   I checked the sector washout count W on the bars that the guard suppresses for each pre-holdout start (2010-11-01,
   2017-01-01, delay1m 2017-02-01). W was 0, 0, 0 and 1, so the guard changes no signal in build/unseen/slip2/strict/delay1m.
   The holdout window was not inspected, as required by the vault rule.

Minor (not a problem): L35 `held = ctx.positions()` is unused.

## Trade trace

No overlay fired in 2017 H1. The smoke run gave 1 row: core SPY bought 2017-01-03 at close 193.4877 for 515 shares, using
$99,696 of $100,000 (cash left $304.01), and closed by the engine at the end on 2017-06-30. To trace an overlay without
looking at other periods, I ran the same engine on a 20-bar synthetic dataset (fake loader). All 9 sectors fall 2% on bar 5,
and XLU is missing on bar 9.
1. Bar 1 (01-01): core buy 998 SPY at 100.00 MOC (cash 100,000 → 150.10).
2. Bar 5 (01-06): washout day, W = 9. No action on that bar because the signal is lagged.
3. Bar 6 (01-07): the signal sees d = 01-06 vs d-1 = 01-05, W = 9 ≥ 8. Swap out: sell 998 SPY at close (cash → 99,900.20).
   V = 99,900.20, so buy QQQ floor(0.499·V/107) = 465 and IWM floor(0.499·V/100) = 498 at the same close. Cash ends at +295.42.
   entry_n = 6.
4. Bars 7, 8, (9 incomplete, skipped, not counted), 10, 11: hold. A washout on bar 11 is ignored on the exit bar.
5. Bar 12 (01-13) = 5th complete bar after entry: sell 465 QQQ at 113 and 498 IWM at 100 MOC (cash 102,589.25). Rebuy SPY
   floor(0.998·cash/100) = 1023 (cash +238.10).
6. Recorded rows: SPY 01-01→01-07, P&L −99.80 (2×5 bps). QQQ 01-07→01-13, 107.0535 → 112.9435 × 465 = +2,738.85. IWM same
   dates, −49.80. SPY 01-13→end. Entry and exit prices include slippage, and the P&L matches (exit − entry) × qty.

## Notes for the analyst / skeptic
- **Trades/PF include the core SPY rows** (#22). Every swap books an SPY round trip, and the final SPY hold books an
  end-of-test row, which is usually the largest row. Gates 1 and 5 (Trades ≥ 30, PF without the best row) are pre-registered on all
  rows, so apply them as written. Also report which row is "best": if it is a core SPY mark-to-market row, say so (#19/#22
  pattern). Gates 7-8 must be computed per overlay trip = QQQ+IWM rows grouped by Entry Time, against SPY close-to-close over
  the same dates.
- Drop or flag rows with Entry Time == Exit Time on the test's final bar (#20).
- Data: all 12 ETFs have aligned dates and no late launches.

VERDICT: PASS
