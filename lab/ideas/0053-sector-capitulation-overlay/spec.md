# 0053 — SPY core, swap into sector/industry ETFs after a high-volume capitulation day

## 1. Thesis & mechanism
A very large down day on very heavy volume in one industry marks investors who must sell (redemptions, margin, risk
limits); their price pressure partly reverses over the following days (Coval & Stafford 2007; Campbell, Grossman, Wang
1993: high-volume declines reverse more). The money is otherwise in SPY, so the strategy is never idle. Related to 0027
(volume premium, either direction) and 0034 (weak close, overnight), but it requires a large DOWN move plus volume and is
funded from SPY rather than cash. DESIGNED AFTER SEEING those results.

## 2. Symbols, timeframe, benchmark
`symbols` order: SPY, XLK, XLF, XLE, XLV, XLI, XLY, XLP, XLU, XLB, SMH, XBI, KRE, XHB, IYT. SPY is core/benchmark and never
a candidate. Daily (1Day). Benchmark SPY. warmup_bars = 65.

## 3. Exact rules
- Act only on bars where SPY has a bar. All orders are market-on-close.
- Signal day is s = the candidate's previous bar (t-1); the candidate must also have a bar at t and at least 62 bars before t.
  - r_s = close_s / close_(s-1) - 1.
  - sd = population standard deviation of the 60 daily returns of the bars s-60 ... s-1 (signal day excluded).
  - avgvol = mean volume of the 50 bars s-50 ... s-1.
  - Signal if r_s <= -2.0 * sd AND volume_s >= 2.0 * avgvol.
- States: CORE (only SPY) and EPISODE.
- First call: if any signal, enter an episode as below; else buy SPY.
- Entry (CORE and at least one signal): n = min(4, number of signals); pick the n with the most negative r_s / sd (tie:
  alphabetical). Sell all SPY. B = 0.998 * ctx.cash. w = 1 / max(n, 2). For each pick: qty = floor(B * w / close_t). If
  n = 1, also buy SPY with qty = floor(B * 0.5 / close_t of SPY).
- Exit: on the 10th SPY bar after the entry bar, sell everything (picks and any SPY), then buy SPY with
  qty = floor(0.998 * ctx.cash / close_t).
- Signals during an episode are ignored; no new entry on the exit bar.
- If a pick has no bar on the exit bar, sell it on its next bar; the SPY buy uses the cash available on the exit bar.
- Max positions 4. No stop or target.

## 4. Parameters
Move threshold 2.0 sd (conventional), volume multiple 2.0 (conventional), hold 10 days (arbitrary), max 4 names
(arbitrary). Lookbacks 60 and 50 (convention). Tunable numbers: 4.

## 5. Fills
Market-on-close with the signal lagged one bar. Justification: full-day volume is only known after the close, so the trade
is made at the NEXT day's close; no look-ahead, and sizing at the fill price means no hidden leverage.

## 6. Pre-registered pass bar (fixed now)
Run build first; stop if it fails. PF = profit factor. "Overlay rows" = rows with symbol other than SPY. "Row return" =
(P&L - Fees) / (Entry Price * Quantity).
1. Build: PF >= 1.3 and Trades >= 30.
2. Unseen: PF >= 1.2 and NetPnL > 0.
3. slip2: PF >= 1.2.
4. strict and delay1m: PF > 0.8 * build PF.
5. Without best trade, build AND unseen separately: drop the one row with the highest (P&L - Fees); PF of the rest >= 1.1.
6. vs SPY, build AND unseen separately (stats.json): CAGR >= BenchCAGR + 0.005 (stricter than default), OR
   (|MaxDDPct| <= 0.6 * |BenchMaxDD| AND CAGR >= 0.7 * BenchCAGR).
Extra (stricter):
7. Overlay rows only: PF >= 1.3 in build, >= 1.2 in unseen and in slip2.
8. Overlay rows: mean row return >= +0.70% in build AND unseen.

Expected: about 20-35 trade rows a year.

## 7. Known risks
- Signals cluster in market-wide sell-offs, where it swaps SPY for higher-beta industries at the wrong time.
- Waiting one day may miss the best part of the rebound.
- Capitulation can be the start of a long industry decline (XLE 2020, KRE).
- ETF volume spikes can be creation/redemption or rebalance noise, not panic.
- Industry list chosen today (mild hindsight). Multiple testing: 48 ideas were tried before this batch of 10.
