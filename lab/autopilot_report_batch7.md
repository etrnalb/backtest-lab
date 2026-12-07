# Autopilot report: batch 7 (ids 0075-0086)

12 ideas, all rejected. No survivors. No holdout (--final) run on any idea. No idea reached the analyst or skeptic.

| id | idea | stage reached | key numbers | verdict |
|---|---|---|---|---|
| 0075 | Sector breadth gate (SPY/IEF) | build | PF 1.88; 21 trades (<30); 6.35%/yr vs SPY 11.17%; no-best PF 0.85 | rejected |
| 0076 | Stock-bond correlation hedge (70/30) | build | PF 1.58; 7.9%/yr vs SPY 11.17%, CM 8.04% | rejected (vs-SPY, vs constant mix) |
| 0077 | Credit dislocation swap | build | PF 1.67; 11.5%/yr vs 11.2%; no-best PF 1.08; overlay excess +0.13%/trip | rejected (no-best, vs-SPY, overlay excess) |
| 0078 | Dow theory confirmation | build | PF 1.76; 14 trades (<30); 5.8%/yr vs 11.2% | rejected |
| 0079 | Gap-down reclaim (intraday) | build | PF 0.80; 362 trades; -2.1%/yr | rejected |
| 0080 | Breadth washout swap | build | PF 1.76; 11.22%/yr vs 11.17%; overlay excess +0.15%/trip | rejected (vs-SPY, overlay excess) |
| 0081 | Low-beta stocks | build/unseen | PF 3.25 / 7.00; 12.24%/yr vs SPY 11.17%, EW 15.54% | rejected (vs-SPY build, equal-weight both periods) |
| 0082 | Commodity producer lag | build | PF 1.20; 5.0%/yr vs 11.2% | rejected |
| 0083 | Inflation breakeven tilt | unseen | PF 2.36 / 3.29; build 14.48%/yr vs 11.17%; unseen 12.99% vs SPY 13.19%, CM 12.79% | rejected (unseen vs-SPY and constant mix) |
| 0084 | Intraday momentum, last half hour | build | PF 0.52; 2307 trades; -12.7%/yr | rejected |
| 0085 | Bond-proxy residual reversal | build gates 1-5 pass | PF 1.39; 8.6%/yr vs 11.2%; overlay excess -0.24%/trip | rejected (vs-SPY, overlay excess) |
| 0086 | Curve bank tilt | build | PF 1.89; 25 trades (<30); 11.1%/yr vs 11.2% | rejected |

## Notes
- Closest misses: 0083 (unseen, 0.2 pts short of the constant-mix bar) and 0081 (PF 3-7, but trailed the same-list equal-weight).
- Pattern: nearly every rotation/overlay idea cleared the profit-factor gates but failed to beat SPY or the same-exposure benchmark.
- Strict test skipped for market-on-close-only strategies (strict equals build; known_bugs #29).
- known_bugs.md gained #28-#32 from reviewers (flash-crash prints, strict equals build, intraday extended-hours bars x2, ticker predecessor history).
- Data added: TIP, SHY (daily).
- Journal now has 87 idea rows (86 ids). Every try counts toward the higher bar.
- Reviewer for 0085 ran the engine over 2010-2022 for data checks (counts only, no P&L). Holdout (2023+) was not touched.
- Before any future holdout: scan 2023+ prices of the 0081 stock list for spin-off jump artifacts (reviewer's note).
