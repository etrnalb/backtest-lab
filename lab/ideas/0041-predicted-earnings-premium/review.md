# 0041 code review: predicted-announcement premium

Reviewed: spec.md, strategy.py (83 lines), lab/known_bugs.md (1-22), FILL RULES in tools/local_engine.py.
Smoke run: `local_engine.py run ... --start 2017-01-01 --end 2017-06-30` > /dev/null (exit 0), plus an instrumented copy of
the same engine run (scratch folder outside the project) that logs only behaviour: orders, cash, exposure, pending buys. No
performance figures were looked at or recorded.

## Universe / data load
- `symbols` = SPY + 101 tickers, exactly the sp100.txt order with BK -> BNY (checked by script against the file; no duplicates).
- All 102 files exist in lab/data/1Day; nothing downloaded. **BNY loads with full history from 2010-01-04** (Yahoo carries the
  BK history under the new ticker), so BK -> BNY loses no data.
- Late starters (no bars until listed; the code skips them through `sym not in bars` / `len(hist) < 311`): GM 2010-11-18,
  TSLA 2010-06-29, META 2012-05-18, NOW 2012-06-29, ABBV 2013-01-02, UBER 2019-05-10, PLTR 2020-09-30, GEV 2024-03-27
  (never trades before 2023).
- Before 2023 no stock is missing a bar on any SPY day between its first and last bar, and no stock has a bar on a day when SPY has none.

## Known-bugs checklist
| # | Item | Status | Reason (lines) |
|---|---|---|---|
| 1 | Data only through ctx | OK | Only `ctx.history` / `bars` (L63, L74, L78). `ctx.history` stops at the cursor, so nothing after t is visible. |
| 2 | Next-open fills | OK | `ctx.buy`/`ctx.close` use the default next_open (L49, L82). Spec section 5 says next open. |
| 3 | Bar time labels | OK | Daily bars only; no clock-time rule. |
| 4 | Enough history / warmup | OK | L64 needs 311 bars. The deepest lookup is offset 249 - 61 = index 0, so 311 is exactly the minimum. warmup_bars 320 (L31). |
| 5 | Window has no future bars, recomputed each bar | OK | event_volume_ratio (L7-17): V uses hist[j-50:j] (excludes j), sd uses returns j-60..j-1, r_j uses close j and j-1. Offsets 55-60 / 244-249 count back from `last` = bar t (L66-70). Nothing is cached. Checked against an independent statistics.pstdev version: all 55 smoke buys are true signals. |
| 6 | Every position has live exit logic | OK | L45-51 runs for every held symbol that has a bar. `age` is set on every buy (L83). A buy always fills on the next bar because there are no bar gaps, so no stale counters. Smoke: every buy got its exit order 10 bars later. |
| 7 | Pending buys counted | OK | L54-55. Smoke: never more than 10 positions. |
| 8 | No second exit while one is pending | OK | `del self.age` (L50) right after the exit order, so the exit is placed once; `ctx.close` cancels other orders. Exiting names are skipped for entries (L61, `held`). |
| 9 | Stop/target OCO | N/A | No stops or targets (spec). |
| 10 | Sizing / allocation <= 100% | OK | L76-80: 0.88*equity/10 per slot, capped by remaining spendable cash; whole shares; qty 0 = no order. Smoke: highest exposure 88.6%. |
| 11 | Reversals | N/A | Long only. |
| 12 | Survivorship | OK (risk) | Spec and docstring state it. Skeptic must discount. |
| 13 | Symbols missing from bars | OK | L46, L61. `bars[s]` in L74 is only read for exiting names, which must have a bar (L46). |
| 14 | Absolute price thresholds | OK | Only ratios. |
| 15 | Data period matches gauntlet | OK | Daily strategy, daily gauntlet. |
| 16 | No prints | OK | None. |
| 17 | Params line | N/A here | backtest-runner checks stats.json. |
| 18 | Cash cap / pending buys | OK | L74-80 cap buys at 88% of cash plus exit proceeds valued at today's close. **Unfilled buys are not subtracted from cash** (spec rule, L74). This is safe here because no stock misses a bar on an SPY day before 2023, so every buy fills on the very next bar and `ctx.pending()` holds no buys when on_bar runs (instrumented smoke: 0 on every bar). If bar gaps ever appear (2023+ data, new tickers), this becomes a real gap: subtract `sum(o.qty * bars[o.symbol].c)` of pending buys. |
| 19 | Scaled positions | N/A | One entry and one full exit per trade. |
| 20 | MOC on last bar | N/A | No MOC orders. A buy placed on the last bar stays unfilled and is dropped; nothing is booked. |
| 21 | Is a 12% buffer enough for the gap? | OK | Going over 100% from a flat book needs the 10 buys to gap up more than ~13.6% on average. Largest one-day average up gap across the universe before 2023: +6.1% (2020-03-13). On the two worst gap days (2020-03-12 and 2020-11-06) only one stock signalled, with gaps of +5.6% and +6.4%. Exits valued at the close and filled at the open move with the buys and mostly cancel out. |
| 22 | Multi-leg rows | N/A | One leg per signal. |

