# 0091 — Turnaround Tuesday: buy index ETFs after a weak Monday, sell at Tuesday's close

## 1. Thesis & mechanism
Weekend news and retail/advisor selling often hit the Monday open, and index-futures and ETF liquidity providers demand a
discount to hold the inventory into Tuesday; the discount fades as buyers return (folk "Turnaround Tuesday"; related to the
documented Monday-return and weekend-risk-premium literature). Payoff shape: about 2-4% of days invested, one-day hold, no
benchmark exposure drift. Different from 0034 (overnight after weak IBS, any weekday; lost money) and 0013/0018 (multi-day
RSI2 with 200-day filter): the trigger is calendar plus a plain Monday return, and the whole Tuesday session is held.

## 2. Symbols, timeframe, benchmark
`symbols`: SPY, QQQ, IWM, DIA. All saved. Daily. warmup_bars = 3. Benchmark SPY reported; bar is benchmark-matched (gate 6T).

## 3. Exact rules
- For each ETF on a bar t that is a Monday, with the previous SPY bar being the Friday exactly 3 calendar days earlier and the
  ETF having a bar on both: r = close_t / close_(t-1) - 1. Signal: r <= -0.0075 and ETF flat.
- Entry: market-on-close at bar t (at="close"). Justification: the trade is the Monday-close-to-Tuesday-close return; r is
  computable at about 2:50 pm CT with small error near the threshold (same convention as 0034).
- Exit: market-on-close on the next SPY bar, only if that bar is the Tuesday exactly 1 calendar day after t (otherwise exit at the
  next bar's close anyway; max hold 1 bar). Hold is always 1 bar. No stop or target.
- qty = floor(0.98 * ctx.portfolio_value / 4 / close_t). Max positions 4 (one per ETF). Mondays after holidays (previous bar
  not 3 days earlier) are skipped.
- Held ETF is checked for exit every bar (#6). Last-bar artefact: MOC entry on the final bar is a zero-length round trip (#20);
  analyst drops it.

## 4. Parameters
Threshold -0.75% (arbitrary), hold 1 bar (conventional for this effect). Tunable: 1.

## 5. Fills
Market-on-close both ways (entry Monday close, exit Tuesday close), justified above. Same-bar nothing; rows span two bars.

## 6. Pre-registered pass bar (fixed now)
Run build first; stop if it fails. Build 2017-01-01..2022-12-31; unseen 2010-11-01..2016-12-31.
1. Build: PF >= 1.3 and Trades >= 30. 2. Unseen: PF >= 1.2 and NetPnL > 0. 3. slip2: PF >= 1.2.
4. strict and delay1m: PF > 0.8 * build PF (MOC/market only; strict = build; delay1m only evidence).
5. Without best trade, build AND unseen: PF >= 1.1.
6. Default vs-SPY gate REPORTED, not required (2-4% time invested cannot beat SPY's raw return; unreachable by construction).
   Gate 6T replaces it, build AND unseen separately:
   (a) mean net row return (P&L - Fees over entry notional) >= +0.30%;
   (b) it also beats the unconditional baseline: mean Tuesday close-to-close return of the same four ETFs on ALL Tuesdays preceded
       by a Friday-Monday pair (standalone script) + 0.25%;
   (c) mean return per day invested exceeds SPY's mean daily return over all days by >= 0.20% (a day-for-day comparison to
       holding SPY on the same days).
7. Cluster check, build AND unseen: drop SPY/QQQ/IWM/DIA rows that share a Monday (keep only the SPY row); the PF of the one-
   per-Monday set >= 1.2 (the 4 ETFs are one bet, so effective trades are fewer).
Expected: about 12-25 rows a year (3-7 independent Mondays).

## 7. Known risks
- Four ETFs share a Monday: effective sample about 25-40 events in build, so noise dominates; trade-count gate is generous.
- Monday-weakness was concentrated in the 1980s-2000s; documented to fade. Bull market 2010-2021 had positive Tuesdays anyway.
- Costs: 2 fills at 5 bps each per trade is about 10 bps of a ~30 bps edge at best.
- Multiple testing: 86 ideas before this.
