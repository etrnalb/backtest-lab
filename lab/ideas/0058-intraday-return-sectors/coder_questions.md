# 0058 coder questions

strategy.py has not been written. One point in spec section 3 needs an answer first.

QUESTION: How large is the SPY buy in the "fewer than 10 eligible" branch?
  (a) The whole account: qty = floor(0.998 * ctx.cash / close_t). This fits section 2 ("SPY is the holding before
      ranking is possible") and section 7 ("Fully invested in equities").
  (b) One slot: target = 0.25 * ctx.portfolio_value, i.e. "Each buy" applies to SPY too, leaving about 75% in cash.
  The "fewer than 10" bullet ends with "stop" and gives no size. The "Each buy" bullet comes after the "Otherwise" bullet,
  so it is unclear whether it covers the SPY buy.

Why it matters: daily data starts in 2010, so this branch should be active at the start of the unseen test
(Nov 2010 until ETFs have 252 bars, about early 2011). The two readings give different unseen results.

Please settle this in spec.md before any test is run.
