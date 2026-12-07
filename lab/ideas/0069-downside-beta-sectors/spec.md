# 0069 — Downside-beta premium: hold the 4 sector/industry ETFs that fall hardest on bad market days relative to their normal beta

## 1. Thesis & mechanism
Loss-averse investors dislike assets that co-move more with the market when it is falling than they do on average, and
demand a premium to hold them (Ang, Chen & Xing 2006; cited from memory, not checked). Each month we hold the four sector
or industry ETFs with the highest "relative downside beta" (downside beta minus ordinary beta) over the past year.
Related to 0063 (low skew, rejected by the skeptic) on the same ETF list: this is a different statistic (co-movement with
SPY on down days, not the ETF's own return shape), but both are "paid for crash risk" stories, so they are correlated tries.
The published return link is strongest contemporaneously and weak as a forecast.

## 2. Symbols, timeframe, benchmark
`symbols` order: SPY, XLK, XLF, XLE, XLV, XLI, XLY, XLP, XLU, XLB, SMH, XBI, KRE, XHB, IYT. Daily (1Day). Benchmark SPY.
warmup_bars = 0. The last 14 symbols are "the sector list". Daily bars close at 3:00 pm CT.

## 3. Exact rules
- Act only on "complete bars": bars where all 15 symbols have a bar. Otherwise do nothing and change no state.
- All orders are market-on-close.
- Signal bar: the first complete bar of the test, and every complete bar whose calendar month differs from the previous
  complete bar's month.
- For each sector ETF: take its last 254 bars (ctx.history(sym, 254)) and SPY's last 254 bars. Valid only if both have
  254 bars and their dates are identical, element by element. Drop the current (last) bar of both. From the 253 remaining
  closes compute 252 simple returns r_i (ETF) and s_i (SPY).
  - beta = sum((r - mean(r)) * (s - mean(s))) / sum((s - mean(s))^2), over all 252 days.
  - Down days D = days with s_i < mean(s) (mean over all 252 days).
  - beta_down = sum((r - mean_D(r)) * (s - mean_D(s))) / sum((s - mean_D(s))^2), over days in D, with mean_D taken over D.
  - rdb = beta_down - beta.
- If all 14 are valid: wanted = the 4 with the HIGHEST rdb; ties go to the earlier symbol in the list. Otherwise:
  wanted = {SPY}.
- Full reset on the first signal bar of the test and the first signal bar of each calendar year: sell every holding, then
  buy every wanted symbol.
- Other signal bars: sell all of each held symbol not in wanted; keep held wanted symbols (no resizing); buy wanted symbols
  not held.
- Buy quantity (every buy, including the first call and the SPY fallback): after all sells on that bar,
  B = 0.998 * ctx.cash / (number of symbols to buy on this bar), measured once before the first buy;
  qty = floor(B / close of the current bar). Buy in rank order (highest rdb first). Skip if qty = 0.
- A signal for a symbol already held does nothing (no adds, no trims). Max positions 4 (1 in the fallback). No stop or target.

## 4. Parameters
Lookback 252 days (conventional); "down day" = below the window mean (conventional, from the paper); 4 holdings (arbitrary,
same as 0063); monthly (conventional); annual reset (conventional); 0.998 buffer (arbitrary). Tunable numbers: 2.

## 5. Fills
Market-on-close with the signal lagged one bar (it uses nothing from the current bar except the sizing price).
Justification: no look-ahead, and sizing at the fill price.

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

Expected: about 20-30 trade rows a year.

## 7. Known risks
- Correlated with 0063 and likely to pick high-beta industry funds (semis, biotech, homebuilders, banks).
- Sector indexes average away much of the stock-level asymmetry.
- The ETF list was chosen today (hindsight on strong industries); gate 7 controls for the list, not for correlated picks.
- A few days (March 2020, August 2011) dominate downside beta for a year.
- The first few months of unseen are the SPY fallback.
- PF of an always-invested rotation is mostly market drift; gates 6 and 7 matter.
- Multiple testing: 68 ideas (69 journal rows) were tried before this batch of 6 (74 ids, 75 rows with it). After this many
  tries the best of them can look like a t-statistic of about 2.4 from noise alone; the skeptic should hold the excess over
  EW to that standard.
