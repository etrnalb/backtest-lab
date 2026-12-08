# Backtest Lab 🧪

An AI agent team that invents trading ideas, codes them, tests them and tries to break them — so only survivors get anywhere near real money.

Eight Claude Code agents run each idea through a fixed gauntlet on a local backtester (free, unlimited, US stocks & ETFs only),
and a journal remembers every try, failures included.

## How it works

```mermaid
flowchart LR
    I[idea-agent<br/>writes spec + pass bar] --> C[coder<br/>strategy.py]
    C --> R[code-reviewer<br/>known-bug checklist]
    R -->|FAIL, max 3 rounds| C
    R -->|PASS| B[backtest-runner<br/>the gauntlet]
    B --> A[analyst<br/>trade stats]
    A --> S[skeptic<br/>tries to break it]
    S -->|SURVIVES| Z[risk-sizer<br/>position sizes]
    Z --> F[forward-tester<br/>paper trading]
    S -->|REJECT| J[(journal.csv)]
    B -->|fails a gate| J
    F --> J
    J -.lessons.-> I
    V{{holdout vault<br/>2023 → today}} -.->|final exam: once, only when the human says so| S
```

| Agent | Model | Job |
|---|---|---|
| `idea-agent` | sonnet | Brainstorms ideas and writes the exact rules and the pass bar **before any code exists** |
| `coder` | sonnet | Turns the spec into `strategy.py` from the template |
| `code-reviewer` | opus | Checks the code against `lab/known_bugs.md` (look-ahead, stuck positions, sizing); must say PASS before anything runs |
| `backtest-runner` | haiku | Runs the standard gauntlet on the local engine; stops at the first failed gate |
| `analyst` | sonnet | Turns results into standard metrics and a buy-and-hold comparison |
| `skeptic` | opus | Looks for overfitting, luck, data-mining and hidden risk; ends SURVIVES or REJECT |
| `risk-sizer` | sonnet | Position sizes per account size, worst case, stop-trading rules (survivors only) |
| `forward-tester` | sonnet | Paper-trading checklist and tracking log (survivors only) |

The orchestrator (`CLAUDE.md`) runs the loop and keeps the journal honest.

## The gauntlet

Daily strategies are tested on Yahoo data (2010 →); intraday strategies on Alpaca data (2016 →). Slippage is per fill.

| Test | Daily period | Intraday period | Slippage | Other |
|---|---|---|---|---|
| `build` | 2017-01 → 2022-12 | 2019-01 → 2022-12 | 5 bps | – |
| `unseen` | 2010-11 → 2016-12 | 2016-03 → 2018-12 | 5 bps | earlier period never used to design the rule |
| `slip2` | 2017-01 → 2022-12 | 2019-01 → 2022-12 | 10 bps | double costs |
| `strict` | 2017-01 → 2022-12 | 2019-01 → 2022-12 | 5 bps | stricter fill rules |
| `delay1m` | 2017-01 → 2022-12 | 2019-01 → 2022-12 | 5 bps | start delayed one month |
| `holdout` | 2023-01 → today | 2023-01 → today | 10 bps | `--final` only, once per idea (the final exam) |

Every idea declares a class before any code. **Class T** (trading rules) uses the default bar below. **Class A** (slow allocation / timing
rules) has no trade-count gate and is judged on the equity curve — enough allocation changes, CAGR ≥ 3%, beats the same assets without the signal,
beats SPY on return per unit of drawdown, survives 2× slippage and a delayed start, and isn't a one-year fluke (see `CLAUDE.md`, Protocol v2).
Before a spec is accepted, `tools/signal_count.py` measures how often the signal fires, using prices only.

**Optional engine models** (off by default; a strategy turns them on with an `engine = {...}` class attribute, so old results never change):
per-share commission, a gross-leverage cap (e.g. 4×), margin calls, interest on borrowed cash, a short-borrow fee, and a regular-hours-only
filter for intraday bars. Financing costs are reported in `stats.json`, not in the trade list. Covered by `tools/test_engine_models.py`.

Default pass bar for Class T (a spec may be stricter, never looser):

| Check | Pass |
|---|---|
| Build period | profit factor ≥ 1.3, ≥ 30 trades |
| Unseen period | profit factor ≥ 1.2, profitable |
| 2× slippage (10 bps per fill) | profit factor ≥ 1.2 |
| Strict fills / 1-month start delay | profit factor drops < 20% |
| Without best trade | profit factor ≥ 1.1 |
| vs holding SPY | higher yearly return, **or** worst drop at least 40% smaller with ≥ 70% of SPY's yearly return |

## Rules the lab never breaks

