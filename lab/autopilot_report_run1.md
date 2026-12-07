# Autopilot report — 2026-12-05 (5 ideas, daily ETFs)

Total ideas tried in the lab: 23. Survivors this run: 0. Holdout (--final) not run.

| id | idea | stage reached | profit factor | verdict |
|---|---|---|---|---|
| 0019 | Turn-of-month hold, SPY/QQQ/IWM/MDY | unseen period | build 1.57 / unseen 1.12 | REJECTED: unseen PF < 1.2; 48% of SPY return |
| 0020 | Monthly momentum rotation, top 4 of 20 ETFs | build period | build 1.22 (no-best 1.09) | REJECTED: PF < 1.3 |
| 0021 | Weekly sector laggard reversal (2 worst of 9) | build period (review round 2) | build 1.06 | REJECTED: PF < 1.3; 2018/2022 loss gates |
| 0022 | Credit risk-on gate (HYG/IEF) on SPY/QQQ/IWM | build period | build 1.06 (no-best 0.89) | REJECTED: PF < 1.3; whipsaw in 2022 |
| 0023 | Donchian 100/50 trend, 30 ETFs | all 5 tests | build 1.52 / unseen 1.98 / slip2 1.48 | REJECTED: vs-SPY gate (31-45% of SPY return) |

## Notes for the human
- **Engine drawdown fixed (2026-12-05, after this run):** `MaxDDPct` now = worst % drop from peak equity (same basis as SPY's).
  Re-run build drops: 0019 -10.0%, 0020 -36.9%, 0021 -39.8%, 0022 -40.9%, 0023 -15.8% (unseen -17.9%) (were -14.4/-45.7/-51.0/-72.3/-22.6).
  No verdict changed. Saved results/*/stats.json from this run and all earlier journal DD % figures (0001-0018) use the OLD metric.
- **No interest on cash**: cash-heavy ideas (0019 ~30% invested, 0022 67%) are understated by roughly T-bill yield x time in cash.
- **0023 is the closest call**: real, robust trend edge (passes every PF / cost / timing / no-best gate, both periods) but far too
  little return vs holding SPY. Any variant (e.g. more slots, leverage-free full investment) is a NEW id.
- 0021 spec ambiguity (7-bar guard vs "keep re-picked holdings") was resolved by the orchestrator before any test ran; recorded in its review.md.
