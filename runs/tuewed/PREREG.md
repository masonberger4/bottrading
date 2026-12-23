# Tuesday close to Wednesday close, long ES (written and pushed before any return was read)

Mase, 2026-12-23: "I buy ES right before close every Tuesday I can and hold 24 hours and sell right before close on
Wednesday. I don't take a trade if Tuesday or Wednesday are holidays that prevent me from trading. I'm the test for $1k
trades" and "This trade has no stop loss".

**Rule.** Buy ES at 15:59 New York on Tuesday, sell at 15:59 on Wednesday. No stop, no target, no filter. Price = open of
the 15:59 one-minute bar, traded (unadjusted) prices. Skip the week if Tuesday or Wednesday is a full NYSE closure. On a
13:00 early close the 12:59 bar stands in. "Close" is read as the 16:00 stock close, not the 17:00 futures halt.

**Size.** One contract every trade: one ES ($50 a point) and, apart, one MES ($5 a point). Changed before the run on
Mase's word (08:18 UTC): "Do the trades in terms of number of contracts bought not dollar amount like $1,000".

**Costs, a round trip at Schwab** (audit_2026-12-04 addendum): ES $4.50 commission + $2.80 fees + $12.50 spread = $19.80;
MES $4.50 + $0.74 + $1.25 = $6.49.

**Years.** ES one-minute bars of 2010-09..2013 and 2019-22 (`runs/loop/fut_hist.py`). 2014-18 and 2023 on stay sealed
and are not read. Repeat on other years: SPY total return less the bill rate, close to close, 1993-02..2010-08
(`runs/profit/daily_data.py`), no costs.

**Passes only if all hold:** (a) mean after MES costs positive with t >= 2 on the pooled ES years; (b) positive after MES
costs in 2010-13 and in 2019-22 separately; (c) before costs, mean above the mean of the other four one-session holds.
Nothing is tuned; no variant of the hold, day or hour will be tried.
Power: about 360 trades at about 1.2% a day gives a standard error near 6 bp, so only an edge of about 12 bp a trade or
more can reach t 2. A miss is therefore "not shown", not "proved absent".

**Rows counted** (`registry.csv`, 7): TW0001 ES at E-mini costs, TW0002 ES at MES costs (judged), TW0003 the SPY repeat,
TW0004-07 the other weekday holds as controls. Shared count 1,741 before, 1,748 after. No look or confirmatory slot used.
Description only, not counted: Fed-decision Wednesdays apart from the rest, each year, worst trades.
