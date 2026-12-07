# 0058 — Own the sector/industry ETFs with the strongest 12-month open-to-close return

## 1. Thesis & mechanism
Overnight and daytime trading are done by different clienteles; institutions trade mostly during the session, and each
component of return tends to persist (Lou, Polk, Skouras 2019, "A tug of war"). Ranking only on the open-to-close part may
pick up where institutional money is accumulating, with retail-driven overnight gaps stripped out. The paper studies
single stocks and component returns, so applying it to ETF total returns is an extrapolation. Different signal from 0020
and 0026 (total return and 52-week high), though still a relative-strength family member.

## 2. Symbols, timeframe, benchmark
`symbols` order: SPY, XLK, XLF, XLE, XLV, XLI, XLY, XLP, XLU, XLB, SMH, XBI, KRE, XHB, IYT. SPY is the holding before
ranking is possible and the benchmark; it is never a candidate. Daily (1Day). Benchmark SPY. warmup_bars = 0.

## 3. Exact rules
- Act only on bars where SPY has a bar. All orders are market-on-close, only for symbols with a bar at t.
- Signal bar: the first call of the test, and every SPY bar whose calendar month differs from the previous SPY bar's.
- Eligible: candidate has a bar at t and at least 252 bars before t.
- Score = product over the 252 bars ending at s = t-1 of (close / open), minus 1. Rank highest first; tie: alphabetical.
- If fewer than 10 are eligible: hold SPY (buy it if nothing is held) and stop. This SPY buy is the whole account, not one
  slot: qty = floor(0.998 * ctx.cash / close_t). The 25% target in "Each buy" below applies to ETF buys only.
- Otherwise: sell SPY if held. Sell each held ETF whose rank is 7 or worse, or that is not eligible. Then fill free slots
  (4 minus ETFs still held) with the best-ranked ETFs not held.
- Each buy: target = 0.25 * ctx.portfolio_value; qty = floor(max(0, min(target, 0.998 * ctx.cash)) / close_t). Buy in rank
  order; qty 0 = no order.
- A held ETF ranked 1-6 is untouched (no top-up or trim). A held ETF with no bar at t is kept.
- A symbol sold on this bar is not rebought on this bar. Max positions 4. No stop or target.

Note 2026-12-05 (pre-test clarification): the size of the SPY buy in the "fewer than 10 eligible" branch was ambiguous
(coder_questions.md). It is settled from the original intent in section 2 (SPY is the holding before ranking is possible).
No strategy.py and no 0058 results existed at the time. No other rule and no part of the pass bar changed.

## 4. Parameters
Lookback 252 (conventional), hold 4 (arbitrary), keep-rank 6 (arbitrary), monthly (conventional). Tunable numbers: 3.

## 5. Fills
Market-on-close with the signal lagged one bar. Justification: no look-ahead, sizing at the fill price, no cash drag.

## 6. Pre-registered pass bar (fixed now)
Run build first; stop if it fails. PF = profit factor.
1. Build: PF >= 1.3 and Trades >= 30.
2. Unseen: PF >= 1.2 and NetPnL > 0.
3. slip2: PF >= 1.2.
4. strict and delay1m: PF > 0.8 * build PF.
5. Without best trade, build AND unseen separately: drop the one row with the highest (P&L - Fees); PF of the rest >= 1.1.
6. vs SPY, build AND unseen separately (stats.json): CAGR >= BenchCAGR + 0.005 (stricter than default), OR
   (|MaxDDPct| <= 0.6 * |BenchMaxDD| AND CAGR >= 0.7 * BenchCAGR).
No other extra gate.

Expected: about 10-25 trade rows a year.

## 7. Known risks
- Yahoo opening prices can be stale or noisy, especially for thinner ETFs; this signal depends on them.
- May simply reproduce ordinary momentum; the skeptic should compare with ranking on total return.
- Fully invested in equities, so it must beat SPY's return outright.
- ETF list chosen today (SMH, XBI known winners).
- Multiple testing: 48 ideas were tried before this batch of 10.
