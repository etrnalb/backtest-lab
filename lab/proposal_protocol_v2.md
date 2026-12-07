# Protocol v2 — design notes

Status: **APPROVED and applied 2026-12-06** (human said "just do what's best"). Decisions on the open questions: keep A4 as drafted (no 70%-of-SPY-return floor); A2 stays a fixed 3% CAGR; holdout rule unchanged for Class A. Applied to `CLAUDE.md`, the idea-agent / analyst / backtest-runner agents, `tools/signal_count.py` and `tools/constant_mix.py`. `lab/gauntlet.json` is unchanged (same tests, same periods). Note: the idea-agent already asked for a mechanism and ≥ 20 trades/yr; the new part is the measured frequency check and the batch-mix rule.
If approved, it applies only to ideas registered **after** approval. Past rejections stay rejected; nothing is re-tested to rescue it.

## Why

106 ideas tried; the only ones that held up are a futures oversold bounce and one weak volume-profile idea. In batch 9 (14 ideas):
- 7 died on the ≥ 30-trade gate (slow rules make 2–4 trades a year; PFs of 2–12 on 11–24 trades say little).
- 2 traded enough but earned 3–5%/yr against SPY's 11–13% and failed the constant-mix test too.
- The specs predicted 10–40 trades/yr; the rules delivered ~3. Nobody checked before coding.

## Change 1 — two classes of idea, declared in the spec before any code

**Class T — trading rule** (enters and exits positions on a signal; short holds): today's bar, unchanged
(PF ≥ 1.3 and ≥ 30 trades in build, etc., default vs-SPY gate).

**Class A — allocation / timing** (long-only ETFs, changes weights or exposure on a slow signal; holds for weeks to months):
no trade-count gate and no profit factor. Judged on the equity curve, same periods as today:

| # | Check (Class A) | Pass |
|---|---|---|
| A1 | Evidence of enough decisions | ≥ 12 allocation changes in build and ≥ 8 in unseen, **and** the spec's expected count (from the frequency check, Change 2) was within 2× of the measured count |
| A2 | Absolute return | CAGR ≥ 3% in both build and unseen |
| A3 | Beats the same assets without the signal | CAGR ≥ constant-mix CAGR + 0.5 pt in both periods (constant mix = same assets, fixed weights chosen to match the strategy's average exposure) |
| A4 | Beats SPY on return per unit of pain | CAGR ÷ \|max drawdown\| ≥ SPY's in both periods **and** worst drop ≥ 25% smaller |
| A5 | 2× slippage | CAGR drops < 20% |
| A6 | 1-month start delay | CAGR drops < 20% (`strict` still equals `build` for market-order-only code, so it is not evidence) |
| A7 | Not one episode | Dropping the best calendar year, CAGR still ≥ 2%; no single year is > 60% of total profit |

Why A4 and not the old "higher return or 40% smaller drop with 70% of return": the old test compares raw return with a bull
market. A4 asks the question that matters for a defensive strategy — is the pain worth the ride — without requiring it to be
a leveraged bet. It is looser than today's bar in one way (no 70%-of-SPY-return floor) and stricter in others (A3, A7, both periods).

**Anti-gaming:** the class is written in `spec.md` and the journal before code. It cannot be changed after results; switching class
is a new idea id. Class A ideas count toward the "number of ideas tried" exactly like Class T ones.

### Sanity check against batch 9 (not a re-test; numbers already in the journal)

SPY Calmar: build 11.2 ÷ 33.7 = 0.33; unseen 13.2 ÷ 18.6 = 0.71.

| Idea | Build CAGR ÷ DD | Clears A4 in build? |
|---|---|---|
| 0092 | 3.5 ÷ 16.5 = 0.21 | no |
| 0097 | 4.9 ÷ 16.5 = 0.30 | no (unseen 0.22 vs 0.71 also no) |
| 0095 | 8.2 ÷ 26.5 = 0.31 | no |
| 0096 | 8.4 ÷ 22.5 = 0.37 | **yes** — would have continued to unseen and the constant-mix test |
| 0099 | 6.8 ÷ 27.4 = 0.25 | no |
| 0100 | 3.7 ÷ 15.0 = 0.25 | no |
| 0101 | 8.3 ÷ 31.9 = 0.26 | no |
| 0103 | 8.3 ÷ 29.3 = 0.28 | no |
| 0104 | 7.5 ÷ 28.5 = 0.26 | no |

Honest reading: the new bar would have let **one** more batch-9 idea (0096) continue; it would not have rescued the rest. Most
rejections are because the ideas are not good, not because the bar is unreachable. The change mainly stops good-looking slow
ideas from dying on an irrelevant gate, and saves compute; it is not a way to manufacture survivors.

## Change 2 — frequency check before any spec is accepted

New helper `tools/signal_count.py` (to be written; standard library only): given the symbols and a signal definition, it counts
signal events per year over the build and unseen periods using **only prices** — no returns, no P&L, nothing from 2023+.
The idea-agent must put in every spec: `class`, `expected events/yr`, `measured events/yr`. Rules:
- Class T with measured < 30 trades / 6 years → rewrite the rule, or declare it Class A only if it truly is an allocation rule.
- Class A with measured < the A1 minimum → drop it before any code is written.
This removes the "spec says 10–40 trades/yr, rules give 3" failure and saves a coder/reviewer/runner pass per idea.

## Change 3 — idea generation

For the idea-agent (`.claude/agents/idea-agent.md`):
1. Every idea states a **mechanism**: who is on the other side of the trade, and why the edge should persist (flows, forced
   selling, index rules, rebalancing, overnight drift, tax-date behaviour) — not just "the price trended".
2. Per batch of N ideas: at most N/3 from the trend / regime / momentum-rotation family; at least N/3 must differ in horizon
   (intraday-to-weekly holds, or cross-sectional ranking) or in universe (not just SPY/QQQ/IWM/TLT/GLD).
3. Read the rejected rows in `lab/journal.csv` first; do not repeat a rejected mechanism with a new parameter.
4. Prefer ideas where the null result is itself useful (e.g. "does X add anything over holding?").

## Change 4 — operating rule

No more batches of the current kind. Run protocol v2 on a small batch first (suggest 5) and review the funnel
(how many fail at frequency check / build / unseen / skeptic) before scaling up.

## What I would change if approved (not done)

- `CLAUDE.md`: add the Class A table next to the default gate table; add "class and expected events/yr in every spec".
- `.claude/agents/idea-agent.md`: Changes 2 and 3. `.claude/agents/analyst.md` / `backtest-runner.md`: Class A gates.
- New `tools/signal_count.py` and, for A3, a small shared `tools/constant_mix.py` (batches 8–9 each wrote their own copy).
- `README.md` gauntlet section: mention the two classes.

## Open questions for the human

1. Is A4 (Calmar ≥ SPY's, drawdown ≥ 25% smaller, no 70%-return floor) the right trade-off, or do you want to keep a return floor?
2. A2: is 3% CAGR a meaningful floor for you (cash currently pays more than that)? Suggest "cash yield + 2 pt" if you want it tied to rates.
3. Should the holdout rule stay exactly as is for Class A (once per idea, only on "final exam")? I recommend yes.
