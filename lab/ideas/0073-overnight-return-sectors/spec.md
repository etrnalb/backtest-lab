# 0073 — Overnight clientele: hold the 4 sector/industry ETFs with the largest 12-month close-to-open return

## 1. Thesis & mechanism
Different investor groups trade at the open and during the day, and their demand persists: the overnight part of an asset's
return tends to keep going overnight (Lou, Polk & Skouras 2019, "A tug of war"; cited from memory, not checked). Each month
we hold the four sector or industry ETFs whose overnight returns over the past year were highest. This is the other half of
0058 (which ranked by open-to-close return and trailed SPY) and was DESIGNED AFTER SEEING 0058's result. The paper also
finds the daytime part tends to offset, so close-to-close holding may earn nothing extra.

## 2. Symbols, timeframe, benchmark
`symbols` order: SPY, XLK, XLF, XLE, XLV, XLI, XLY, XLP, XLU, XLB, SMH, XBI, KRE, XHB, IYT. Daily (1Day). Benchmark SPY.
warmup_bars = 0. The last 14 symbols are "the sector list". Daily bars close at 3:00 pm CT.

## 3. Exact rules
- Act only on "complete bars": bars where all 15 symbols have a bar. Otherwise do nothing and change no state.
- All orders are market-on-close.
- Signal bar: the first complete bar of the test, and every complete bar whose calendar month differs from the previous
  complete bar's month.
- For each sector ETF: take ctx.history(sym, 254). Valid only if it has 254 bars. Drop the current (last) bar, leaving
  253 bars. score = sum over the last 252 of them of ln(o_d / c_(d-1)). Invalid if any price used is <= 0.
- If all 14 are valid: wanted = the 4 with the HIGHEST score; ties go to the earlier symbol in the list. Otherwise:
  wanted = {SPY}.
- Full reset on the first signal bar of the test and the first signal bar of each calendar year: sell every holding, then
  buy every wanted symbol.
- Other signal bars: sell all of each held symbol not in wanted; keep held wanted symbols (no resizing); buy wanted symbols
  not held.
- Buy quantity (every buy, including the first call and the SPY fallback): after all sells on that bar,
  B = 0.998 * ctx.cash / (number of symbols to buy on this bar), measured once before the first buy;
  qty = floor(B / close of the current bar). Buy in rank order (highest score first). Skip if qty = 0.
- A signal for a symbol already held does nothing. Max positions 4 (1 in the fallback). No stop or target.

## 4. Parameters
Lookback 252 days (conventional), 4 holdings (arbitrary), monthly (conventional), annual reset (conventional), 0.998
buffer (arbitrary). Tunable numbers: 2.

## 5. Fills
Market-on-close with the signal lagged one bar. Justification: no look-ahead, and sizing at the fill price. Positions are
held close-to-close (not traded in and out each night; daily round trips would be destroyed by costs).

## 6. Pre-registered pass bar (fixed now)
Run build first; stop if it fails. PF = profit factor.
1. Build: PF >= 1.3 and Trades >= 30.
2. Unseen: PF >= 1.2, NetPnL > 0 and Trades >= 30.
3. slip2: PF >= 1.2.
4. strict and delay1m: PF > 0.8 * build PF.
5. Without best trade, build AND unseen separately: drop the one row with the highest (P&L - Fees); PF of the rest >= 1.1.
6. vs SPY, build AND unseen separately (stats.json): CAGR >= BenchCAGR + 0.005, OR
   (|MaxDDPct| <= 0.6 * |BenchMaxDD| AND CAGR >= 0.7 * BenchCAGR).
7. vs the same list with no rule, build AND unseen separately: strategy CAGR >= EW CAGR + 0.005. No drawdown alternative.

**How EW is computed (fixed now; a standalone script, not the engine):**
- List: the 14 sector-list ETFs. Data: lab/data/1Day; delete every row dated after 2022-12-31 before any calculation.
- Periods: build = 2017-01-01..2022-12-31; unseen = 2010-11-01..2016-12-31. Calendar = SPY's dates inside the period.
- Rebalance at the close of the first calendar date of the period and of the first date of each later calendar month.
- An ETF is eligible on a rebalance date if it has a bar that date (no history requirement). An ineligible ETF that is
  already held is not traded and stays at its last close; the others split the remaining equity equally.
- At a rebalance: E = equity marked at that close; target = (E - value of untradeable holdings) / number eligible;
  cost = 0.0005 * sum(|target - current value|) over eligible ETFs; every eligible holding is then set to
  target * (1 - cost / E). Fractional shares, no cash held, no interest. Between rebalances weights drift.
- Start equity 100000 before the initial purchase cost. At the last date deduct 0.0005 of the final holdings value.
- EW CAGR = (E_end / 100000)^(1 / years) - 1, years = (last date - first date).days / 365.25.
- Reference only (the 0063 skeptic's own figures, which the runner must recompute): about 11.3% build, 14.3% unseen.

Expected: about 15-25 trade rows a year.

## 7. Known risks
- Published mainly for single stocks; the daytime offset may cancel the whole effect.
- Yahoo opening prices can be stale or wrong, especially for thinner ETFs early in the sample. Reviewer: scan for
  |o_d / c_(d-1) - 1| > 15% and confirm each is real.
- Overnight return may simply proxy for recent winners with high beta (momentum cousin of 0026/0058).
- The ETF list was chosen today. The first few months of unseen are the SPY fallback.
- Multiple testing: 68 ideas (69 journal rows) were tried before this batch of 6 (74 ids, 75 rows with it).
