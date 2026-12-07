# 0029 — Leveraged-ETF trend filter (hold 2x ETFs only while the unleveraged index is above its 100-day average)

## 1. Thesis & mechanism
Daily-reset leveraged ETFs compound well in persistent, low-volatility trends and lose to volatility drag in choppy
declines. Volatility is on average lower above a long moving average and higher below it (volatility clustering, forced
deleveraging), so holding 2x exposure only above the average may keep most of the upside and skip much of the damage
(Gayed & Bilello 2016, "Leverage for the long run"). Designed after seeing earlier lab results (0022, 0023, 0025 failed
the vs-SPY gate for earning too little), and with knowledge that US equities, tech especially, rose strongly in the
test years. Treat a pass with that hindsight in mind.

## 2. Symbols, timeframe, benchmark
`symbols` order: SPY, QQQ, MDY, IWM, DIA, XLK, XLF, XLE, SSO, QLD, MVV, UWM, DDM, ROM, UYG, DIG. Daily (1Day).
Benchmark SPY. warmup_bars = 120. Signal -> traded: SPY->SSO, QQQ->QLD, MDY->MVV, IWM->UWM, DIA->DDM, XLK->ROM,
XLF->UYG, XLE->DIG. The first eight are signals only and are never traded. The 2x ETFs are not yet saved.

## 3. Exact rules
- If SPY has no bar at t: do nothing. A pair is evaluated only if both of its symbols have a bar at t, the signal symbol
  has 100 closes up to and including t, and neither the traded symbol has a pending order.
- m = arithmetic mean of the signal symbol's last 100 closes including t; c = its close at t.
- Exit (checked first, every bar): traded symbol held and c < 0.99 * m: sell all at next open.
- Entry: traded symbol not held and c > 1.01 * m: buy at next open. Entry is level-based (no fresh cross needed),
  including on the first call. Between the two bands, keep the current state. Equality with a band does nothing.
- Sizing: 8 slots, one per pair. P = ctx.cash + sum of qty * close_t over positions sold on this bar. S = 0.98 * P
  (2% cash buffer). For each buy: target = 0.98 * ctx.portfolio_value / 8; qty = floor(max(0, min(target, S)) /
  close_t of the traded symbol); then S = S - qty * close_t. qty 0 = no order.
- Ranking (only matters when cash is short): highest c/m - 1 first; tie: traded symbol alphabetical.
- Max positions 8. No stop, no target, no counters, no trims or top-ups. A signal while holding is ignored.

## 4. Parameters
- Average length 100 (conventional but chosen over 200 to get enough trades; arbitrary), band 1% (arbitrary),
  2% buffer (convention). Pair list fixed (arbitrary). Tunable numbers: 2.

## 5. Fills
Next open (default).

## 6. Pre-registered pass bar (fixed now; 38th idea in this lab)
Run build first; stop if it fails. PF = profit factor.
1. Build: PF >= 1.3 and Trades >= 30.
2. Unseen: PF >= 1.2 and NetPnL > 0.
3. slip2: PF >= 1.2.
4. strict and delay1m: PF > 0.8 * build PF.
5. Without best trade, build AND unseen separately: drop the one trades.csv row with the highest (P&L - Fees); PF of the
   remaining rows >= 1.1.
6. vs SPY, build AND unseen separately (stats.json): CAGR > BenchCAGR, OR (|MaxDDPct| <= 0.6 * |BenchMaxDD| AND
   CAGR >= 0.7 * BenchCAGR).
7. EXTRA (leverage risk), build AND unseen separately: MaxDDPct >= -0.45.

Expected: about 20-30 trade rows a year.

## 7. Known risks
- Hindsight: a 2x product on the best decade for US indexes will look good; QLD and ROM may carry the result.
- The eight pairs are highly correlated; independent bets are far fewer than the trade count.
- Whipsaw around the average, and gap crashes from above the average (no stop).
- Leveraged ETF expenses and financing are inside the prices; ROM, DIG, MVV, DDM are thinner than 5 bps assumes.
- Return may come purely from leverage rather than from the filter; the skeptic should compare with always holding.
