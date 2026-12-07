# 0078 Dow theory confirmation: code review

Reviewed: `strategy.py` (77 lines) against `spec.md`, `lab/known_bugs.md` #1-28, and the FILL RULES in `tools/local_engine.py`.

## Known bugs checklist

| # | Status | Reason (lines) |
|---|---|---|
| 1 | OK | Only `ctx.history`, `ctx.cash`, `ctx.positions/position` and `bars` are used (L31, 49, 70-75). No file reads or globals. |
| 2 | OK | All orders use `at="close"` (L73, L77). Spec 3 and 5 require market-on-close. Signals drop the current bar (L35, L52), so the one-bar lag is real. |
| 3 | OK | Daily bars at 3:00 pm CT. There are no clock-time rules. |
| 4 | OK | L32 requires exactly 65 bars and L50 exactly 201. `warmup_bars = 0` as spec 2 says. Pre-window data is visible through `ctx.history`: there are 209 bars before 2010-11-01 for all 4 symbols, so the first bar of every test is valid. |
| 5 | OK | Max/min and the SMA are recomputed from fresh history each bar (L31-38, L49-53). Nothing is cached except the spec's own state variables. |
| 6 | OK | Each complete bar recomputes the target and closes any held symbol that differs from it (L69-73). On incomplete bars the code returns early (L23), but all 4 CSVs have identical row counts (4258), so this never happens. |
| 7 | OK | MOC orders fill immediately, so nothing is pending. Max 1 position is enforced because the code closes every non-target symbol and buys only if the target is flat (L74). |
| 8 | OK | No stops or targets. `ctx.close` cancels anything pending. No duplicate exits are possible because MOC fills at once. |
| 9 | N/A | No stop or target orders. |
| 10 | OK | `int(0.998 * ctx.cash / close)` (L75): floor, whole shares, guarded by `qty > 0`. The sell fills first (L73), so cash includes its proceeds. When flat, cash equals equity, so allocation is at most 100%. |
| 11 | N/A | Long only. |
| 12 | N/A | ETFs only. |
| 13 | OK | SPY, IEF, DIA and IYT all have bars from 2010-01-04. The L23 guard handles a missing symbol. |
| 14 | OK | Only relative rules (highs/lows, SMA comparison). No absolute price thresholds. |
| 15 | OK | Daily data, daily gauntlet periods. |
| 16 | OK | No prints. |
| 17 | N/A | Engine output. The backtest-runner checks it. |
| 18 | OK | The buy fills at the same bar's close the size was computed from. The 0.2% buffer is larger than slippage (5 or 10 bps), so cash cannot go negative. |
| 19 | N/A | No partial sells or adds. Each state change produces one full round trip. |
| 20 | NOTE (not a bug) | If a state switch happens on a test's last bar, the MOC buy becomes a zero-length row (Entry == Exit, P&L about -2x slippage). Analyst: drop or flag any such row on the final bar only. Also, the last row of every test is the end-of-test mark-to-market close, not a strategy exit. With so few trades, "without best trade" may be removing that row, so tell the skeptic. |
| 21 | OK | Fills at the same close, so there is no overnight gap between sizing and fill. |
| 22 | N/A | Single leg. |
| 23 | N/A | No same-bar round trips except the #20 case. |
| 24 | N/A | ETFs only, and no spin-off artifacts are expected. |
| 25 | N/A | No hard-coded calendar. |
| 26 | N/A | No volume rule. |
| 27 | N/A | No dollar volume. |
| 28 | N/A | Closes only. High and low are not used. |

## Spec rule-by-rule

