# 0038 — Treasury month-end (long TLT and IEF for the last four weekdays of each month)

## 1. Thesis & mechanism
Bond indexes add newly issued bonds and drop short ones at month-end, lengthening duration; index trackers and
liability-matching investors must buy long Treasuries around that close, which pushes prices up in the final days
(Hartley & Schwarz 2019, "Predictable end-of-month Treasury returns"). Designed after seeing earlier lab results: 0024
bought IEF near month-end only when stocks had beaten bonds, from an equity core; this is an unconditional bond-flow
test from cash.

## 2. Symbols, timeframe, benchmark
`symbols` order: SPY, TLT, IEF. SPY = calendar/benchmark only. All saved. Daily (1Day). Benchmark SPY. warmup_bars = 5.

## 3. Exact rules
- R(t) = number of Monday-to-Friday dates strictly after t's date within the same calendar month (holidays not removed).
- prev = the previous SPY bar. "Entry bar" = R(t) <= 4 AND (prev is in another month OR R(prev) > 4).
- If SPY, TLT or IEF has no bar at t: do nothing.
- Exit first: if held and (R(t) == 0 OR t's month differs from the entry month): sell all at this bar's close. (The second
  condition covers a month whose last weekday is a holiday.)
- Entry: if t is an entry bar, nothing is held and nothing was sold on this bar: buy TLT and IEF at this bar's close.
  qty = floor(0.49 * ctx.portfolio_value / close_t) each, portfolio value read once (2% buffer).
- Max positions 2. No ranking, stop or target. Nothing else.

## 4. Parameters
- 4 weekdays before month-end (conventional "last few days"), 49% each (structural). Tunable numbers: 1.

## 5. Fills
Market-on-close for entry and exit. Justification: the signal is the calendar only, known in advance, and index
rebalancing happens at the closing price.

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
7. EXTRA (more than carry), build AND unseen separately: arithmetic mean over trades.csv rows of
   (Exit Price / Entry Price - 1) >= 0.0015.

Expected: 24 trade rows a year (12 independent events).

## 7. Known risks
- Almost certain to fail gate 6: a few percent a year at most against SPY's 11-13%. Tests whether the flow edge exists.
- TLT and IEF are one bet, not two.
- Adjusted prices include monthly distributions that go ex near the start of the month.
- Known effect; others may trade ahead of it.
