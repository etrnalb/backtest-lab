# 0106 paper: Opening Range Breakout on "Stocks in Play"

**Citation:** Zarattini, C., Barbon, A., Aziz, A. (2024). "A Profitable Day Trading Strategy For The U.S. Equity Market."
SSRN 4729284 (doi 10.2139/ssrn.4729284).

## Reading status
Verified against the full paper text (extracted with `mutool` by the orchestrator after the subagent could not open the PDF;
the earlier draft of this file relied on memory and is superseded by this section).

## Sample and universe (verified)
More than 7,000 US stocks including delisted names (CRSP-sourced daily data, stated to be free of survivorship bias), 1 Jan 2016
to 31 Dec 2023, 5-minute bars. Also compares 15-, 30- and 60-minute opening ranges and lists the 25 best and worst stocks.

## Rule tested (verified)
- Opening range = first 5-minute bar. Long if it closes up (buy stop at its high), short if it closes down (sell stop at its low).
- Base filters: opening price > $5; 14-day average volume >= 1,000,000 shares; 14-day ATR > $0.50.
- "Stocks in Play": relative volume in the first 5 minutes >= 100% (vs the average of previous days); trade the top 20 by relative volume.
- Stop at 10% of the 14-day ATR from the executed entry; exit at the 4:00 pm ET close if not stopped.
- Sizing: 1% of capital at risk per trade if the stop is hit; leverage capped at 4x. Start capital $25,000; commission $0.0035 per share.

## Headline results (verified, abstract)
Top-20 Stocks-in-Play portfolio: total net performance over 1,600%, Sharpe ratio 2.81, annualized alpha 36%, versus 198% total return
for passive S&P 500 over the same period. t-statistics and drawdown figures are in the body of the paper and were not extracted here.

## Data it needs
5-minute bars for the whole US stock universe including delisted names, daily relative-volume ranking across thousands of
stocks, ATR per stock, short selling with borrow, up to 4x intraday leverage.

## Replicability verdict: NOT REPLICABLE
- Universe: thousands of stocks including delisted ones; our lab has a short hand-picked list of survivors (known_bugs #12),
  so a Stocks-in-Play ranking cannot be built honestly. A top-20 pick from a survivor list would be a different strategy.
- Intraday data: Alpaca 5-minute bars are only fetched for symbols we choose; no bulk universe download exists.
- Leverage and shorting: the portfolio is long-short (about half the trades are short) with up to 4x leverage; the engine does not model margin, borrow or leverage limits for this use.
- Survivorship: the paper's universe includes delisted stocks (CRSP); ours cannot, so the Stocks-in-Play ranking cannot be reproduced.
- Sample 2016 to 2023 overlaps the 2023+ holdout vault, so a faithful sample cannot be used without breaking the vault.
- Approximating it with ORB on SPY/QQQ (no Stocks-in-Play filter) would be a different idea, not a replication; it also sits
  near rejected intraday ideas 0043, 0079 and 0084 where costs killed the edge.
No spec.md written. Journal row to be added with status `info`, stage `not replicable`.
