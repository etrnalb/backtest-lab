# 0065 — Large caps lead small caps: hold UWM (2x small caps) for a week after the S&P 500 rose

## 1. Thesis & mechanism
Market-wide news is priced first in large, heavily traded stocks and only later in small ones (Lo & MacKinlay 1990; Hou 2007).
If SPY rose over the past week we hold 2x small caps for the next week, otherwise cash. Average exposure is near 1x. The
effect was found in data decades old and is probably largely gone in ETFs; this tests whether anything is left.

## 2. Symbols, timeframe, benchmark
`symbols` order: SPY (signal and benchmark, never traded), UWM. Daily (1Day). Benchmark SPY. warmup_bars = 0.

## 3. Exact rules
- Act only on "complete bars": bars where both symbols have a bar. Otherwise do nothing and change no state.
- All orders are market-on-close.
- Signal bar: the first complete bar of the test, and every complete bar whose ISO (year, week) differs from the previous
  complete bar's.
- c = ctx.closes("SPY", 7). If len(c) < 7: wanted = cash. Else m = c[-2] / c[0] - 1 (5-day return ending the previous bar);
  wanted = UWM if m > 0, else cash (m = 0 gives cash).
- If wanted = UWM and UWM is not held: buy qty = floor(0.998 * ctx.cash / UWM close_t). Skip if qty = 0.
- If wanted = cash and UWM is held: sell all UWM.
- Otherwise do nothing (no resizing). No action between signal bars. Max positions 1. No stop, target or ranking.

## 4. Parameters
Lookback 5 days (conventional), threshold 0 (conventional), weekly (conventional), 2x via UWM (arbitrary). Tunable numbers: 2.

## 5. Fills
Market-on-close with the signal lagged one bar. Justification: no look-ahead, and sizing at the fill price. The one-bar lag
may remove part of the effect; that is accepted.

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

Expected: about 15-25 round trips a year.

## 7. Known risks
- Old effect, likely arbitraged; the weekly signal is close to a coin flip.
- 2x small caps in a bad week (2020) can break the drawdown gate.
- Costs: about 20 round trips a year at 10 bps each.
- Different from 0033 (US-to-country next-day fade): weekly, continuation, size segment.
- Multiple testing: 58 ideas were tried before this batch of 10 (68 with it).
