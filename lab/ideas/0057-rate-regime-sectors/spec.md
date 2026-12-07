# 0057 — Rate-regime sector rotation: choose sectors by whether Treasury prices have been rising or falling

## 1. Thesis & mechanism
Interest-rate changes feed into sector earnings and valuations with a delay because many investors do not update across
markets quickly (Hong, Torous, Valkanov 2007 on slow diffusion; Conover et al. on monetary regimes). When bonds have been
falling (rates up), banks, energy, industrials and materials should do better; when rising, long-duration growth and
defensives should. The money is always in sectors. HINDSIGHT WARNING: the sector assignment was chosen by an author who
knows what happened in 2022.

## 2. Symbols, timeframe, benchmark
`symbols` order: SPY, IEF (signal only), XLF, XLE, XLI, XLB, XLK, XLV, XLP, XLU. Daily (1Day). Benchmark SPY.
warmup_bars = 65.

## 3. Exact rules
- Act only on bars where all 10 symbols have a bar. All orders are market-on-close.
- Signal bar: the first call of the test, and every SPY bar whose calendar month differs from the previous SPY bar's.
- s = t-1. m = IEF close_s / IEF close_(s-63) - 1.
- Basket RISING_RATES (m < 0): XLF, XLE, XLI, XLB. Basket FALLING_RATES (m >= 0): XLK, XLV, XLP, XLU.
- Trade on a signal bar only if (a) first call, or (b) the wanted basket differs from the held one, or (c) it is the first
  signal bar of a new calendar year (annual re-balance).
- When trading: sell every holding, then buy the four basket ETFs in the order listed, each with target
  0.25 * ctx.portfolio_value measured after the sells; qty = floor(max(0, min(target, 0.998 * ctx.cash)) / close_t).
- Max positions 4. No stop, target or partial resizing. Signals that match the held basket are ignored.

## 4. Parameters
Lookback 63 days (conventional 3 months), threshold 0 (conventional), two baskets of four (arbitrary). Tunable numbers: 1.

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

Expected: about 12-20 trade rows a year.

## 7. Known risks
- Hindsight in the baskets (stated above). A build pass driven by 2022 alone should be rejected by the skeptic.
- The sector/rate relation changes sign between decades.
- Monthly signal flips can whipsaw when m is near zero.
- PF is mostly market drift; gate 6 carries the weight.
- Multiple testing: 48 ideas were tried before this batch of 10.
