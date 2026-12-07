# 0052 — Stacked: half in SSO plus trend-filtered bonds, gold, commodities and dollar in the other half

## 1. Thesis & mechanism
Leverage-averse investors leave diversifying assets under-combined with equities; a 2x ETF frees half the capital to add
them without giving up stock exposure. Holding each diversifier only while above its 200-day average uses slow-trend
persistence (Faber 2007; Moskowitz, Ooi, Pedersen 2012) to step aside in sustained falls such as bonds in 2022. DESIGNED
AFTER SEEING 0036 and 0040 (unlevered and levered stock/bond mixes that failed); the new angle is a trend filter on the
diversifiers and no extra equity leverage.

## 2. Symbols, timeframe, benchmark
`symbols` order: SPY, SSO, TLT, IEF, LQD, GLD, DBC, UUP. SPY is calendar/benchmark only. UUP may need downloading.
Daily (1Day). Benchmark SPY. warmup_bars = 201.

## 3. Exact rules
- Act only on bars where SPY has a bar. All orders are market-on-close, only for symbols with a bar at t.
- Signal bar: the first call of the test, and every SPY bar whose calendar month differs from the previous SPY bar's.
- On a signal bar, for each of TLT, IEF, LQD, GLD, DBC, UUP: UP if close_s > mean of the 200 closes ending at s, where s is
  that symbol's previous bar (needs 200 closes before t).
- Reset bar: the first call, and the first signal bar of each new calendar year. On a reset bar: sell every holding, then
  buy SSO, then buy each UP diversifier.
- Other signal bars: first sell every held diversifier that is not UP; then buy every UP diversifier not held. SSO untouched
  (buy it only if not held).
- Targets: SSO 0.50 * ctx.portfolio_value; each diversifier 0.081 * ctx.portfolio_value (measured after the sells).
- Every buy: qty = floor(max(0, min(target, 0.998 * ctx.cash)) / close_t). Buy order: SSO, then diversifiers in the order
  listed above. qty 0 = no order.
- Max positions 7. No stops, targets or resizing between reset bars.

## 4. Parameters
Average 200 days (conventional), monthly check (conventional), SSO weight 50% (arbitrary), 6 diversifiers equal weight
(arbitrary list). Tunable numbers: 2.

## 5. Fills
Market-on-close with the signal lagged one bar. Justification: no look-ahead, sizing at the fill price (no hidden
leverage), no large cash buffer.

## 6. Pre-registered pass bar (fixed now)
Run build first; stop if it fails. PF = profit factor. "Sleeve rows" = rows with symbol other than SSO.
1. Build: PF >= 1.3 and Trades >= 30.
2. Unseen: PF >= 1.2 and NetPnL > 0.
3. slip2: PF >= 1.2.
4. strict and delay1m: PF > 0.8 * build PF.
5. Without best trade, build AND unseen separately: drop the one row with the highest (P&L - Fees); PF of the rest >= 1.1.
6. vs SPY, build AND unseen separately (stats.json): CAGR >= BenchCAGR + 0.010 (stricter than default), OR
   (|MaxDDPct| <= 0.6 * |BenchMaxDD| AND CAGR >= 0.7 * BenchCAGR).
Extra (stricter):
7. Sleeve rows only: PF >= 1.3 in build, >= 1.2 in unseen.
8. MaxDDPct >= -0.45 in build AND unseen.

Expected: about 12-20 trade rows a year.

## 7. Known risks
- Diversifiers earned little in some years (2011-2015 gold and commodities); the sleeve may not cover SSO's drag.
- Asset list chosen today, knowing the dollar and commodities rose in 2022.
- Annual reset rows inflate trade count and PF.
- Shares much of its core with 0051; the two are not independent tries.
- DBC and UUP are futures funds; their costs are inside the price.
- Multiple testing: 48 ideas were tried before this batch of 10.
