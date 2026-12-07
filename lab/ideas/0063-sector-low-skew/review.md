# Review — 0063 sector low skew

Reviewed: `strategy.py` (66 lines) against `spec.md`, `lab/known_bugs.md` (#1–#25), and the FILL RULES in `tools/local_engine.py`.
Smoke run: `run --start 2017-01-01 --end 2017-06-30` with stdout sent to /dev/null; it exited 0. No performance figures were viewed.
`run` writes no trades.csv, so the trace below was worked out by hand from `lab/data/1Day/*.csv`.

## Known-bugs checklist

| # | Item | Status | Reason (lines) |
|---|---|---|---|
| 1 | Only ctx for data | OK | Data comes only from `ctx.closes` (L32) and `bars` (L41, L64). No file reads, no globals. |
| 2 | Next-open default; close only if spec says MOC | OK | `at="close"` on L56/L66. Spec §3/§5 require market-on-close. |
| 3 | Bar time labels | OK | Daily bars are labelled 15:00 CT. Only the calendar month/year of `t` is used (L44, L50). |
| 4 | Enough history | OK | L28 n=254, and L33 `len(c) != n` triggers the SPY fallback. `warmup_bars=0` follows the spec. History before the start date is available (the engine's cursor runs from 2010). |
| 5 | Window has no future bars and is recomputed | OK | `ctx.closes` ends at t. `c[:-1]` (L36) drops bar t, which gives the one-bar lag the spec asks for. Skew is recomputed on every signal bar, with no caching. |
| 6 | Live exit logic for every position | OK | Every held symbol is checked on every signal bar (L54–56). By the spec, holdings only change monthly. |
| 7 | Pending buys vs slots | OK / N/A | MOC fills right away inside `place`, so there are never pending orders. At most 4 buys (1 in the fallback). |
| 8 | Double exits / cancel | OK | `ctx.close` cancels first. Nothing is ever pending. |
| 9 | OCO stop+target | N/A | No stops or targets. |
| 10 | Sizing, whole shares, ≤100% | OK | Sized from `ctx.cash` after the sells (the spec's rule, and more conservative than portfolio_value), with floor and qty>0 (L62–66). |
| 11 | Reversals | N/A | Long only. |
| 12 | Survivorship of single stocks | N/A | ETFs only. |
| 13 | Symbol missing from bars | OK | L41 skips incomplete bars without changing state. The data check found all 15 symbols with 3272 identical dates from 2010-01-04 to 2022-12-30, with 0 gaps. SMH history is continuous through its 2011 relaunch. |
| 14 | Absolute price thresholds | OK | Only returns and skew are used. |
| 15 | Matching data/periods | OK | Daily, daily gauntlet set. |
| 16 | No prints | OK | None. |
| 17 | Params line | OK | Engine-generated; nothing in the strategy affects it. |
| 18 | Cash never checked / leverage | OK | Buys are sized from cash after the sells, at this bar's close, and filled at the same close. The 0.2% buffer covers slippage of up to 10 bps (5 bps × 4 buys < 0.2%). Kept holdings are never resized. Total spend stays below cash. |
| 19 | Scaled positions | N/A | There are no partial sells or adds: a symbol is only bought when it is not held, and full resets close whole positions. |
| 20 | MOC buy on the test's last bar | OK (note for analyst) | Last bars are 2022-12-30 and 2016-12-30, neither of which is a signal bar. Holdout: if the last available bar is the first trading day of a month, zero-length rows will appear. See the analyst notes. |
| 21 | % buffer vs overnight gap | OK / N/A | Fills are at the same close used for sizing, so there is no gap risk. |
| 22 | Multi-leg rows | N/A | Not hedged. Each holding is its own row, which is the correct unit here. |
| 23 | Same-bar round trips | N/A | Holdings last at least about 1 month. The only Entry==Exit rows would be the #20 end-of-test artefact. |
| 24 | Spin-off / fake jumps | OK | I scanned all 15 ETFs from 2010 to 2022 for \|daily return\| > 12%. Every hit is real: March 2020 crash days (2020-03-09/12/13/16/17/18/24, 04-06) and the 2020-11-09 vaccine rally (XLE, KRE). There are no artefacts. Skew is dominated by these days, but that is real data. |
| 25 | Hard-coded calendars | N/A | None. |

## Spec compliance (rule by rule)

| Spec rule | Code | Status |
|---|---|---|
| Symbol order and list, 1Day, warmup 0, benchmark SPY | L19–21. SPY is symbols[0] and the engine's default benchmark. | OK |
| Act only on complete bars, change no state otherwise | L41–42 return before `prev_month` is touched. | OK |
| Signal bars: first complete bar, then each month change vs the previous complete bar | L44–48. `prev_month` updates only on complete bars. | OK |
| c = closes(254), valid iff len 254, x=c[:-1], 252 returns, population moments, m3/m2^1.5 | L8–14, L28–36 | OK |
| All 14 valid → lowest 4, earlier symbol wins ties; otherwise {SPY} | L31–37: sort key (skew, index). An early return gives ["SPY"]. | OK |
| Full reset on the first signal bar and the first signal bar of each year | L50, L55 | OK |
| Other signal bars: sell non-wanted, keep held wanted (no resize), buy missing | L54–59 | OK |
| B = 0.998·cash/n_buys once after sells; qty = floor(B/close); rank order; skip 0 | L62–66. `to_buy` keeps rank order. | OK |
| Max 4 positions (1 fallback); no stop/target | Follows from the logic above. | OK |
| Extra rules | None found. | OK |

Minor, not a problem: `return_skew` would raise ZeroDivisionError if a 252-day window were completely flat. That cannot happen with this data, and it would fail loudly rather than silently.

## Trade trace (worked out by hand from the data files; no engine output used)

1. **2017-01-03 15:00 CT** is the first complete bar of the build test, so `prev=None` and this is a full-reset signal bar. All 14 ETFs have 254 closes. The skews on x = the 253 closes ending 2016-12-30 are: XLU −0.83, SMH −0.62, XLY −0.50, XLP −0.45 (5th: XHB −0.41). So wanted = [XLU, SMH, XLY, XLP].
2. There are no holdings to sell. Cash = 100,000, so B = 0.998·100,000/4 = 24,950.
3. XLU: qty = floor(24,950 / 17.8457) = 1,398. It fills at this bar's close with 5 bps slippage: 17.8457·1.0005 = 17.8546. Cash falls by about 24,961. SMH, XLY and XLP are bought the same way (XLY: floor(24,950/37.18) = 671).
4. 2017-01-04 to 01-31: same month, so nothing happens.
5. **2017-02-01** is a signal bar (month change, same year, so no reset). The new ranking is XLU, SMH, XLP, XLK. XLY is not wanted, so `ctx.close(XLY, at="close")` fills at the 02-01 close × 0.9995. The engine records the row: Entry 2017-01-03T15:00-06:00, Exit 2017-02-01T15:00-06:00, P&L = (exit − 37.18·1.0005)·671, Fees 0. XLU, SMH and XLP are kept and not resized.
6. Then B = 0.998·cash / 1, and XLK is bought with floor(B / 22.8795) shares at the 02-01 close × 1.0005.
7. XLU stays wanted until the 2018-01 reset (or a monthly drop-out), which closes it at that close and books its row.

## Notes for the analyst / skeptic

- **Row meaning:** one trades.csv row is one stint holding one ETF. The forced January reset closes every holding, and the same ETFs are often bought back at the same close. This splits long holds into yearly rows and adds one round-trip of costs per holding per year. That follows the spec; it is not a bug. "Without best trade" removes at most one stock-year.
- **End-of-test rows** (the 2022-12-30 / 2016-12-30 closes) are marks to market, not exits made by the strategy.
- **#20 (holdout only):** if the last available bar of the holdout is the first trading day of a month, MOC buys on that bar become rows with Entry==Exit and P&L = −2×slippage. Drop or flag them. This cannot happen in any other test.
- **Strict gate is trivial:** `strict_fills` only affects limit orders, and this strategy has none, so strict = build exactly. Gate 4 really depends on `delay1m`.
- **Unseen warm-up:** 254 closes are first available in early Jan 2011 (2011-01-03 has only 253). So the Nov 2010, Dec 2010 and Jan 2011 signal bars use the SPY fallback (about 3 months, as the spec says). Unseen results start with an SPY stretch.
- **Always invested:** PF is mostly market drift (spec §7). Gate 6 (CAGR ≥ BenchCAGR + 0.5 pp, or the drawdown alternative) is the deciding gate.
- **Skew fragility:** the ranks depend on a few March 2020 / Nov 2020 days (all verified real). Expect picks to jump when those days leave the window (Mar 2021, Nov 2021).

VERDICT: PASS
