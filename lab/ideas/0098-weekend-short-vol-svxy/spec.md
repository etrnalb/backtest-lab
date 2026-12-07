# 0098 — Weekend volatility decay: hold SVXY from Friday close to the next processed close

## 1. Thesis & mechanism
VIX futures prices embed time decay (contango roll-down) that accrues by calendar day, while implied volatility is marked by trading days;
weekends therefore transfer calendar-day theta to short-volatility holders without matching realised variance (markets are closed), and
hedgers de-risk into the weekend pricing it in on Friday. A short-volatility ETF (SVXY) should earn more over Friday-close to Monday-close
than over an ordinary one-day hold. Payoff shape: small exposure, very frequent trades (~50 a year), negative skew (volatility spikes on a
Monday: Feb 5 2018 SVXY fell more than 80%). Related to 0030/0054 (VIXY/SVXY timing) but a pure calendar mechanism.

## 2. Symbols, timeframe, benchmark
Symbols (saved): SPY (calendar + reported benchmark only), SVXY (traded). SVXY has bars from 2011-10-04, so the unseen period for this idea
starts at SVXY's first bar and ends 2016-12-31 (the gauntlet's unseen start 2010-11-01 simply has no SVXY bars; code must handle the missing symbol,
known_bugs #13). SVXY exposure changed from -1x to -0.5x on 2018-02-28 (inside build); the strategy uses actual prices. Daily.
Benchmark: SPY reported; the fair bar is benchmark-matched (gate 6W) because ~10% exposure for ~1 day a week cannot compete with SPY.

## 3. Exact rules
- Processed bar: SPY and SVXY both have a bar. Entry bar: a processed bar whose weekday is Friday (weekday()==4; determined at the bar, no look-ahead).
  If Friday is a holiday there is no entry that week (no replacement).
- Entry: market-on-close (at="close") on the Friday bar: qty = floor(0.10 × ctx.portfolio_value / close_t(SVXY)). Needs SVXY close_t > 0 and a bar.
- Exit: market-on-close on the NEXT processed bar of SVXY after the entry bar (age 1), at that bar's close. Holiday Monday means Tuesday close (fine;
  exit is by bar count). A same-bar exit order may not be sent before the next bar exists. Never carried further. No stop (MOC both, flat each week at close).
- Max 1 position; no pyramiding; signal while holding: ignored. Held position checked every bar (#6). Gross <= 10% (no leverage; the cap is deliberate).
- Last bar of a test: an MOC buy there becomes a zero-length round trip (known_bugs #20): analyst drops the row with Entry Time == Exit Time on the final bar.

## 4. Parameters
Entry weekday Friday (the mechanism), hold 1 bar, size 10% (arbitrary, chosen so a repeat of Feb 2018 costs at most ~8% of equity). Tunable: 1 (size, not tuned).

## 5. Fills
Market-on-close both ways. Justification: the effect is defined close-to-close (Friday settlement-to-Monday settlement of the VIX futures that
SVXY holds); an open fill would add Monday's open gap without relation to the mechanism. Slippage per fill at the engine's default; SVXY spread is wider
than SPY's, so slip2 matters.

## 6. Pre-registered pass bar (fixed now)
Build 2017-01-01..2022-12-31; unseen = first SVXY bar (2011-10-04)..2016-12-31. Build first; stop if it fails.
1. Build: PF >= 1.3 and Trades >= 30 (expected ~300). 2. Unseen: PF >= 1.2 and NetPnL > 0. 3. slip2: PF >= 1.2.
4. strict = build (market only); delay1m: drop < 20%. 5. Without best trade, build AND unseen: PF >= 1.1; also without the 3 worst rows PF is REPORTED.
6W. Default vs-SPY gate REPORTED; replaced by (build AND unseen separately): (a) mean net return per trade minus the unconditional mean one-day
    close-to-close SVXY return on all Tue-Thu to next-day closes (standalone script, same costs) >= +0.20%; (b) positive net P&L in at least 4 of the
    6 calendar years of build and 4 of 5 of unseen (2012-2016); (c) MaxDDPct no worse than -20% (the Feb 2018 gap is inside this).
Why fair: the claim is a weekend premium over ordinary days in a product with stable inverse exposure; being a 10% book it is judged on excess return per
trade and tail, not on absolute CAGR.

## 7. Known risks
- Feb 2018 (2018-02-05 Monday) is in build; authors know it. The single trade may erase years of premium (PF gates and gate 5 are the check).
- SVXY -1x to -0.5x change halves exposure after 2018-02-28; XIV was terminated; SVXY adjusted prices include a share-class change.
- Sample is one regime (short-vol 2012-2017 was the best period ever). Risk of a pure beta-to-SPY (positive drift) effect, hence gate 6W(a).
- 92 ideas before this.
