# 0090 — Treasury rate-spike reversal: buy TLT/IEF after a 5-day fall of 1.75+ sd, hold 5 days

## 1. Thesis & mechanism
Sharp one-week drops in long Treasuries (yield spikes) are partly forced and mechanical: mortgage-convexity hedgers sell
duration into rising yields, risk-parity and vol-target funds cut bonds, and leveraged holders hit margin. Slower buyers (pension
liability-driven investors, insurers, foreign central banks, yield-bogey buyers) step in at higher yields and the spike
partially reverses over the next week. Payoff shape: low exposure, uncorrelated to the equity-index long bias, bond-asset only.
Related lab work: 0038 (Treasury month-end calendar flow; weak) and TLT inside 0018's 30-ETF RSI2 bounce (needed price above
200d average; failed). New angle: sd-scaled 5-day drop in bonds only, no trend filter.

## 2. Symbols, timeframe, benchmark
`symbols`: SPY (calendar and benchmark only, never traded), TLT, IEF. Both saved. Daily. warmup_bars = 65. Benchmark SPY
reported; bar is benchmark-matched (gate 6) because ~15% average exposure in bonds cannot beat SPY by construction.

## 3. Exact rules
- Act only on bars where SPY has a bar, the ETF has a bar, and its last 66 bars have the same dates as SPY's.
- r5 = close_t / close_(t-5) - 1. sd60 = population sd of the last 60 daily simple returns (ending at t). z5 = r5 / (sd60 *
  sqrt(5)). Signal: z5 <= -1.75, ETF flat, no pending order for it.
- Entry at next open. Sizing (cash-capped; amended, see section 7). On the signal bar t, for the signalling ETF X compute
  qty = min(A, B), where
  A = floor(0.95 * ctx.portfolio_value / 2 / close_t(X)), and
  B = floor(0.95 * (ctx.cash - P) / close_t(X)),
  with P = the sum, over every OTHER ETF Y that has a pending (unfilled) buy order at this moment, of qty_Y * close_t(Y)
  (that order's quantity times Y's close on the bar where its signal fired, i.e. the price used when it was sized). P = 0 if
  there is none. close_t(.) is the close of the signal bar, never the next open. If B <= 0 or qty < 1, send no order. The
  0.95 factor covers gap-up fills at the next open; gross exposure must never exceed 100% of equity on any bar (reviewer
  checks max gross, known_bugs #18/#21). Held positions are not resized.
- Exit: bar-count definition. Let F be the bar on which the entry order fills (at that bar's open): age = 0 on bar F; age
  += 1 on every later processed bar of that ETF. On the bar where age = 4 after the update (bar F+4 in processed bars),
  send a market exit order that fills at the NEXT bar's open (bar F+5). So the position is held from the open of bar F to
  the open of bar F+5: 5 bars open to open, which is exactly the horizon of gate 6B's unconditional 5-bar open-to-open
  baseline. No early exit, no stop. A new signal may be taken on the bar after the exit order is sent (bar F+5 or later,
  once flat and no pending order); no pyramiding.
- Max positions 2 (one per ETF). Held ETF is checked for exit every bar (#6).

## 4. Parameters
Return window 5 days (conventional), sd window 60 (conventional), threshold -1.75 sd (arbitrary), hold 5 bars (arbitrary),
cash/size factor 0.95 (conventional safety buffer, not tuned).
Tunable: 3 (threshold, hold, window shared 5/sd 60 counted as conventional).

## 5. Fills
Next open (default) both ways. Signal on the close of bar t, fill at the open of bar t+1.

## 6. Pre-registered pass bar (fixed now)
Run build first; stop if it fails. Build 2017-01-01..2022-12-31; unseen 2010-11-01..2016-12-31.
1. Build: PF >= 1.3 and Trades >= 30. 2. Unseen: PF >= 1.2 and NetPnL > 0. 3. slip2: PF >= 1.2.
4. strict and delay1m: PF > 0.8 * build PF (strict = build; delay1m only evidence).
5. Without best trade, build AND unseen: PF >= 1.1.
6. Default vs-SPY gate REPORTED, not required. Gate 6B replaces it, build AND unseen separately:
   (a) mean net return per trade (P&L - Fees over entry notional) minus the unconditional mean 5-bar open-to-open return of the
       same ETF over all days of the period (standalone script on lab/data/1Day, cost 0.0010 per round trip deducted) >= +0.25%;
   (b) CAGR >= 1.5% and CAGR/|MaxDDPct| >= SPY's of that period (build 0.33, unseen 0.71);
   (c) positive net P&L in at least 4 of the 6 calendar years of build and at least 4 of 6 of unseen (2011-2016).
7. Without March 2020 (drop all rows with Entry Time in 2020-03): build PF >= 1.2 (the Treasury dash-for-cash is the
   obvious one-off).
Expected: 12-25 trades a year across both ETFs.

## 7. Known risks
- Bond bull market 2010-2020 inflates buy-the-dip in bonds; 2022 (persistent rate rise) can produce a long run of losing signals.
- Spikes cluster (2013 taper tantrum, 2022), so trades are not independent; effective sample is small.
- 5-day windows overlap; signals repeat as the fall continues, blocked only while held.
- Multiple testing: 86 ideas before this.
- AMENDMENT (before any test; no results for 0090 exist, so id unchanged): (1) Sizing changed from
  floor(0.98 * portfolio_value / 2 / close_t) to the cash-capped min(A, B) rule in section 3, because code review found the
  old rule can exceed 100% gross on gap days at next-open fills (measured 101.13% on 2020-03-16 and 100.42% on 2016-06-24;
  known_bugs #18/#21). (2) Exit wording "the fifth bar after the fill bar" replaced by the exact bar-count rule (exit order
  at age 4, fill at the next open = 5 bars open to open) to match the intended rule and gate 6B's baseline. No pass-bar
  threshold changed.
