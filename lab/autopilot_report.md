# Autopilot report — batch 9 (14 ideas, 0092–0105)

No idea survived. No `--final` (holdout) was run on any idea. All 14 are journaled as `rejected` (0 survivors, 0 broken).
Journal after this batch: 106 rows — 101 rejected, 1 survivor (0013), 1 weak survivor (0006), 2 info (0011, 0016), 1 broken (0037).

| Id | Idea | Stage reached | PF (build) | Verdict |
|---|---|---|---|---|
| 0092 | GTAA-5 ten-month trend | Full gauntlet; failed gate 6C + vs-SPY | 1.87 (31 tr); unseen 1.84 | REJECT |
| 0093 | Credit carry spread-trend | Build | 1.05 (20 tr) | REJECT |
| 0094 | Gold-dollar double confirmation | Build | 0.64 (14 tr) | REJECT |
| 0095 | Silver/gold ratio equity gate | Build | 2.48 (11 tr) | REJECT (trade count) |
| 0096 | Rebalancing bands 60/20/20 | Build | 12.89 (11 packages) | REJECT (trade count, vs SPY) |
| 0097 | Index drawdown stop + rebound re-entry | Full gauntlet; failed vs-SPY + constant mix | 1.99 (43 tr); unseen 1.86 | REJECT |
| 0098 | Weekend short-vol SVXY | Build | 0.83 (303 tr) | REJECT |
| 0099 | Stocks-vs-gold regime | Build | 2.06 (16 tr) | REJECT (trade count) |
| 0100 | Treasury duration trend ladder | Build | 3.03 (14 tr) | REJECT (trade count) |
| 0101 | Core-satellite absolute momentum | Build | 1.07 satellite-only (30 tr) | REJECT |
| 0102 | Credit lags equity | Build | 1.07 (48 tr) | REJECT |
| 0103 | Overextension trim | Build | 6.26 inflated (24 rows) | REJECT (trade count) |
| 0104 | Bond-volatility deleveraging gate | Build | 3.02 (12 rows / 4 packages) | REJECT (trade count) |
| 0105 | Bear-rally fade short | Skeptic (passed all its own spec gates) | 1.77 (77 tr); unseen 1.59 | REJECT (skeptic) |

## Patterns
- **Trade count killed 7 ideas** (0094–0096, 0099, 0100, 0103, 0104). Slow trend/regime rules make 2–4 trades a year; the 30-trade gate stays as pre-registered. Their high PFs rest on 1–3 trades.
- **Benchmark gates killed the two that traded enough** (0092, 0097): good PF, low drawdown, but 3–5%/yr against SPY's 11–13%, and below equal-weight / constant-mix.
- **0105** was the closest: passed every gate in its own spec, but fails the default vs-SPY gate (3.4%/yr vs 11.2%) and 2022 is 107% of build net (ex-2022 −$1.6k). Skeptic: REJECT.
- 0098/0102 (short-term edges) simply lost money after costs.

## Things the human should know
- **Spec gates were loosened for several ideas** (0092, 0093, 0094, 0098, 0100, 0102, 0105 replaced the default vs-SPY gate with a custom one). None passed anyway, but 0105 only looked alive because of that. Raw vs-SPY is reported for every idea.
- **Pre-test spec fixes (before any test, recorded in spec + journal):** 0092, 0097, 0103 cash cap changed from 0.97×(cash−P) to 0.97×cash−P (buffer was applied to the residual); 0099 weekly check also runs on the first bar; 0104 gate 7 wording clarified. These are not rule changes after results.
- **Code-review caught real latent bugs** in almost every idea (silent skips when a data bar is missing freezing exits; cash cap; first-bar check). Now fail-loud guards. known_bugs.md now has items up to #41; a few ids are duplicated by concurrent reviewers and could use renumbering.
- Per-idea evidence is in `lab/ideas/<id>/review.md`, `results/`, and (0105) `analysis.md`, `skeptic.md`.
- The skeptic for 0105 cited a "many-ideas PF hurdle" (1.3 + 0.02 × ideas). That is its own estimate, not a CLAUDE.md rule.
- Prior batch reports: `autopilot_report_batch8.md` (and earlier).
