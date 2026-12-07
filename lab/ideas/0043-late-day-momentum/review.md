# Review — 0043 late-day momentum (strategy.py)

Reviewer checks: spec.md, strategy.py, lab/known_bugs.md (1–22), FILL RULES in tools/local_engine.py.
Data checks: 30Min SPY/QQQ/IWM/DIA, 2016-01 → 2022-12 only (holdout years not opened). Smoke run: 2017-01-01 → 2017-06-30,
engine summary sent to /dev/null, trades written to a scratch folder; no performance figures were looked at or recorded.

## Known-bugs checklist

| # | Item | Status | Reason (lines) |
|---|---|---|---|
| 1 | Only ctx for data | OK | Uses only `bars`, `ctx.history`, `ctx.portfolio_value` (L36–65). |
| 2 | Next-open default; `at="close"` only if spec says MOC | OK | Entry `ctx.buy/sell` default next_open (L63, L65); exit `at="close"` (L43) is the market-on-close exit named in spec §5. |
| 3 | Bar labels | OK | Decision on bar labelled 14:00 (L7, L39) = bar closing 14:30. Data check: Alpaca UTC → CT handled by engine; on 0 of 1,310 summer/winter days does the 08:00 bar out-trade the 08:30 open bar, so DST labelling is right. Every normal day 2016–2022 has 14:00 and 14:30 bars for all 4 symbols. |
| 4 | Enough history / warmup | OK | `warmup_bars=400` (L33); C0 = None → skip (L55–56). 400 bars ≈ 12 sessions incl. extended hours, ample to find yesterday's close. |
| 5 | Windows recomputed, no future bars | OK | C0 searched fresh each 14:00 bar, `d < today` (L21–27, L54). Decision uses the 14:00 bar's close, which is complete when on_bar runs (engine calls on_bar after the bar). |
| 6 | Every held symbol has live exit | OK | Every non-14:00 bar closes any held symbol that has a bar (L39–44). See "overnight" below. |
| 7 | Pending buys counted | OK | One per symbol, `ctx.position(sym) or ctx.pending(sym)` (L52); max 4 = number of symbols. |
| 8 | No double exit | OK | Exit is immediate MOC (no pending order left); `ctx.close` cancels other orders. |
| 9 | OCO | N/A | No stops/targets. |
| 10 | Sizing | OK | `int(0.23*value // close)`, value read once per bar (L50, L59), qty>0 check (L60). 4×23% = 92% gross. |
| 11 | Explicit reversals | N/A | Flat every day; entry skipped if a position exists (L52). |
| 12 | Survivorship | N/A | Index ETFs only. |
| 13 | Missing symbol in bars | OK | `sym not in bars` (L42, L52). |
| 14 | Absolute price thresholds | OK | Relative return r only. |
| 15 | Periods match data | OK | Spec uses intraday gauntlet periods (build 2019–2022, unseen 2016-03–2018). |
| 16 | No prints | OK | None. |
| 17 | Params line | N/A | Engine-side; runner checks stats.json. |
| 18 | Cash / free leverage | OK | Book is flat at 14:00 on normal days; max 14:00-close → 14:30-open move 2016–2022 is ≤0.07% (all 4 symbols), so gross ≤ ~92.1% incl. slippage. Shorts add cash; gross, not cash, is the binding limit and stays < 100%. |
| 19 | Scaled positions | N/A | Single entry, single exit. |
| 20 | MOC buy on last bar | N/A | Entries are next-open; a 14:00 entry on the end date fills at 14:30 and exits at its close (data runs to 19:00 CT). |
| 21 | % buffer vs gap | OK | The "gap" here is 30 minutes intraday, max ≤0.07% (see #18); 8% buffer is far larger. |
| 22 | Multi-leg / Entry==Exit rows | OK for code — **analyst warning** | Every row of this strategy legitimately has Entry Time == Exit Time (both stamped with the 14:30 bar; fill at its open, exit at its close). The #20/#22 "drop rows with Entry Time == Exit Time" rule must NOT be applied here — it would delete every trade. Holding-time stats are meaningless (always 0). Added as #23 in known_bugs.md. |

## Spec rule by rule

| Spec rule | Code | Status |
|---|---|---|
| Symbols SPY, QQQ, IWM, DIA; 30Min; warmup 400; benchmark SPY | L31–33 (benchmark = engine default SPY) | OK |
| Early-close date: weekday Jul 3, weekday Dec 24, day after 4th Thursday of Nov | L12–18: Friday with day 23–29 in Nov = day after 4th Thursday (22–28) | OK. Data confirms all 13 early-close days 2016–2022 have their big volume end at the 11:30/12:00 bars; no unlisted early close found in SPY/QQQ/IWM (one DIA-only thin day 2017-09-19 is not an early close). |
| C0 = close of latest bar before today labelled 14:30 (normal) / 11:30 (early-close), from history(sym, 400), None = skip | L21–27, L54–56 | OK |
| Entry only on 14:00 bar, not early-close date, bar present, no position, no pending | L39, L47–49, L52 | OK. Early-close days do have after-hours 14:00 bars in the data; L48 blocks them. No 14:00 bar exists on weekends/holidays or on a day without a regular session. |
| r > 1% long, r < −1% short, exactly ±1% nothing | L58, L62–65 | OK. `round(r,10)` only removes float noise at the boundary. |
| Exit: any non-14:00 bar, held symbol with a bar, close at this bar's close | L39–44 | OK |
| Sizing 23% of value/close_t, value read once per bar, gross ≤ 92% | L50, L59 | OK |
| Max 4 positions, no ranking/stop/target | — | OK, no extra rules. |

## Requested specific checks

- **Bar START-time labelling (Chicago):** correct (see #3). Note: the 15:00 CT "after-hours" bar holds the 16:00 ET closing print
  (SPY median 15:00 volume ≈ 0.8× the 14:30 bar). The exit uses the 14:30 bar close = last trade before 15:00:00 CT, as the spec
  defines; this is a hair before the official auction price, not a bug.
- **14:30 decision uses only completed bars:** yes; decision on the 14:00 bar's close (complete at 14:30), fill at 14:30 bar open.
- **Early-close days:** handled (no entry; C0 uses 11:30 bar next session).
- **Overnight holds:** only possible if a symbol has the 14:00 bar but no 14:30 bar (entry would fill at the next available bar —
  the 15:00 after-hours bar or next morning's pre-market — and exit at that bar's close). Count in 2016–2022 data:
  **0 days for each of the 4 symbols.** Smoke run: 39 of 39 rows entered and exited on the same 14:30 bar. 2023+ not inspected
  (holdout vault); the runner's holdout output should be checked for any Exit Time not ending `T14:30:00`.
- **Extended-hours bars:** present (≈03:00–19:00 CT). They trigger nothing except the exit loop, which is a no-op when flat.
- **Gross exposure with shorts:** ≤ ~92.1% (see #18).

## Trade trace (IWM short, 2017-01-12, winter so CT = UTC−6)

1. C0: latest 14:30-labelled bar before today = 2017-01-11 14:30 CT (20:30Z), close 120.80.
2. Signal bar 2017-01-12 14:00 CT (20:00Z), close 119.56 → r = 119.56/120.80 − 1 = −1.03% < −1% → `ctx.sell(IWM, 192)` (192 ≈ 23% of equity / 119.56).
3. Fill: next bar 14:30 CT (20:30Z) open 119.57 − 5 bps slippage = 119.5102 (trades.csv Entry Price 119.5102).
4. Exit: same bar's on_bar, label ≠ 14:00 → `ctx.close(at="close")` at 119.85 + 5 bps = 119.9099 (Exit Price 119.9099).
5. P&L = (119.9099 − 119.5102) × −192 = −76.74 (matches trades.csv); Fees 0. Entry Time = Exit Time = 2017-01-12T14:30:00-06:00.

## Notes for the analyst

- Every trade row has Entry Time == Exit Time by design. Do not drop them (known_bugs #23).
- Borrow cost for shorts is ignored (spec §7).

VERDICT: PASS
