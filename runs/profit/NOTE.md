# Profit lane notes

## P1, scored once 2026-12-03 (pre-registration dc5a992, coordinator's go 18:57 UTC)
Window 2010-09..2013 plus 2019-22, after costs, daily statistics, dollars with one day's standard deviation = $1,000.

| row | days | Sharpe | t | t at 2x costs | 2010-13 | 2019-22 | $ a year | drawdown |
|---|---|---|---|---|---|---|---|---|
| S1 intraday momentum, sized (ES+NQ+YM) | 1,798 | 0.50 | 1.33 | 0.08 | -0.12 | 1.05 | 7,932 | 27,986 |
| S1 fixed size | 1,798 | 0.62 | 1.65 | | 0.08 | 0.98 | 9,801 | 20,692 |
| S2 trend, 24 ETFs | 1,798 | 0.84 | 2.24 | 2.05 | 0.77 | 0.89 | 13,308 | 21,617 |
| S2 long-or-flat | 1,798 | 0.91 | 2.43 | | 0.70 | 1.11 | 14,451 | 22,582 |
| S3 vol-managed SPY (market premium) | 1,798 | 0.72 | 1.93 | 1.90 | 1.11 | 0.45 | 11,458 | 27,018 |
| S3 capped at 2 | 1,798 | 0.99 | 2.65 | | 1.23 | 0.79 | 15,755 | 17,239 |
| **P = S1 + S2 at equal risk (JUDGED)** | 1,678 | **1.24** | **3.21** | 2.22 | 0.85 | 1.56 | 19,724 | 20,583 |
| P3 = S1 + S2 + S3 | 1,678 | 1.28 | 3.30 | 2.52 | 1.20 | 1.35 | 20,299 | 21,563 |

P PASSES its written test (t >= 2, positive in each period alone, positive at twice the costs). It is below the counted
bar (3.21 against 4.14). A pass earns only the request for the 2014-18 look. P by year, $: 2010 107, 2011 12,829,
2012 14,777, 2013 12,115, 2019 19,269, 2020 29,636, 2021 16,079, 2022 26,526 (no losing year). Against SPY: beta -0.19,
alpha t 3.21. Correlation of S1 and S2: -0.05.

What weakens it, read after the score (description, no new row):
- About 0.6 of P's t comes from the 120 warm-up days the scaling rule drops (the first 60 scored days of each period),
  on which S1 happened to lose 22 daily standard deviations. The plain half-and-half mix over all 1,798 days: Sharpe
  0.97, t 2.59. Still above 2, but that is the fairer size.
- S1 alone is not shown: t 1.33, a loss in 2010-13 (costs of 1.66 bp a round trip at 1.76 fills a market-day), nothing
  left at twice the costs (t 0.08). Before costs Sharpe 0.97, t 2.6. By market: ES 0.88 (t 2.3), NQ 0.64, YM -0.24.
  The paper's 1.33 was at about 0.2 bp a round trip on SPY.
- S2 carries P. On its own 23.9 CHOOSE years (1999..2013, 2019-22): Sharpe 0.46, t 2.24 (2.11 at 2x). Its mean gross
  exposure is 3.2 times equity (40% volatility a position, as published), so it needs futures or a margin account.
- S3 is the market: against holding SPY its alpha has t 1.83 on 24.8 years; SPY itself had Sharpe 1.07 on this window.
- These are well-known effects; the choosing years were known to be kind to them (2020, 2022 for trend; a rising market).
  Only the sealed years can say more.
