# Known bugs checklist (the code-reviewer checks every item)

Several of these have already produced wrong results in this lab once.

## Look-ahead and timing
1. Only `ctx` may be used for data: no file reads, no global price lists, nothing that could reveal bars after `t`.
2. Default fills are the NEXT bar's open. `at="close"` (same bar's close) is allowed only if the spec says market-on-close.
3. Daily bars are labelled 3:00 pm CT of their day; intraday bars with their START time. A rule like "at 2:55 pm" on
   5-minute bars means the bar labelled 14:55 (it closes at 15:00).
4. Indicators need enough history: check `len(ctx.closes(sym, n)) == n` before using an n-bar average, and set `warmup_bars`.
5. An indicator computed from a window (e.g. RSI from the last 60 closes) must not include future bars and must be
   recomputed each bar, not cached from an earlier bar by mistake.

## Positions & orders
6. **No position may exist without live exit logic.** *(Burned us: stocks held 5–10 years because their exit signal
   stopped updating when they left a universe.)* Every held symbol must be checked for exits every bar.
7. Count pending buy orders before opening new positions, or more positions than slots get bought.
8. Don't place a second exit while one is pending (`ctx.pending(sym)`); cancel stops/targets when exiting by market (`ctx.close` does).
9. Stop + target must share an `oco` id so one cancels the other.
10. Size from `ctx.portfolio_value` and the current price; whole shares > 0; total allocation ≤ 100% unless the spec says leverage.
11. A reversal (long → short) must be explicit; the engine records the old trade when the position crosses zero.

## Data & universe
12. A fixed list of single STOCKS chosen today = survivorship bias (they're today's winners). ETF lists are fine;
    single-stock ideas must state this risk in the spec, and the skeptic discounts their results.
13. ETFs launched after 2010 simply have no bars before launch; code must handle a symbol missing from `bars`.
14. Prices are split + dividend adjusted: fine for returns, but price levels before dividends are lower than the real
    quotes, so absolute price thresholds ("buy under $50") are wrong. Use relative rules.
15. Intraday data starts 2016 (Alpaca); daily data starts 2010 (Yahoo). Specs must use the matching gauntlet periods.

## Reporting
16. Strategies don't print inside loops; results come from the engine's trades.csv and stats.json.
17. The `Params` line in stats.json must show the test's dates and slippage; if it doesn't, the run is invalid.

## Added by reviewer
18. **The engine never checks cash** (`Engine.fill` just subtracts; negative cash is allowed, with no interest and no rejection).
    Any buy sized from today's close but filled at the next open, or sized from equity while held positions have grown,
    can push exposure above 100% = silent free leverage. Cap buys by available cash (cash + proceeds of exits filling at
    the same open − pending buys) with a small buffer for the gap and slippage. *(Found in 0018: 100.23% exposure in 2017 H1.)*
19. **Scaled positions (partial sells / adds) change what trades.csv means.** The engine books each partial sell as its own row
    at the running average cost; buys make no row; `Entry Time`, MAE/MFE and entry fees stay tied to the FIRST entry and are
    not reset by later adds. So Trades = trims + end-of-test closes (not round trips), PF is inflated by trims of a rising core
    holding, the end-of-test rows are usually the biggest (the "without best trade" gate removes a mark-to-market, not an edge),
    and holding-time / MAE stats are meaningless. Reviewer must flag this to the analyst; judge such ideas on equity-curve gates.
    *(Found in 0025.)*
20. **A market-on-close buy on the test's LAST bar becomes a zero-length round trip.** `run()` discards the pending
    next-open exit and closes the position at the last close, which is the same price as the entry. The row has
    Entry Time == Exit Time and P&L = −2×slippage, and it is not a real trade of the strategy. It is conservative but
    inflates Trades and slightly lowers PF. Analyst: drop or flag rows with Entry Time == Exit Time for MOC strategies.
    *(Found in 0034.)*
21. **A % buffer on close-based sizing is not a cash cap.** When the book is flat at entry, cash = equity, so "cap by cash" adds
    nothing. Only the size of the overnight gap matters. Before accepting an X% buffer, check the largest next-open/close gap on
    the actual entry signal days. Index ETFs gapped about +6% on 2020-03-13. *(Found in 0037: ~103.8% exposure with a 2% buffer.)*
    Also note that `local_engine.py run` prints a summary line with performance; reviewers should send it to /dev/null.
