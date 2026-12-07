# 0107b - Opening-range breakout on "Stocks in Play", scaled to the S&P 100 (mechanical fixes to 0107)

Journal state when written: 109 lines in lab/journal.csv before this row. 0107b is a corrected copy of 0107 (original untouched at
lab/ideas/0107-orb-stocks-in-play-sp100/). It is a SCALED replication of 0106 (Zarattini, Barbon, Aziz 2024, SSRN 4729284; see
lab/ideas/0106-orb-stocks-in-play/paper.md). The paper's claims are not a gate.
Try accounting: 0107's smoke test (Jan 2019 trades) and the code-review trace (2017 H1 runs) were seen by the orchestrator and
reviewer, so 0107b is counted as a NEW try. Every change below is an "Erratum from 0107": a defect found in code review (review.md,
VERDICT: FAIL), NOT a P&L-driven tuning. N=5, the universe, RV >= 1.0, entry/stop/exit rules, 1% risk sizing, the gauntlet and the
default Class T gates are exactly as in 0107. No data after 2022-12-31 was looked at.

## 1. Thesis & mechanism
Stocks with unusually heavy volume in the first 5 minutes (news, earnings, analyst actions) have a pool of newly informed and
forced participants: stop-loss orders, market makers re-hedging, and slow-reacting institutions. The direction of the first
5-minute candle marks the side that won the initial imbalance, and a break of that candle's extreme in the same direction
signals continued order flow into the close (intraday momentum / under-reaction to news). A tight stop (10% of ATR) cuts losers
fast and a close exit gives winners the whole day. The paper reports this on about 7,000 stocks (top 20 by relative volume per
day). 0106 could not be tested at that size, so this idea keeps the rule and shrinks the universe to the S&P 100 (top 5 per day).

## 2. Symbols, timeframe, benchmark
- Universe: symbols in lab/universes/sp100_2016.txt that have 5Min data (all 100 have files; sp100_2016_missing.txt does not exist).
  The list is the S&P 100 as of about 2016, RECONSTRUCTED FROM MEMORY, and includes later-delisted names only where Alpaca has their
  bars. Survivorship caveat applies (known_bugs #12).
- Timeframe: 5Min bars, regular session only. Bar labels are Central Time START times: the 08:30 bar is the 9:30-9:35 ET opening
  range; the last regular bar is 14:55 CT (11:55 CT on NYSE half days). Use tools/local_engine.early_close_days(year) and
  raise if a day's last regular bar does not match the calendar (fail loud, known_bugs #30/#31).
- Benchmark: SPY (daily or 5-min, buy and hold over the same period).
- Class: T (trading rule).
- Expected events/yr: about 1,000 entries/yr (about 4.5-4.9 picks per session, most trigger; the earlier 0107 check counted
  trigger touches of the top-5 at 949-1,042/yr; with the 0.8x cap all 5 can be taken, so that count is now the expectation).
- measured events/yr: ~1,000 entries/yr with the 0107b filters and gap-clear (picks 4.6-4.9 per session; trigger touched 960-1,049 per year 2016-2022; freq_check.py in this folder; prices and volumes only, nothing after 2022-12-31).
  of session history); the orchestrator will run it with prices and volumes only, nothing from 2023+.

## 3. Exact rules
Daily statistics (prior sessions only; each session built from regular-session 5-min bars: open = first bar's open, high/low =
max/min of the day's bars, close = last regular bar's close, volume = sum). A session counts only if complete (all expected bars,
78, or 42 on half days). Need >= 14 prior complete sessions, else the symbol is skipped that day.

