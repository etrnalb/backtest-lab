# Review 0046 — same-calendar-month seasonality

Reviewed: spec.md, strategy.py, lab/known_bugs.md (1–22), FILL RULES + Engine/Ctx in tools/local_engine.py.
Smoke run 2017-01-01..2017-06-30 (summary to /dev/null). Behaviour probes (cash/exposure, eligibility counts only, no
performance figures) in a scratch folder, not in this idea's folder.

## Known bugs checklist

| # | Item | Status | Reason (lines) |
|---|---|---|---|
| 1 | Data only via ctx | OK | Only `ctx.history`, `bars`, `ctx.positions/pending/cash/portfolio_value` (L40–76). No file reads, no globals with prices. |
| 2 | Next-open fills | OK | `ctx.close` / `ctx.buy` with default `at="next_open"` (L66, L79); spec 5 = next open. |
| 3 | Bar labels / clock | OK | Daily only; calendar month taken from bar label date (3 pm CT of the trading day), so month boundaries are right. |
| 4 | Enough history / warmup | OK | `warmup_bars = 400` as spec; score needs >= 2 defined values (L19); `history(sym, 1600)` (~6.3 y) covers Dec of Y-6, which Jan of Y needs (~1260 bars). |
| 5 | Window without future bars, recomputed each bar | OK | `same_month_score` rebuilt every signal bar from fresh history (L55). Loop y = Y-1..Y-5 only (L14); the current, incomplete month (Y, M) is in `month_close` but never read. Prev month of y uses (y, M-1) or (y-1, 12) (L16), always complete. Probe asserted defined count matches an independent count on every call. |
| 6 | Live exit logic for every holding | OK | Every signal bar re-ranks; any holding not in target is closed (L64–67), including holdings that lose eligibility. Only holds-without-review cases are the spec's own skip rules (pending / held ETF has no bar / < 15 eligible). All 31 symbols have bars from 2010-01-04, so none of these can freeze a position for long. |
| 7 | Pending buys counted | OK | Whole month skipped if any order is pending (L48), so no buys stack. |
| 8 | No double exit | OK | Same L48 guard; `ctx.close` cancels other orders of the symbol. |
| 9 | Stop/target OCO | N/A | No stops or targets. |
| 10 | Sizing from PV and price, whole shares, <= 100% | OK | L70–79: `floor(max(0, min(0.9*PV/5, S))/close)`, qty 0 skipped, S reduced per buy. |
| 11 | Explicit reversals | N/A | Long only; `close` sells exactly the held qty. |
| 12 | Survivorship (single stocks) | N/A | ETF list only. |
| 13 | Missing symbols | OK | ETFs without a bar at t skipped (L53); held ETF without a bar -> skip month (L48); missing SPY -> return (L36). |
| 14 | Absolute price thresholds | OK | Only ratios of adjusted closes. |
| 15 | Matching gauntlet periods | OK | Daily strategy, daily gauntlet. |
| 16 | No printing | OK | None. |
| 17 | Params line | OK | Engine-generated; nothing in strategy can break it. |
| 18 | Engine never checks cash | OK | P = cash + proceeds of this bar's sells at close_t, 10% buffer (L63–71). Probe over unseen (2010-11..2016), build (2017–2022) and delay1m paths: cash after each bar's fills never negative (minimum about 6% of equity, July 2020); max gross exposure about 94%. Note: within one open the engine fills symbols in list order, so a buy can fill before a sell and cash is briefly negative mid-bar; harmless (no interest, no rejection, all fills at the same open). |
| 19 | Scaled positions | N/A | No adds or trims: held-and-in-target is left untouched (L73). One row = one round trip. |
| 20 | MOC buy on last bar | N/A | No `at="close"`. |
| 21 | % buffer vs overnight gap | OK | Checked on actual 2010–2022 signal days (see 18): worst end-of-bar cash still ~+6% of equity, so the 10% buffer held. |
| 22 | Multi-leg rows | N/A | Independent single-ETF positions, not hedged packages. |

## Spec rule by rule

| Spec rule | Code | Status |
|---|---|---|
| No SPY bar -> do nothing | L36–37 (before `started` is set, so "first call with a SPY bar") | OK |
| Signal = first SPY call, then SPY month change vs previous SPY bar | L40–45 (`history("SPY",2)[0]` = previous SPY bar) | OK |
| Skip month if any pending or held ETF lacks a bar | L47–49 | OK |
| R(y,M) = last close in (y,M) / last close in previous month - 1, both must exist | L12, L15–18 (later bars overwrite -> last close) | OK |
| Score = mean over y = Y-1..Y-5; eligible = bar at t and >= 2 values | L14, L19, L53 | OK |
| < 15 eligible -> do nothing, keep holdings | L58–59 | OK |
| Rank desc, tie ticker alphabetical, top 5 | L60 | OK |
| Sell held not in target; keep held in target; sells before buys | L63–67 before L72–79 | OK |
| Sizing PV, P = cash + sold qty*close_t, S = 0.9P, per target min(0.9PV/5, S) | L70–77 | OK |
| Max 5 positions, no stop/target/trims | Holdings are always a subset of the last target (<= 5) | OK |
| SPY not tradable | L53 | OK |
| No extra rules | none found | OK |

## Early-history behaviour (data starts 2010-01-04 for all 31 symbols)
- Unseen test (start 2010-11-01): first on_bar call 2011-08-04 (SPY bar 400). Aug 2011 – Jan 2012: every ETF has only
  1 defined value (0 eligible), so nothing trades. Jan 2012 still has 1 value because R(2010, 1) needs Dec 2009, which
  does not exist. First signal with all 30 eligible: Feb 2012 (2 values); first entry fills 2012-02-02. Unseen therefore
  trades about 4.9 of its 6.2 years, scoring on 2 values in 2012, rising to 5 by 2015. Spec 7 already accepts this.
- Build (2017+): all 30 ETFs have 5 values from the first signal.

## Trade trace (2017 H1 smoke run)
1. First on_bar with SPY bar: 2017-01-03 -> signal. Y=2017, M=1; all 30 eligible with 5 values each.
2. Independent recompute of mean R(y,1), y=2012..2016, from saved files: top 5 = SLV, GLD, TLT, XBI, XLU, the same as order ids 1–5.
3. XBI: PV=100,000, S=90,000; qty = floor(min(18,000, S)/58.7843 close of 01-03) = 306. Matches trades.csv.
4. Fill 2017-01-04 at open 58.8534 x 1.0005 slippage = 58.8828 = recorded Entry Price.
5. Next SPY month change: 2017-02-01 -> signal; XBI not in Feb top 5 -> `close`.
6. Exit fill 2017-02-02 at open 63.8647 x 0.9995 = 63.8328 = recorded Exit Price; qty 306; fees 0.
7. Recorded P&L = (exit - entry) x 306 (checked; figure not reported here).

## Notes for analyst
- Unseen idle time (2010-11 to 2012-02) lowers CAGR in gate 6, as the spec says.
- trades.csv rows are true round trips (no scaling), so the usual per-row stats are valid.

VERDICT: PASS
