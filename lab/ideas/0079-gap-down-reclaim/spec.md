# 0079 — Gap-down reclaim: buy an index ETF that gaps down 0.5% and then closes its first half hour higher; exit at the close

## 1. Thesis & mechanism
Overnight gaps in index ETFs come from thin pre-market trading and news digestion. When the gap is down at least 0.5% but
the first 30 minutes of regular trading close above their own open, sellers who needed to exit at the open have finished and
dip buyers are absorbing the flow. The confirmation (first bar up) separates a stabilising gap from a gap that is trending
down. The bounce is held to the close only, no overnight risk. Related to 0001 (levels) and 0034 (overnight reversal) only
in spirit: here the entry is 30 minutes after the open with a confirmation bar, intraday data, and no overnight position.
Intraday strategies pay 10 bps round trip at the default 5 bps per fill, so the edge must exceed that.

## 2. Symbols, timeframe, benchmark
`symbols` order: SPY, QQQ, IWM, DIA. 30-minute bars (timeframe "30Min", saved in lab/data/30Min; Alpaca, from 2016).
Benchmark SPY. warmup_bars = 400. Bar labels are START times in Central Time: the 08:30 bar closes 09:00; the 14:30 bar closes
15:00. The data may contain pre-market and after-hours bars; only the labels named below trigger anything.

## 3. Exact rules
- Early-close date = a weekday July 3, a weekday December 24, or the day after the fourth Thursday of November. No entries on
  those dates.
- Previous regular close C0 of a symbol: the close of the latest bar in ctx.history(sym, 400) dated before today that is
  labelled 14:30 on a non-early-close date, or labelled 11:30 on an early-close date. None = skip.
- Entry, per symbol: only on a bar labelled 08:30 on a non-early-close date, if the symbol has that bar, holds nothing and has
  no pending order. G = open of this bar / C0 - 1. If G <= -0.005 AND close of this bar > open of this bar: buy at next open
  (the 09:00 bar's open).
- Exit: on the bar labelled 14:30, close any position at that bar's close (at="close"). Safety: if a position exists on any bar
  dated after its entry date, close it at that bar's close.
- Sizing: qty = floor(0.23 * ctx.portfolio_value / close of the signal bar), value read once per bar. Max 4 positions.
- No stop or target; no shorts.

## 4. Parameters
Gap threshold -0.5% (arbitrary), confirmation = first bar closes up (conventional), exit at the close (conventional).
Tunable numbers: 1.

## 5. Fills
Entry: next open (default). Exit: market-on-close of the 14:30 bar; fixed by the clock.

## 6. Pre-registered pass bar (fixed now)
Intraday periods: build 2019-2022, unseen 2016-03 to 2018. Run build first; stop if it fails. PF = profit factor.
1. Build: PF >= 1.3 and Trades >= 30.
2. Unseen: PF >= 1.2 and NetPnL > 0.
3. slip2: PF >= 1.2.
4. strict and delay1m: PF > 0.8 * build PF.
5. Without best trade, build AND unseen separately: PF of the rest >= 1.1.
6. vs SPY, build AND unseen separately: CAGR > BenchCAGR, OR (|MaxDDPct| <= 0.6 * |BenchMaxDD| AND CAGR >= 0.7 * BenchCAGR).
7. EXTRA, build AND unseen: mean over trades.csv rows of (Exit/Entry - 1) >= 0.0010.

Expected: 8-25 trade rows a year (the gap condition is rare in calm years). Gate 6 will probably fail (small exposure);
state it plainly in the verdict.

## 7. Known risks
- Gate 6 and costs. Trade count may be below 30 in calm years (2017-2019 unseen).
- Gap-down days cluster in crashes (March 2020, 2022): a first-bar green close is a weak filter in a downtrend.
- Data gaps in the Alpaca free feed; check bars exist for the 08:30 and 09:00 labels.
- Multiple testing: 74 ideas (75 journal rows) were tried before this batch of 12.