Erratum from 0107 (item 4, ticker reuse; code review P3 / #32): if a symbol has a gap of more than 10 calendar days between
consecutive sessions in its data, its session history is cleared, so it needs 14 NEW complete sessions before it can trade again.
This handles DOW (Dow Chemical -> Dow Inc), MON, PCLN. Applies in the bootstrap and in the daily roll.

1. AvgVol14 = mean daily volume of the previous 14 sessions. Require >= 1,000,000 shares.
2. ATR14 = simple mean of true range over the previous 14 sessions; TR = max(H-L, |H-prevC|, |L-prevC|) from daily high/low and the
   previous session's close. Used for stop and sizing only (no ATR filter).
3. RelativeVolume (RV) = volume of today's 08:30 bar / mean of the 08:30-bar volumes of the previous 14 sessions. Require RV >= 1.0.
4. Rank all symbols passing 1-3 by RV descending (ties: alphabetical). Take the TOP 5 ("Stocks in Play"). N=5 is pre-registered.

Erratum from 0107 (item 3, filters; code review P2 / #14): the 0107 filters price > $5 and ATR14 > $0.50 are DROPPED. Alpaca history
is split/dividend-adjusted as of 2026, so absolute dollar thresholds use information from after 2022 and wrongly exclude names such
as AAPL, WMT, GOOG, T in early years (e.g. WMT 213/213 days in 2016). This is a defect fix, not tuning. Consequence: the scaled
variant is slightly broader than the paper's filters. Kept: 14-session average volume >= 1,000,000 (share counts are adjusted for
splits too, which only makes the filter looser in early years; known and accepted) and RV >= 1.0.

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
Erratum from 0107 (item 1, sizing cap; code review P1): with the 0107 rule (floor(0.01 x E / (0.10 ATR)) with a running 4x cap), a
single S&P 100 position is already about 4-7x equity, so the first order consumed the whole cap and later picks were skipped or cut
to 1-25 shares (only 1.48 orders/day vs about 4.8 picks). Fix: each order's notional is also capped per order:
shares = floor(min(0.01 x equity / (0.10 x ATR14), 0.8 x equity / trigger_price)).
0.8 = 4x / 5 picks, so every pick can be taken and total gross can never exceed the paper's 4x. The 0107 rule "earlier-ranked
pending entries consume the cap" is REMOVED. Engine max_leverage 4.0 stays as backstop. Longs and shorts both allowed; no locate
is modelled. Max positions: 5. Positions can never carry overnight, so a new day starts flat.

Engine attributes (strategy class attribute `engine`):
`{"regular_hours_only": True, "lookback_days": 60, "commission_per_share": 0.0035, "max_leverage": 4.0,
"borrow_fee_annual": 0.005, "margin_interest_annual": 0.06}`
Erratum from 0107 (item 2, margin): `maintenance_margin` is REMOVED. Intraday margin calls are not part of the paper's model; the
positions are flat every night; and the review showed that cap == 1/maintenance (4x vs 25%) liquidates the book on any adverse
5-minute close, making the margin call, not the 0.10 ATR stop, the main exit. Margin calls are therefore NOT modelled (known risk).
Commission is the paper's IB Tiered rate. Borrow fee and interest are assumptions; with a flat-every-night book their impact is ~0.
Slippage is the gauntlet's (5 bps/fill build, 10 bps in slip2). The paper assumed commissions only, so our costs are STRICTER.

Reporting (Erratum from 0107, item 6; code review P4): the strategy exposes `report()` returning a dict that includes
`incomplete_days`, `skipped_no_open_bar` and `clears_after_gap` (counters, per symbol or totals); the engine's new optional
strategy.report() hook (documented in the engine header) copies it into stats.json. The reviewer should confirm these appear.

## 4. Parameters
| Parameter | Value | Origin |
|---|---|---|
| Opening-range length | 5 min | paper (conventional) |
| Volume filter (14-session mean) | >= 1,000,000 | paper |
| ATR period | 14 sessions (stop and sizing only; no ATR filter) | paper |
| RV lookback / threshold | 14 sessions, >= 1.0 | paper (arbitrary lookback) |
| Top-N | 5 | ARBITRARY, scaled from paper's 20 of ~7,000; not tuned |
| Stop distance | 0.10 x ATR14 | paper (arbitrary) |
| Risk per trade | 1% of equity | paper |
| Gross leverage cap | 4x total (engine backstop) | paper |
| Per-order notional cap | 0.8 x equity (= 4x / 5) | derived from 4x and N=5 (erratum) |
| Session-history gap clear | > 10 calendar days | engineering (erratum) |
| Commission | $0.0035/share | paper |
| lookback_days | 60 | engineering (covers 14 sessions) |
| borrow 0.5%, interest 6% | assumptions | ~0 impact |
Removed vs 0107: price > $5, ATR14 > $0.50, maintenance_margin 0.25, running 4x pending-entry cap.

## 5. Fills
- Entry: stop orders placed after the 08:30 bar completes; they fill from the next bar (09:35 ET onward) when a bar trades
  through the trigger, at the trigger or at the open if gapped through (engine). Honest, no look-ahead.
- Stop: placed on the first on_bar after the entry fill is seen, so it is NOT active inside the fill bar (engine limitation;
  see risks). Gaps past it fill at the open.
- Exit at close: at="close" on the last regular bar. Justification: the paper exits at the close; the signal (clock time) is known
  in advance, so a market-on-close order is feasible. Approximation per #31.
- Erratum from 0107 (item 5): strict_fills affects only limit orders (known_bugs #29). This strategy uses stop and market orders
  only, so `strict` EQUALS `build` and is NOT evidence. The strict/delay1m gate is judged on delay1m only (plus slip2).

## 6. Pre-registered pass bar (Class T default gates from CLAUDE.md, unchanged), standard INTRADAY set in lab/gauntlet.json
| Check | Pass |
|---|---|
| Build (2019-01-01 to 2022-12-31, 5 bps) | profit factor >= 1.3, >= 30 trades |
| Unseen (2016-03-01 to 2018-12-31) | profit factor >= 1.2, profitable |
| slip2 (10 bps per fill) | profit factor >= 1.2 |
| strict | equals build (#29); not evidence, not counted |
| delay1m | PF drops < 20% vs build |
| Without best trade | PF >= 1.1 |
| vs SPY | higher yearly return, OR worst drop >= 40% smaller with >= 70% of SPY's yearly return |
Holdout (2023 onward): only with --final, once, after the skeptic says SURVIVES and the human says "final exam".
Build first; stop if it fails.

Replication section (required in analysis.md): the analyst compares our results with the paper's claims: Sharpe 2.81, more than
1,600% net total return, alpha about 36% per year versus S&P about 198% buy and hold over the sample, average about 0.08R per trade
at RV > 1 and about 0.38R at RV > 30x. Report ours: Sharpe, net return, alpha vs SPY, average R per trade (R = risk at 0.10 ATR,
risk-weighted), and average R by RV bucket (1-2, 2-5, >5). These are descriptive and are NOT gates. Expect decay and weaker
selectivity (see risks). Rows with Entry Time == Exit Time must not be dropped as artefacts without checking (#23).

## 7. Known risks
- Margin calls are NOT modelled (erratum item 2). The real 4x book could be margin-called intraday on bad days; with the per-order
  0.8x cap and 0.10 ATR stops this is unlikely to be the main exit, but the backtest cannot show it.
- Scaled universe: top 5 of ~100 is 5% of names, similar to the paper's 20 of 7,000 in rank terms, but the S&P 100 has far fewer
  extreme volume spikes, so our RV values are much less extreme than the paper's top picks (the 0.38R effect sits at RV > 30x).
  Edge may be mostly missing. The most extreme RVs (30-46x) are third Fridays of Mar/Jun/Sep/Dec (expiry auction volume), not news (#26).
- Filters slightly broader than the paper (no price/ATR floor); more low-priced or low-ATR names could rank. Sizing cap 0.8x equity
  per order means low-ATR names are size-capped below 1% risk (risk per trade is then less than 1R-at-1%).
- Survivorship / reconstruction: the sp100_2016 list is from memory; delisted names present only if Alpaca has bars (#12, #32).
- Sample overlap: the paper's sample (2016-2023) overlaps our holdout; build and unseen are in-sample for the paper, so not a true
  post-publication check.
- Entry-bar stop gap: the stop is not active inside the fill bar, so a fast reversal in that 5-min bar is unprotected (losses can
  exceed 1R); gap-past-stop fills at the open.
- Data: Alpaca/SIP volume vs the paper's data; RV ranks can differ. AMGN 2016-10-25 has bad prints inflating its ATR for 14 sessions (#28).
- Costs: 5 bps per fill (10 bps in slip2) on a tight stop (0.10 ATR is often 10-20 bps of price). Slippage may dominate the edge.
- Heavy compute: about 100 symbols x 5-min bars x 4-6 years. Keep per-bar work cheap.
- Look-ahead: the 08:30 bar is complete when on_bar sees it, and entry stops fill from the NEXT bar only. Daily stats must exclude
  today (previous sessions only); RV baseline excludes today's first bar.
- Half-day calendar: last bar 11:55 CT on half days; fail loudly on mismatch; derive sessions from data (#25, #33).
- Missing-bar guards (#6/#37/#41): a held symbol with no bar at t must raise; incomplete days and skipped symbols are counted in
  stats.json via report() (incomplete_days, skipped_no_open_bar, clears_after_gap). Verify with a synthetic dropped bar while held,
  and a test that DOW on 2019-04-03 returns no stats after the gap clear.
- Same-bar fills: several entries can trigger in the same bar; the engine fills in symbol order. With the 0.8x per-order cap the
  gross cannot exceed 4x, so max_leverage trims should be about zero; report LevTrimmed.
- Short side: no locate or hard-to-borrow modelled; S&P 100 names are easy to borrow, so low risk.
- Reviewer-noted engine items E1/E2 (margin-call order cancel; liquidation with no bar) do not apply here since maintenance_margin
  is off; they remain open engine issues for other strategies.


## Erratum 2 (found when the first build run crashed, before any result existed)
Held symbol with no bar (trading halt or data hole; first seen OXY 2020-03-10 10:40 CT, bars missing from 10:40 to the close):
- Not an error. The position stays, its resting stop stays (the engine fills it at the next bar that trades through it, gap fills at that bar's open, as for any stop).
- If the missing bar is the last regular bar of the day (so the close exit cannot be placed), the position is closed with a market order on the first bar the symbol has afterwards (the next session's 08:30 bar), tagged 'halt carry exit'.
- Counters in stats.json: HeldNoBarBars (bars where a held symbol had no bar) and HaltCarryExits. A symbol with a held position and still no bars for more than 5 sessions raises (data ended, e.g. delisting).
- Why now: no gauntlet result has been produced; the crash happened before any trade list was written. Recorded so that it is not a post-result change.
- Ranking: a symbol still held (waiting for its halt-carry exit) is dropped before the top 5 is taken at 08:30, so the next-ranked name moves up. Written down before any result exists; this matches the code reviewed in round 3.
