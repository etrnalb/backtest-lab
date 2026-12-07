# 0027 — High-volume return premium on 19 US equity ETFs (buy volume spikes, hold 20 days)

## 1. Thesis & mechanism
An unusual burst of volume raises an asset's visibility and widens the set of potential buyers, while short-sale limits
keep the extra attention from being symmetric; returns over the following weeks are higher (Gervais, Kaniel & Mingelgrin
2001). Spikes also often mark forced selling that liquidity providers are paid to absorb. With 19 ETFs and a 20-day hold,
slots should be filled most of the time. New data input for this lab: no earlier idea used volume as the signal across
ETFs. The published evidence is on single stocks, so transfer to ETFs is the thing being tested.

## 2. Symbols, timeframe, benchmark
SPY, QQQ, IWM, DIA, MDY, XLK, XLF, XLE, XLV, XLI, XLY, XLP, XLU, XLB, SMH, XBI, KRE, XHB, IYT (all saved in lab/data/1Day).
Timeframe 1Day. Benchmark SPY. warmup_bars = 60.

## 3. Exact rules
Checked every bar, exits first.
- Age counter (per position): age = number of this symbol's own bars after its fill bar. The fill bar (first bar where the
  position exists in on_bar) has age 0; each later bar of that symbol adds 1. It is created at each new fill, deleted when
  the position closes, and is never reset or extended by new signals. It can be computed from stored fill-bar dates.
- Exit: when age >= 19, sell the whole position at the next open (so a normal trade runs from the open of the age-0 bar to
  the open of the 20th bar after it).
- Signal: symbol has a bar at t, at least 50 volumes up to and including t, v_t > 0, and fewer than 5 of the previous 49
  volumes (t-1 .. t-49) are >= v_t. That is, today's volume ranks in the top 5 of the last 50.
- Eligible to buy: signal true, not held (including a position being sold on this bar), no pending order.
- Free slots = 5 - held positions + positions being sold on this bar - pending buys.
- Ranking when more signals than slots: highest v_t / mean(previous 49 volumes) first; ties alphabetical.
- Signal while holding: ignored. A symbol can be bought again from the first bar after its exit fill if it signals then.
- Missing bar: no signal and no new order for that symbol that day; age does not advance; its exit is checked on its next bar.
- Sizing: budget = max(0, 0.99 * (ctx.cash + sum of qty * close_t over positions sold on this bar) - sum of qty * close_t
  of pending buys); 1% cash buffer. In rank order, dollars = min(ctx.portfolio_value / 5, remaining budget);
  qty = floor(dollars / close_t); subtract qty * close_t. qty 0 = no order.
- All market orders at next open. No price direction filter, trend filter, stop or target. Max positions 5.

## 4. Parameters
- volume window 50 (conventional, as in the paper), top 5 of 50 = top decile (conventional), hold 20 bars (conventional
  1 month), slots 5 (arbitrary). Tunable numbers: 4.

## 5. Fills
Next open (default). The volume is only final after the close, so market-on-close would be look-ahead.

## 6. Pre-registered pass bar (fixed now)
Run build first; stop if it fails.
1. Build: ProfitFactor >= 1.3 and Trades >= 30.
2. Unseen: ProfitFactor >= 1.2, NetPnL > 0.
3. slip2: ProfitFactor >= 1.2.
4. strict and delay1m: ProfitFactor > 0.8 * build ProfitFactor (strict equals build: market orders only).
5. Build trades.csv without the row of highest (P&L - Fees): profit factor >= 1.1.
6. vs SPY, build AND unseen separately: CAGR > BenchCAGR, OR (|MaxDDPct| <= 0.6 * |BenchMaxDD| AND CAGR >= 0.7 * BenchCAGR).
7. EXTRA, build AND unseen separately: arithmetic mean over trades.csv rows of (Exit Price / Entry Price - 1) >= 0.005
   (0.5% per 20-day trade, so the result is more than a thin slice of market drift).

Expected: about 50-65 trades a year.

## 7. Known risks
- Volume spikes cluster on market-wide days (selloffs, option expiry, index rebalances), so the 5 slots fill at once with
  correlated names, and there are far fewer independent bets than trades.
- Calendar-driven volume (quarterly expiry) carries no attention information.
- The effect may not exist in ETFs, whose volume reflects hedging and creation/redemption.
- Buying into a crash with no stop (Feb-Mar 2020) can produce a large drawdown.
- Slots may sit empty in quiet periods, lowering return versus SPY.
- Any PF above 1 may just be equity drift; compare mean trade return with SPY's typical 20-day return.
