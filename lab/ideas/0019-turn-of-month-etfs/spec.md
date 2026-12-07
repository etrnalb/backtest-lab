# 0019 — Turn-of-month on 4 equity ETFs

## 1. Thesis & mechanism
Equity returns concentrate around the turn of the month (last ~2 and first ~3 trading days). Mechanism: structural cash
flows: payroll-linked 401(k)/pension contributions, monthly fund inflows, and month-end window-dressing and rebalancing all
arrive at the same time, creating predictable net buying. Published (Ariel 1987; Lakonishok & Smidt 1988; McConnell & Xu 2008).
Known lab lesson (0011): DCA timing did not matter, so this tests whether a *short, concentrated* holding window carries a
return per day invested well above average. It will sit in cash about 70% of the time.

## 2. Symbols, timeframe, benchmark
Symbols: SPY, QQQ, IWM, MDY (all already in lab/data/1Day). Timeframe 1Day. Benchmark SPY buy and hold. Fills at 3:00 pm CT
bar labels (daily), executed at next open.

## 3. Exact rules
- Calendar test uses bar dates (New York date of the bar). No future calendar lookups.
- ENTRY signal (per symbol): the first bar in a calendar month whose day-of-month >= 27, if not already holding or pending.
  Buy at the NEXT open (so the buy happens at the open of the day after the first bar dated the 27th or later).
  (If the first such bar is the last trading day of the month, the buy fills on the first day of the next month; accepted.)
- EXIT: count bars dated in the month AFTER the entry-signal month. On the close of the 3rd such bar, sell at the NEXT open
  (so the position is held through the close of trading day 3 and exits at the open of day 4).
- Safety exit: if a position is older than 12 trading bars for any reason, close at next open.
- No stop, no target (max hold is about 8 trading days; the exit is time-based).
- Sizing: each symbol gets 25% of portfolio_value (at signal close), whole shares, capped by available cash (known_bugs #18).
  Max 4 positions (one per symbol). Signals fire on the same day for all 4; no ranking needed.
- Signal while already holding: ignored.

## 4. Parameters
- day-of-month threshold 27 (arbitrary; conventional "last 3-4 trading days")
- exit on trading day 3 of new month (conventional: Ariel/Lakonishok use days -1 to +3/4)
- slots 4 (equal weight, structural), safety max-hold 12 bars (arbitrary guard, not tuned)
Total tunable numbers: 2.

## 5. Fills
Next open for entry and exit (default). No market-on-close.

## 6. Pre-registered pass bar
Default gates from CLAUDE.md (build 2017-2022: PF >= 1.3, >= 30 trades; unseen Nov 2010-2016: PF >= 1.2 and profitable;
2x slippage PF >= 1.2; strict fills / 1-month delay PF drop < 20%; without best trade PF >= 1.1; vs SPY: higher yearly return
OR worst drop >= 40% smaller with >= 70% of SPY's yearly return). Stricter additions: mean net return per trade >= +0.25%
at the default slippage in BOTH build and unseen periods; the strategy must also beat a placebo of the same hold length
started on day-of-month 12 (analyst to report; not a gate on its own, but a tie with placebo = REJECT at skeptic stage).
Note: with ~30% time invested the SPY-return gate is unlikely; the drawdown route requires >= 70% of SPY yearly return.

## 7. Known risks
- Effect has decayed since publication (arbitraged / 2010s data thin).
- Low exposure means total return lags SPY; passing depends on the drawdown route.
- Four ETFs are 90% correlated: ~48 trades/yr is really ~12 independent bets.
- The day-27 entry rule is a calendar proxy; months with early holidays shift the true window.