- **Pre-registration** — the pass bar is written in `spec.md` before any code. Change a rule after seeing results and it becomes a new idea id.
- **Every try counts** — failed, broken and abandoned ideas all get a journal row; the more ideas tested, the higher the bar.
- **One holdout exam** — the 2023 → today test runs once per idea, only after the skeptic says SURVIVES, and only when the human says "final exam".
- **Always versus buy & hold** — every verdict is compared with simply holding SPY (or the spec's benchmark).
- **No real money, ever** — agents never place live orders or touch broker accounts. Going live is the human's decision. API keys live only in `.env`.

## Results

<!-- RESULTS:START -->
**109 ideas tried · 2 survivors · 102 rejected · 2 broken · updated 2026-12-08**

| # | Idea | Market | Result | Reached | Key numbers |
|---|---|---|---|---|---|
| 0107b | ORB on Stocks in Play, scaled (S&P-100-2016), corrected sizing: per-position 0.8x equity… | Stocks | 🔴 rejected | build period | Build PF 0.75 (gate 1.3), 4,092 trades, win rate 17.9%, -51.8%/yr, worst drop -94.8% (SPY +13.5%/yr, -35.1%); every year lost money (2019 -42k, 2020 -23k, 2021… |
| 0107 | ORB on Stocks in Play, scaled to S&P-100-2016 universe (SSRN 4729284; 5-min opening range… | Stocks | ⚫ broken | code review FAIL (spec defect) | Not run (gauntlet never started). Smoke test Jan-2019 + reviewer 2017-H1 trace showed the pre-registered sizing is degenerate |
| 0106 | ORB on Stocks in Play (Zarattini/Barbon/Aziz, SSRN 4729284; 5-min opening range, top 20 b… | Stocks | ℹ️ info | not replicable | Not run; paper claims Sharpe 2.81, >1,600% net vs 198% S&P 500, 2016-2023 |
| 0105 | Bear-market rally fade (short SPY/QQQ/IWM 5 bars after +3% 3-day bounce below 200d mean;… | ETFs | 🔴 rejected | skeptic (passed all spec gates) | Build PF 1.77 (77 tr) 3.4%/yr DD -10.7%; unseen PF 1.59 (39 tr) 1.4%/yr DD -9.8%; slip2 1.65; delay1m 1.77; 6S mean short +0.93%/+0.78%, excess +1.19%/+1.56%;… |
| 0104 | Bond-volatility deleveraging gate (SPY/QQQ/IWM to cash while TLT 21d vol >= 1.5x 252d med… | ETFs | 🔴 rejected | build period | Build PF 3.02 but only 12 rows / 4 packages (needs 30); 7.5%/yr vs SPY 11.2%; DD -28.5% vs -33.7%; top-3 trades 93% of profit; no-best-3 PF 1.15 |
| 0103 | Overextension trim (halve SPY/QQQ/IWM/DIA sleeve when >= 10% above 200d mean; restore at… | ETFs | 🔴 rejected | build period | Build PF 6.26 (trade-level, inflated by trim rows) but 24 rows (needs 30; 20 trims + 4 end marks); 8.3%/yr vs SPY 11.2%; DD -29.3% vs -33.7%; 2022 -$5.3k |
| 0102 | Credit lags equity (buy HYG 5 bars after SPY 5d >= +2% while HYG captured <= 25%) | ETFs | 🔴 rejected | build period | Build PF 1.07 (48 tr; 0.2%/yr; DD -7.9%; 16% invested) vs SPY 11.2%/-33.7%; no-best PF 0.76, no-best-3 0.58 |
| 0101 | Core-satellite (70% SPY + 30% best 126d absolute-momentum of QQQ/IWM/EFA/EEM/VNQ/GLD; mon… | ETFs | 🔴 rejected | build period | Build satellite-only PF 1.07 (30 tr) vs gate 1.3; net +$1,687; no-best PF 0.84; engine line PF 3.41 inflated by SPY core mark row; yearly 8.3% vs SPY 11.2%, DD… |
| 0100 | Treasury duration trend ladder (TLT then IEF then SHY by 150d trend with 1% band) | ETFs | 🔴 rejected | build period | Build PF 3.03 but only 14 trades (needs 30); 3.7%/yr vs SPY 11.2%; DD -15.0% vs -33.7%; 2020 alone +$33.7k of $24.6k net; PF without best 3 trades 0.15 |
| 0099 | Stocks-versus-gold regime (SPY while SPY/GLD > 150d mean with 2% band; else GLD; weekly) | ETFs | 🔴 rejected | build period | Build PF 2.06 but only 16 trades (needs 30); 6.8%/yr vs SPY 11.2%; DD -27.4% vs -33.7%; no-best PF 1.16, no-best-3 0.60 |
| 0098 | Weekend volatility decay (SVXY Friday close to next close; 10% size; MOC) | ETFs | 🔴 rejected | build period | Build PF 0.83 (303 tr; -0.9%/yr; DD -11.8%; 20% invested) vs SPY 11.2%/-33.7%; no-best PF 0.79; 2017 +$6.4k then negative 2018-2022 (except 2021 flat) |
| 0097 | Index drawdown stop with rebound re-entry (SPY/QQQ/IWM; exit -8% from 252d high; re-enter… | ETFs | 🔴 rejected | benchmark gates (full gauntlet run) | Build PF 1.99 (43 tr) 4.9%/yr DD -16.5% vs SPY 11.2%/-33.7%; unseen PF 1.86 (42 tr) 3.6%/yr DD -16.7% vs SPY 13.2%/-18.6%; slip2 PF 1.92; delay1m 1.94 (-2.5%);… |
| 0096 | Threshold-band rebalancing premium (60% SPY/20% TLT/20% GLD; rebalance at 4-point drift) | ETFs | 🔴 rejected | build period | Build PF 12.89 but only 11 rebalance packages (19 rows; needs 30); 8.4%/yr vs SPY 11.2%; DD -22.5% vs -33.7% (33% smaller, needs 40%); +$43k of $62k net is end… |
| 0095 | Silver/gold ratio equity gate (SPY while SLV/GLD > 100d mean with 2% band; else IEF; week… | ETFs | 🔴 rejected | build period | Build PF 2.48 but only 11 trades (needs 30); 8.2%/yr vs SPY 11.2%; DD -26.5% vs -33.7%; no-best PF 1.10, no-best-3 0.47; 2022 -$37.9k |
| 0094 | Gold-dollar double confirmation (GLD while GLD > 100d mean and UUP < 100d mean) | ETFs | 🔴 rejected | build period | Build PF 0.64 (14 tr, needs 30; -1.5%/yr; DD -18.0%; 32% invested) vs SPY 11.2%/-33.7%; no-best PF 0.34 |
| 0093 | Credit carry with spread-trend stop (HYG and LQD held while ratio to IEF > 100d mean; 1%… | ETFs | 🔴 rejected | build period | Build PF 1.05 (20 tr, needs 30; 0.1%/yr; DD -15.4%; 85% invested) vs SPY 11.2%/-33.7%; no-best PF 0.56; 2022 -$11k erased the gains |
| 0092 | GTAA-5 ten-month trend (SPY/EFA/IEF/DBC/VNQ; 20% sleeves; monthly) | ETFs | 🔴 rejected | benchmark gate 6C (full gauntlet run) | Build PF 1.87 (31 tr) 3.5%/yr DD -16.5% vs SPY 11.2%/-33.7%; unseen PF 1.84 (28 tr) 2.3%/yr DD -11.8% vs SPY 13.2%/-18.6%; slip2 1.83; delay1m 1.84; 6C: CAGR<4… |
| 0091 | Turnaround Tuesday (SPY/QQQ/IWM/DIA after Monday <= -0.75%; MOC to Tuesday close) | ETFs | 🔴 rejected | unseen period (excess-over-baseline gat… | Build PF 2.01 (202 tr; 4.1%/yr; DD -3.2%; ~5% invested) vs SPY 11.2%/-33.7%; unseen PF 1.63 (196 tr; 1.9%/yr; DD -4.2%) vs SPY 13.2%/-18.6%; slip2 1.73; delay1… |
| 0090 | Treasury rate-spike reversal (TLT/IEF after 5d fall <= -1.75 sd; hold 5d) | ETFs | 🔴 rejected | build period (gate 6B(b) CAGR/DD); unse… | Build PF 1.73 (66 tr; 1.5%/yr; DD -7.8%; 14% invested) vs SPY 11.2%/-33.7%; unseen PF 1.41 (49 tr; 0.7%/yr; DD -4.0%) vs SPY 13.2%/-18.6%; slip2 1.44; delay1m… |
| 0089 | Calm-regime leverage vol target (17% target; SPY+SSO blend up to 1.5x; weekly) | ETFs | 🔴 rejected | build period (vs-SPY and constant-mix g… | Build PF 3.69 (53 tr; 11.95%/yr; DD -22.5%) vs SPY 11.17%/-33.7%, CM 11.96%/-37.7%; unseen PF 4.41 (55 tr; 11.99%/yr; DD -21.1%) vs SPY 13.19%/-18.6%, CM 15.70… |
| 0088 | Intra-region country-ETF reversal (2 long/2 short of 6 Europe and 6 Asia-Pacific; weekly) | ETFs | 🔴 rejected | build period | Build PF 0.95 (1633 legs; -2.4%/yr; DD -20.4%) vs SPY 11.2%/-33.7%; long PF 1.14 (+$16.3k), short PF 0.78 (-$29.9k); no-best PF 0.94 |
| 0087 | Competitor stock pairs (10 rival pairs; 60d z-score 2; market neutral) | Stocks | 🔴 rejected | build period | Build PF 1.03 rows / 1.10 pairs (570 rows, 285 pair trades; 0.45%/yr; DD -3.1%) vs SPY 11.2%/-33.7%; corr to SPY 0.07; mean pair trade +0.10% (bar +0.40%) |
| 0086 | Curve-steepening bank tilt (SPY to XLF+KRE while TLT/SHY 62d <= -3%) | ETFs | 🔴 rejected | build period | Build PF 1.89 (25 tr; 11.1%/yr; DD -34.0%) vs SPY 11.2%/-33.7%; no-best PF 1.36, no-best-3 0.67 |
| 0085 | Bond-proxy residual reversal (SPY to XLU/XLP/VNQ after 2-sd 5d residual drop vs SPY+IEF) | ETFs | 🔴 rejected | build period (vs-SPY and overlay-excess… | Build PF 1.39 (73 tr; 8.6%/yr; DD -40.7%) vs SPY 11.2%/-33.7%; unseen PF 1.44 (93 tr; 6.4%/yr; DD -22.1%) vs SPY 13.2%/-18.6%; slip2 1.33; delay1m 1.39; no-bes… |
| 0084 | Intraday momentum (first half-hour + 14:00 bar predict last half-hour; 30-min) | ETFs | 🔴 rejected | build period | Build PF 0.52 (2307 tr; -12.7%/yr; DD -41.8%) vs SPY 13.6%/-34.8%; long PF 0.48, short PF 0.55 |
| 0083 | Inflation-expectations tilt (TIP/IEF 63d: half SPY to XLE+XLB or QQQ; monthly) | ETFs | 🔴 rejected | unseen period (vs-SPY and constant-mix… | Build PF 2.36 (56 tr; 14.48%/yr; DD -31.3%) vs SPY 11.17%/-33.7%, CM 11.60%; unseen PF 3.29 (62 tr; 12.99%/yr; DD -18.8%) vs SPY 13.19%/-18.6%, CM 12.79%; slip… |
| 0082 | Commodity-to-producer lead-lag (SPY to XLE/XLB when USO/DBC ran 6pt ahead over 21d; weekl… | ETFs | 🔴 rejected | build period | Build PF 1.20 (66 tr; 5.0%/yr; DD -33.9%) vs SPY 11.2%/-33.7%; no-best PF 1.11, no-best-3 0.97 |
| 0081 | Betting against beta (20 lowest-beta of 95 large stocks; 252d; monthly) | Stocks | 🔴 rejected | build period (vs-SPY gate; equal-weight… | Build PF 3.25 (213 rows; 12.24%/yr; DD -28.8%) vs SPY 11.17%/-33.7%, EW 15.54%; unseen PF 7.00 (16.29%/yr; DD -10.9%) vs SPY 13.19%/-18.6%, EW 15.95%; slip2 3.… |
| 0080 | Breadth washout swap (SPY to QQQ+IWM for 5d after >=8 of 9 sectors fall >=1.5%) | ETFs | 🔴 rejected | build period (vs-SPY and overlay-excess… | Build PF 1.76 (73 tr; 11.22%/yr; DD -33.1%) vs SPY 11.17%/-33.7%; unseen PF 2.75 (12.88%/yr; DD -21.6%) vs SPY 13.19%/-18.6%; slip2 1.69; delay1m 1.76; overlay… |
| 0079 | Gap-down reclaim (index ETF gap <=-0.5% and first 30-min bar up; hold to close) | ETFs | 🔴 rejected | build period | Build PF 0.80 (362 tr; -2.1%/yr; DD -15.6%; invested 6%) vs SPY 13.6%/-34.8%; no-best PF 0.78 |
| 0078 | Dow theory confirmation (SPY after DIA+IYT 63d highs; IEF after both lows) | ETFs | 🔴 rejected | build period | Build PF 1.76 (14 tr; 5.8%/yr; DD -30.1%) vs SPY 11.2%/-33.7%; no-best PF 0.77 |
| 0077 | Credit dislocation swap (SPY to HYG/LQD for up to 10d after 2-sd 5d fall of ratio to IEF) | ETFs | 🔴 rejected | build period (vs-SPY and overlay-excess… | Build PF 1.67 (65 rows/32 overlay; 11.5%/yr; DD -28.8%) vs SPY 11.2%/-33.7%; unseen PF 2.01 (10.6%/yr; DD -21.9%) vs SPY 13.2%/-18.6%; slip2 1.59; delay1m 1.66… |
| 0076 | Stock-bond correlation hedge (70% SPY + 30% TLT when 126d corr<0 else cash; monthly) | ETFs | 🔴 rejected | build period (vs-SPY and constant-mix g… | Build PF 1.58 (47 legs/25 pkgs; 7.9%/yr; DD -24.9%) vs SPY 11.17%/-33.7%, CM 8.04%/-26.6%; unseen PF 2.83 (11.6%/yr; DD -8.4%) vs SPY 13.19%/-18.6%, CM 11.63%;… |
| 0075 | Sector breadth gate (SPY while >=6 of 9 sectors above 100d mean; else IEF; weekly) | ETFs | 🔴 rejected | build period | Build PF 1.88 (21 tr; 6.35%/yr; DD -30.4%) vs SPY 11.17%/-33.7%; no-best PF 0.85 |
| 0074 | Accumulation sectors (4 highest 63d volume-weighted close location of 14; monthly) | ETFs | 🔴 rejected | unseen period (vs-SPY and equal-weight… | Build PF 2.31 (122 tr; 15.25%/yr; DD -29.8%) vs SPY 11.17%/-33.7%, EW13 10.41%; unseen PF 1.92 (136 tr; 12.05%/yr; DD -25.4%) vs SPY 13.19%/-18.6%, EW13 14.36%… |
| 0073 | Overnight-return sectors (4 highest 252d close-to-open return of 14; monthly) | ETFs | 🔴 rejected | unseen period (equal-weight gate; all o… | Build PF 2.65 (53 tr; 16.07%/yr; DD -31.9%) vs SPY 11.17%/-33.7%, EW 11.23%; unseen PF 4.35 (14.49%/yr; DD -29.4%) vs SPY 13.19%/-18.6%, EW 14.60%; slip2 2.61;… |
| 0072 | Correction leverage sleeves (5 index ETFs; 2x from -10% until within 2% of 252d high) | ETFs | 🔴 rejected | build period | Build PF 1.51 (69 tr; 8.87%/yr; DD -55.8%) vs SPY 11.17%/-33.7%, CM 11.92%; no-best 1.42 |
| 0071 | Leveraged-ETF volume sentiment (half SPY; other half SSO when 2x volume share is low else… | ETFs | 🔴 rejected | unseen period (vs-SPY, constant-mix and… | Build PF 2.01 (39 tr; 12.30%/yr; DD -31.1%) vs SPY 11.17%/-33.7%, CM 10.94%; unseen PF 2.43 (8.67%/yr; DD -27.5%) vs SPY 13.19%/-18.6%, CM 15.24%; slip2 1.97 |
| 0070 | Illiquidity-shock sectors (4 highest 21d/252d Amihud ratio of 14; monthly) | ETFs | 🔴 rejected | unseen period (vs-SPY and equal-weight… | Build PF 1.66 (149 tr; 11.96%/yr; DD -36.3%) vs SPY 11.17%/-33.7%, EW13 10.41%; unseen PF 1.97 (12.47%/yr; DD -29.3%) vs SPY 13.19%/-18.6%, EW13 14.36%; slip2… |
| 0069 | Downside-beta premium sectors (4 highest relative downside beta of 14; 252d; monthly) | ETFs | 🔴 rejected | skeptic (all 7 tests passed) | Build PF 1.84 (96 tr; 13.03%/yr; DD -39.4%) vs SPY 11.17%/-33.7%, EW 11.23%; unseen PF 3.90 (15.67%/yr; DD -25.8%) vs SPY 13.19%/-18.6%, EW 14.60%; slip2 1.81 |
| 0068 | Style momentum (top 2 of 6 Russell style ETFs by 21d; monthly) | ETFs | 🔴 rejected | unseen period (vs-SPY gate; all PF gate… | Build PF 1.91 (85 tr; 14.18%/yr; DD -33.6%) vs SPY 11.17%/-33.7%; unseen PF 1.48 (7.51%/yr; DD -24.7%) vs SPY 13.19%/-18.6%; slip2 1.85; delay1m 1.92 |
| 0067 | Bond-confirmed sector trend (hold if sector and IEF 252d returns > 0; 14 sleeves) | ETFs | 🔴 rejected | build period | Build PF 2.70 (67 tr; 4.18%/yr; DD -27.3%) vs SPY 11.17%/-33.7%; no-best 2.13 |
| 0066 | Dollar cycle switch (EEM when UUP fell 21d, else SPY; weekly) | ETFs | 🔴 rejected | unseen period (vs-SPY and EEM-row gates) | Build PF 1.77 (78 tr; 14.0%/yr; DD -36.0%) vs SPY 11.2%/-33.7%; unseen PF 1.46 (6.6%/yr; DD -26.7%) vs SPY 13.2%/-18.6%; slip2 1.67; EEM-row PF 1.61 / 0.74 |
| 0065 | Large-cap lead on small caps (UWM for a week after SPY up week; else cash) | ETFs | 🔴 rejected | build period | Build PF 0.84 (74 tr; -7.9%/yr; DD -58.0%) vs SPY 11.2%/-33.7% |
| 0064 | Earnings-season industry drift (SPY core swap to 3 best sectors from day 25 for a month) | ETFs | 🔴 rejected | unseen period (overlay excess gate) | Build PF 2.06 (97 tr; 15.2%/yr; DD -32.9%) vs SPY 11.2%/-33.7%; unseen PF 2.29 (13.76%/yr; DD -22.3%) vs SPY 13.19%/-18.6%; slip2 1.98; sector mean excess +1.0… |
| 0063 | Low-skew sectors (4 most negative 252d skew of 14; monthly) | ETFs | 🔴 rejected | skeptic (all 5 tests passed) | Build PF 2.60 (70 tr; 15.69%/yr; DD -31.2%) vs SPY 11.17%/-33.7%; unseen PF 2.99 (15.65%/yr; DD -26.4%) vs SPY 13.19%/-18.6%; slip2 2.55 |
| 0062 | Quarter-end window dressing (SPY core swap to 3 best quarter-to-date sectors) | ETFs | 🔴 rejected | build period | Build PF 1.24 (97 tr; 6.1%/yr; DD -34.0%) vs SPY 11.2%/-33.7%; no-best 1.12; sector mean excess -1.04% |
| 0061 | Oil-shock timing (SSO after USO fell 21d; IEF after it rose; weekly) | ETFs | 🔴 rejected | build period | Build PF 0.81 (55 tr; -5.20%/yr; DD -62.8%) vs SPY 11.17%/-33.7%; no-best 0.69 |
| 0060 | Linked-industry lead-lag (3 of 7 followers by customer/supplier ETF month; monthly) | ETFs | 🔴 rejected | build period | Build PF 1.51 (127 tr; 11.33%/yr; DD -35.0%) vs SPY 11.17%/-33.7%; no-best 1.36 |
| 0059 | FOMC cycle: SSO in even weeks since the meeting; cash otherwise | ETFs | 🔴 rejected | build period | Build PF 0.81 (147 tr; -8.84%/yr; DD -60.7%) vs SPY 11.17%/-33.7%; no-best 0.77 |
| 0058 | Top 4 of 14 sector/industry ETFs by 12-month open-to-close return | ETFs | 🔴 rejected | build period | Build PF 2.62 (41 rows; 9.98%/yr; DD -39.7%) vs SPY 11.17%/-33.7%; no-best 2.03 |
| 0057 | Rate-regime sector rotation by 63d IEF return (monthly) | ETFs | 🔴 rejected | unseen period (vs-SPY gate; all PF gate… | Build PF 3.20 (76 rows; 15.85%/yr; DD -31.1%) vs SPY 11.17%/-33.7%; unseen PF 3.12 (12.68%/yr; DD -19.5%) vs SPY 13.19%/-18.6%; slip2 3.12; delay1m 3.24 |
| 0056 | Sector correlation-spike gate (SPY to IEF) | ETFs | 🔴 rejected | build period | Build PF 2.17 (21 rows; 8.1%/yr; DD -19.8%) vs SPY 11.2%/-33.7%; no-best 0.77 |
| 0055 | Buyback-window tilt (SPY+SSO in open windows; SPY+IEF in blackouts) | ETFs | 🔴 rejected | build period | Build PF 1.75 (55 rows; 8.3%/yr; DD -30.9%) vs SPY 11.2%/-33.7%; no-best 1.57; SSO mean row +2.39% |
| 0054 | SPY core to SSO 2x for 10 days after a VIXY spike peaks | ETFs | 🔴 rejected | build period | Build PF 1.64 (37 rows; 13.7%/yr; DD -33.7%) vs SPY 11.2%/-33.7%; no-best 1.42; 18 overlay rows PF 1.48 |
| 0053 | SPY core swap into sector ETFs after high-volume capitulation day (10d) | ETFs | 🔴 rejected | build period | Build PF 1.32 (151 rows; 8.85%/yr; DD -35.7%) vs SPY 11.17%/-33.7%; no-best 1.22; overlay PF 1.22; overlay mean +0.41% |
| 0052 | Stacked: 50% SSO + trend-filtered TLT/IEF/LQD/GLD/DBC/UUP | ETFs | 🔴 rejected | build period | Build PF 2.34 (54 rows; 11.28%/yr; DD -29.9%) vs SPY 11.17%/-33.7%; no-best 1.47 |
| 0051 | Stacked: 50% SSO + 0023 Donchian sleeve on 30 ETFs | ETFs | 🔴 rejected | build period | Build PF 1.96 (133 rows; 10.90%/yr; DD -33.2%) vs SPY 11.17%/-33.7%; no-best 1.29; sleeve PF 1.45 |
| 0050 | SPY core to SSO 2x on scheduled FOMC announcement days (MOC) | ETFs | 🔴 rejected | build period | Build PF 1.50 (95 rows; 10.48%/yr; DD -33.6%) vs SPY 11.17%/-33.7%; no-best 1.42; overlay PF 1.37; overlay mean +0.20% |
| 0049 | SPY core to SSO 2x during RSI2 oversold bounces (MOC) | ETFs | 🔴 rejected | build period | Build PF 1.65 (85 tr; 11.63%/yr; DD -36.8%) vs SPY 11.17%/-33.7%; no-best 1.56; overlay PF 1.60 |
| 0048 | Country-ETF long-term reversal (5 worst 3-year; monthly) | ETFs | 🔴 rejected | build period | Build PF 1.22 (360 rows; 5.6%/yr; DD -38.7%) vs SPY 11.2%/-33.7%; no-best 1.19 |
| 0047 | Residual short-term reversal on S&P 100 (10 worst beta-adjusted month) | Stocks | 🔴 rejected | build period | Build PF 1.38 (651 tr; 11.27%/yr; DD -38.7%) vs SPY 11.17%/-33.7%; no-best 1.36 |
| 0046 | Same-calendar-month seasonality (top 5 of 30 ETFs; monthly) | ETFs | 🔴 rejected | build period | Build PF 1.01 (287 rows; 0.36%/yr; DD -32.9%) vs SPY 11.17%/-33.7%; no-best 0.98 |
| 0045 | Tax-loss rebound switch (SPY core; 20 worst S&P 100 YTD mid-Dec to late Jan) | Stocks | 🔴 rejected | build period | Build PF 2.67 (126 tr; 10.8%/yr; DD -30.9%) vs SPY 11.2%/-33.7%; no-best 1.92; loser-leg mean +1.91% |
| 0044 | Pre-holiday drift (SPY/QQQ/IWM/MDY; MOC) | ETFs | 🔴 rejected | build period | Build PF 1.45 (216 rows; 0.95%/yr; DD -2.4%) vs SPY 11.17%/-33.7%; no-best 1.37; mean trade +0.12% |
| 0043 | Late-day momentum on 1% days (SPY/QQQ/IWM/DIA; 30-min) | ETFs | 🔴 rejected | build period | Build 2019-22 PF 0.65 (1441 tr; -6.54%/yr; DD -26.7%) vs SPY 13.6%/-34.8%; no-best 0.63 |
| 0042 | Seasonal sector rotation (cyclicals Nov-Apr; defensives May-Oct) | ETFs | 🔴 rejected | build period | Build PF 1.43 (252 rows; 9.22%/yr; DD -33.1%) vs SPY 11.17%/-33.7%; no-best 1.40 |
| 0041 | Predicted-announcement premium on S&P 100 (news days 1q and 1y ago; hold 10d) | Stocks | 🔴 rejected | build period | Build PF 1.07 (508 tr; 1.6%/yr; DD -17.3%) vs SPY 11.2%/-33.7%; no-best 1.05; mean trade +0.27% |
| 0040 | Levered balanced 2x (SSO 60 / UBT 40; monthly) | ETFs | 🔴 rejected | build period | Build PF 1.16 (144 rows; 7.2%/yr; DD -43.5%) vs SPY 11.2%/-33.7%; no-best 1.10 |
| 0039 | 12-1 month momentum on S&P 100 (top 10; monthly) | Stocks | 🔴 rejected | skeptic (all 5 tests passed) | Build PF 2.66 (194 tr; 21.7%/yr; DD -34.0%) vs SPY 11.2%/-33.7%; unseen PF 5.56 (25.8%/yr) vs 13.2%; slip2 2.62 |
| 0038 | Treasury month-end (TLT/IEF last 4 weekdays; MOC) | ETFs | 🔴 rejected | build period | Build PF 1.37 (144 tr; 1.49%/yr; DD -6.9%) vs SPY 11.17%/-33.7%; no-best 1.30; mean trade +0.13% |
| 0037b | Option-expiration week long (SPY/QQQ/DIA/IWM) (6% cash buffer) | ETFs | 🔴 rejected | build period | Build PF 0.83 (288 rows; -2.16%/yr; DD -24.2%) vs SPY 11.17%/-33.7%; no-best 0.80; mean trade -0.17% |
| 0037 | Option-expiration week long (SPY/QQQ/DIA/IWM) | ETFs | ⚫ broken | code review | Not run |
| 0036 | Inverse-volatility multi-asset (SPY/TLT/GLD/DBC; monthly) | ETFs | 🔴 rejected | build period | Build PF 1.28 (288 rows; 5.49%/yr; DD -20.2%) vs SPY 11.17%/-33.7%; no-best 1.25 |
| 0035 | Substitute-ETF pairs (6 pairs; 60d z-score 2; market neutral) | ETFs | 🔴 rejected | build period | Build PF 1.06 (362 legs; 0.61%/yr; DD -3.9%) vs SPY 11.17%/-33.7%; no-best 1.02; pair PF 1.20 |
| 0034 | Overnight reversal after weak close (IBS<=0.2; MOC to next open) | ETFs | 🔴 rejected | build period | Build PF 0.91 (1273 tr; -1.33%/yr; DD -14.6%) vs SPY 11.17%/-33.7%; no-best 0.89 |
| 0033 | Country-ETF overreaction to US moves hedged with SPY (1-day) | ETFs | 🔴 rejected | build period | Build PF 0.87 (3160 legs; -5.51%/yr; DD -29.8%) vs SPY 11.17%/-33.7%; no-best 0.85; package PF 0.55 |
| 0032 | Low-volatility sector selection (4 calmest of 14; 60d; monthly) | ETFs | 🔴 rejected | build period | Build PF 1.56 (288 rows; 11.16%/yr; DD -32.7%) vs SPY 11.17%/-33.7%; no-best 1.52 |
| 0031 | News-jump drift on S&P 100 (3 sd up day + 2x volume; hold 40d; 10 slots) | Stocks | 🔴 rejected | build period | Build PF 1.68 (282 tr; 11.42%/yr; DD -33.6%) vs SPY 11.17%/-33.7%; no-best 1.64 |
| 0030 | Volatility risk premium (SVXY 50% while VIXY < 10d mean) | ETFs | 🔴 rejected | build period | Build PF 1.22 (124 tr; 5.1%/yr; DD -26.0%) vs SPY 11.2%/-33.7%; no-best 1.13 |
| 0029 | Leveraged-ETF trend filter (8 2x ETFs while underlying > 100d mean; 1% band) | ETFs | 🔴 rejected | build period | Build PF 1.56 (148 tr; 8.88%/yr; DD -35.1%) vs SPY 11.17%/-33.7%; no-best 1.35 |
| 0028 | Utilities-signal beta rotation (SPY/QQQ/MDY vs XLU/XLP/XLV; 20d; weekly) | ETFs | 🔴 rejected | build period | Build PF 1.49 (237 rows; 10.3%/yr; DD -33.5%) vs SPY 11.2%/-33.7%; no-best 1.44 |
| 0027 | High-volume return premium on 19 US equity ETFs (top 5 of 50d volume; hold 20d) | ETFs | 🔴 rejected | build period | Build PF 1.26 (328 tr; 7.5%/yr; DD -38.1%) vs SPY 11.2%/-33.7%; no-best 1.23; mean trade +0.81% |
| 0026 | 52-week-high nearness across 14 sector/industry ETFs (hold 4; weekly) | ETFs | 🔴 rejected | unseen period (vs-SPY gate; all PF gate… | Build PF 2.40 (133 tr; 12.0%/yr; DD -32.9%) vs SPY 11.2%/-33.7%; unseen PF 2.47 (11.7%/yr; DD -18.3%) vs SPY 13.2%/-18.6%; slip2 2.30; delay1m 2.42 |
| 0025 | Volatility-managed index core (15% target; 21d vol; weekly; no leverage) | ETFs | 🔴 rejected | build period | Build PF 3.82 (128 rows; 7.15%/yr; DD -19.5%) vs SPY 11.17%/-33.7%; no-best 3.70; CAGR/DD 0.37 vs 0.33 |
| 0024 | Month-end rebalancing-flow switch (SPY/QQQ/IWM/MDY core to IEF when stocks beat bonds MTD) | ETFs | 🔴 rejected | build period | Build PF 1.64 (259 rows; 10.45%/yr; DD -28.6%) vs SPY 11.17%/-33.7%; no-best 1.58; mean switch edge +0.02% |
| 0023 | Donchian 100d-high/50d-low trend across 30 ETFs (10 slots) | ETFs | 🔴 rejected | benchmark gate (all PF gates passed) | Build PF 1.52 (127 tr; 3.5%/yr; -15.8% DD) vs SPY 11.2%/-33.7%; unseen PF 1.98 (6.0%/yr; -17.9%) vs SPY 13.2%/-18.6%; slip2 1.48; no-best 1.36 |
| 0022 | Credit risk-on gate (HYG/IEF > 50d mean) holding SPY/QQQ/IWM | ETFs | 🔴 rejected | build period | Build PF 1.06 (111 tr; 1.0%/yr; DD -40.9%) vs SPY 11.2%/-33.7%; no-best PF 0.89; 2021 +48k then 2022 -66k (whipsaw) |
| 0021 | Weekly sector laggard reversal (2 worst of 9 XL; SPY>200d) | ETFs | 🔴 rejected | build period | Build PF 1.06 (363 tr; 1.7%/yr; DD -39.8%) vs SPY 11.2%/-33.7%; no-best 1.04; 2018 -14.5k; 2020 -16.6k |
| 0020 | Monthly cross-asset momentum rotation (top 4 of 20 ETFs; 126d; >0) | ETFs | 🔴 rejected | build period | Build PF 1.22 (106 tr; 2.6%/yr; DD -36.9%) vs SPY 11.2%/-33.7%; no-best 1.09; 2019 -11.9k |
| 0019 | Turn-of-month hold on SPY/QQQ/IWM/MDY (day>=27 to day 3) | ETFs | 🔴 rejected | unseen period | Build PF 1.57 (284 tr; 5.4%/yr; -10.0% DD; +0.48%/trade) vs SPY 11.2%/-33.7%; unseen PF 1.12 (1.4%/yr; +0.14%/trade) vs SPY 13.2%/-18.6%; slip2 1.42 |
| 0018 | Oversold bounce across 30 ETFs (5 slots; daily Yahoo) | ETFs | 🔴 rejected | build period | Build 2017-22: PF 0.97; -0.5%/yr; -21.8% drop; 700 trades vs SPY 11.2%/yr, -33.7% |
| 0017 | UT Bot 3R + BE step trail (brother-in-law) | ES | 🔴 rejected | build period | 5-min: -$89k; PF 0.79; account blown 2022 |
| 0016 | Oversold bounce on SPY/QQQ/NVDA/AAPL/MSFT (cash in T-bills) | ETFs | ℹ️ info | complete | Edge real (PF 1.5-2.3) but far below buy & hold return |
| 0015 | Oversold bounce on top-100 stocks (10 slots) | Stocks | 🔴 rejected | backtest | ~6%/yr vs SPY ~13%; PF 1.13; -39% drop |
| 0014 | ES oversold bounce + 3% stop | ES | 🔴 rejected | both periods | Lower PF; deeper drawdown (stop clusters) |
| 0013 | ES oversold bounce (RSI2<10; >200d; exit >5d) | ES | 🟢 survivor | slippage + unseen | PF 2.66/2.09 (2-tick 2.62/2.09); worst trade ~-$2k per MES |
| 0012 | Dip-buying with new cash (18 rules) | SPY | 🔴 rejected | complete | No rule beat monthly buying in every period |
| 0011 | DCA day-of-week/month schedules | SPY | ℹ️ info | complete | All schedules within 0.07%/yr |
| 0010 | v13 + exhaustion exit near target | ES | 🔴 rejected | build period | -$7k; cut winners short |
| 0009 | v13 + estimated delta agrees | ES | 🔴 rejected | build period | Less profit; PF 1.55 vs 1.50 (noise) |
| 0008 | v13 + skip absorption candles | ES | 🔴 rejected | unseen period | Noise: +0.03 PF build / -0.03 unseen |
| 0007 | v13 + breakout volume confirm | ES | 🔴 rejected | build period | PF 1.21 vs 1.51; removed winners |
| 0006 | Volume profile HVN breakout v13 (30-day profile; hold overnight) | ES | 🟡 survivor-weak | all realism tests | PF ~1.5 (2019-26) / 1.46 (2010-16); 2-tick PF 1.50; failed on NQ; ~6.5%/yr per MES |
| 0005 | HalfTrend shorts on Bitcoin | BTC | 🔴 rejected | backtest | Lost money |
| 0004 | HalfTrend multi-timeframe (4H/1H/15m) | ES | 🔴 rejected | backtest | PF 1.10; weaker than buy & hold |
| 0003 | Squeeze for prop firm rules (flat by close) | MES | 🔴 rejected | backtest | Failed prop simulation |
| 0002 | Bollinger/Keltner squeeze longs (RTH) | MES | 🔴 rejected | unseen period | Profitable 2019-2026; failed 2010-2016 |
| 0001 | Levels: PDH/PDL/ONH/ONL fades + momentum | ES | 🔴 rejected | backtest | Lost money; few trades |

🟢 survivor · 🟡 weak survivor · 🔵 paper trading · 🔴 rejected · ⚫ broken · ⚪ spec only · ℹ️ info
<!-- RESULTS:END -->

## Lessons so far

- **Passing the profit-factor gates is easy; beating buy & hold is not.** Nearly every rejected idea has a decent profit factor and a small drawdown, but earns a fraction of SPY's return — often because it sits in cash most of the time.
- **Slow rules don't produce enough trades.** Trend and regime ideas that switch 2–4 times a year can't reach the 30-trade gate, and their high profit factors rest on one to three trades.
- **The oversold bounce is the one real edge found** (2-day RSI < 10, above the 200-day average, exit above the 5-day average): it works on indexes, but sits in cash most of the time and fails on single stocks (gap risk, costs). Its two survivors are older futures-based tests, outside today's stocks-and-ETFs-only scope.
- **Timing tricks didn't help** — dip-buying with new cash and day-of-week/month DCA schedules do no better than plain monthly buying.
- **Code review earns its keep.** The reviewer found a silent bug in almost every strategy (missing-bar freezes, cash buffers applied to leftover cash, first-bar checks) before it could cost a backtest its credibility.

## Run it yourself

**Requirements:** Python 3.9+ (standard library only), [Claude Code](https://claude.ai/code), and optionally a free Alpaca paper account for intraday data. Built and used on Debian.

```bash
git clone <this repo> backtest-lab && cd backtest-lab
python tools/data.py check          # Yahoo daily data should say OK
python tools/data.py get SPY QQQ IWM TLT IEF GLD   # saved to lab/data/, never downloaded again
```

Intraday ideas only: make a free Alpaca paper account, then `cp .env.example .env`, paste the keys in, `chmod 600 .env`.
Don't set `ANTHROPIC_API_KEY` unless you want pay-per-use API billing instead of your Claude plan.

```bash
claude      # start Claude Code in the repo, then:
```

| Command | What happens |
|---|---|
| `/brainstorm [theme]` | the idea-agent proposes 5 ideas, you pick |
| `/cycle <id or idea text>` | spec → code → review → gauntlet → analysis → skeptic → sizing → paper plan |
| `/paper <pdf or url>` | replicate a research paper: summary and claims → spec → code → review → gauntlet → analysis with a *Replication* table (paper vs ours) |
| `/autopilot N` | brainstorm N ideas and run them all without stopping for approval (never the holdout) |
| `/status` | ideas tried, survivors, paper trading, how fresh the data is |

### Research papers (`/paper`)

Give it a PDF (put it in `lab/papers/`, which is not committed) or a URL: `/paper lab/papers/some-paper.pdf`.

1. The idea-agent extracts the paper's exact rules and its **claimed numbers** into `paper.md` *before* any test, then writes a normal `spec.md`.
2. You see a short summary (claims, rules, class, pass bar, what we can't replicate) and say yes or change something.
3. Same loop and same pass bar as any idea: frequency check → coder → reviewer → gauntlet → analyst → skeptic. A paper's claims never lower the bar.
4. The analyst adds a **Replication** table: the paper's numbers next to ours, for build and unseen separately.

Replicate first: the paper's own parameters, no tuning. Papers are treated as untrusted text (rules and numbers only). If our data can't test it
honestly (full 7,000-stock universe, fundamentals, futures, options, pre-2010 history), it is journaled as `info` / `not replicable` and nothing else is
substituted. A scaled version (smaller universe, our own costs) gets a new idea id and says so: e.g. 0106 (paper, not replicable) → 0107 (scaled to the S&P 100 of 2016).
Every paper idea counts as a try, and the holdout stays closed until you say "final exam".

Data: `python tools/data.py list` shows what's saved; `python tools/data.py update` adds new bars (only when you ask).
Refresh the results table in this README with `python tools/update_readme.py`.

## Repository layout

```
CLAUDE.md                    orchestrator rules (gates, holdout, journal, no real money)
.claude/agents/              the 8 agents
.claude/commands/            /cycle /brainstorm /autopilot /status
lab/journal.csv              one row per idea tried, failures included
lab/gauntlet.json            the standard tests
lab/known_bugs.md            checklist the reviewer enforces
lab/ideas/<id>-<slug>/       spec.md, strategy.py, review.md, results/, analysis.md, skeptic.md, …
lab/autopilot_report*.md     summaries of past autopilot runs
lab/data/                    saved market data (not committed)
lab/universes/               symbol lists (sp100.txt today's; sp100_2016.txt reconstructed 2016 list)
templates/local_strategy.py  strategy template
tools/local_engine.py        the backtester (fill rules documented at the top)
tools/data.py                data download / update / list (`--end DATE` keeps intraday downloads out of the 2023+ vault)
tools/test_engine_models.py  checks for the optional engine models
tools/analyze_trades.py      stats from trades CSVs
tools/signal_count.py        frequency check: how often a rule changes state (prices only)
tools/constant_mix.py        benchmark for allocation ideas: same assets without the signal
tools/update_readme.py       refreshes the results table above
```

## Disclaimer

This is a research project, **not financial advice**. Backtests are simulations: they ignore real-world frictions such as borrow costs,
margin and partial fills, and past results don't predict future ones. The lab places no real trades and never connects to a brokerage account.
