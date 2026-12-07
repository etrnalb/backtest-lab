# 0060 — Linked-industry lead-lag: buy the industries whose customer or supplier industry just did best

## 1. Thesis & mechanism
Investors who specialise in one industry are slow to price news that arrives first in an economically linked industry
(Cohen & Frazzini 2008 on customer-supplier links; Menzly & Ozbas 2010 on supplier and customer industries). Each month we
rank seven "follower" ETFs by the past month's return of a linked "leader" ETF, not by their own return. The links below are
an author's judgment, not an input-output table, which is a weakness stated up front.

## 2. Symbols, timeframe, benchmark
`symbols` order: SPY, XLB, IYT, XLI, SMH, XLE, XLK, XBI, XHB, XLY, XLF, XLV. Daily (1Day). Benchmark SPY. warmup_bars = 0.

Pairs, in this fixed order (follower <- leader):
1. XLB <- XHB (builders buy materials)
2. IYT <- XLY (consumer goods demand drives freight)
3. XLI <- XLE (energy capital spending orders equipment)
4. SMH <- XLK (technology firms buy chips)
5. XLE <- IYT (transport is a fuel customer)
6. XLK <- XLF (financial firms are large technology buyers)
7. XBI <- XLV (health-care firms buy and partner with biotech)

XHB, XLY, XLF and XLV are signal-only. IYT, XLE and XLK are both leaders and followers.

## 3. Exact rules
- Act only on "complete bars": bars where all 12 symbols have a bar. Otherwise do nothing and change no state.
- All orders are market-on-close.
- Signal bar: the first complete bar of the test, and every complete bar whose calendar month differs from the previous
  complete bar's month.
- For a leader L: c = ctx.closes(L, 23). Valid only if len(c) = 23. score = c[-2] / c[0] - 1 (21-day return ending the
  previous bar).
- If all seven scores are valid: wanted = the 3 followers with the highest leader score (sign ignored). Ties: earlier pair
  in the list wins. If any score is invalid: wanted = {SPY}.
- Full reset when it is the first signal bar of the test, or the first signal bar of a calendar year: sell every holding,
  then buy every wanted symbol.
- Other signal bars: sell all of each held symbol not in wanted; keep held symbols that are in wanted (no resizing); then buy
  each wanted symbol not held.
- Buy quantity (used for every buy, including the first call and the SPY fallback): after all sells on that bar,
  B = 0.998 * ctx.cash / (number of symbols to buy on this bar), measured once; qty = floor(B / close_t of that symbol).
  Buy in pair order. Skip a symbol if qty = 0. If nothing is to be bought, leftover cash stays.
- Max positions 3 (1 in the SPY fallback). No stop or target.

## 4. Parameters
Lookback 21 days (conventional), 3 holdings (arbitrary), the pair list (arbitrary), annual reset (conventional).
Tunable numbers: 2.

## 5. Fills
Market-on-close with the signal lagged one bar. Justification: no look-ahead, and sizing at the fill price.

## 6. Pre-registered pass bar (fixed now)
Run build first; stop if it fails. PF = profit factor.
1. Build: PF >= 1.3 and Trades >= 30.
2. Unseen: PF >= 1.2, NetPnL > 0 and Trades >= 30.
3. slip2: PF >= 1.2.
4. strict and delay1m: PF > 0.8 * build PF.
5. Without best trade, build AND unseen separately: drop the one row with the highest (P&L - Fees); PF of the rest >= 1.1.
6. vs SPY, build AND unseen separately (stats.json): CAGR >= BenchCAGR + 0.005 (stricter than default), OR
   (|MaxDDPct| <= 0.6 * |BenchMaxDD| AND CAGR >= 0.7 * BenchCAGR).
No other extra gate.

Expected: about 20-28 trade rows a year.

## 7. Known risks
- The links were chosen today by judgment, knowing which industries did well.
- Industry-level lead-lag is much weaker than the firm-level effect and may be arbitraged.
- Three concentrated sectors can fall more than SPY. PF of an always-invested rotation is mostly market drift; gate 6 matters.
- Cousin of rotation ideas 0020/0026/0058 in form; the ranking signal (another industry's return) is new.
- SMH sits inside XLK and XBI inside the health-care theme, so some "links" are partly the same stocks.
- Multiple testing: 58 ideas were tried before this batch of 10 (68 with it).
