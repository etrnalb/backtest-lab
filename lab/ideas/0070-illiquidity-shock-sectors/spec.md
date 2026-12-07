# 0070 — Liquidity-provision premium: hold the 4 sector/industry ETFs whose price impact per dollar traded has risen most

**AMENDMENT 2026-12-05 (pre-test data fix; no results exist):** SMH removed from the list because its Yahoo dollar volume
steps down about 6x at 2011-12-19/20 (HOLDRS trust became the VanEck ETF), which would rank it #1 on every signal from
2011-12 to 2012-08 (known_bugs #26). The list is now 13 sector ETFs: "top 4 of 13", the fallback and the equal-weight
benchmark list use the same 13. Nothing else changed; the pass bar is identical.

## 1. Thesis & mechanism
When liquidity in a group of stocks dries up, holders who must sell move prices further per dollar traded, and buyers who
step in demand a higher expected return (Amihud 2002; cited from memory, not checked). Each month we hold the four sector
or industry ETFs whose recent Amihud ratio (|daily return| / dollar volume) is highest relative to their own past year.
Not in the journal: 0027 bought unusually HIGH volume (attention), 0053 bought one-day capitulation; neither measured price
impact. ETF trading volume is only a proxy for the liquidity of the underlying stocks.

## 2. Symbols, timeframe, benchmark
`symbols` order: SPY, XLK, XLF, XLE, XLV, XLI, XLY, XLP, XLU, XLB, XBI, KRE, XHB, IYT. Daily (1Day). Benchmark SPY.
warmup_bars = 0. The last 13 symbols are "the sector list". Daily bars close at 3:00 pm CT.

## 3. Exact rules
- Act only on "complete bars": bars where all 14 symbols have a bar. Otherwise do nothing and change no state.
- All orders are market-on-close.
- Signal bar: the first complete bar of the test, and every complete bar whose calendar month differs from the previous
  complete bar's month.
- For each sector ETF: take ctx.history(sym, 254). Valid only if it has 254 bars. Drop the current (last) bar, leaving
  253 bars. For each of the last 252 of them: illiq_d = |c_d / c_(d-1) - 1| / (c_d * v_d). A day with v_d = 0 is excluded.
  - L = mean of illiq over the 252 days; require at least 250 usable days.
  - S = mean of illiq over the most recent 21 of those 252 days; require at least 20 usable days.
  - score = S / L. If a requirement fails or L = 0, the ETF is invalid.
- If all 13 are valid: wanted = the 4 with the HIGHEST score; ties go to the earlier symbol in the list. Otherwise:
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
Short window 21 days (conventional), long window 252 days (conventional), 4 holdings (arbitrary), monthly (conventional),
annual reset (conventional), 0.998 buffer (arbitrary). Tunable numbers: 3.

## 5. Fills
Market-on-close with the signal lagged one bar. Justification: no look-ahead (today's volume is not used), and sizing at
the fill price.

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
- List: the 13 sector-list ETFs. Data: lab/data/1Day; delete every row dated after 2022-12-31 before any calculation.
- Periods: build = 2017-01-01..2022-12-31; unseen = 2010-11-01..2016-12-31. Calendar = SPY's dates inside the period.
- Rebalance at the close of the first calendar date of the period and of the first date of each later calendar month.
- An ETF is eligible on a rebalance date if it has a bar that date (no history requirement). An ineligible ETF that is
  already held is not traded and stays at its last close; the others split the remaining equity equally.
- At a rebalance: E = equity marked at that close; target = (E - value of untradeable holdings) / number eligible;
  cost = 0.0005 * sum(|target - current value|) over eligible ETFs; every eligible holding is then set to
  target * (1 - cost / E). Fractional shares, no cash held, no interest. Between rebalances weights drift.
- Start equity 100000 before the initial purchase cost. At the last date deduct 0.0005 of the final holdings value.
- EW CAGR = (E_end / 100000)^(1 / years) - 1, years = (last date - first date).days / 365.25.
- Reference only (the 0063 skeptic's figures were for the 14-ETF list including SMH, so they do not apply exactly; the
  runner must recompute for the 13).

Expected: about 30-40 trade rows a year.

## 7. Known risks
- The ratio rises mostly when volatility rises faster than volume, so this may be a disguised short-term loser / high-vol
  buy (cousin of 0021). The skeptic should compare its picks with the worst 1-month return picks.
- ETF volume is dominated by hedging and trading in the ETF itself, not by liquidity of the holdings.
- Monthly turnover is likely high.
- Check that Yahoo volume is split-adjusted consistently (a break would distort the 252-day mean for a year), and scan
  every symbol for step changes in the 60-day median dollar volume (known_bugs #26).
- The ETF list was chosen today. The first few months of unseen are the SPY fallback.
- Multiple testing: 68 ideas (69 journal rows) were tried before this batch of 6 (74 ids, 75 rows with it).
