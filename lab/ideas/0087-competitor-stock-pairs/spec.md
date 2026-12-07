# 0087 — Competitor stock pairs: market-neutral mean reversion of 10 direct-rival pairs

## 1. Thesis & mechanism
Direct rivals (Visa/Mastercard, Coke/Pepsi, Home Depot/Lowe's) face the same demand, rates and regulation, so the log price
ratio is anchored by fundamentals. Index flows, sector-fund flows and single-name liquidity demand push one name away from
the other for days to weeks; arbitrageurs with limited capital close the gap (Gatev, Goetzmann, Rouwenhorst 2006). Different
from 0035: that tested 6 ETF pairs (EWA/EWC, GLD/SLV, sectors) and failed; single stocks have larger idiosyncratic noise, so
larger spread moves per trade against the same fixed cost. Both legs are today's survivors, so survivorship bias largely
cancels in a long/short pair (known_bugs #12 still stated). Payoff shape: market neutral, low drawdown, not a SPY substitute.

## 2. Symbols, timeframe, benchmark
Pairs (A,B): (V,MA) (KO,PEP) (HD,LOW) (XOM,CVX) (JPM,WFC) (GS,MS) (UPS,FDX) (MRK,PFE) (AMAT,LRCX) (T,VZ).
`symbols` order: SPY, V, MA, KO, PEP, HD, LOW, XOM, CVX, JPM, WFC, GS, MS, UPS, FDX, MRK, PFE, AMAT, LRCX, T, VZ. SPY is a
calendar and benchmark only, never traded. All saved in lab/data/1Day; no download. Daily. warmup_bars = 65. Benchmark SPY
for reporting; the bar in section 6 is benchmark-matched (see gate 6N) because a market-neutral book cannot be judged on
SPY's raw return in a bull market without being unreachable by construction.

## 3. Exact rules
- Act only on bars where SPY has a bar. A pair is processed only if both legs have a bar today, their last 61 bars have
  identical dates, and neither leg has a pending order. Otherwise its counters do not advance.
- x_i = ln(closeA_i / closeB_i) for the last 60 bars ending at t (bar t included, close known). z = (x_t - mean) / population
  sd. sd = 0: skip.
- Entry (pair flat, not blocked): z <= -2: buy A, short B. z >= +2: short A, buy B. Fill next open. age = 0.
- Exit both legs at next open when: (long A and z >= 0) or (short A and z <= 0) [convergence]; OR age >= 30 processed bars
  after entry [time]; OR |z| >= 4 [divergence stop]. Time and divergence exits set the pair blocked; blocked clears on the first
  processed bar with |z| < 2. A cleared pair may re-enter from the next bar. No re-entry on an exit bar.
- Sizing: each leg qty = floor(0.98 * ctx.portfolio_value / 20 / close_t). If either qty is 0, open neither. Short proceeds are
  NOT used to fund longs; long and short notional both count against the 98% cap (reviewer: check known_bugs #18, #21).
- Max 10 pairs (20 positions), one slot per pair; new signals while held are ignored. No stop/target orders, no resizing.
- Reviewer: scan the 20 stocks for |daily return| > 25% (known_bugs #24) and for predecessor history (#32); list for the skeptic.

## 4. Parameters
Window 60 (conventional), entry 2.0 sd (conventional), exit 0 (conventional), max hold 30 (arbitrary), divergence stop 4 sd
(arbitrary). Tunable: 4 (window, entry, max hold, stop). Pair list is judgment by business similarity (arbitrary, chosen today).

## 5. Fills
Next open (default) for all entries and exits.

## 6. Pre-registered pass bar (fixed now; this is idea 87 in the lab)
Run build first; stop if it fails. PF = profit factor. Build = 2017-01-01..2022-12-31; unseen = 2010-11-01..2016-12-31.
1. Build: PF >= 1.3 and Trades >= 30 (rows).
2. Unseen: PF >= 1.2 and NetPnL > 0.
3. slip2 (10 bps per fill): PF >= 1.2.
4. strict and delay1m: PF > 0.8 * build PF. (Market orders only: strict = build, known_bugs #29; only delay1m counts as evidence.)
5. Without best trade, build AND unseen separately: PF of the rest >= 1.1.
6. Default vs-SPY gate is REPORTED but not required (a ~98% gross neutral book earning no cash interest cannot beat SPY's
   raw return in 2017-22 or 2010-16; requiring it would be unreachable by construction). Gate 6N replaces it, build AND unseen
   separately: CAGR >= 3.0% AND CAGR/|MaxDDPct| >= SPY's CAGR/|MaxDD| of that period (build 11.17/33.7 = 0.33; unseen
   13.19/18.6 = 0.71, recomputed from stats.json) AND |correlation of daily equity returns with SPY| <= 0.35.
7. Pair level, build AND unseen: sum (P&L - Fees) of the two legs sharing an Entry Time = one pair trade; PF >= 1.2 and
   mean pair trade >= +0.40% of the pair's gross entry notional (cost is about 0.20% round trip).
Expected: 40-80 pair trades a year (80-160 rows).

## 7. Known risks
- Divergences can be permanent (earnings shock, litigation, merger news); z = 2 often means news, and news persists.
- Borrow fees and short-sale availability are not modelled; leg weights drift after entry (no hedge-ratio update).
- Pair list chosen knowing today's competitive landscape (e.g. AMAT/LRCX, V/MA tracked each other well); hindsight in pair choice.
- Gate 6N is stated by us, not CLAUDE.md default; the orchestrator should log that deviation. Multiple testing: 86 ideas before this.
