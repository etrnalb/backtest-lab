# 0107 - Opening-range breakout on "Stocks in Play", scaled to the S&P 100 (replication of 0106)

Journal state when written: 109 lines in lab/journal.csv (about 108 ideas/versions tried, 0106 = info / not replicable). This is a
SCALED replication of 0106 (Zarattini, Barbon, Aziz 2024, SSRN 4729284; see lab/ideas/0106-orb-stocks-in-play/paper.md). All design
points below were fixed by the orchestrator before any test. They are not tuned. No data after 2022-12-31 and no results were looked at.

## 1. Thesis & mechanism
Stocks with unusually heavy volume in the first 5 minutes (news, earnings, analyst actions) have a pool of newly informed and
forced participants: stop-loss orders, market makers re-hedging, and slow-reacting institutions. The direction of the first
5-minute candle marks the side that won the initial imbalance, and a break of that candle's extreme in the same direction
signals continued order flow into the close (intraday momentum / under-reaction to news). A tight stop (10% of ATR) cuts losers
fast and a close exit gives winners the whole day. The paper reports this on about 7,000 stocks (top 20 by relative volume per
day). 0106 could not be tested at that size, so this idea keeps the rule and shrinks the universe to the S&P 100 (top 5 per day).

## 2. Symbols, timeframe, benchmark
- Universe: symbols in lab/universes/sp100_2016.txt that have 5Min data. Missing ones are listed in
  lab/universes/sp100_2016_missing.txt (not traded). The list is the S&P 100 as of about 2016, RECONSTRUCTED FROM MEMORY, and includes
  later-delisted names only where Alpaca has their bars. Survivorship caveat applies (known_bugs #12).
- Timeframe: 5Min bars, regular session only. Bar labels are Central Time START times: the 08:30 bar is the 9:30-9:35 ET opening
  range; the last regular bar is 14:55 CT (11:55 CT on NYSE half days). Use tools/local_engine.early_close_days(year) and
  raise if a day's last regular bar does not match the calendar (fail loud, known_bugs #30/#31).
- Benchmark: SPY (daily or 5-min, buy and hold over the same period).
- Class: T (trading rule).
- Expected events/yr: about 5 candidates x ~60% that trigger x ~250 days = ~700 trades/yr (an expectation only).
- measured events/yr: ~1,000 entries/yr (picks 4.5-4.9 per session; trigger touched 949-1,042 per year, 2016-2022; script: scratchpad freq_0107.py, prices and volumes only, nothing after 2022-12-31). Above the 700 expected and far above the 30-trade minimum.

## 3. Exact rules
Daily statistics (prior sessions only; each session built from regular-session 5-min bars: open = first bar's open, high/low =
max/min of the day's bars, close = last regular bar's close, volume = sum). A session counts only if complete (all expected bars,
78, or 42 on half days [pre-test arithmetic fix: spec draft said 54; 9:30-13:00 ET is 42 five-minute bars]). Need >= 14 prior complete sessions, else the symbol is skipped that day.
1. Opening price = open of today's 08:30 bar. Require > $5.
2. AvgVol14 = mean daily volume of the previous 14 sessions. Require >= 1,000,000 shares.
3. ATR14 = simple mean of true range over the previous 14 sessions; TR = max(H-L, |H-prevC|, |L-prevC|) from daily high/low and the
   previous session's close. Require ATR14 > $0.50.
4. RelativeVolume (RV) = volume of today's 08:30 bar / mean of the 08:30-bar volumes of the previous 14 sessions. Require RV >= 1.0.
5. Rank all symbols passing 1-4 by RV descending (ties: alphabetical). Take the TOP 5 ("Stocks in Play"). N=5 is pre-registered.

Direction, evaluated when the 08:30 bar is complete (on_bar at t = 08:30 sees it; orders are placed on that bar):
- close > open: place a BUY STOP at that bar's high.
- close < open: place a SELL (short) STOP at that bar's low.
- close == open (doji): no trade for that symbol (it is NOT replaced by the 6th-ranked name).

Entry order lives until the last regular bar of the day, then is cancelled. At most one entry per symbol per day: after a stop-out
there is no re-entry. A fill from a stop order happens from the NEXT bar on (engine rule), never in the 08:30 bar itself.

Stop: protective stop order placed on the first on_bar after the entry fill is seen, at 0.10 x ATR14 from the ENTRY TRIGGER price
(bar high for longs: stop = high - 0.10 ATR; bar low for shorts: stop = low + 0.10 ATR), not from the actual fill price. A gap past
the stop fills at the open per engine rules. No target.

Exit: any position still open exits at the close of the last regular bar (at="close"; market-on-close style; the real 16:00 ET
auction print lands in the following bar, known_bugs #31, so this is an approximation). The strategy is flat every night. Cancel the
stop with the exit (ctx.close does; do not place a second exit while one is pending, #8). Every held symbol is checked for exit
logic on every bar, including after the symbol drops out of the ranking (#6).

Sizing: risk 1% of equity per trade, equity = ctx portfolio value at the 08:30 bar close.
shares = floor(0.01 x equity / (0.10 x ATR14)).
Leverage cap: process the ranked symbols in RV order; cap each order so that (sum of notional of open positions) + (notional of
earlier-ranked pending entries at their trigger price) + (this order at its trigger price) <= 4 x equity. Reduce shares to what
fits (zero = skip). Pending-entry counting must filter on entry orders only (o.qty sign and kind), never an exit order (#36).
The engine's max_leverage = 4.0 is the backstop. Longs and shorts both allowed; no locate is modelled. Max positions: 5 (one per
Stock in Play). Positions can never carry overnight, so a new day starts flat.

Engine attributes (strategy class attribute `engine`):
`{"regular_hours_only": True, "lookback_days": 60, "commission_per_share": 0.0035, "max_leverage": 4.0, "maintenance_margin": 0.25,
"borrow_fee_annual": 0.005, "margin_interest_annual": 0.06}`
Commission is the paper's IB Tiered rate. Borrow fee and interest are assumptions; with a flat-every-night book their impact is ~0.
Slippage is the gauntlet's (5 bps/fill build, 10 bps in slip2). The paper assumed commissions only, so our costs are STRICTER.

## 4. Parameters
| Parameter | Value | Origin |
|---|---|---|
| Opening-range length | 5 min | paper (conventional) |
| Price filter | > $5 | paper |
| Volume filter (14-session mean) | >= 1,000,000 | paper |
| ATR period / filter | 14 sessions, > $0.50 | paper |
| RV lookback / threshold | 14 sessions, >= 1.0 | paper (arbitrary lookback) |
| Top-N | 5 | ARBITRARY, scaled from paper's 20 of ~7,000; not tuned |
| Stop distance | 0.10 x ATR14 | paper (arbitrary) |
| Risk per trade | 1% of equity | paper |
| Leverage cap | 4x | paper |
| Commission | $0.0035/share | paper |
| lookback_days | 60 | engineering (covers 14 sessions) |
| borrow 0.5%, interest 6% | assumptions | ~0 impact |

## 5. Fills
- Entry: stop orders placed after the 08:30 bar completes; they fill from the next bar (09:35 ET onward) when a bar trades
  through the trigger, at the trigger or at the open if gapped through (engine). Honest, no look-ahead.
- Stop: placed on the first on_bar after the entry fill is seen, so it is NOT active inside the fill bar (engine limitation;
  see risks). Gaps past it fill at the open.
- Exit at close: at="close" on the last regular bar. Justification: the paper exits at the close; the signal (clock time) is known
  in advance, so a market-on-close order is feasible. Approximation per #31.
- strict_fills is meaningful here (stop orders): it tests the engine's treatment of stop fills.

## 6. Pre-registered pass bar (Class T default gates from CLAUDE.md, unchanged), standard INTRADAY set in lab/gauntlet.json
| Check | Pass |
|---|---|
| Build (2019-01-01 to 2022-12-31, 5 bps) | profit factor >= 1.3, >= 30 trades |
| Unseen (2016-03-01 to 2018-12-31) | profit factor >= 1.2, profitable |
| slip2 (10 bps per fill) | profit factor >= 1.2 |
| strict | PF drops < 20% vs build |
| delay1m | PF drops < 20% vs build |
| Without best trade | PF >= 1.1 |
| vs SPY | higher yearly return, OR worst drop >= 40% smaller with >= 70% of SPY's yearly return |
Holdout (2023 onward): only with --final, once, after the skeptic says SURVIVES and the human says "final exam".
Build first; stop if it fails.

Replication section (required in analysis.md): the analyst compares our results with the paper's claims: Sharpe 2.81, more than
1,600% net total return, alpha about 36% per year versus S&P about 198% buy and hold over the sample, average about 0.08R per trade
at RV > 1 and about 0.38R at RV > 30x. Report ours: Sharpe, net return, alpha vs SPY, average R per trade (R = risk at 0.10 ATR), and
average R by RV bucket (1-2, 2-5, >5). These are descriptive and are NOT gates. Expect decay and weaker selectivity (see risks).

## 7. Known risks
- Scaled universe: top 5 of ~100 is 5% of names, similar to the paper's 20 of 7,000 in rank terms, but the S&P 100 has far fewer
  extreme volume spikes, so our RV values are much less extreme than the paper's top picks (the 0.38R effect sits at RV > 30x).
  Edge may be mostly missing.
- Survivorship / reconstruction: the sp100_2016 list is from memory; delisted names are present only if Alpaca has bars. Mild bias
  toward survivors; large caps limit it (#12, #32).
- Sample overlap: the paper's sample (2016-2023) overlaps our holdout; we use only <= 2022-12-31 outside --final. Build and unseen
  are therefore in-sample for the paper, so they are not a true post-publication check.
- Entry-bar stop gap: the stop is not active inside the fill bar, so a fast reversal in that 5-min bar is unprotected (losses can
  exceed 1R, sometimes sharply); gap-past-stop fills at the open. Costs us in stop-heavy days; the engine may flatter or hurt.
- Data: Alpaca/SIP-consolidated volume vs the paper's data (likely different first-bar volume), so RV ranks can differ.
- Costs: 5 bps per fill (10 bps in slip2) on a tight stop (0.10 ATR is often 10-20 bps of price). Slippage may dominate the edge:
  the paper assumed commission only.
- Heavy compute: about 100 symbols x 5-min bars x 4-6 years. Keep per-bar work cheap; use regular_hours_only and lookback_days.
- Look-ahead: the 08:30 bar is complete when on_bar sees it, and entry stops fill from the NEXT bar only. Daily stats must exclude
  today (previous sessions only); RV baseline excludes today's first bar.
- Half-day calendar: last bar 11:55 CT on half days (early_close_days); fail loudly on a mismatch. Also guard Juneteenth-type
  closures (#33) by deriving sessions from data, not a hard-coded list; no calendar list may end before 2022-12-31 silently (#25).
- Missing-bar guards (#6/#37/#41): a symbol with a missing bar or an incomplete day must raise (or be excluded from that day's
  ranking explicitly and logged) rather than silently freeze exits; any held position must always have exit logic; a held symbol
  with no bar at t must raise. Orchestrator/reviewer: verify with a synthetic dropped bar while held.
- Leverage: 4x gross can gap past the stop on bad days; maintenance_margin 0.25 would liquidate the book at that bar's close. The
  reviewer should confirm LevTrimmed and MarginCalls in stats.json and report them.
- Same-bar fills: several entries can trigger in the same bar; the engine fills in symbol order, not rank order, so the pre-trigger
  4x cap (by RV rank at trigger price) is the intended limit and max_leverage the backstop.
- Short side: no locate or hard-to-borrow modelled; S&P 100 names are easy to borrow, so low risk.