| Spec rule | Code | Status |
|---|---|---|
| Symbols SPY, IEF, DIA, IYT in that order, daily, warmup 0 | L9-11 | OK |
| Act only on complete bars (all 4) | L23 | OK |
| history(65), valid only with 65 bars, else skip | L31-34, L39-40 | OK |
| Drop current bar; P = last close; M63/m63 over the 63 closes before P | L35-36 (64 closes, prior = 63) | OK |
| HighEvent P > M63, LowEvent P < m63 (strict) | L37-38 | OK |
| k += 1 per complete bar | L25 | OK (see adjudication A) |
| lastHigh/lastLow = k of latest event, updated once per bar | L41-45, updated before the confirmation test, so the current event counts with age 0 | OK |
| BULL: at least one HighEvent this bar AND both k - lastHigh <= 20 | L56-59 (`<= confirm - 1` = 20) | OK |
| BEAR: same with lows | L62 | OK |
| Both on one bar: ignore | L63-66 | OK (see D) |
| Initial state: SPY history 201, drop current, last close > mean of 200 closes -> BULL else BEAR | L48-53 | OK (see B) |
| BULL = 100% SPY, BEAR = 100% IEF; sell non-target, buy floor(0.998*cash/close) | L69-77 | OK |
| Max positions 1, no stop or target | L71-77 | OK |
| MOC fills with one-bar signal lag | L35, L52, L73, L77 | OK |

There are no missing or extra rules.

## Adjudication of the coder's ambiguities

- **A. k increments before the validity skip.** The spec says "k increases by 1 per complete bar processed", and an incomplete-history bar is still a complete bar. In every gauntlet window the 65-bar and 201-bar histories are always available (there are 209 pre-window bars even for unseen 2010-11-01), so the skip path never runs. Acceptable, with no effect on results.
- **B. Initial state set, then same-bar confirmation applied.** The spec says "initial (first bar with valid data) ... Then BULL on a BULL confirmation...". The state machine is evaluated every bar, the first bar included, and nothing in the spec exempts the first bar. Acceptable. With no seeding (C), a first-bar confirmation needs both events on that one bar, which is rare.
- **C. Event state starts at the window start (not seeded).** The spec defines lastHigh/lastLow as "k of its latest HighEvent", and k counts only processed bars. Events before the first processed bar have no k, so the spec does not require seeding. The only pre-window lookback the spec asks for is the 63/200-close windows, which the code reads through `ctx.history`. Not seeding is the literal reading. Practical effect: for the first 20 bars of each test, a confirmation cannot use a partner event from before the window. The initial 200-SMA state covers that period. Skeptic should note this for delay1m: it restarts state, which is the purpose of that test.
- **D. Both confirmed on one bar: state unchanged.** This matches "If both on one bar: ignore". OK.

## Trade trace (2017-01-01 .. 2017-06-30, run via the Engine in a scratch script; performance not inspected)

1. Bar 2017-01-03 (k=1): first valid bar. SPY prior close 192.02 > 200-close mean 181.59, so the initial state is BULL. No HighEvent or LowEvent pair produces a bear confirmation.
2. Nothing held, so target is SPY. qty = int(0.998 * 100000 / 193.4877) = 515.
3. MOC fill on the same bar: 193.4877 * 1.0005 = 193.5844, matching trades.csv Entry Price 193.5844, qty 515.
4. An independent recompute of events in H1 2017 shows bull confirmations only (e.g. 2017-01-26 k=17, 2017-02-10 k=28) and no bear confirmation. The state stays BULL and no switch rows appear, consistent with the engine.
5. End of test 2017-06-30: the engine closes at 209.6342 * 0.9995 = 209.5294. Row: Entry 2017-01-03, Exit 2017-06-30, 515 shares. This is an end-of-test mark-to-market row (#20 note).
6. A synthetic switch test (fake data: DIA new low on bar 250, IYT on bar 255) checked the switch path. The SPY row exits at the close of the bar AFTER IYT's low close (one-bar lag correct), and IEF is bought on the same bar with qty = int(0.998 * 103790.4 / 80) = 1294. Correct.

## Notes for analyst and skeptic

- Trades are about 1 per state change, plus an end-of-test row. The spec itself expects that Trades >= 30 in build may fail.
- Drop or flag Entry == Exit rows on the final bar only (#20).
- Check whether the "best trade" is the end-of-test mark-to-market row.

VERDICT: PASS
