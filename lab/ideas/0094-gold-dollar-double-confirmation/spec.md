# 0094 — Gold held only when gold trends up AND the dollar trends down

## 1. Thesis & mechanism
Gold has no cash flow; its price responds to the opportunity cost of holding it (real rates), dollar strength and central-bank/ETF
flows, which move in multi-month trends. A falling dollar raises the dollar price of gold directly and shifts foreign demand. Requiring
both a gold uptrend and a dollar downtrend removes many false gold uptrends in strong-dollar regimes (2013-2015, 2022) where gold
rallies fail. Payoff shape: single commodity-ETF, long-only, in cash a large fraction of time, low correlation to equities. Different
from 0066 (dollar switch into EEM) and 0061/0082 (oil): asset is GLD, signal is a two-market confirmation.

## 2. Symbols, timeframe, benchmark
Symbols (saved): SPY (calendar + reported benchmark only), GLD (traded), UUP (signal only). Daily. warmup_bars = 105.
UUP launched 2007; both have full history 2010+. Benchmark: SPY reported; fair comparison = GLD buy-and-hold (BHG) over the same
period, because a gold sleeve with idle cash cannot be asked to match SPY's return.

## 3. Exact rules
- Processed bar: SPY, GLD, UUP all have a bar and the last 105 bars have identical dates.
- sG = mean of last 100 GLD closes; sU = mean of last 100 UUP closes (both ending at t).
- Flat, no pending order: ENTER when close_t(GLD) > sG AND close_t(UUP) < sU.
- Held, no pending sell: EXIT (market sell all) when close_t(GLD) < 0.99 × sG OR close_t(UUP) > 1.01 × sU.
- Evaluate every processed bar; orders fill at the next open.
- Sizing: qty = floor(min(0.95 × ctx.portfolio_value, 0.97 × ctx.cash) / close_t(GLD)). One position (max 1). No stop beyond the exit
  rule, no target. Gross never > 100% (#18/#21; GLD gap risk small). Signal while holding: ignored.

## 4. Parameters
Window 100 (conventional), band 1% on the exit (arbitrary), size 95% (conventional). Tunable: 2 (window, band).

## 5. Fills
Next open, both ways.

## 6. Pre-registered pass bar (fixed now)
Build 2017-01-01..2022-12-31; unseen 2010-11-01..2016-12-31.
1. Build: PF >= 1.3 and Trades >= 30. 2. Unseen: PF >= 1.2 and NetPnL > 0. 3. slip2: PF >= 1.2.
4. strict = build; delay1m: PF drops < 20%. 5. Without best trade, build AND unseen: PF >= 1.1.
6G. Default vs-SPY REPORTED; replaced by (build AND unseen): (a) CAGR >= 3%; (b) CAGR/|MaxDDPct| >= max(BHG's of the period, 0.30);
    (c) CAGR >= BHG's CAGR (2010-16 BHG was negative, so this is the key unseen test; 2017-22 BHG ~+7%/yr is the build test);
    (d) positive correlation of daily returns to SPY < 0.35 (reported diversification claim).
Why fair: the strategy holds a non-equity asset; it must beat holding the same asset, at no worse risk per return, and be uncorrelated.
Expected trades: 5-12 a year, so >= 30 in 6 years is NOT assured; the trade gate is not loosened.

## 7. Known risks
- Trade count may fall below 30. Gold's 2011 peak and 2013 collapse dominate the unseen period; build period 2019-2020 gold bull is
  the whole profit (check without-best gate).
- Dollar and gold signals are correlated; the filter may only delay entries. UUP is a futures-based ETF (roll artifacts small).
- 92 ideas before this.
