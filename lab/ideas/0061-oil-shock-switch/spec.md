# 0061 — Oil-shock timing: SSO after oil fell over the past month, IEF after it rose

## 1. Thesis & mechanism
Driesprong, Jacobsen and Maat (2008, "Striking oil") find that a rise in oil prices predicts lower stock-market returns the
following weeks, because investors underreact to the cost and rate effects of oil news. We hold 2x stocks when the past
month's oil return was zero or negative and intermediate Treasuries when it was positive, so average equity exposure is near
1x and the signal has to do the work. The paper's sample ends long before our tests. The relation can flip sign when oil
moves on demand rather than supply (2020).

## 2. Symbols, timeframe, benchmark
`symbols` order: SPY (calendar and benchmark, never traded), SSO, IEF, USO (signal only). Daily (1Day). Benchmark SPY.
warmup_bars = 0. USO is not yet in lab/data and must be downloaded.

## 3. Exact rules
- Act only on "complete bars": bars where all 4 symbols have a bar. Otherwise do nothing and change no state.
- All orders are market-on-close.
- Signal bar: the first complete bar of the test, and every complete bar whose ISO (year, week) differs from the previous
  complete bar's.
- c = ctx.closes("USO", 23). If len(c) = 23: m = c[-2] / c[0] - 1 (21-day return ending the previous bar).
  wanted = IEF if m > 0, else SSO (m = 0 gives SSO). If len(c) < 23: wanted = SPY (fallback; SPY is then traded).
- On a signal bar, if wanted differs from the held symbol (or nothing is held): sell all of the held symbol, then buy
  qty = floor(0.998 * ctx.cash / close_t of wanted), measured after the sell. Skip if qty = 0.
- If wanted is already held, do nothing (no resizing). No action between signal bars.
- Max positions 1. No stop, target or ranking.

## 4. Parameters
Lookback 21 days (conventional), threshold 0 (conventional), weekly check (conventional), 2x via SSO and IEF as the
off asset (arbitrary). Tunable numbers: 2.

## 5. Fills
Market-on-close with the signal lagged one bar. Justification: no look-ahead, and sizing at the fill price.

## 6. Pre-registered pass bar (fixed now)
Run build first; stop if it fails. PF = profit factor.
1. Build: PF >= 1.3 and Trades >= 30.
2. Unseen: PF >= 1.2, NetPnL > 0 and Trades >= 30.
3. slip2: PF >= 1.2.
4. strict and delay1m: PF > 0.8 * build PF.
5. Without best trade, build AND unseen separately: drop the one row with the highest (P&L - Fees); PF of the rest >= 1.1.
6. vs SPY, build AND unseen separately (stats.json): CAGR >= BenchCAGR + 0.010 (stricter than default), OR
   (|MaxDDPct| <= 0.6 * |BenchMaxDD| AND CAGR >= 0.7 * BenchCAGR).
Extra (stricter):
7. MaxDDPct >= -0.45 in build AND unseen.

Expected: about 10-16 switches a year.

## 7. Known risks
- 2x stocks through March 2020 (oil was collapsing) can break the drawdown gate.
- IEF in 2022 (oil rising, bonds falling) loses on both legs; the author knows both episodes.
- USO is a futures fund that changed its holdings rules and had a reverse split in 2020; check for adjustment errors.
- Different from 0057 (sectors by bond trend) and 0022/0028 (credit and utilities gates): the signal is oil.
- Multiple testing: 58 ideas were tried before this batch of 10 (68 with it).
