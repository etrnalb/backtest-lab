# 0033 — Country-ETF overreaction to US moves, hedged with SPY (1-day hold)

## 1. Thesis & mechanism
Asian and European ETFs trade in New York while their home markets are closed, so US traders price them mainly off the
S&P: on big US days they overshoot what the home market then does (Levy & Lieberman 2013, "Overreaction of country ETFs
to US market returns"). Fade the move for one day and remove market exposure with an opposite SPY position. Designed
after seeing earlier lab results (dip-buying family 0013/0018; this is two-sided and market-neutral).

## 2. Symbols, timeframe, benchmark
`symbols` order: SPY, EWJ, EWG, EWU, EWA, EWH, EWY, EWT. EWJ and SPY are saved; the other six are not yet saved.
Daily (1Day). Benchmark SPY. warmup_bars = 5.

## 3. Exact rules
- If SPY has no bar at t: do nothing.
- Exit first: every position held at the start of this call is closed at this bar's close (at="close"). A held symbol
  with no bar at t is closed at the first later bar where it and SPY both have a bar.
- Entry (same bar, only if all positions are now zero): s = SPY close_t / close_(t-1) - 1. Act only if |s| >= 0.01.
- Eligible countries: those with a bar at t and at least 2 bars. If none, do nothing.
- For each: n = floor(0.07 * ctx.portfolio_value / close_t), read once before placing entry orders. H = floor(sum of
  n * close_t over the eligible countries / SPY close_t).
- s <= -0.01: buy n of each country, sell short H of SPY. s >= +0.01: sell short n of each country, buy H of SPY. All at
  this bar's close.
- Gross exposure at entry is at most 98% (2% buffer). Max 8 positions. No ranking, stop or target. Consecutive signals
  mean close then reopen at the same close.

## 4. Parameters
- SPY move threshold 1% (conventional), 7% per country (arbitrary), hold 1 day (conventional). Tunable numbers: 3.

## 5. Fills
Market-on-close for entry and exit. Justification: the only trigger is whether SPY moved 1% on the day, known within a
few basis points a few minutes before the close (order by about 2:50 pm CT), and the effect is a close-to-close effect.
Days near the threshold could differ live.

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
7. EXTRA (package level), build AND unseen separately: sum (P&L - Fees) over rows sharing an Entry Time = one package;
   PF of packages >= 1.2.

Expected: about 20-60 signal days a year, about 200-400 trade rows a year.

## 7. Known risks
- Weak chance against gate 6: a hedged, mostly-flat book earns little and cash pays nothing.
- 20 bps round trip per leg pair against a small edge.
- Borrow fees and short availability are not modelled.
- Effect published; may be gone.