22. **Multi-leg / hedged ideas: one trades.csv row per leg, not per signal.** A hedged entry (e.g. 7 country ETFs + an SPY
    hedge) books each leg as its own row sharing one `Entry Time`; `Trades`, per-row PF, win rate and "without best trade"
    then measure unhedged legs (dropping the best row usually removes one hedge leg). Reviewer must tell the analyst to judge
    on packages (sum P&L − Fees by `Entry Time`) and equity-curve gates. Also: with `at="close"` entries, anything opened on the
    final bar is closed by the engine at the same close → rows with Entry Time = Exit Time and P&L = −slippage. *(Found in 0033.)*
23. **Same-bar round trips (enter at a bar's open, exit at that bar's close) have Entry Time == Exit Time on EVERY row.**
    This is legitimate, not the #20/#22 end-of-test artefact. Applying the "drop rows with Entry Time == Exit Time" rule to such
    a strategy deletes all its trades, and holding-time stats are always 0. Reviewer must tell the analyst which case applies;
    for #20/#22 the artefact is only the row(s) on the test's final bar. *(Found in 0043.)*
24. **Spin-off adjustment artifacts in the Yahoo data create fake one-day jumps.** Example: DHR 2016-07-05 closes +61.2% vs the
    prior close (Fortive spin-off; the pre-spin history is over-adjusted). Real P&L for anyone holding across it is fake, and
    volume/price "event" detectors treat it as news. Reviewer: for single-stock ideas, scan the universe for |daily return| > 25%
    and confirm each one is a real move (earnings etc.) before PASS; tell the skeptic which ones are artifacts. *(Found in 0041.)*
    *Reviewer note (0039 audit):* the damage is not limited to positions held across the jump. Any lookback signal (12-1
    momentum, N-day high, relative strength) sees the fake jump for the whole lookback window. In 0039, DHR ranked 3rd-6th
    (true rank 39-76) on every monthly signal from 2016-09 to 2017-07 and was held for 11 months only because of the artifact.
    For ranking ideas, check whether each artifact ticker's rank changes once the jump is removed.
25. **Hard-coded calendars (FOMC, CPI, earnings dates...) that end before the test window ends fail silently.** Rules like
    "k weekdays since the last event" keep counting past the last listed date, so the strategy drifts into permanent cash
    (or permanent exposure) with no error. Reviewer: compare the last listed date with the END of every test that will run
    (including holdout), and ask for a fail-loud guard (e.g. raise if d > last date + 60 days). *(Found in 0059: list ends
    2022-12-14; holdout would sit in cash from about 2023-01-31.)*
26. **Instrument conversions break volume series silently.** SMH was the Merrill HOLDRS trust until 2011-12-19/20, then the VanEck
    ETF under the same ticker: Yahoo dollar volume drops ~6x overnight (no split, prices continuous). Any rule using a long volume
    or dollar-volume baseline (Amihud, relative volume, turnover) is distorted for the whole lookback after the break. In 0070,
    SMH ranked #1 on every monthly signal 2011-12..2012-08 from this alone. Reviewer: for volume-based ideas, scan each symbol
    for step changes in the 60-day median dollar volume (>3x) and confirm each is real. *(Found in 0070.)*
27. **Dollar volume from dividend-ADJUSTED closes drifts with yield.** lab/data stores adjusted c, so c*v of older bars is
    scaled down by the dividends paid since. Comparing dollar volume across symbols with different yields (SPY ~2% vs SSO/QLD
    ~0-0.5%) over a long window biases ratios by ~yield difference per year. Usually small; reviewer should estimate it vs the
    signal's typical move and tell the skeptic. *(Found in 0071: ~1-1.5% tilt of a 1-year median, vs ~5% weekly gauge moves.)*
28. **Flash-crash high/low prints distort range-based indicators.** Yahoo daily bars keep extreme intraday prints such as
    2015-08-24 (XLK/XLF/XLV/XBI high-low range about 20% of the close) and 2010-05-06 (KRE 28%). Close-location, ATR, stochastics,
    Williams %R and range-breakout rules treat these as real, and they are heavy-volume days. Reviewer: for range-based ideas,
    scan for (h - l) / c > 15% and check whether removing those days changes any signal inside their lookback windows; tell the skeptic.
    *(Found in 0074: one holding out of 4 changed on 2015-11-02.)*
