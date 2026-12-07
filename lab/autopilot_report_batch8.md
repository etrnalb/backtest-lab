# Autopilot report: batch 8 (ids 0087-0091)

5 ideas, all rejected. No survivors. No holdout (--final) run on any idea. No idea reached the analyst or skeptic.
Batch 7 report is saved in lab/autopilot_report_batch7.md.

| id | idea | stage reached | key numbers | verdict |
|---|---|---|---|---|
| 0087 | Competitor stock pairs (10 pairs, z=2 reversion) | build | PF 1.03 rows / 1.10 pairs; 0.45%/yr; DD -3.1%; corr to SPY 0.07 | rejected (PF, CAGR floor, pair gates) |
| 0088 | Country-ETF reversal within Europe and Asia-Pacific | build | PF 0.95; -2.4%/yr; long PF 1.14, short PF 0.78 | rejected |
| 0089 | Vol-targeted SPY/SSO leverage | build + unseen | PF 3.69 / 4.41; 11.95% / 11.99%/yr vs SPY 11.17% / 13.19%, CM 11.96% / 15.70% | rejected (vs SPY, constant mix) |
| 0090 | Treasury rate-spike reversal (TLT/IEF) | build + unseen | PF 1.73 / 1.41; 1.5% / 0.7%/yr; ~14% invested | rejected (CAGR/DD ratio, unseen excess) |
| 0091 | Turnaround Tuesday | build + unseen | PF 2.01 / 1.63; 4.1% / 1.9%/yr; ~5% invested | rejected (unseen excess over baseline) |

## Notes
- Spec amendments before any test (ids kept): 0088 signal bar changed from a next-bar definition (look-ahead) to a holiday-calendar rule; 0090 sizing changed to cash-capped (gross exposure exceeded 100% on gap days).
- Review rounds: 0088, 0089, 0090 each needed 1-2 fix rounds (Juneteenth missing; leveraged-ETF gap allowance; pending-sell counted as pending buy). All fixed before testing.
- Bars departed from CLAUDE.md defaults: the idea-agent replaced the vs-SPY gate with benchmark-matched gates for 0087, 0088, 0090, 0091 (low-exposure or market-neutral books cannot beat SPY by construction). None would have survived the default gate either; raw vs-SPY is reported in each journal row.
- PF-style gates keep passing for low-exposure ideas (0090, 0091) while the return/risk gates fail: the edges are real but too small to matter next to SPY.
- known_bugs.md gained #33-#36 (calendar rules, leveraged-ETF gap allowance, grouping multi-leg rows, ctx.pending includes sells).
- Journal now has 92 idea rows (91 ids). Every try counts toward the higher bar.
