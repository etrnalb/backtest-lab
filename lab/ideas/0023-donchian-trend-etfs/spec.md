# 0023 — Donchian trend following across 30 ETFs (100-day high in, 50-day low out)

## 1. Thesis & mechanism
Trends persist because of slow information diffusion and large institutions moving gradually; trend following across many
uncorrelated asset classes (equities, bonds, gold, commodities, countries) has positive skew and earns in sustained moves
while cutting losses early (Faber 2007; Hurst-Ooi-Pedersen 2013; the "turtle" system). Breaking a 100-day high marks new
price discovery; falling below a 50-day low ends the trend. Unlike 0018's bounce, losers are cut and winners are held,
so a bear market (2018, 2022) produces small stopped-out losses instead of repeated catching of falling knives.

## 2. Symbols, timeframe, benchmark
The same 30 ETFs as 0018 (all in lab/data/1Day): SPY, QQQ, IWM, DIA, MDY, XLK, XLF, XLE, XLV, XLI, XLY, XLP, XLU, XLB, SMH,
XBI, KRE, XHB, IYT, EFA, EEM, EWJ, FXI, EWZ, TLT, IEF, HYG, GLD, SLV, VNQ. Timeframe 1Day. Benchmark SPY.

## 3. Exact rules
- ENTRY: close_t > max of the previous 100 closes (t-1 ... t-100, today excluded) and symbol not held or pending. Buy next open.
- EXIT: close_t < min of the previous 50 closes (t-1 ... t-50). Sell next open. Checked every bar for every held symbol
  (known_bugs #6).
- No separate stop or target (the 50-day-low exit is the stop).
- Max positions 10. Each new position = portfolio_value/10 at signal close, whole shares, capped by available cash including
  exit proceeds at the same open minus pending buys, 0.5% buffer (known_bugs #18).
- Ranking when more signals than free slots: highest 100-day return (close_t / close_(t-100) - 1) first; ties alphabetical.
- Signal while already holding: ignored (no pyramiding). Re-entry allowed on any later breakout.
- Missing symbol / short history: skip until 101 bars exist (known_bugs #13).

## 4. Parameters
- entry window 100 (conventional range 50-200), exit window 50 (conventional half of entry), max positions 10 (arbitrary).
Total tunable numbers: 3.

## 5. Fills
Next open (default).

## 6. Pre-registered pass bar
Default gates from CLAUDE.md. Stricter: build-period worst drawdown smaller than SPY's. Trades expected 40-70/yr (many small
losses, few large winners: PF may be modest, so the skeptic will focus on "without best trade" PF >= 1.1, kept as default).

## 7. Known risks
- Trend following has long flat/losing stretches (2011-2016 choppy years in the unseen period).
- Win rate ~35-40%; profit depends on a few big winners, so the without-best-trade gate is the real hurdle.
- Many ETFs are correlated (equity sectors), so 10 slots can end up 8 equity-beta positions in one crash.
- Gap risk at exit (next-open fill after a close below the 50-day low) can be larger than expected.
