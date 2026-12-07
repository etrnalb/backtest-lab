# 0018 — Oversold bounce across 30 ETFs (local engine, Alpaca data)

## Thesis & mechanism
The ES oversold bounce (0013) works on the S&P. Index, sector, country, bond and commodity ETFs are diversified
baskets like the S&P (few single-company news gaps), so the same short-term panic-and-relief effect should appear
across them, giving many more trades per year than ES alone.

## Instruments, timeframe
30 ETFs (see strategy.py), daily bars (Yahoo, split/dividend adjusted, 2010+). Benchmark: hold SPY.

## Exact rules
1. Each day after the close, for every ETF not held: 2-day Wilder RSI < 10 AND close > 200-day simple average → candidate.
2. Up to 5 positions at once, each sized at 1/5 of the account (no leverage). If more candidates than free slots,
   take the lowest RSI first.
3. Exit a holding when its close > its 5-day simple average.
4. All orders fill at the next day's open.

## Parameters
RSI length 2, threshold 10, averages 200 and 5 (published rule, not tuned); 5 slots (chosen before testing).

## Pre-registered pass bar
Default gates from CLAUDE.md, plus: must beat holding SPY on return per unit of worst drop
(yearly return ÷ |worst drop|) in the build period. The earlier test on 5 symbols (0016) showed the edge is real
but returns trail buy & hold when money sits idle — this version must show that using many ETFs fixes that.

## Known risks
Bond/commodity ETFs behave differently from equities; a broad selloff hits all slots at once (correlation);
a few ETFs launched after 2010 (they simply join when their data starts).