29. **The `strict` gauntlet test only changes limit-order fills.** `strict_fills` adds the $0.01 edge only to limit orders. For a
    strategy using only market orders (next_open or MOC), `strict` gives the same result as `build`, so gate 4 "strict" passes
    automatically and tells you nothing. Reviewer: say so in review.md so the analyst/skeptic don't count it as evidence; only
    delay1m actually tests anything there. *(Found in 0083.)*
30. **Alpaca intraday files include pre-market and after-hours bars, also on early-close days.** On NYSE half-days
    (July 3, day after Thanksgiving, Dec 24) the files still have bars labelled 12:00-15:30 CT, including 14:30. These
    are thin after-hours prints. A rule such as "exit on the 14:30 bar", "previous close = last bar of the day" or "close
    of the 15:00 bar" silently uses after-hours prices. Every day also has a 15:00+ after-hours bar. `TimeInvested` counts
    all these bars, so it understates regular-session exposure by about 2x.
    Reviewer: for intraday ideas, check that:
    - every label rule is restricted to regular-session labels (08:30-14:30 CT, or 08:30-11:30 on half-days);
    - "previous close" comes from the 14:30 bar, or the 11:30 bar on half-days;
    - no entry or exit can land on an after-hours bar.
    *(Found while reviewing 0079; 0079 handles it correctly.)*
31. **Intraday files include EXTENDED-HOURS bars, and the closing auction lands in the bar AFTER the last regular bar.**
    lab/data/30Min (Alpaca) has bars labelled 03:00-18:30 CT (pre-market from 04:00 ET, after-hours to 20:00 ET). So "the last
    bar of yesterday", `history(...)[-1]` of the previous date, "the first bar of today", or a day's high/low/volume all silently
    use thin pre/after-hours prints, and on early-close days bars labelled 12:00-14:30 still exist (after-hours), so a rule keyed
    on the 14:00/14:30 labels trades after-hours unless early-close dates are excluded. Also the 16:00 ET closing-auction print is
    time-stamped in the bar labelled 15:00 CT (12:00 CT on early closes): its volume spikes there. The 14:30 bar's close is the last
    trade before 16:00 ET, not the official close. Reviewer: confirm every "previous close" / "today's open" / session-range rule
    selects bars by regular-session label (08:30-14:30 CT, 08:30-11:30 on early closes), and tell the skeptic that "market-on-close"
    at the 14:30 bar's close is an approximation of the auction price. *(Found in 0084, which handles it correctly.)*
32. **A surviving ticker can carry a different company's price history.** After a reverse merger the survivor keeps the
    acquirer's listing: TMUS before 2013-05-01 is MetroPCS (1-for-2 reverse split plus a cash distribution; the -15.8% close
    on 2013-05-01 may be partly an adjustment artifact, below the #24 25% scan). Betas, momentum and volatility computed
    across the switch describe the old company. Reviewer: for single-stock ideas, list tickers whose history before a
    merger/listing date belongs to a predecessor and tell the skeptic which test periods they touch. *(Found in 0081.)*
