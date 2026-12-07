# Review — 0054 vix-peak-overlay

Reviewed: `strategy.py` (79 lines) against `spec.md`, all items of `lab/known_bugs.md`, and the FILL RULES and Ctx/Engine code in `tools/local_engine.py`.
Smoke test: `python tools/local_engine.py run lab/ideas/0054-vix-peak-overlay --start 2017-01-01 --end 2017-06-30 > /dev/null` exited 0 with no errors. No performance output was viewed.
**Limitation:** the permission system blocked a second check: a scratchpad script meant to list the 2017 H1 trade rows and scan SPY/SSO/VIXY (data up to 2022 only) for one-day moves over 25%. I did not try to get around the block. The trace below therefore comes from reading the code, not from trade rows. The data scan is left to the skeptic (see analyst notes).

## Known-bugs checklist

| # | Item | Status | Reason (lines) |
|---|---|---|---|
| 1 | Data only via ctx | OK | Only `ctx.history`, `ctx.position`, `ctx.cash` and `bars` are used (L27, L50, L77). No file reads or globals. |
| 2 | Next-open default; `close` only if spec says MOC | OK | Spec 3 and 5 say market-on-close. All orders use `at="close"` (L72, L79). The VIXY signal uses only bars up to s=t-1 (L54). The exit is a bar count. Both are known before the close. |
| 3 | Bar time labels | OK | Daily bars only. No clock-time rules. |
| 4 | Enough history and warmup | OK | L50-52 require 31 VIXY bars (t plus 30 before). The oldest spike test uses index 20, so its 20-bar window (indexes 1-20) is complete. `warmup_bars=0` follows spec 2. |
| 5 | Window has no future bars and is recomputed | OK | Recomputed on every call from `ctx.history`. The window ends at s (`history[:-1]`, L54). Nothing is cached. |
| 6 | Every position has live exit logic | OK | SSO exit is checked on every bar where SPY and SSO both have a bar (L25-32). SPY is the permanent core by spec. The engine closes it at the end. |
| 7 | Count pending buys | N/A | MOC orders fill inside `place()` right away. Nothing is ever pending. |
| 8 | No double exit; cancel stops | N/A | There are no stop or limit orders. Each exit is one MOC sell that fills at once. |
| 9 | Stop/target share an oco id | N/A | There are no stops or targets. |
| 10 | Sizing, whole shares, ≤100% | OK | `floor(0.998*cash/close)` (L77) is computed after the sell has filled. At this point cash equals total equity. Fill cost = 0.998 × (1+slip) × cash: 0.9985× at 5 bps and 0.999× at 10 bps. Never above 100%. The 2x leverage inside SSO is the spec's design. |
| 11 | Explicit reversal | N/A | Long only. Each switch sells all shares of the old symbol (L72) and then buys the new one. |
| 12 | Survivorship (single stocks) | N/A | ETFs only. |
| 13 | ETFs launched after 2010 | OK | VIXY starts in Jan 2011 and the unseen test starts 2010-11. L48-52 return False, so the strategy holds SPY. L21 handles a missing SPY or SSO bar. |
| 14 | Adjusted prices / absolute levels | OK | Every VIXY rule is a ratio against its own averages. There are no price levels. |
| 15 | Matching data period | OK | Daily strategy, daily gauntlet, Yahoo data from 2010. |
| 16 | No prints | OK | No prints. |
| 17 | Params line valid | OK | The engine writes it. The runner should confirm it in each stats.json. |
| 18 | Engine never checks cash | OK | The sell fills first and its proceeds go to cash. The buy is sized from that cash and fills at the same close, so cash cannot go negative (see #10). |
| 19 | Scaled positions | N/A | There are no partial sells or adds. Every row is a full round trip. |
| 20 | MOC buy on the last bar | Flag for analyst | If ENTRY or EXIT fires on the test's final bar, the newly bought symbol produces a row with Entry Time == Exit Time and P&L = −slippage. Drop that row only. |
| 21 | % buffer vs overnight gap | N/A | The buy fills at the same close it is sized from. There is no overnight gap. |
| 22 | Multi-leg rows | N/A (note) | Not hedged. trades.csv alternates SPY rows (core periods) and SSO rows (overlays). See analyst notes. |
| 23 | Same-bar round trips | N/A | Holdings last at least 10 bars. Entry Time == Exit Time can only be the #20 last-bar artefact. |
| 24 | Spin-off and adjustment jumps | Not verified (ETF idea, but relevant) | This is not a single-stock idea. However, VIXY has had several reverse splits. A badly adjusted split would look like a +25% or larger one-day jump and would trigger `spike()` directly. My scan was blocked by permissions. The skeptic should run it (data up to 2022 only). |

## Spec rule by rule

| Spec rule | Code | Status |
|---|---|---|
| Act only when SPY and SSO both have a bar | L21-22 | OK |
| ENTRY needs a VIXY bar at t and 30 or more VIXY bars before t | L48-52 (31 bars including t) | OK |
| s = previous VIXY bar | L54 `past = history[:-1]`, `closes[-1]` = close_s | OK |
| spike(d): close_d > 1.15 × mean of the 20 closes ending at d | L66-67 (window includes d) | OK |
| A spike on any of the 10 bars ending at s, strictly after the last exit bar | L63-65 (indexes 20-29; `<= last_exit_t` skipped) | OK |
| close_s < mean of the 5 closes ending at s | L58-60 | OK |
| First call: ENTRY → SSO, otherwise SPY | L39-43 (sets entry_t if SSO) | OK |
| Holding SPY and ENTRY → sell SPY, buy SSO | L35-38, L71-73 | OK |
| EXIT on the 10th SPY bar after the entry bar → SSO to SPY, no re-entry that bar | L27-32 (counts SPY bars with t > entry_t; `return` at L32 blocks re-entry; last_exit_t = t) | OK |
| ENTRY while in SSO is ignored; no stop or target | L32 | OK |
| Sizing floor(0.998 × cash / close_t) after the sell fills | L72-79 (the engine fills the MOC sell inside `place()`, so `ctx.cash` already includes the proceeds) | OK |
| Max 1 position | One symbol held at any time | OK |
| VIXY never traded | Only read through history | OK |

No missing, different or extra rules were found.

## One trade, end to end (from the code)
1. Bar t (3:00 pm CT, SPY and SSO present, holding SPY). `entry_signal` loads 31 VIXY bars. s = bar t-1. Suppose close_s is below its 5-bar mean and VIXY on some d in [s-9, s], after the last exit, closed above 1.15 × its 20-bar mean. The function returns True.
2. L37 `switch`: `ctx.sell("SPY", all, at="close")`. `Engine.place` fills it right away at SPY close_t × (1 − 5 bps). A SPY row is recorded, and cash = proceeds.
3. L77: qty = floor(0.998 × cash / SSO close_t). `ctx.buy("SSO", qty, at="close")` fills at SSO close_t × (1 + 5 bps). Cash stays at about +0.15% of equity. entry_t = t.
4. Bars t+1 … t+9: L27 counts SPY bars after entry_t, giving 1 … 9. Each bar returns at L32, so new ENTRY signals are ignored.
5. Bar t+10: count = 10. `switch` sells all SSO at close × (1 − 5 bps). The SSO row has Entry = t and Exit = t+10, and P&L = (exit − entry) × qty with slippage built into both prices. SPY is bought with the proceeds at the same close. last_exit_t = t+10.
6. Bar t+11 onward: spikes dated on or before t+10 are ignored, so the same VIXY episode cannot re-trigger.

## Analyst notes
- **trades.csv mixes two kinds of rows.** SSO rows are the overlays (about 10 bars each). SPY rows are the core holding periods between overlays, often months long. Spec gates 1-5 use all rows, as pre-registered. Expect PF and "without best trade" to be driven mostly by long SPY core rows. Gates 7-9 use SSO rows only. Filter with `Symbols == "SSO"`.
- **Row count:** each overlay episode produces about 2 rows (one SPY, one SSO), plus the first and last rows of the test. Gate 9 counts SSO rows only.
- **#20 artefact:** if a switch happens on the test's final bar, the newly bought symbol has a row with Entry Time == Exit Time. Drop only that row. No other row can have equal times (#23 does not apply).
- **Row return (gate 8):** Entry Price already includes slippage. Fees are $0, so the return is P&L / (Entry Price × Quantity).
- **Unseen test:** the strategy holds only SPY until VIXY has 31 bars (about mid-Feb 2011). This is by design.
- **Data check left open (#24):** before relying on results, scan VIXY (and SSO) for one-day closes beyond ±25%, using data up to 2022 only. Confirm each is a real market move (e.g. 2018-02-05, Mar 2020) and not a reverse-split adjustment error. A fake jump would create a fake spike and a fake overlay entry.
- **Episode overlap:** spec 7 notes that the early-March 2020 first peak puts 2x exposure into the crash. The code follows the spec, so this is a property of the idea, not a bug.

VERDICT: PASS
