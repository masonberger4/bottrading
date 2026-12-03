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

## P1, the look at 2014-18 (look 4 of 5; coordinator's approval 18:59 UTC; module pushed at 32be430 before the run; run once)
Integrity first: S1 rebuilt on the look's path equals the registered run on all 768 days of 2010-13.
Pass rule written before the run: P positive with t >= 1 on 2014-18 and S2 positive alone. RESULT: LOOK PASSED.

| row (2014-18, 1,247 days, after costs) | Sharpe | t | t at 2x costs | $ a year | drawdown | by year, $k |
|---|---|---|---|---|---|---|
| S1 intraday momentum, sized | 0.83 | 1.84 | 0.77 | 13,120 | 28,346 | +17, +19, -16, -3, +48 |
| S1 fixed size | 0.87 | 1.93 | | 13,785 | 20,887 | |
| S2 trend, 24 ETFs | 0.04 | 0.08 | -0.13 | 562 | 27,363 | +3, +18, -20, +18, -16 |
| S2 long-or-flat | 0.08 | 0.18 | | 1,262 | 40,036 | |
| S3 vol-managed SPY | 0.43 | 0.96 | 0.93 | 6,821 | 24,434 | |
| S3 capped at 2 | 0.56 | 1.24 | | 8,868 | 19,971 | |
| **P = S1 + S2 at equal risk (JUDGED)** | **0.69** | **1.54** | 0.57 | 11,020 | 32,068 | +11, +29, -27, +15, +28 |
| P3 = S1 + S2 + S3 | 0.61 | 1.36 | | 9,679 | 20,529 | |
| secondary: plain half-and-half mix | 0.66 | 1.46 | | 10,439 | 32,416 | |

Reading it:
- P kept about half its choosing-years size (Sharpe 0.69 against 1.24, or against 0.97 for the plain mix). One losing
  year in five (2016). All twelve years together (two windows, 2,925 days): t about 3.4, Sharpe about 1.0. Still below
  the counted bar of 4.14.
- The sleeves swapped places. S1 held up and was better than on the choosing years (0.83; before costs 1.31, t 2.9;
  NQ 1.13, ES 0.49, YM 0.37). S2 made nothing (0.04; "positive alone" by $2.8k in five years, which is zero in any
  honest sense; negative at twice the costs). 2014-18 was a known poor stretch for trend following.
- S3 against holding SPY: alpha t -0.11. No sign that volatility management adds to simply holding the market here.
- So what is supported: the two together make a modest profit after costs with no reliance on the market's direction;
  neither sleeve is shown alone; the size to expect is nearer Sharpe 0.7 than 1.2.
- 2014-18 is now SPENT for P1's rules. 2023-26 is untouched (it would be look 5 of 5, the last).

## Independent review of P1 and the look (2026-12-03, thread "Re-check the profitable pair's results")
Full text: `review_p1/REVIEW.md`; own scoring `review_p1/rescore.py`. All 17 registered rows match a scoring written from
PREREG_P1.md alone, and the stored result files reproduce byte for byte. No lookahead in the rules, costs as written, no
sealed-year number in any file, look rule frozen before the run. Corrections and cautions:
- The four circuit-breaker days of March 2020 (03-09, 03-12, 03-16, 03-18) are missing from every choosing-year row,
  because the 380-bar tradable-day rule is only known after the close and the window is S1's scored days. With them in:
  P Sharpe 1.20, t 3.10 (2.11 at twice the costs), still a pass; S2 0.77, t 2.06; S2 long-or-flat 0.57, t 1.53; plain
  mix 0.91, t 2.45. 2014-18 has no such day.
- The integrity line above should read 816 days, not 768.
- $5 a side is low for market orders on ES (about $8) and for the micros (about $12 to $15 in ES terms); S1 has nothing
  left at twice the costs, so the paper test must book real fees and the bid / ask.