33. **Calendar rules that replace a "next bar" definition must cover EVERY NYSE closure in every test, holdout included.**
    "Last bar of the week/month" read literally needs bar t+1 (look-ahead, #1), so coders switch to a holiday rule
    ("Friday, or Thursday if Friday is closed"). An incomplete holiday list makes it miss the period silently (no signal, legs held
    2 periods). The usual gap is **Juneteenth** (NYSE holiday since 2022; Fri 2026-06-19, observed Fri 2027-06-18), plus
    unscheduled closures (national days of mourning, weather). Reviewer: compare the rule's signal dates with the real SPY calendar
    for 2010-2022, list holidays that fall on the period's last weekday through the holdout end, and require a fail-loud guard
    (raise if a period ends with no signal). *(Found in 0088: exact for 678/678 weeks 2010-2022, but would skip 2026-W25.)*
34. **Leveraged-ETF blends need a gap allowance scaled by leverage, and the engine does not fill in placement order.**
    A cash cap priced at the signal close (`avail // close`) with a 1% target buffer protects only against a ~1% blended gap;
    SSO/QLD-type legs gap ~2x the index, so at 1.5x effective exposure an index gap of only ~0.6% pushes cash below zero.
    Also, same-bar orders fill in the strategy's `symbols` order (process_orders per symbol), not "sells first"; harmless only
    because cash is unchecked (#18). Reviewer: haircut sell proceeds and gross up buy prices per leg (about the leg's
    leverage x the largest index gap on buy-fill days), and check the first flat bar of every test. *(Found in 0089: unseen first
    fill 2010-11-02, SPY +0.75% / SSO +1.56% gap, about 100.2% invested with negative cash.)*
35. **Grouping multi-leg rows by `Entry Time` alone merges different packages that enter on the same bar.** #22 says to
    sum legs sharing an Entry Time, but in a book of independent pairs/packages several can fill on the same open. In 0087
    (10 stock pairs) 2 of ~25 pair entries in 2017 H1 shared an Entry Time with another pair (4 rows each), which would
    corrupt pair-level PF, mean pair return and "without best trade". Reviewer: when packages are independent, tell the
    analyst to group by (Entry Time, package id), e.g. the pair's two symbols, and to drop the best PACKAGE for gate 5.
    *(Found in 0087.)*
36. **`ctx.pending(sym)` returns EVERY open order, exits included.** Code that uses it to mean "has a pending buy" (e.g. to
    subtract pending-buy notional from cash in a cash cap, or to count slots) also catches the symbol's own pending exit
    sell, often with a stale cache of the old buy size. In 0090 round 2, an ETF signalling on the same bar as the other
    ETF's 5-bar exit would have been sized ~10x too small (48 vs 494 shares). This never happened in 2010-2022, so build and unseen
    looked clean and it would have bitten only in paper/holdout. Reviewer: wherever pending orders feed sizing or slots,
    require a side filter (`o.qty > 0`) and build a synthetic case where an exit and a new signal share a bar. *(Found in 0090.)*
37. **A strict multi-bar date-alignment check turns ONE missing bar into ~N bars with no exit logic.** Rules like "process only if
    the last N bars of A, B, C have identical dates" return early before the exit check, so a single missing bar of any signal
    symbol freezes a HELD position for the whole N-bar window (#6). It fails silently and only in data you haven't scanned
    (holdout/paper). Reviewer: scan 2010-2022 for mismatches and require a fail-loud guard (raise on a mismatch after warmup,
    at least while held) rather than a silent skip. *(Found in 0094: window 105; synthetic 1-bar UUP gap held GLD to end of data.)*
38. **In a rebalancing / scaled book, group rows into packages by `Exit Time`, not `Entry Time`.** #22/#35 say to sum legs
    sharing an Entry Time, but in a fixed-weight rebalancing book every row keeps the FIRST fill's Entry Time (#19), so all
    rebalance trims plus the end-of-test closes share one Entry Time (0096 build: every row 2017-01-04). Grouping by Entry
    Time merges the whole test into one "package", and gate 5 "without best trade" becomes meaningless. Reviewer: tell the
    analyst to group by Exit Time (one rebalance = the sells filling on one open), and to treat the end-of-test rows as
    mark-to-market, not a package. *(Found in 0096.)*
39. **Signals computed on ADJUSTED backtest closes will differ in paper/live trading, where quotes are UNADJUSTED.** Monthly-payer
    bond ETFs (HYG, JNK, LQD, TLT...) drop ~0.3-0.5% on each ex-dividend date in real quotes, but not in lab/data. Any short-lookback
    return rule whose threshold is about that size ("HYG 5-day return <= 0.5%") fires on ex-div weeks live but never in the backtest.
    Reviewer: for return-threshold ideas on high-yield symbols, compare the threshold with the per-period dividend and tell the
    forward-tester to compute the signal on adjusted closes (or add dividends back). *(Found in 0102.)*
40. **After-hours events land in the NEXT daily bar, so a spec's event date can differ from the bar that carries the move.**
    Yahoo daily bars are regular-session close-to-close. SVXY's "Feb 5 2018 -80%" (XIV termination, after the close) appears in the
    Tue 2018-02-06 bar (-83%); the Mon 2018-02-05 bar is only -32%. A Friday-close to Monday-close strategy therefore never holds
    the -83% bar, and a spec sizing or risk argument built on "the -80% Monday" describes something the backtest did not simulate.
    Reviewer: for every tail event the spec names, find the bar that carries it and say whether the strategy held that bar; tell
    the skeptic when the tail was dodged by timing luck rather than measured. *(Found in 0098.)*
37. **A "processed bar" filter with a long alignment window freezes the whole strategy silently.** Requiring "last N bars
    have identical dates across symbols" means ONE missing or extra date in any symbol makes every bar fail the filter for the
    next N bars (~5 months for N = 105). If exit checks / held-position sweeps sit below that `return`, #6 is broken for the
    whole window, and the periodic signal is skipped with no error. Related: setting a "period seen" marker (e.g. `last_week`)
    before a guard that can skip the check silently consumes the period. Reviewer: run exit/held sweeps before any alignment
    `return`, and require a fail-loud guard (raise when the primary symbol has a bar but the filter rejects it, or when a new
    period's check cannot run). Scan the data for misaligned dates through 2022; holdout is unscanned by rule. *(Found in 0095:
    0 misaligned dates 2010-2022, so build/unseen were unaffected.)*
    *Reviewer note (0101):* the same class also bites when the alignment check is a per-symbol `continue` inside a ranking loop
    (no early return, so no frozen position). One missing bar silently drops the symbol from the ranking for N bars. A missing
    bar of the CALENDAR symbol (SPY) misaligns every candidate, so the book goes to cash for N bars. A held symbol with no bar at t
    gets a stale-close sizing estimate, and its sell fills later than the new buy, so gross goes above 100% (#18). Same fix:
    raise after warmup on any missing bar or date mismatch.
37. **A cash buffer applied to the RESIDUAL is not a buffer.** `B = 0.97 × (cash − P)`, where P goes up by the full notional
    of each buy placed in the same loop, gives every later buy 97% of what is left. The sum tends to 100% of cash
    (synthetic test in 0092: $29,990 committed against a 0.97 × $30,000 = $29,100 cap with 4 buys), so any positive gap
    makes cash negative (#18). Reviewer: when several buys can go out on one bar, require the buffer on the total
    (`B = 0.97 × cash − P`) and test it with a low-cash case where every symbol signals. *(Found in 0092.)*
38. **A once-per-period latch set before the per-symbol checks freezes exits silently.** `if month == last: return;
    last = month`, followed by per-symbol `continue`s (no bar, history dates don't match, too little history), means a
    symbol that can't be processed on the period's first bar is skipped for the whole period. If one date is missing
    inside a 215-bar date-alignment window, a held position goes about 10 months with no exit check (#6). This can't be
    seen in data that happens to be clean. Reviewer: require a separate "done" flag per symbol, set only after the symbol
    was actually checked, plus a raise if a HELD symbol can't be checked. *(Found in 0092; 0 date mismatches 2010-2022,
    so it would only have hit holdout/paper.)*
37. **An initial-position block that `return`s early swallows the first periodic evaluation.** Specs often say both "at the first
    bar of the test, buy X" and "evaluate on the first bar of each week/month". If the code opens X and returns, the period
    marker is already consumed, so the first week/month is never evaluated, even when the signal says to be elsewhere. This is
    silent and depends on the start date, so a single test can be affected while the others look clean. Reviewer: for every gauntlet
    start date (not holdout), compute the signal on the first processed bar and check whether it disagrees with the
    initial position. If the spec is contradictory (buy X AND switch away gives >100% gross), require one consistent reading
    in both spec and code. *(Found in 0099: unseen starts Mon 2010-11-01 with ratio/M = 0.964 < 0.98 (switch to GLD), but
    the code holds SPY until 2010-11-08.)*
37. **A data-alignment guard that silently `return`s freezes exit logic for the whole lookback.** Rules like "process only if the
    last N bars of every symbol share dates" are a good data check. But if the code just skips the bar, ONE missing or extra bar
    in any file (common after `data.py update` with Yahoo) blocks every bar for the next N bars, with positions held and no error.
    This breaks #6. Real 2010-2022 data can be perfectly aligned, so build and unseen look clean and the freeze appears only in
    holdout or paper trading. Reviewer: when all symbols have a bar at t but the N-bar dates differ, require a fail-loud `raise`,
    not a silent skip. Check this with a synthetic run where one bar is dropped while positions are held. *(Found in 0104: one dropped TLT bar kept
    the sleeves held straight through a volatility spike with no exit.)*
    *Reviewer note (0104 round 2):* a raise that fires ONLY while held/pending still leaves a silent freeze of ENTRIES: when flat
    (stress-state cash, or the very first bars of a test) one bad bar keeps the book in cash for N bars with no error. Require the
    raise on every mismatch after warmup, not only while held, and test it with a bar dropped while flat.
39. **A warm-up longer than the data before a test's start leaves the strategy in forced cash while the benchmark is already counted.**
    The engine skips `on_bar` until the first symbol's cursor reaches `warmup_bars`, but it builds the equity curve and BenchCAGR/
    BenchMaxDD from the test's start date. Daily data begins 2010-01-04, so warmup_bars > ~210 pushes the first processed bar past the
    unseen start (2010-11-01): with 255 the first signal is 2011-01-06, giving 47 forced-cash bars while SPY rose +8.2%. That biases
    vs-SPY, CAGR and constant-mix/invested-fraction gates against the strategy in unseen, silently. Reviewer: for daily ideas, compute
    the first processed date of each test (SPY bar index = warmup_bars), report the forced-cash span and the benchmark move over it,
    and tell the analyst to show a secondary comparison from the first fill. *(Found in 0097.)*
38. **Short books: cash never limits anything, and gross exposure can drift over the cap with no new trade.** A short sale
    *credits* cash, so the #18/#21 cash checks are meaningless for a short-only book. The real limit is gross/PV, and it grows
    by itself when the shorted prices rise, because short notional goes up while PV goes down. A 90% short book reaches 100% after a
    uniform rise of about 5.6%. The engine also models no borrow fee, margin interest or margin call. Adjusted prices do make a short
    pay dividends, which is correct. Reviewer: run an instrumented pass (no P&L) that records gross/PV at each open after fills
    and at each close, and report the maximum and the dates. Also check that any "entry fill price" reference uses the fill-bar open
    (the strategy can't see the engine's slippage) and count the decisions that differ from open x (1 ± slip).
    *(Found in 0105: 101.4% gross at the close of 2020-03-26 from an intraday rally on a 3-short book; 0 stop decisions changed.)*
41. **A fail-loud alignment guard that is silent "when flat" still swallows the FIRST entry.** The #37 fix "raise only while held /
    pending" leaves one silent hole: a missing or extra date inside the N bars before a run starts keeps an always-invested strategy in
    cash for up to N bars, with no error. Gauntlet starts are safe when the pre-start data is scanned clean, but a fresh paper-trading start is not.
    Reviewer: run a synthetic test that drops one bar just before the start, and tell the forward-tester to assert date alignment
    before day 1. *(Found in 0100 round 2: one IEF bar dropped on 2016-11-15 moved the first buy from 2017-01-04 to 2017-06-30.)*
    *Reviewer note (0095 round 2):* the flat exemption is never needed for always-invested strategies, because the engine calls `on_bar`
    only after `warmup_bars` and the 2010-2022 data has no mismatches. An unconditional raise gave no false raise on any pre-holdout window.
    When the reviewer's fix asked for an unconditional raise, require that form and treat a narrowed "only when exposed" guard as a PROBLEM.
41. **A fail-loud alignment guard is bypassed by an earlier "symbol missing at t" `return`.** Code often does
    `if A not in bars or B not in bars: return` and only then checks the N-bar dates and raises. One missing bar inside the data is
    caught on the NEXT bar, when the dates no longer match. But if one symbol's file simply ENDS early (a stale or failed
    `data.py update`, or a delisting), every later bar takes the silent `return`. The held position then gets no exit logic until
    the end of the data (#6). The engine keeps iterating on the union of dates, and this happens even when the missing symbol is
    the calendar/benchmark symbol. Reviewer: run a synthetic test that truncates each signal symbol's file mid-test while a position
    is held, and require a raise in the "symbol missing" branch too (at least while a position is held). *(Found in 0099 round 2:
    GLD file cut at 2018-06-13, SPY held silently to 2018-12-31.)*
    *Reviewer note (0103, applies to the 0092 "buffer on the residual" item):* the spec itself can prescribe the buggy formula
    ("qty = floor(min(w × PV, 0.97 × (cash − P)) / close)"). The coder then implements it literally, and the round-1 review
    missed it because the code matched the spec. A position-size cap (w × PV) that binds first hides it in 2010-2022. In 0103 it
    bound on every restore, 0 cash-capped, closest case 184 vs 140 shares. It is still reachable once sleeves drift (mock case:
    98.8% of cash committed by 2 restores; a 2% gap makes cash negative). Reviewer: check the spec's sizing formula as well as the
    code, and ask for a spec erratum (`0.97 × cash − P`) before any test runs.
42. **Absolute price/ATR thresholds on Alpaca intraday bars also see FUTURE splits.** `data.py` downloads 5Min bars with
    `adjustment=all` at download time (2026), so every split up to then rescales 2016-2022 prices: AAPL 4:1 (2020), AMZN and
    GOOG/GOOGL 20:1 (2022), WMT 3:1 (**2024**), T (WBD spin-off 2022). A rule like "ATR14 > $0.50" or "price > $5" then
    silently drops names that a trader at the time would have kept. This is worse than the dividend drift in #14, and it leaks post-2022 information into the
    2016-2022 universe. Reviewer: for any absolute threshold on intraday data, count the excluded symbol-days per symbol and year, and
    require raw prices (or split-factor un-adjustment) or a relative threshold. *(Found in 0107: 10% of symbol-days excluded by
    ATR > $0.50, e.g. WMT 213/213 and AAPL 174/213 days in 2016.)*
43. **A strategy leverage cap equal to 1 / maintenance_margin means a margin call at the first adverse close.** With the engine's
    `maintenance_margin` m and gross/equity L at the fill, a margin call fires after an adverse move of
    x > (1/L - m)/(1 - m) for a long and x > (1/L - m)/(1 + m) for a short (m = 0.25: (4/L - 1)/3 and (4/L - 1)/5). At L = 4 that is 0%, and after slippage and commission even a close AT
    the trigger triggers it. The margin call, not the strategy's stop, becomes the exit, and it also cancels every pending order (E1 in
    0107 review). Reviewer: whenever `maintenance_margin` is on, compute the adverse-move tolerance at the strategy's real
    leverage, and count exits by tag (margin call / stop / close) in a short instrumented run. *(Found in 0107: 68 margin calls
    in 125 sessions; 72 of 127 exits were margin calls.)*
44. **Ticker reuse across a data gap carries another company's history into rolling statistics.** Alpaca files can contain two
    companies under one ticker with a gap between them: DOW = Dow Chemical to 2017-08-31, then Dow Inc. from 2019-04-02; MON =
    Monsanto to 2018-06-06, then a SPAC from 2021-03-16 (-92%). A rolling "previous N sessions" deque spans the gap, so ATR, average
    volume and the RV baseline mix the two companies (DOW passed every 0107 filter on 15 days from 2019-04-03 with an RV measured
    against Dow Chemical's volume). Reviewer: scan each symbol for session gaps > 5 trading days through 2022 and require a history
    reset on a gap. *(Found in 0107; complements #32.)*
45. **Data holes that look like halts, and circuit-breaker days, hit many symbols at once.** Alpaca 5Min files have gaps that
    cover a whole block of symbols on the same day, often an alphabetical block:
    - 2021-10-25: about 55 S&P 100 names (AIG ... XOM) have ONLY the 09:30 ET bar.
    - 2022-01-26: SLB ... XOM lack 15:00-16:00 ET, although the stocks traded.
    - The market-wide Level-1 halts of 2020-03-09/12/16/18 remove 2-4 bars from EVERY stock. On 03-16, 16 names have no
      09:30 ET bar at all.

    Effects:
    - A "complete sessions only" rule silently drops the most volatile days from ATR, volume and RV baselines.
    - A "held symbol must have a bar" guard either crashes or, if relaxed, turns a data hole into an overnight carry.

    Reviewer: for intraday specs, scan the build and unseen periods for days where many symbols miss bars. Report them to the
    analyst/skeptic, and check that the strategy's halt handling is spec'd (not improvised). *(Found in 0107b round 2.)*
46. **An end-of-bar "cancel pending orders" sweep can cancel an exit placed earlier in the same on_bar.** Exemption sets that
    are cleared when the exit is placed (e.g. `halt_marks.discard(s)` right after `ctx.close(s)`, then `cancel` for symbols
    not in `halt_marks`) remove the exit they were meant to protect. The position is left with no stop and no exit (#6).
    Reviewer: for every order placed on the last bar of a session, trace it through the day-end cancel loop. Keep exemptions until
    the position is flat. Test this with a synthetic "first bar back is the last bar" case. *(Found in 0107b round 2: a halt-carry
    exit was cancelled and the run hit a KeyError the next morning.)*