## Spec vs code, rule by rule
| Spec rule | Code | Status |
|---|---|---|
| SPY first, never traded; 101 tickers, BK->BNY | L22-29, loop starts at symbols[1:] (L60) | OK |
| Daily; warmup 320 | L30-31 | OK |
| No SPY bar: nothing happens, counters stay | L39-40 (returns before the age update) | OK |
| Offsets use the stock's own bars | `ctx.history(sym, …)` per symbol, `last - k` | OK |
| Event bar: vol >= 2V, abs(r) >= 2 sd, sd > 0, V > 0; V = mean of 50 prior bars; sd = population sd of 60 returns ending j-1 | L9-17 | OK |
| Eligible: bar at t, >= 311 bars, not held, no pending order | L61-65 | OK |
| Signal: event at 55-60 AND at 244-249 | L68-70 (`range(55,61)`, `range(244,250)`) | OK |
| age = 0 at the buy order; +1 on each later call where held and has a bar; exit when age >= 10, counter deleted | L83, L45-51. Buy placed at t gets age 1 at t+1 after the fill; exit order at the stock's 10th bar after the signal, filled at the 11th bar's open | OK |
| Exits first, then entries; a stock exiting on t is not bought on t; signals while holding ignored | L44-51 before L59; `held` was read before the exits (L41, L61) | OK |
| Free = 10 - (held - exiting) - pending buys | L54-57 | OK |
| Ranking: highest vol/V among events at 55-60, tie by ticker | L71 `(-max(recent), sym)`, sorted, sliced by `free` (L77). On 2017-01-25 (3 free slots) META 3.80 > SBUX 2.63 > CMCSA 2.60 were bought and COP 2.17 was left out, as the spec says. | OK |
| Unfilled signals discarded | No signal state is stored | OK |
| P = cash + exit qty*close_t; S = 0.88P; qty = floor(max(0, min(0.88*PV/10, S))/close); S -= qty*close; qty 0 = no order | L74-82 | OK |
| No stop, target or trims | none | OK |
| No extra rules | none found | OK |

## Trace (LRCX, smoke run)
1. Signal on 2017-01-03 (bar t). Event bars: offset 60 = 2016-10-06 (vol/V 4.57) and offset 244 = 2016-01-14 (2.13), both from bars before t.
2. Book is flat: slot = 0.88*100,000/10 = 8,800; close 9.4142 gives qty floor(8800/9.4142) = 934; `buy LRCX 934`, age 0.
3. Fill on 2017-01-04 at the open 9.4449 * 1.0005 = 9.4496 = the trades.csv Entry Price. (Entry Time is labelled with the bar's 15:00 CT stamp; this is the engine's convention, the price is the open.)
4. Age goes 1..10 over the LRCX bars 01-04 .. 01-18 (the 2017-01-16 holiday is skipped). On 01-18 age hits 10: `close LRCX -934`, counter deleted.
5. Fill on 2017-01-19 at the open 9.7767 * 0.9995 = 9.7718 = the trades.csv Exit Price, qty 934. P&L = (exit - avg entry) * 934 (both slippage legs are in the prices).
6. The slot freed on 01-18 was refilled the same bar (NOW bought), and the free-slot count includes the exit.

## Notes for downstream agents (not code problems)
- **Unseen-period history:** on_bar first runs on 2011-04-11 (SPY bar 320; there are only 209 SPY bars before 2010-11-01), and most stocks are eligible from about 2011-03-28 (311 own bars). So the strategy sits in cash from 2010-11-01 to 2011-04-11, about 5.3 of the 6.2 unseen years being live. stats.json still counts CAGR and BenchCAGR from 2010-11-01, so gates 6 and 8 are slightly harsher on the strategy (conservative). Build (2017+) has full history. GM, META, NOW and ABBV join the pool later (2012-2014).
- **Data artifact:** DHR 2016-07-05 shows a fake +61.2% close-to-close jump (Fortive spin-off; the pre-spin prices are over-adjusted) with 4.57x volume, so it counts as an "event bar" (verified). It can create phantom DHR signals in about Sept-Oct 2016 (unseen) and June-July 2017 (build). DHR is never held across the jump itself (no signal in the 11 bars before it). Skeptic: check DHR rows in those windows. Added to known_bugs as #23.
- TMUS bars before May 2013 are MetroPCS (reverse merger). GOOG and GOOGL are both in the list, so the strategy can hold the same company twice. This follows the spec; skeptic to weigh it.
- Before the holdout (2023+), recheck for bar gaps (item 18 note).

VERDICT: PASS
