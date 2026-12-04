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

## P2, scored once 2026-12-03 (pre-registration 67e30c5, correction and builders 7542743, coordinator's go 19:14 UTC)
Window 2010-09..2013 plus 2019-22, after costs, daily statistics, dollars with one day's standard deviation = $1,000.

| row | days | Sharpe | t | t at 2x costs | 2010-13 | 2019-22 | $ a year | drawdown |
|---|---|---|---|---|---|---|---|---|
| S1L intraday momentum through a limit order | 1,798 | 0.18 | 0.49 | -0.41 | -0.40 | 0.70 | 2,903 | 36,676 |
| S1L with every fill at $5 | 1,798 | 0.05 | 0.12 | | -0.61 | 0.63 | 738 | 47,412 |
| S4 month-end Treasuries (IEF, last 3 days) | 1,798 | 0.92 | 2.44 | 1.93 | 0.96 | 0.88 | 14,521 | 19,593 |
| S4 control: IEF on all other days | 1,798 | -0.49 | -1.31 | | -0.06 | -0.84 | -7,773 | 82,211 |
| S5 six-currency carry | 1,798 | 0.27 | 0.72 | 0.54 | 0.22 | 0.33 | 4,260 | 29,792 |
| S6 dollar carry | 1,798 | 0.13 | 0.36 | 0.25 | 0.02 | 0.23 | 2,133 | 47,679 |
| **Q = S4 + S5 + S6 at equal risk (JUDGED)** | 1,678 | **0.70** | **1.82** | 1.30 | 0.51 | 0.86 | 11,174 | 26,346 |
| Q on its own window (2007-03..2013 + 2019-22) | 2,610 | 0.48 | 1.54 | 0.98 | 0.30 | 0.82 | 7,616 | 38,874 |
| B = S1L + S2 + S4 + S5 + S6 (holds seen sleeves) | 1,678 | 1.17 | 3.01 | 2.15 | 0.76 | 1.51 | 18,494 | 23,824 |

### A. The limit-order rule for S1: NOT CONFIRMED, and clearly worse
- D = S1L - S1: -1.57 bp a day, t -7.9 (2010-13: -1.41, t -4.6; 2019-22: -1.70, t -6.6). S1 itself reproduces P1 exactly
  (Sharpe 0.50, t 1.33).
- 7,887 orders: 68% filled at the limit, 24% marketable at the next open (S1's own fill), 8% never traded through and
  were chased. The chased 8% gave up 11.2 bp each. Those are the breakouts that keep running, which is where S1 makes
  its money: before costs S1L makes Sharpe 0.52 against S1's 0.97.
- The cost saved (about 0.7 bp a day) is a third of the price lost. Break-even maker cost: minus $3.32 a side, so no fee
  level rescues it. The same holds with every fill at $5 (row 2).
- So S1's cost is the price of getting in at once, and a resting order at the decision price does not avoid it. S1 stays
  on market orders. Closed: no other rest time, offset or tick rule is to be tried on these years (that would be tuning).

### B. The basket Q: NOT CONFIRMED (t 1.82 against 2), positive in both periods and at twice the costs
- The plain mix over all 1,798 days (description) has t 2.17, so the written 126-day rule cost Q about 0.35 this time;
  the rule was written first and stands. Q against SPY: alpha t 1.14.
- Month-end Treasuries carry it: Sharpe 0.92 (the paper says 0.88), t 2.44, about the same in both periods, the 2019-22
  half being after the paper's sample. 88 months, 58% positive, +18.7 bp a month after costs (the paper: +17 gross on
  futures). The paper's own control agrees: other days lose (Sharpe -0.49), difference t 3.18 (259 hold days at +7.7 bp
  against 1,539 other days at -1.3 bp). On IEF's own 15.4 choosing years: Sharpe 0.84, t 3.31, t 2.6 at twice the costs.
  By year, $: 2010 13,305; 2011 13,035; 2012 22,647; 2013 -218; 2019 17,672; 2020 20,444; 2021 -6,290; 2022 23,011.
  It is one sleeve of three picked out after the score, so it is a lead, not a result: it was not a judged row.
- The two carry sleeves made nothing: 0.27 and 0.13 on the window, zero on their own 10.8 years (-0.01 and 0.02). That
  matches the reports that carry in the large currencies has been flat since 2008. Not to be re-proposed on these ETFs.
- Correlations are all small (largest: dollar carry with ETF trend, 0.29; month-end Treasuries with S1 -0.05, with S2 -0.03).
- B is printed for the trader's view only: it holds S1 and S2, whose choosing years were already seen, and S1L, which is
  worse than S1.

### What follows (recommendations; the coordinator decides)
1. Keep S1 on market orders in the paper test.
2. Month-end Treasuries is the one new lead. It is one IEF round trip a month. It has never been looked at on 2014-18
   or 2023-26. Options: paper-trade it beside P (slow: 12 trades a year), or pre-register it alone and spend the last
   look on it together with P. Not asked for here.
3. Carry is closed on these six ETFs.

Counts after P2: registry 17 scored rows (PR0001-PR0017) plus 9 look rows. Shared count 1,465. Confirmatory 4 of 5
(Q, not confirmed). Looks 4 of 5. Ledger N 1,422 (bar 4.14), untouched.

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

## P3, an exploratory screen, scored once 2026-12-03 (pre-registration 48a9550; no confirmatory slot, no look)
Brief: low-cost, published, unrelated sleeves on data we have, choosing years only, every row counted, a power line
each. Eleven candidates were listed with their power (PREREG_P3.md). ONE cleared the 50% line and was built: S7,
trading ahead of stock and bond rebalancers (Harvey, Mazzoleni, Melone 2025; SPY minus IEF, daily). The paper's rule
was read in full and our signals match its own table (Threshold sd 0.073 against 0.08, autocorrelation 0.66 against
0.61; Calendar 0.174 against 0.16, 0.91 against 0.91) before any return was computed.

| row (2010-09..2013 + 2019-22, after costs) | days | Sharpe | t | t at 2x costs | 2010-13 | 2019-22 | $ a year | drawdown |
|---|---|---|---|---|---|---|---|---|
| **S7 trading ahead of rebalancers, all days (LEAD ROW)** | 1,847 | **0.28** | **0.76** | 0.16 | 0.16 | 0.36 | 4,452 | 46,136 |
| S7 on S1's scored days | 1,798 | 0.22 | 0.59 | 0.00 | 0.05 | 0.34 | 3,534 | 50,166 |
| S7a Threshold part alone | 1,847 | 0.58 | 1.56 | 1.14 | 0.23 | 0.77 | 9,170 | 19,252 |
| S7b Calendar part alone (month-end) | 1,847 | -0.18 | -0.48 | -0.99 | 0.02 | -0.32 | -2,789 | 54,533 |
| S7b placebo (windows 10 trading days earlier) | 1,847 | -0.39 | -1.05 | | -1.27 | 0.05 | -6,183 | 73,582 |
| S7 a day late | 1,847 | -0.35 | -0.94 | | -0.30 | -0.38 | -5,536 | 81,608 |
| S7 without March 2020 | 1,825 | -0.07 | -0.18 | | 0.16 | -0.27 | -1,074 | 66,281 |
| S7 on its own window (2002-08..2013 + 2019-22) | 3,882 | 0.51 | 2.02 | 1.18 | 0.57 | 0.36 | 8,165 | 43,907 |
| B3 = S1 + S2 + S4 + S7 equal risk (holds seen sleeves) | 1,678 | 1.20 | 3.09 | 1.82 | 0.87 | 1.45 | 18,993 | 18,582 |

S7 is NOT A LEAD (written rule: t >= 2, positive in each period, positive at twice the costs, positive without March
2020; it fails the first and the last). By the rule written first it is closed on these ETFs: no other range, scale,
window, instrument or timing.
- Before costs S7 makes Sharpe 0.50 (t 1.36) against the paper's 1.11; costs take 1.85% a year (mean daily change of
  weight 0.17), about what was assumed. So the shortfall is in the effect, not in our costs.
- All of it is March 2020: the five best days are 141% of the total, and without that month the row is negative. By
  year, $: 2010 -1,601; 2011 24,334; 2012 2,782; 2013 -18,535; 2019 -7,760; 2020 22,985; 2021 5,330; 2022 5,093. It pays
  in the two years with a crash (2011, 2020) and loses in the smooth rises (2013, 2019), where it is short stocks.
- The month-end (Calendar) part makes nothing: 0.02 before costs; the last-week days lose 1.5 bp a day net (440 days) and
  the first-day reversal loses 5.5 bp (88 days). Its placebo is no better. So the paper's month-end leg does not show
  on SPY and IEF in these years. (S4, long IEF over the last three days whatever stocks did, made Sharpe 0.92 on the
  same days; the two are uncorrelated, 0.00.)
- The Threshold part alone is the better half (0.58, t 1.56; before costs 0.73, t 1.98), all of it in 2019-22. It is a
  part picked after the score, below 2, and it is mostly the March 2020 days; not a lead.
- A day late it loses, as the paper's one-day effect would predict: whatever is there needs the same-close fill.
- The own window passes 2 only with 2008 inside (0.57 before 2014), which is the paper's own best stretch.
- S7 against SPY: beta 0.06, alpha t 0.44. Correlations with S1, S2, S4: 0.00, 0.08, 0.00. It is unrelated, as hoped,
  but it adds nothing: B3 (1.20, t 3.09) is no better than P alone on the same days (1.24, t 3.21).

What the screen says:
1. No new sleeve. The lane still holds P (S1 + S2, being paper-traded) and one lead, S4 (month-end Treasuries).
2. On free data and 7.3 choosing years, nothing else published reaches 50% power (the table in PREREG_P3.md). The two
   that would are blocked on data or a ruling: the VIX futures basis (VIX futures history, free from Cboe but not from
   the cloud; the laptop could fetch it) and the turn of the month in stocks (read once on 2019-22 futures; whether the
   ETF version on 2010-13 + 2019-22 is open is the coordinator's ruling).
3. The last confirmatory slot cannot add evidence on the choosing years for P or S4: both have been seen there. The
   only unread evidence for them is the sealed years and forward paper.

Counts after P3: registry 26 scored rows (PR0001-PR0026) plus 9 look rows. Shared count 1,474. Confirmatory 4 of 5,
looks 4 of 5, ledger N 1,422 (bar 4.14): all unchanged.

## P4, the VIX futures basis, scored once 2026-12-03 (pre-registration cd2ad6b; second part of the screen; no slot, no look)
P3's table had this rule as "no data". Cboe's public futures files now answer from the cloud (276 monthly contracts,
`vx_data.py`) and the paper (Simon and Campasano 2014) was read in full, so it was built: sell one VIX future when the
front contract stands more than 0.10 a day above the VIX, buy when more than 0.10 below, exit inside 0.05 or after 9
days, hedged with SPY by the paper's regression. Before any profit was computed our rule made 65 short and 33 long
entries on the paper's own years against its 62 and 40.

| row (2010-09..2013 + 2019-22, after costs) | days | Sharpe | t | t at 2x costs | 2010-13 | 2019-22 | $ a year | drawdown |
|---|---|---|---|---|---|---|---|---|
| **S8 VIX futures basis, hedged, all days (LEAD ROW)** | 1,847 | **0.62** | **1.69** | 1.04 | 1.51 | 0.27 | 9,903 | 33,530 |
| S8 on S1's scored days | 1,798 | 0.49 | 1.32 | 0.62 | 1.41 | 0.06 | 7,815 | 30,933 |
| S8 short trades only | 1,847 | 0.32 | 0.88 | | 1.26 | -0.28 | 5,141 | 40,354 |
| S8 long trades only | 1,847 | 0.47 | 1.26 | | 0.83 | 0.42 | 7,387 | 36,093 |
| S8 without the hedge | 1,847 | 0.61 | 1.64 | | 1.25 | 0.29 | 9,629 | 29,169 |
| S8 a day late | 1,847 | 0.16 | 0.43 | | 1.38 | -0.33 | 2,515 | 72,218 |
| S8 on its own window (2007..2013 + 2019-22) | 2,771 | 1.11 | 3.69 | 2.86 | 1.88 | 0.27 | 17,648 | 34,277 |
| B4 = S1 + S2 + S4 + S8 equal risk (holds seen sleeves) | 1,678 | 1.50 | 3.87 | 2.47 | 1.70 | 1.37 | 23,816 | 18,677 |

S8 is NOT A LEAD (written rule: t >= 2; it is 1.69; the other three conditions hold, weakly: without its best short
and best long trade Sharpe 0.38, t 1.03). By the rule written first it is closed on these data: no other threshold,
hold, contract, hedge or timing.
- It worked in the years next to the paper's sample and has faded since: 2010-09..2011 (inside the sample) Sharpe 1.91;
  2012-13 (just after) 1.21; 2019-22 0.27, where the short side loses (-0.28). By year, $ of one contract: 2010 5,103;
  2011 13,653; 2012 16,048; 2013 -234; 2019 -7,065; 2020 25,489; 2021 -6,853; 2022 2,377.
- The short side, 114 of the 134 trades, makes $140 a trade against the paper's $792 (52% winners, t 0.83). The long
  side makes $1,625 on 20 trades, most of it one trade of $15,844 in the 2020 crash. The five best days are 64% of
  the total; the worst day is 11 daily standard deviations (a short trade, August 2020 was the worst trade, -$7,523).
- Costs matter: before costs Sharpe 0.87 (t 2.35); the paper's $51.50 a side takes $2,534 a year of $9,154 on one
  contract. A day late it makes nothing, so it also needs the same-settlement fill.
- The hedge did not help here (0.61 without it).
- The own window passes easily (t 3.69) only because it holds 2007-2011, the paper's sample.
- It is unrelated to the other sleeves (correlations -0.04, 0.01, 0.00 with S1, S2, S4). B4 is the best-looking row of
  the lane (1.50, t 3.87, drawdown $18.7k), but on the same days S1 + S2 + S4 without S8 already makes 1.44, t 3.72,
  and every sleeve in it has been seen on these years. It is the trader's view, not evidence.

What the whole screen (P3 + P4) says:
1. Two published rules with real power were tested on fresh instruments and neither reached the size in its paper:
   rebalancing 0.28 against 1.11, VIX basis 0.62 against about 1.6. Both are positive, both fail the written line.
   Both papers' effects are concentrated in crashes, and outside them these years show little.
2. The lane's holdings are unchanged: P (S1 + S2, being paper-traded) and the lead S4 (month-end Treasuries). S4 is
   the only sleeve of P2-P4 that reproduced its paper (0.92 against 0.88) in both periods.
3. Recommendation for the last confirmatory slot and the last look (the coordinator decides): do not spend the slot on
   the choosing years (nothing unread is left there for P or S4). Add S4 to the forward paper test now (one IEF round
   trip a month). Keep the last look for "P + S4" as one judged basket, when the coordinator is ready to decide what
   is traded. S7 and S8 are not candidates.
4. Still open, each needing a ruling or data: the turn of the month in stocks on ETFs (read once on 2019-22 futures);
   S1 decided hourly (a change to a seen rule).

Counts after P4: registry 34 scored rows (PR0001-PR0034) plus 9 look rows. Shared count 1,482. Confirmatory 4 of 5,
looks 4 of 5, ledger N 1,422 (bar 4.14): all unchanged.

## P5, the turn of the month in stocks, scored once 2026-12-03 (pre-registration 8972e20; last part of the screen; no slot, no look)
The coordinator ruled it open at 19:49 UTC. S9: long SPY over the last trading day of a month and the first three of
the next (Lakonishok and Smidt 1988; McConnell and Xu 2008), 2 bp a side. Known before the run: the same days on
2019-22 futures had been read at Sharpe 0.48 (t 0.95), so only 2010-13 was fresh; power 48% at the published size.

| row (2010-09..2013 + 2019-22, after costs) | days | Sharpe | t | t at 2x costs | 2010-13 | 2019-22 | $ a year | drawdown |
|---|---|---|---|---|---|---|---|---|
| **S9 turn of the month, SPY, all days (LEAD ROW)** | 1,847 | **0.61** | **1.65** | 1.49 | 0.85 | 0.45 | 9,676 | 27,817 |
| S9 on S1's scored days | 1,798 | 0.51 | 1.37 | 1.22 | 0.65 | 0.43 | 8,158 | 28,255 |
| Control: SPY on all other days | 1,847 | 0.59 | 1.60 | | 0.91 | 0.42 | 9,373 | 38,316 |
| S9 on its own window (1993-02..2013 + 2019-22) | 6,277 | 0.43 | 2.14 | 1.85 | 0.43 | 0.45 | 6,805 | 38,089 |
| B5 = S1 + S2 + S4 + S9 equal risk (holds seen sleeves) | 1,678 | 1.41 | 3.62 | 2.59 | 1.21 | 1.55 | 22,300 | 16,903 |

S9 is NOT A LEAD (written rule: t >= 2 and turn days beating other days with a Welch t of 2; it has 1.65 and 0.86).
Closed: no other set of days, market or side.
- The turn days do earn about twice an ordinary day: 11.7 bp against 5.5 bp (2010-13: 14.2 against 6.6; 2019-22: 9.6
  against 4.5; on SPY's whole 24.9 choosing years 8.5 against 2.3). 89 turns, +44 bp a turn after costs (the published
  50), 60% in profit. The direction and the size are the papers'. But four days a month of a 1.1% a day market cannot
  show 6 bp a day on 7.3 years, and the other days earned too: against SPY the alpha is 2.1% a year, t 0.76 (beta 0.18).
- So in these years it is a cheap way to hold a fifth of the stock market's days, with a Sharpe (0.61) equal to
  holding the other four fifths (0.59). It adds market exposure, not a new edge: B5 (1.41) is below S1 + S2 + S4
  on the same days (1.44).
- Correlations with S1, S2, S4: -0.05, 0.04, -0.07.

## The screen P3 + P4 + P5 in one table (lead rows; choosing years, after costs)
| sleeve | published Sharpe | ours | t | verdict |
|---|---|---|---|---|
| S7 trading ahead of rebalancers (SPY - IEF) | 1.11 before costs | 0.28 | 0.76 | closed |
| S8 VIX futures basis (hedged) | about 1.6 | 0.62 | 1.69 | closed |
| S9 turn of the month (SPY) | about 0.7 | 0.61 | 1.65 | closed (not distinct from holding stocks) |
| for comparison, S4 month-end Treasuries (P2) | 0.88 | 0.92 | 2.44 | the lane's one lead; on paper since PR #349 |

The search pauses here by the coordinator's ruling: the last confirmatory slot and the last look are reserved for
"P + S4" as one basket, to be decided on paper evidence. A new idea re-opens the search only if it clears the power
line (PREREG_P3.md's table lists what does not).

Counts after P5: registry 39 scored rows (PR0001-PR0039) plus 9 look rows. Shared count 1,487. Confirmatory 4 of 5,
looks 4 of 5, ledger N 1,422 (bar 4.14): all unchanged.

## P6 (2026-12-03): month-end Treasuries (S4) on long free histories. Pre-registration PREREG_P6.md (acb03e1); scored once
Brief: use longer free histories while the paper test runs. Approved by the coordinator at 20:30 and 20:35 UTC: S4's
rule, unchanged, on a constant-maturity 7-year note built from free daily yield curves, on years and markets neither the
paper nor this lane had read. No slot, no look, no sealed year. After costs of 2 bp a side:

| row | days | Sharpe | t | t at 2x costs | before costs: Sharpe, t | hold days bp / other days bp | Welch t |
|---|---|---|---|---|---|---|---|
| US curve note 1990-01..2002-07 (VALIDATION, inside the paper's sample) | 3,127 | 0.66 | 2.34 | | 0.86, 3.02 | 5.9 / 1.2 | 2.23 |
| **US curve note 1961-06..1989-12 (THE FRESH YEARS, lead row A1)** | 7,114 | **-0.18** | **-0.98** | -2.00 | 0.01, 0.05 | 0.1 / 0.4 | -0.23 |
| proxy check: US curve note on IEF's days (IEF itself: 0.85, t 3.31) | 3,859 | 0.83 | 3.26 | | | 7.4 / 0.3 | 3.58 |
| UK, 1979-01..2013 + 2019-22 | 9,856 | 0.30 | 1.89 | 0.78 | 0.48, 3.00 | 3.6 / 0.4 | 2.44 |
| Germany, 1999-01..2013 + 2019-22 | 4,831 | 0.10 | 0.45 | -0.66 | 0.36, 1.56 | 1.9 / 0.4 | 1.09 |
| Japan, 1974-09..2013 + 2019-22 | 11,169 | -0.08 | -0.52 | -2.88 | 0.28, 1.88 | 1.0 / 1.1 | -0.15 |
| **ABROAD = the three at equal risk (lead row abroad)** | 11,578 | **-0.09** | **-0.60** | -3.38 | | | 1.54 |
The six control rows (all other days) are in `results/p6_rows.csv`; registry rows PR0040-PR0052.

Verdicts by the written rules: the PROXY IS GOOD (0.66 against the needed 0.5; and on IEF's days the curve note makes
0.83, t 3.26 against IEF's 0.85, t 3.31, daily correlation 0.955). A1: NOT SHOWN BEFORE 1990, closed. S4 abroad: NOT
SHOWN ABROAD, closed.

What it says:
- Before 1990 there is no month-end effect in US Treasuries. Hold days against other days, bp a day: 1960s -1.2 / -0.8,
  1970s -1.5 / 0.2, 1980s 2.7 / 1.6, then 1990s 4.9 / 1.0, 2000-02 9.6 / 2.1, IEF's days 7.4 / 0.3. It appears with
  the index funds and grows with them. That fits the paper's cause (index and insurer buying at month-end) and rules out
  an old calendar habit. For S4 it cuts both ways: the cause is real and still here, but 29 fresh years add no evidence
  that the effect pays, and an effect that arrived with a market structure can leave with one (the paper found it
  weaker in 2015-18; ours was strong again in 2019-22).
- Abroad it is a UK effect at half the US size and nothing elsewhere. UK before costs: Sharpe 0.48, t 3.0, hold days
  3.6 bp against 0.4 (Welch 2.44); after 4 bp a month 0.30, t 1.89. Germany 0.36 before costs, 0.10 after. Japan
  nothing (hold days 1.0 bp, other days 1.1). The plain mean of the three: Sharpe 0.22, t 1.49.
- The judged basket is below zero (-0.09) because the equal-risk rule scales each country by its own recent risk, and
  in quiet stretches (Japan under a pinned yield, the 1970s) a fixed 4 bp a month is large against the note's moves.
  That is the written rule and it stands; the plain mean and the Welch test (1.54) fail it too.
- All three foreign markets lost in 2019-22 (UK -0.20, Germany -0.27, Japan -0.53) while the US made 0.99 on the
  same rule. UK and Germany were strong in 2010-13 (0.91 and 0.83). Monthly correlation of S4 with the US: UK 0.66,
  Germany 0.52, Japan 0.44, so a foreign sleeve would mostly add the same days' risk.
- Dollars at $1k risk a day: US 1961-89 -$2.9k a year (drawdown $183k); UK +$4.8k a year (drawdown $89k); ABROAD
  -$1.4k a year (drawdown $177k).

What follows (recommendations; the coordinator decides):
1. Nothing new to trade. No gilt, Bund or JGB sleeve is to be pre-registered: the UK effect is half-size and lost in
   2019-22; with futures costs (about 1 bp a month) it would be about 0.4, under the power line for any forward test.
2. S4 keeps its place on paper and in the reserved "P + S4" basket, with this added to its file: it is a post-1990,
   US-centred effect. The forward paper months matter more for it than we assumed; old years cannot vouch for it.
3. Long free histories are now used up for S4 and S2 (PREREG_P6.md lists what was not built and why: sector momentum,
   pre-holiday days, the Treasury auction cycle, factor portfolios, country momentum; all faded in print or not
   tradable here). The open lanes are the strategy map's (STRATEGY_MAP_2026-12-03.md).

How-to: `python3 runs/profit/curve_data.py download` (about 60 MB, one minute; needs openpyxl), `check` prints counts
only. The Fed curve file (feds200628.csv), the Bank of England zip, the Bundesbank API and Japan's Ministry of Finance
file all answer from the cloud; FRED and the Bank of Canada do not. The Treasury's auction list (fiscaldata API,
`auctions_query`, from 1979-10) answers too and is saved beside the curves for later use.

Counts after P6: registry 52 scored rows (PR0001-PR0052) plus 9 look rows, not counting the options thread's PO rows.
Shared count 1,511 (1,487 + the options thread's 11 + these 13). Confirmatory 4 of 5, looks 4 of 5, ledger N 1,422
(bar 4.14): all unchanged. 2014-18 and 2023 on were not read for any market.

## P7 (2026-12-03): selling index options, on Cboe's free benchmark indexes (PREREG_P7.md; pushed as PREREG_P6.md at 1303e79, renamed because the parallel thread's month-end Treasuries test is also P6)
Mase asked whether options, options on futures and option spreads are being looked at. First test with options in
the project. Free data only: Cboe's daily total-return indexes of fixed S&P 500 option rules (history from 1986; the
option is sold at the traded price on each roll, so the index is not marked at an untradeable mid). Each index is held
against a short SPY position sized by its beta over the previous 252 days, so a row measures what the OPTION adds and
not the stock exposure a put seller carries. Costs: 3 bp per roll on top of the index, plus the hedge. Choosing years
only (before 2014 and 2019-22), scored once, eleven counted rows (PO0001-PO0011).

| row | days | Sharpe | t | t at 2x costs | before 2014 | 2019-22 | $ a year at $1k risk | drawdown $ |
|---|---|---|---|---|---|---|---|---|
| Hedged PUTY (sell a 2% out-of-the-money put monthly), 1993-08..2013 + 2019-22. LEAD ROW | 6,148 | -0.05 | -0.23 | -0.68 | 0.08 | -0.55 | -737 | 113,894 |
| Hedged PUTY, D88 window | 1,847 | -0.55 | -1.48 | -1.72 | -0.58 | -0.55 | -8,695 | 86,667 |
| Hedged PUT (at the money), 2007-07 on | 2,643 | -0.08 | -0.26 | -0.55 | 0.12 | -0.42 | -1,253 | 63,102 |
| Hedged WPUT (weekly puts), 2006-08 on | 2,873 | -0.51 | -1.71 | -2.57 | -0.01 | -1.48 | -8,043 | 120,895 |
| Hedged BXMD (sell a 30-delta call against stock) | 6,147 | 0.06 | 0.31 | -0.43 | 0.23 | -0.72 | 995 | 79,042 |
| Hedged CNDR (iron condor) | 6,147 | 0.13 | 0.62 | 0.06 | 0.26 | -0.52 | 1,982 | 89,742 |
| Hedged BFLY (iron butterfly) | 6,147 | -0.02 | -0.11 | -0.47 | 0.03 | -0.26 | -355 | 101,042 |
| Put overlay: PPUT minus SPY (always own a 5% put) | 6,274 | -0.38 | -1.91 | -2.09 | -0.42 | -0.26 | -6,068 | 152,317 |
| Timed: hedged PUT only after the VIX closes below the 3-month VIX, D88 | 1,847 | -0.38 | -1.02 | -1.62 | -0.36 | -0.40 | -5,976 | 83,090 |
| Unhedged PUTY in excess of bills | 6,148 | 0.35 | 1.71 | | 0.36 | 0.31 | 5,484 | 51,054 |
| B6 = S1 + S2 + S4 + hedged PUTY, equal risk (holds seen sleeves) | 1,678 | 1.14 | 2.94 | 1.87 | 0.66 | 1.51 | 18,092 | 18,435 |

S10 is NOT A LEAD (written rule: t >= 2, positive in each of three parts, positive at twice the costs; row 1 has
t -0.23 and is negative in 2010-13 and in 2019-22). Closed on these data: no other index, hedge window, strike or
timing signal. The timing row is not a lead either.
- Once the stock exposure is taken out there is nothing left. Row 1 in three parts: 1993-08..2010-08 +1.2% a year
  (Sharpe 0.20, t 0.82), 2010-09..2013 -3.1% (-0.58), 2019-22 -4.3% (-0.55). Costs are 0.57% a year, so it is not the
  costs: gross Sharpe 0.04. A plain regression on SPY says the same: alpha of PUTY 0.13% a year (t 0.10), PUT 0.13%
  (0.06), WPUT -1.05%, BXMD 1.11% (1.07), CNDR 1.38% (0.96), BFLY 0.38%. The published 2.4% a year for PUT
  (1986-2018, monthly returns) is not in the daily returns of our choosing years; what was there sits before 2010.
- The spreads are no better. The iron condor is the best row at a Sharpe of 0.13 (t 0.62) and it is negative in
  2019-22; the iron butterfly is zero. Defined risk did not mean small drawdowns: 41% and 70% of notional.
- Weekly puts are the worst (-0.51; -1.48 in 2019-22), before any of the extra trading a weekly seller does.
- Unhedged put selling earns (Sharpe 0.35, 4.0% a year over bills at 11.6% volatility) because it is about half a
  stock position (beta 0.48). SPY on the same days is the fair comparison, and the put seller's worst days are as
  bad as the stock holder's: -11.6% on 2020-03-16 (SPY -10.9%), -16.6% in October 2008, -37% peak to trough in
  2007-09, -29% in February to March 2020. On 1987-10-19 the back-calculated PUTY shows -29.9% (S&P 500 -20.5%).
- Tail of the hedged rows (percent of the put's notional): worst day -3.9% (2011-08-08), worst month -9.0%
  (2001-09), 2008 drawdown -16%, February to April 2020 -14%, deepest -45% (a ten-year slide to 2020-09).
  Skewness -0.8.
- Timing by the VIX term structure points the expected way and is far too weak: hedged PUT earns -6.0 bp on the
  day after a backwardation close against -0.3 bp after contango (Welch t 0.72; 145 flat days, 80 switches). The
  timed rule loses less than the untimed one in both periods (-0.5 against -0.8 bp a day; -0.9 against -1.2) and
  still loses.
- Hedges for P: always owning a 5% put costs 3.8% a year (t -1.91) and P does not need it. On the overlay's 20 best
  days S1 alone makes +1.41 of its own daily standard deviations and P +0.31; the overlay's correlation with P is
  -0.03. Adding the short-option sleeve to S1 + S2 + S4 lowers the Sharpe from 1.44 to 1.14 (B6).
- What this does NOT show: (a) 2014-18 and 2023 on are sealed and unread; (b) these are Cboe's rules on S&P 500
  index options with a slow beta hedge, held to expiry. A daily delta hedge, other strikes and expiries, verticals,
  calendars, same-day options and options on ES / NQ futures cannot be tested on index files. They need option
  chains; the quote is in the thread and in the handoff.
- Weakness of the test, as pre-registered: power about 34% for row 1; a "nothing" does not prove the premium is
  absent, and the daily hedge ratio is cruder than the monthly regressions in the papers.

Counts after P7: this thread adds 11 PO rows to the registry. Shared count +11 from this thread (the parallel
thread adds its own; the coordinator sums). Confirmatory 4 of 5, looks 4 of 5, ledger N 1,422: unchanged.

## The Databento quote for option chains (2026-12-03 20:43 UTC; `runs/quote_options.py` on the laptop; 160 free metadata calls, nothing bought)
History: CME futures options (GLBX.MDP3) from 2010-06-06; US index and ETF options (OPRA.PILLAR) from 2013-04-01.
"Monthly cycle" = the quarterly options plus the third-Friday weekly of the other months (ES + EW3; NQ + QN3).
"All Fridays" adds the month-end and the other Friday weeklies. Dollars; credit left is about $0.89.

| what | schema | 2010-13 | 2019-22 | both choosing periods | 2014-18 (sealed) | 2023 on (sealed) |
|---|---|---|---|---|---|---|
| ES monthly cycle | statistics (daily settlement of every strike, open interest) | 4.34 | 30.81 | 35.15 | 15.13 | 41.20 |
| ES monthly cycle | definition (strike, expiry, put or call) | 5.42 | 11.38 | 16.80 | 11.09 | 17.14 |
| ES monthly cycle | ohlcv-1d (daily bars of traded prices only) | 5.19 | 19.20 | 24.39 | 16.12 | 21.18 |
| ES monthly cycle | ohlcv-1m | 14.39 | 36.50 | 50.89 | 36.29 | 42.02 |
| ES monthly cycle | tbbo (bid and ask at every trade) | 15.11 | 28.94 | 44.05 | 36.34 | 36.31 |
| ES monthly cycle | bbo-1m (bid and ask every minute) | 1,153 | 6,962 | 8,115 | 4,119 | 9,107 |
| ES all Fridays | statistics | 7.58 | 71.45 | 79.03 | 33.00 | 87.42 |
| ES all Fridays | definition | 8.89 | 24.83 | 33.72 | 22.27 | 37.43 |
| ES all Fridays | tbbo | 26.22 | 68.71 | 94.93 | 66.03 | 94.86 |
| NQ monthly cycle | statistics | 2.91 | 33.94 | 36.85 | 18.57 | 19.87 |
| NQ monthly cycle | definition | 2.26 | 4.91 | 7.17 | 6.22 | 4.25 |
| NQ monthly cycle | ohlcv-1d | 0.70 | 4.57 | 5.27 | 2.56 | 5.55 |
| NQ monthly cycle | tbbo | 0.52 | 3.00 | 3.52 | 1.83 | 6.12 |
| NQ all Fridays | statistics | 3.69 | 85.79 | 89.48 | 36.90 | 54.94 |
| SPX index options (OPRA) | ohlcv-1d | none before 2013-04 | 47.11 | | 28.79 | 76.67 |
| SPX index options (OPRA) | cbbo-1m (bid and ask every minute) | | 343.77 | | 211.85 | 473.63 |
| SPXW weeklies (OPRA) | ohlcv-1d / cbbo-1m | | 124.85 / 737.46 | | 63.90 / 433.18 | 198.04 / 944.43 |
| XSP (OPRA) | ohlcv-1d / cbbo-1m | | 18.42 / 470.62 | | 2.83 / 183.54 | 57.23 / 764.32 |
| SPY (OPRA) | ohlcv-1d / cbbo-1m | | 710.36 / 533.39 | | 325.73 / 340.36 | 916.69 / 580.56 |

Reading it:
- THE CHEAPEST SET THAT CAN TEST SPREADS HELD FOR DAYS: ES monthly-cycle `statistics` for the two choosing periods,
  $35.15 (daily settlement prices of every strike). The file's own symbol table names each option (root, month, put
  or call, strike), so `definition` (+$16.80, total $51.95) is a convenience, not a need. NQ the same way: +$36.85.
  ES + NQ settlements, both periods: $72.00.
- `ohlcv-1d` is cheaper for NQ ($5.27) but holds only strikes that traded that day, at trade prices. Settlements are
  the honest daily mark for a spread.
- Anything intraday is `tbbo` (quotes at trade times; ES monthly $44, all Fridays $95). Minute-by-minute quotes cost
  thousands and are out.
- OPRA's `statistics` before 2023 is tiny (open interest only, by its size), so SPX needs `ohlcv-1d` ($47) or minute
  quotes ($344) for 2019-22, and there is no 2010-13 at all. ES options are the better buy.
- Nothing here is needed for 2014-18 or 2023 on while those years stay sealed.

Recommendation on the quote (the coordinator decides; a purchase is Mase's): do not buy to re-test plain option
selling or the standard spreads. CNDR and BFLY are those spreads and show nothing, and a spread held to expiry is a
sum of the same legs. With 88 monthly trades on the choosing years a vertical or a calendar would need a Sharpe near
0.74 to reach t 2 half the time, and no published size for one could be read. Worth asking Mase for only with a
written rule that clears the power line and that the index files cannot speak to: (1) S1 through same-day ES options
(defined risk, no stop slippage; needs `tbbo` on S1's days), (2) daily delta-hedged short straddles (the premium
without the slow hedge used here). Handoff: /mnt/project-files/mentorship/handoff_options_2026-12-03.md.

## P7 follow-up (2026-12-03): power lines for the two option rules that would need bought chains. Neither clears; the options lane is closed
The coordinator ruled (20:59 UTC): no purchase now; write the power lines for the two candidates from published
sizes; pre-register one only if it clears the line. Nothing was scored for this section.

| candidate | published size | what we could test | expected t, power | verdict |
|---|---|---|---|---|
| Daily delta-hedged short straddles on ES options (the variance premium without P7's slow hedge) | Before 2007: about 0.9 a year for the seller before costs (Coval and Shumway 2001, -3% a week on zero-beta straddles; Santa-Clara and Saretto 2009, who add that spreads and margin take much of it). SINCE ABOUT 2010: "over the past 15 years, option alphas have become indistinguishable from zero" (Dew-Becker and Giglio, "The Decline of the Variance Risk Premium", Chicago Fed WP 2025-17, abstract) | CME option history starts 2010-06, so only 2010-09..2013 + 2019-22 (7.33 years) can be bought: exactly the years the paper calls zero | At the old size less costs (0.8): t 2.2, 57%. At the size published for the years on sale (about 0): under 10%. Our own readings of those years agree: every hedged P7 row is negative in 2010-13 and 2019-22, the butterfly (a short straddle with wings) is 0.03 before 2014 and -0.26 in 2019-22, S8 fell from 1.51 to 0.27 | NO: the published size for the only years we can buy is zero |
| S1 through same-day ES options (buy the option in the signal's direction instead of the future) | None could be read (one practitioner article, paywalled; no paper with a size after bid and ask) | S1's own choosing-year Sharpe is 0.50 (t 1.33) and it dies at twice the futures costs. An option costs about 2 to 4 times the future per side (half a tick-and-a-bit of spread on a 0.5 delta) and pays the day's time value on top. Same-day ES expiries exist only on Fridays in 2010-13 and on Monday, Wednesday, Friday in 2019-22 (CME launch dates, from memory): about 770 of the 1,847 days | At S1's seen size with no extra cost at all: t 0.96 on 770 days, 16%; lower with the costs. And it is a change to a seen rule, as "S1 decided hourly" was | NO: power, and no published size |

So no chain data is asked for. The options lane is CLOSED with the P7 result: on free data, selling index options
or the standard spreads earned nothing beyond stock exposure in our choosing years, and the one recent paper on the
question says the premium has been gone since about 2010. To re-open it: a published option rule with a size for
years after 2010 that reaches 50% power on 7.3 years, or a sealed-year look the coordinator chooses to spend.
The quote above stays valid as a price list (`runs/quote_options.py` re-quotes for free).

## E1, earnings events in single stocks, scored once 2026-12-03 (pre-registration 47cab36; a free screen on survivor data; no slot, no look)
Thread "Test stock earnings-event strategies". Exploratory: its job was to decide whether paid data with dead
companies in it ($69, Sharadar) is worth buying for this family. Rows EA0001-EA0008.

Data: Nasdaq earnings calendar 2009-01..2026-12 (225,938 rows) and Yahoo daily bars of its 5,212 symbols. Both list
only what still trades (2010: 8,729 rows, 2,311 symbols, against 4,000+ real companies), no time of day. On
2010-13 and 2019-22: 92,649 calendar rows, 66,635 eligible events (72%), 21,738 SMALL ($0.5-10M a day traded) and
33,830 BIG events with both ranks.

| row | Sharpe | t | 2010-13 | 2019-22 | $ a year at $1k daily risk | drawdown |
|---|---|---|---|---|---|---|
| 1 SMALL, both signals, days 2-60, best minus worst, no costs (LEAD ROW) | 0.64 | 1.81 | 0.94 | 0.52 | 10,185 | -45,165 |
| 2 SMALL, best group held long, hedged with IWM, after costs | 0.17 | 0.48 (twice the costs -1.17) | -0.00 | 0.28 | 2,699 | -55,667 |
| 3 SMALL, analyst surprise alone, no costs | 0.72 | 2.02 | 0.88 | 0.65 | 11,366 | -59,929 |
| 4 SMALL, announcement return alone, no costs | 0.25 | 0.71 | 0.90 | -0.10 | 4,008 | -68,162 |
| 5 SMALL, both signals, days 2-6, no costs | 0.35 | 0.99 | 1.21 | -0.09 | 5,555 | -33,442 |
| 6 BIG, both signals, days 2-60, no costs (control) | 0.34 | 0.96 | 0.80 | 0.11 | 5,415 | -31,808 |
| 7 announcement premium, BIG, days -1..+1, hedged with SPY, no costs | 0.40 | 1.13 | 0.38 | 0.45 | 6,366 | -42,898 |
| 8 the same after costs | -0.15 | -0.43 (twice the costs -2.00) | -0.47 | -0.03 | -2,435 | -60,419 |

Verdict by the rule written first: NOT A LEAD, for the drift (row 1 t 1.81, under 2; row 2 not positive in 2010-13)
and for the premium (row 8 negative). The purchase is not recommended for this family. No other window, threshold,
group or signal is tried on these data.

What the numbers say, in words:
- The drift is there before costs at about the size the papers give: 6.4% a year between the best and worst small
  names (Sharpe 0.64; planned 0.75 to 1.1 at Martineau's microcap size), positive in both periods and in 7 of 8
  years. It is almost all on the long side: the best group beat IWM by 5.6% a year (t 2.14), the worst lagged by 1.1%.
  About 100 names a leg; 3,679 and 3,827 positions.
- What a small account can trade (long the best group, short IWM) keeps 1.2% a year of that after costs on 7.3%
  volatility: $2,699 a year at $1k daily risk against a $55,667 drawdown, zero in 2010-13, and a loss at twice the
  costs. Costs took about 4.4% a year (about 4.6 round trips a year in names that cost 25 to 50 bp a side). The costs
  are assumptions (no quotes), so this row could be better or worse in real trading, but the gap to a usable Sharpe
  is large either way.
- The analyst surprise carries it (row 3, t 2.02); the price reaction alone does not (row 4), and nothing is left in
  the first five days (row 5) or in large names (row 6) after 2019. That is Martineau's picture.
- The announcement premium: 0.10% an event before costs (37,736 events, month-clustered t 0.88), less than the
  10 to 20 bp it costs to trade in and out. Heitz et al. are right for our purposes.
- Without the bad-tick filter (9 events dropped, one of them a +471% day in the worst group) row 1 is Sharpe 0.50,
  t 1.41. The largest single position-day kept is +182%.
- Limits: survivors only (long-only numbers are biased up; the spread probably toward zero), the surprise is as
  stored today, the date is the actual one. "No reason to pay", not "shown absent".

Counts after E1: this lane adds 8 scored rows (EA0001-EA0008) to the registry (now 52 PR + 11 PO + 8 EA scored rows,
plus 9 look rows). Shared count 1,519 (1,511 after P6 and P7, + these 8; other lanes still running may add more).
Confirmatory 4 of 5, looks 4 of 5, ledger N 1,422: unchanged. 2014-18 and 2023-26 untouched for single stocks: no
return dated there was computed.
## CEF, closed-end fund discounts, scored once 2026-12-03 (pre-registration 9c323a5; builder d29edd6, e1158cd pushed before the run)
EXPLORATORY SCREEN ON SURVIVORS: 302 funds listed today with a daily NAV on Yahoo (106 eligible in 2005, 248 in 2022;
the industry listed about 635 and 441). Window 2005-03..2013 plus 2019-22, 3,212 days, monthly re-forming, signal one
day before the trade. Costs 30 / 60 bp a side on the funds, 3% a year to borrow a fund short, hedge with six ETFs.

| row | Sharpe | t | t at 2x costs | before 2010 | 2010-13 | 2019-22 | $ a year | drawdown |
|---|---|---|---|---|---|---|---|---|
| PC0001 L: cheapest minus richest fifth, BEFORE costs | 1.56 | 5.56 | | 1.68 | 1.26 | 1.79 | 24,705 | 22,516 |
| PC0002 L: the same after costs and borrow | 0.65 | 2.33 | -0.82 | 0.76 | 0.48 | 0.73 | 10,368 | 34,158 |
| PC0003 L: cheapest fifth hedged | 0.32 | 1.14 | 0.28 | 0.39 | 0.15 | 0.36 | 5,054 | 65,242 |
| PC0004 Z: cheapest minus richest, after costs | 0.35 | 1.26 | -3.70 | 0.66 | -0.44 | 0.69 | 5,603 | 56,702 |
| PC0005 Z: cheapest fifth hedged | 0.15 | 0.53 | -0.97 | 0.24 | 0.22 | 0.03 | 2,359 | 55,338 |
| PC0006 C: cheapest minus richest, after costs | 0.68 | 2.44 | -2.21 | 0.83 | 0.33 | 0.88 | 10,838 | 30,561 |
| **PC0007 C: cheapest fifth hedged (JUDGED)** | **0.18** | **0.66** | -0.77 | 0.31 | 0.03 | 0.11 | 2,913 | 61,472 |
| PC0008 C: cheapest fifth minus all funds | 0.46 | 1.63 | -1.24 | 0.63 | 0.06 | 0.71 | 7,251 | 39,319 |
| PC0009 control: richest fifth hedged | -0.95 | -3.37 | -4.79 | -0.82 | -1.20 | -1.04 | -15,002 | 192,821 |
| PC0010 control: all funds hedged | 0.19 | 0.68 | 0.41 | 0.20 | 0.39 | 0.09 | 3,038 | 64,247 |
| PC0011 C: 20 cheapest funds hedged | 0.16 | 0.55 | -1.04 | 0.30 | -0.12 | 0.10 | 2,465 | 60,776 |
| PC0012 C: cheapest fifth unhedged, over bills | 0.49 | 1.73 | 0.95 | 0.37 | 0.75 | 0.50 | 7,701 | 57,136 |

VERDICT by the written rules: the signal REPLICATES (row 1: 1.56 against the papers' 1.52), the judged row is NOT
CONFIRMED (t 0.66; fails a, c and d; passes b and e). The simple discount rules are closed on free data.

Reading it:
- The effect is real before costs and has not faded (1.79 in 2019-22). The discount of the cheapest fifth narrows 0.44
  points over the next month, that of the richest widens 0.81.
- A small account cannot collect it. The cheapest fifth hedged makes 6.8% a year before costs (Sharpe 0.58, t 2.08)
  and 2.1% after: costs take 4.6% a year at 4.65 turns a year. On $25,000 that is about $530 a year at 11.6%
  volatility. At $1,000 a day of risk it needs $137,000 long and had a $61,000 drawdown (2008: -$25k, 2009: +$43k).
- The hedge is loose: 11.6% a year left over, against the 6 to 8% planned, because discounts widen together in a
  sell-off. Regressed on the six ETFs the judged row's intercept is -1.4% a year (t -0.55).
- More than half of the long-short figure is the SHORT side: the richest fifth hedged loses 11.3% a year after costs
  (6.3% before). Avoiding funds at a premium is the usable finding; shorting them needs a borrow that a small
  account often cannot get, and rows 2 and 6 are gone at twice the costs.
- Costs decide it and are assumed, not quoted. The bars put the median spread near 26 bp in 2010-13 and 2019-22
  (75th percentile 40 to 54), so 30 bp a side is on the high side for the median fund and about right for the wide
  ones; no cheaper figure was scored. Correlation of the judged row with P: 0.02.
- Disclosure: the dry run on random returns printed one real description before the scored run, the next-month
  discount change by fifth (above). No rule, cost or row was changed after it.
- Survivors only: dead funds are missing and the bias is of unknown sign, so even row 1 is a screen, not a claim.

Not built: activist and tender events (no free event list from the cloud; SEC EDGAR wants a declared contact).
Counts: 12 rows PC0001-PC0012 (shared count +12). No look, no confirmatory slot, nothing bought.

## X1 (2026-12-03): reversal, seasonality and overnight persistence in single stocks, a free survivor-data screen

Families 7 and 9 of the strategy map. `PREREG_X1.md` was pushed (53ad5a3) before any return was computed; the rows
were scored once (`portfolio_x1.py`, `results/x1_*`). Yahoo daily bars from 1990 of the earnings lane's 5,212 symbols
(survivors only), today's Nasdaq sectors, the Nasdaq earnings calendar for the earnings windows. Scored days:
2010-13 and 2019-22 (2,014 days). BIG = at least $50M traded a day (379 names in 2010, 712 in 2019), MID = $10-50M
(396 and 704). Costs 5 bp a side BIG, 10 bp MID, 0.5% a year borrow on the short leg. Dollars with one day's standard
deviation = $1,000.

| row | Sharpe | t (twice the costs) | 2010-13 | 2019-22 | $ a year | drawdown $ |
|---|---|---|---|---|---|---|
| 1 week reversal, BIG, sector-relative without earnings days, no costs (lead row) | 0.82 | 2.32 | 1.32 | 0.75 | 13,006 | -34,022 |
| 2 the same after costs | 0.26 | 0.73 (-0.86) | 0.18 | 0.32 | 4,100 | -49,269 |
| 3 the same with the hold rule, after costs (the tradable form) | 0.30 | 0.84 (-0.42) | 0.32 | 0.33 | 4,736 | -43,891 |
| 4 week reversal, MID, no costs | 0.80 | 2.27 | 1.62 | 0.59 | 12,735 | -43,578 |
| 5 MID with the hold rule, after costs | -0.17 | -0.47 (-3.04) | -0.27 | -0.15 | -2,643 | -77,897 |
| 6 month reversal, BIG, no costs | 0.24 | 0.68 | 0.37 | 0.21 | 3,804 | -26,771 |
| 7 the same after costs | 0.05 | 0.15 (-0.37) | 0.05 | 0.06 | 857 | -28,462 |
| 8 plain week reversal, BIG, no costs (control) | 0.65 | 1.84 | 1.08 | 0.57 | 10,355 | -38,582 |
| 9 same-calendar-month seasonality, LIQ, no costs (lead row) | 0.03 | 0.08 | 0.47 | -0.23 | 460 | -38,643 |
| 10 the same after costs | -0.38 | -1.06 (-2.19) | -0.09 | -0.56 | -5,977 | -57,160 |
| 11 same-weekday seasonality, BIG, no costs | 0.62 | 1.76 | 0.62 | 0.67 | 9,908 | -26,295 |
| 12 the same after costs | -2.84 | -8.03 (-17.81) | -4.63 | -2.05 | -45,065 | -361,271 |
| 13 overnight persistence, BIG, no costs | 1.00 | 2.83 | 1.77 | 0.79 | 15,876 | -28,081 |
| 14 the same after costs | -5.29 | -14.94 (-32.71) | -9.71 | -4.03 | -83,913 | -672,152 |
| 15 basket: rows 3 + 7 + 10 at equal risk | -0.01 | -0.03 (-1.39) | 0.12 | -0.06 | -179 | -39,701 |

Verdict by the rule written first:
- REVERSAL IS A LEAD (screen only): row 1 has t 2.32 (the counted bar is 4.14), is positive in each period, and row 3
  is positive in each period at the stated costs. It is a thin one: see below.
- Seasonality (row 9 t 0.08), the weekday rule (row 12 negative), the overnight rule (row 14 negative) and the
  basket (row 15 zero) are NOT leads and are closed on these data. No other window, threshold, group, horizon or
  signal is tried on these data for them.

What the numbers say, in words:
- Week reversal is still there in liquid names before costs: 4.9 bp a day (12.4% a year) between last week's losers
  and winners, about 121 names a leg. Both sides carry it: the losers beat the whole group by 6.4% a year (t 1.83)
  and the winners lagged it by 6.1% (t 2.31), so it is not only the missing dead losers. Removing the sector and the
  earnings days helps a little (0.82 against 0.65 plain). It pays in stressed years (2010, 2011, 2020, 2022 make
  $90k of the $104k) and nothing in calm ones (2012, 2019, 2021), as Nagel's liquidity story says.
- After costs little is left. The naive form trades 63% of a leg a day and pays 3.4 bp a day of its 4.9. The hold
  rule cuts trading to 43% a day and keeps 1.6 bp a day: 4.0% a year on 13.3% volatility, Sharpe 0.30, $4,736 a year
  at $1k daily risk against a $43,891 drawdown, negative in 2012, 2019 and 2021, and a loss at twice the costs.
  Break-even cost: 7.8 bp a side naive, 9.2 bp with the hold rule. Arithmetic from the printed figures, not a scored
  row: at 2 bp a side row 3 would keep about 2.9 bp a day, a Sharpe near 0.55. So even with almost free trading the
  ceiling here is about 0.55 to 0.75, on data whose long side is biased up.
- MID names have the same gross size (0.80) and twice the cost: negative after costs.
- Month reversal (the Novy-Marx form) is small: 3.3% a year, Sharpe 0.24, nothing after costs. Planned 0.5.
- Same-calendar-month seasonality is gone: 0.25% a year, Sharpe 0.03 (0.47 in 2010-13, -0.23 in 2019-22). The
  published 0.40% a month for 2003-11 was its last sign of life.
- Same-weekday seasonality and overnight persistence both exist before costs (2.9 and 3.2 bp a day; the overnight
  long side beats its group by 6.7% a year overnight, t 3.91) at about a fifth of the published sizes, and both need
  a trade or more a day: break-even 0.9 and 0.8 bp a side. Not tradable by anyone who pays a spread.
- Without the bad-tick guard: row 1 0.79 (t 2.24), row 9 0.01, row 11 0.59, row 13 1.05. Yahoo's open equals the
  previous close on 0.3% to 0.6% of BIG name-days (13 bad opens in 22 million bars), so the open-priced rows are not
  an artefact of stale opens.
- Limits: survivors only (the reversal long side is biased up by an unknown amount); liquidity stands in for size;
  sectors are today's; costs are assumptions; Yahoo's open is the first print, not a fill. Fifteen rows were scored
  and one gross row cleared t 2; that is weak evidence on its own.

What the lead earns (the coordinator decides; nothing was bought): the recommendation is NOT to buy Sharadar for
this. Dead-company data can only lower the long side, cannot say what a trade costs, and the tradable row's power on
any history we could buy is about 12% to 35% at a net Sharpe of 0.3. What decides reversal is the cost per side
(needs about 3 bp or less), and that can be measured free once the Alpaca data key the opening-range lane is
waiting for arrives: the gap between the official open and the first minutes' prices in the traded names, then a
fresh pre-registration. Until then it is parked as a candidate sleeve, not an edge.

Counts after X1: this lane adds 15 scored rows (XS0001-XS0015). Shared count as merged here: 1,519 after E1, + 12
closed-end-fund rows (PC) + 11 crypto rows (CR) + these 15 = 1,557 (the six CL rows are look rows; the Kalshi lane
is not merged yet and adds its own). Confirmatory 4 of 5, looks 4 of 5, ledger N 1,422: unchanged. 2014-18
and 2023-26 untouched for single stocks: no return dated there was computed.
## IN1, insider buying in single stocks, scored once 2026-12-03 (pre-registration 4540eb0; builder b0cddf8 pushed before the run)
EXPLORATORY SCREEN ON SURVIVORS (family 6 of the map). Filings: every SEC Form 4 since 2003 from the free Layline copy
on Harvard Dataverse (245,938 qualifying officer / director purchase filings; 103,772 of them, 42%, find one of today's
3,368 linked price series). Prices: the E1 Yahoo file. Window 2010-13 plus 2019-22, 2,014 days. A position is bought
at the open of the day after the filing day and held 63 trading days; "matched survivors" = 3 random stocks of the
same traded-value tier and the same past-126-day-return fifth, bought and held the same way. Costs 25 to 50 bp a side
in small names ($0.5M to $10M traded a day), IWM hedge 2 bp a side and 0.5% a year.

| row | Sharpe | t | t at 2x costs | 2010-13 | 2019-22 | $ a year | drawdown |
|---|---|---|---|---|---|---|---|
| IN0001 small, all buys, 63 days, minus matched survivors, NO costs (lead row) | 0.75 | 2.13 | | 1.82 | 0.14 | 11,959 | 34,781 |
| **IN0002 small, all buys, 63 days, hedged with IWM, after costs (the tradable form)** | **0.26** | **0.73** | -0.59 | 0.93 | -0.09 | 4,098 | 37,279 |
| IN0003 small, 3+ insiders in 30 days, minus matched, no costs | 0.38 | 1.08 | | 0.84 | 0.08 | 6,063 | 22,712 |
| IN0004 small, 3+ insiders, hedged, after costs | 0.15 | 0.42 | -0.45 | 0.57 | -0.14 | 2,365 | 33,050 |
| IN0005 small, opportunistic (the paper's rule), minus matched, no costs | 0.30 | 0.84 | | 1.14 | -0.10 | 4,724 | 37,691 |
| IN0006 small, all buys, 126 days, hedged, after costs | 0.30 | 0.84 | -0.04 | 0.98 | -0.05 | 4,718 | 36,022 |
| IN0007 small, all buys, 21 days, minus matched, no costs | 0.91 | 2.57 | | 1.50 | 0.47 | 14,438 | 32,936 |
| IN0008 big ($10M+ a day), all buys, 63 days, minus matched, no costs | 0.69 | 1.94 | | 0.62 | 0.77 | 10,914 | 28,214 |

VERDICT by the written rule: NOT A LEAD. Row 1 clears t 2 and is positive in both periods, but the tradable form
(row 2) loses in 2019-22 and at twice the costs. Insider buying in small names is closed on free data.

Reading it:
- The effect is there before costs and about the published size: bought small names beat their matched survivors by
  5.1% a year (1.23% per position against IWM over 63 days, month-clustered t 3.25; the matched survivors 0.46%,
  t 0.77). Without the bad-tick filter row 1 is t 1.92.
- It has faded: Sharpe 1.82 in 2010-13, 0.14 in 2019-22 (2020 lost, 2021-22 flat). The paper's own "opportunistic"
  filter and the cluster rule do not rescue it; both are worse than plain buys, on a fifth of the names.
- It is front-loaded, which is what kills the small account. Held 21 days it earns 9.1% a year over matched stocks
  before costs (t 2.57) but that many trades cost 9.8% a year. Held 63 days the cost is 3.1% a year against 5.7% over
  IWM; held 126 days, 1.7% against 4.3%. After costs and the hedge about 2% a year is left on 7 to 8% of volatility:
  on $25,000 about $500 a year, and nothing at twice the costs.
- Big names (row 8) are the one row that did not fade (0.62 then 0.77, t 1.94 before costs, 3.6% a year over matched
  stocks, and they would cost only about 0.65% a year to trade). It is one of eight rows, in the group the papers
  said would be weaker, and no after-cost row was written for it, so it is an observation, not a lead; by the
  written rule nothing more is tried on these data. A fresh pre-registration would have to spend 2014-18.
- The long leg by itself after costs: 17.3% a year at 26.7% volatility (Sharpe 0.65), most of it the small-cap
  market. Correlation of row 2 with P: -0.05.
- Survivors only: the control leg takes out the average survivor's advantage, not all of it (purchases in companies
  that later died are missing on the long side only). Even row 1 is a screen, not a claim.

Counts: 8 rows IN0001-IN0008 (shared count +8). No look, no confirmatory slot, nothing bought. 2014-18 and 2023-26
untouched for single stocks. Data: /mnt/project-files/mentorship/data/layline_insider/ (three built files; rebuild
with `python3 runs/profit/insider_data.py download`).

## BF1, scored once 2026-12-03: trend, carry and the futures curve on 47 futures (pre-registration c02a34b; plumbing fix 0259f8c before the run; exploratory screen on a free data set)
Window 2010-13 plus 2019-22 (2,032 days), after costs, daily statistics, dollars with one day's standard deviation
= $1,000. Data: the pysystemtrade price files (held contract and the contract next to it), `bf_data.py`.

| row | Sharpe | t | t at 2x costs | 2010-13 | 2019-22 | $ a year | drawdown |
|---|---|---|---|---|---|---|---|
| T trend, 47 futures | 0.76 | 2.16 | 1.96 | 0.89 | 0.66 | 12,093 | 21,940 |
| C commodity carry (12-month average), 22 | 0.36 | 1.02 | 0.87 | 0.82 | 0.09 | 5,692 | 39,222 |
| BM commodity basis-momentum, 22 | 0.18 | 0.51 | 0.25 | 0.02 | 0.31 | 2,833 | 36,667 |
| M commodity cross-sectional momentum, 22 | -0.03 | -0.09 | -0.28 | 0.27 | -0.26 | -502 | 35,960 |
| CA carry timing, all markets | 0.13 | 0.37 | 0.13 | 1.09 | -0.76 | 2,060 | 85,202 |
| TS = C + BM at equal risk | 0.41 | 1.17 | 0.88 | 0.60 | 0.27 | 6,541 | 34,914 |
| **BF = T + C + BM at equal risk (LEAD ROW)** | **0.77** | **2.18** | 1.84 | 1.01 | 0.57 | 12,206 | 22,387 |
| BFs small-account basket, 3x costs (6x beside) | 0.64 | 1.81 | 1.21 | 0.70 | 0.60 | 10,117 | 24,946 |

VERDICT by the written rule: A LEAD (BF t 2.18, Newey-West 2.03; positive in each period; positive at twice the
costs; the non-trend half TS positive in each period). Below the counted bar (4.14). It earns a message to the
coordinator, nothing more.

Reading it (the lead is thin, and most of it is not new):
- The basket is no better than its own trend sleeve (0.77 against 0.76). Adding the commodity curve sleeves did not
  raise the Sharpe; it only kept it. TS alone is t 1.17: positive in both periods, shown in neither.
- The trend sleeve is S2 again, on futures. Correlation of T with S2 0.65; T's alpha against S2 has t 0.75. BF against
  P (what the paper test already holds): correlation 0.27, alpha t 1.07. So BF adds little to P that is shown.
- T's money is in rates: of $107k gross (at $1k a day) $60k came from the ten bond futures (2010 and 2022), $17k
  equity indices, $16k energy, currencies nothing, softs a loss. BF by year, $: 2010 29,235, 2011 6,721, 2012 336,
  2013 22,625, 2019 17,203, 2020 -4,729, 2021 -2,217, 2022 29,249. The known good trend years carry it.
- Commodity carry faded as the papers warned: 0.82 in 2010-13, 0.09 in 2019-22 (lost $17k in 2021). Basis-momentum
  came in at a fifth of its published size (0.18 against 0.9) and made nothing in 2010-13. Cross-sectional
  commodity momentum: nothing (-0.03). Carry timing across all markets: 1.09 then -0.76; it is not a rule.
- Costs are not the problem: T pays 0.86% a year on 12% volatility (gross Sharpe 0.83), the rank sleeves 0.9 to
  1.2% a year on 14 to 17%. BF as a plain mean of the three sleeves (no trailing scaling): Sharpe 0.66, t 1.89,
  so about 0.3 of the t is the scaling rule. With the five extreme market-days set to zero: t 2.30.
- Small account: BFs holds up at three times the costs (0.64, t 1.81) but not as a book of $1,000 a day: on the last
  day most positions are under ONE micro contract (S&P -0.13, Nasdaq -0.09, the Treasury notes 0.07 to 0.13 of a
  full contract, gold -0.94; only the energy and grain legs reach 1 to 3.5). Gross $215k. It needs roughly five
  times that risk (about $5,000 a day, a several-hundred-thousand-dollar account) before the rounding stops
  deciding the result. The map's "account-size problem" stands.

What a lead earns here, and the recommendation sent to the coordinator: no purchase now. The free files cover
2014-18, so the one honest next step is this lane's own look at 2014-18 with BF, pass rule written first. Prior
knowledge says trend made nothing there (S2 0.04), so the look mostly asks whether C + BM hold up; if TS is not
positive there, the family closes. Exchange data (the Databento quote, laptop) is worth asking for only after that.

Counts: 8 rows BF0001-BF0008 (shared count +8). No look, no confirmatory slot, nothing bought. 2014-18 and 2023 on
untouched for these markets. Data: /mnt/project-files/mentorship/data/pst_futures/ (47 daily files, 33 MB; rebuild
with `python3 runs/profit/bf_data.py download <dir>` then `build <dir>`). The files end 2024-03-28.

## BF1, the lane's own look at 2014-18 (coordinator's approval 2026-12-03 22:13 UTC; module pushed at c639687 before the run; run once; outside the five holdout looks)
Integrity first: the six rows rebuilt on the look's path equal the registered run on all 1,012 days of 2010-13.
Pass rule written before the run: BF positive with t >= 1 on 2014-18 AND TS (carry + basis-momentum) positive.
RESULT: LOOK FAILED (BF t 0.96; TS positive). The family is closed on free data.

| row (2014-18, 1,288 days, after costs) | Sharpe | t | t at 2x costs | $ a year | drawdown | by year, $k |
|---|---|---|---|---|---|---|
| T trend, 47 futures | 0.47 | 1.07 | 0.86 | 7,522 | 24,680 | +27, +23, -7, +10, -14 |
| C commodity carry | -0.09 | -0.20 | -0.38 | -1,381 | 38,766 | -30, +11, -13, +25, 0 |
| BM commodity basis-momentum | 0.45 | 1.02 | 0.76 | 7,192 | 21,423 | +9, +17, -9, +22, -2 |
| TS = C + BM | 0.20 | 0.46 | 0.18 | 3,225 | 28,957 | -13, +16, -11, +28, -3 |
| **BF = T + C + BM (the look's row)** | **0.42** | **0.96** | 0.64 | 6,724 | 21,115 | +6, +22, -11, +27, -9 |
| BFs small-account basket, 3x costs | 0.11 | 0.24 | -0.37 | 1,716 | 26,832 | +11, +9, -18, +21, -14 |

Reading it:
- A miss by 0.04 of a t is a miss; the rule was written first and is not bent. And a pass would only have earned a
  data quote. BF kept a little over half its choosing-years size (0.42 against 0.77), two losing years in five.
  All 13 years together it is about Sharpe 0.6, t about 2.3: a modest positive, far under the counted bar (4.14).
- Trend on futures held up better here than S2 did on ETFs (0.47 against 0.04 in the same years), on 2014-15
  (equity indices, bonds, energy). Commodity carry made nothing (gross -0.1% a year); with 0.09 in 2019-22 it has
  now been flat for a decade. Basis-momentum was the better curve signal here (0.45, gross Sharpe 0.57) after 0.18
  on the choosing years: about 0.3 over all 13 years, a third of the published 0.9, t about 1.
- The small-account form made nothing at three times the costs (0.11) and lost at six. With the sizing problem
  (most positions under one micro contract at $1,000 a day) there is no small-account version to carry forward.
- What stands from this lane: a broad trend book makes about what S2 makes and is mostly the same bet; the
  commodity curve signals are positive but small and unproven after costs; nothing here adds to P at a size that
  can be shown or traded small. No Databento quote is requested.

Counts: 6 look rows BL0001-BL0006 (shared count +6). 2014-18 is now SPENT for these 47 futures; 2023 on untouched
(the free files end 2024-03-28). Nothing bought.

## MF1: a trend rule on stale-priced bond mutual funds, bought and sold at NAV (PREREG_MF1.md at effc0b6; code at 7d7e8bb before the run; scored once; SURVIVORS ONLY)
97 funds from Yahoo (45 high-yield, 15 bank-loan, 24 muni, 13 emerging-debt; 27 no-load). Rule R21: in a fund when its
own excess total return of the last 21 days is above zero, else in bills; the order uses NAVs up to yesterday, fills at
today's NAV and earns from tomorrow. Hold rule: no sale for 30 days after a purchase, no re-purchase for 30 days after
a sale. No leverage, no spread, no commission. Judged on 2010-13 + 2019-22 (2,014 days).

RESULT: THE JUDGED ROW PASSED all six written checks. It is a LEAD, not a claim of profit: t 3.03 against the counted
bar of 4.14, survivors only, eight years.

Stale NAVs smooth the daily series (the daily Sharpe of the judged row is 2.10, the monthly one 1.05), so every figure
below is the honest one: monthly Sharpe, Newey-West t with 20 lags, dollars with the monthly risk set to $1,000 a day.

| row (2010-13 + 2019-22) | monthly Sharpe | NW t | % a year over bills | $ a year | drawdown | alpha over holding, % a year (t) |
|---|---|---|---|---|---|---|
| Held: the funds, always in | 0.52 | 1.38 | 3.82 | 8,305 | 46,993 | |
| R21, no hold rule (not allowed) | 1.55 | 4.32 | 5.58 | 24,694 | 23,178 | 4.65 (4.69) |
| **R21, hold 30 / block 30 (JUDGED)** | **1.05** | **3.03** | 3.86 | 16,628 | 40,716 | 2.82 (2.81) |
| R21, hold 60 | 1.09 | 2.98 | 4.27 | 17,257 | 35,732 | 3.11 (2.70) |
| R21, hold 90 | 1.23 | 3.47 | 5.26 | 19,582 | 35,097 | 3.91 (3.17) |
| R21, hold 30, no re-buy block | 0.94 | 2.63 | 4.47 | 14,907 | 31,112 | 2.81 (3.36) |
| R5, hold 30 | 1.03 | 2.77 | 3.90 | 16,388 | 40,328 | 2.14 (3.52) |
| R63, hold 30 | 1.16 | 3.28 | 3.87 | 18,378 | 26,582 | 3.03 (3.40) |
| Judged row paying 1% on sales inside 90 days | 0.32 | 0.90 | 1.28 | 5,010 | 53,228 | 0.19 (0.17) |
| ETF signal (close of t-1), hold 30 | 0.93 | 2.79 | 3.61 | 14,705 | 49,509 | 2.64 (2.37) |
| ETF signal, same-day close (upper bound) | 0.90 | 2.64 | 3.76 | 14,364 | 45,571 | 2.39 (2.65) |
| The same rule on HYG, BKLN, MUB, EMB at traded prices, after costs | 0.25 | 0.75 | 1.06 | 3,925 | 54,693 | |
| Judged rule, the 27 no-load funds only | 0.91 | 2.64 | 3.32 | 14,469 | 42,560 | |
| Judged rule: high-yield alone | 0.67 | 1.96 | 3.20 | 10,566 | 40,890 | |
| Judged rule: bank loans alone | 1.61 | 4.54 | 4.16 | 25,506 | 27,455 | |
| Judged rule: munis alone | 1.05 | 3.21 | 4.43 | 16,718 | 29,296 | |
| Judged rule: emerging debt alone | 0.53 | 1.54 | 3.63 | 8,363 | 49,273 | |
| S2 + judged rule at equal risk (holds a seen sleeve) | 0.97 | 2.81 | | 15,750 | 33,417 | |

| early rows (not judged) | monthly Sharpe | NW t | % a year over bills | alpha over holding (t) |
|---|---|---|---|---|
| 2000-04 held / R21 no rule / R21 hold 30 | 1.09 / 2.47 / 2.16 | 2.40 / 5.34 / 4.75 | 5.29 / 7.12 / 6.20 | - / 4.68 (6.24) / 3.61 (4.96) |
| 2005-09 held / R21 no rule / R21 hold 30 | 0.22 / 1.75 / 1.35 | 0.48 / 3.93 / 3.00 | 2.18 / 8.31 / 6.31 | - / 7.70 (4.63) / 5.62 (3.81) |

The six checks: (a) NW t 3.03 >= 2; (b) both periods positive (monthly Sharpe 1.55 in 2010-13, 0.68 in 2019-22);
(c) alpha over holding 2.82% a year, t 2.81; (d) alpha over S2 (same day and five lags) 3.60% a year, t 2.71, and
S2 + rule 0.97 against S2 alone 0.66 on the same 1,894 days; (e) hold 60 and hold 90 positive with positive alphas;
(f) no-load funds positive. By year, judged row against held, % over bills: 2010 7.2 / 9.2, 2011 1.8 / 5.0,
2012 9.2 / 13.2, 2013 1.5 / 0.3, 2019 4.9 / 8.5, 2020 10.2 / 4.2, 2021 1.7 / 3.2, 2022 -5.6 / -13.0.

Reading it:
- It adds to S2 and is not S2. Correlation with S2 0.04 daily, -0.06 monthly; with P -0.03. Held funds have no
  significant alpha over S2 (t 1.09); the rule has (t 2.71).
- The edge is the stale price, not credit trend. The same rule on the ETFs at traded prices makes 1.06% a year
  (t 0.75); on the funds at NAV it makes 2.79% a year more (t 4.14). An ETF signal is no better than the fund's own
  NAV. The funds are as stale as ever: first-order autocorrelation of the median fund 0.33 / 0.02 / 0.29 / 0.20
  (HY / loans / muni / EM) in 2000-04, 0.37 / 0.35 / 0.50 / 0.36 in 2010-13, 0.33 / 0.40 / 0.57 / 0.27 in 2019-22;
  the ETF of the day before predicts the fund with a slope of 0.2 to 0.5. Fair-value pricing after 2004 did not
  remove it in bond funds. Yahoo's NAV dates line up with ETF dates (same-day correlation 0.64 to 0.73 is the
  largest; the fund never leads the ETF), so the result is not a date-stamp error.
- The hold rule costs about 40% of the raw effect (alpha 4.65% without it, 2.82% with it) and longer holds did not
  hurt: hold 90 made the most (5.26% a year) and never sells inside 90 days, so it pays no Schwab fee and no
  redemption fee. A 1% fee on short sales wipes the hold-30 form out (alpha 0.19%). Hold 90 was a reported row,
  not the judged one; choosing it now would be choosing on seen years.
- Bank loans and munis carry it (1.61 and 1.05); high-yield and emerging debt are weaker (0.67, 0.53).
- It decayed: alpha over holding 3.6% (2000-04), 5.6% (2005-09), 2.8% (judged years); monthly Sharpe 1.55 in
  2010-13 and 0.68 in 2019-22. It lost 5.6% in 2022 (held lost 13.0%).
- The size is small for a small account. No leverage is possible, so $1,000 of honest daily risk needs about $431,000
  in the funds; on $25,000 the judged row is about $965 a year over bills (3.86%), with a worst fall of about 9.4%
  of capital. Trades: 3.5 round trips a fund a year (2.2 at hold 90), about 64% of days invested.

Limits: survivors only (funds that exist today and came to mind); Yahoo's distribution records were not checked
against the funds' own (a missed capital-gain payout reads as a loss; 635 distributions were treated as special);
funds can refuse a frequent trader whatever the stated rule; fund minimums ($1,000 to $3,000 each) limit how many a
small account can hold; two of the three papers were read as abstracts only. Power at the planned size was 28% to
61%, so a pass this size is more likely than usual to be flattered by luck.

What the written rule earns: a request to the coordinator for this lane's own look at 2014-18 (never read for
these funds), the broker question for Mase, and a paper test. Nothing is re-tuned.

Counts: 24 rows MF0001-MF0024 (shared count +24: 1,573 to 1,597 if no other lane merged between). 2014-18 and
2023 on untouched for these funds. Nothing bought.

## MF1, the lane's own look at 2014-18 (coordinator's approval 2026-12-03 22:44 UTC; module pushed at 4784255 before the run; run once; outside the five holdout looks)
Integrity first: the rows rebuilt on the look's path equal the registered run on every open day (difference 1e-16).
Pass rule written before the run: the judged row positive over bills with Newey-West t >= 1; its alpha over holding
the funds positive with t >= 1; its mean above the same rule on the ETFs at traded prices.
RESULT: LOOK PASSED, on all three, with room.

| row (2014-18, 1,258 days) | monthly Sharpe | NW t | % a year over bills | $ a year | drawdown | alpha over holding (t) | by year, % |
|---|---|---|---|---|---|---|---|
| Held: the funds, always in | 0.87 | 2.02 | 2.98 | 13,877 | 25,930 | | +4.5, -0.7, +8.6, +6.3, -3.9 |
| R21, no hold rule (not allowed) | 1.82 | 4.33 | 3.98 | 28,901 | 9,267 | 2.93 (5.06) | +5.0, +1.5, +9.7, +4.4, -0.6 |
| **R21, hold 30 / block 30 (the look's row)** | **1.35** | **3.26** | 3.04 | 21,532 | 15,504 | 1.74 (3.20) | +3.5, +1.2, +7.0, +3.9, -0.4 |
| R21, hold 90 | 1.03 | 2.51 | 2.83 | 16,362 | 16,855 | 0.91 (1.79) | +4.5, +1.0, +6.4, +4.1, -1.9 |
| The look's row, 27 no-load funds only | 1.20 | 2.96 | 2.73 | 19,040 | 15,414 | 1.46 (2.62) | +2.7, +0.9, +7.1, +3.5, -0.5 |
| Same rule on the ETFs at traded prices, after costs | 0.39 | 0.93 | 0.92 | 6,152 | 29,278 | | +1.8, -0.8, +3.1, +1.5, -1.1 |

Dollars are at the honest size (monthly risk = $1,000 a day). The rule beat the ETF form by 2.12% a year (t 4.28).

Reading it:
- The rule held up on years it had never seen: the same return as holding the funds (3.0% a year over bills) on
  about 60% of the risk, one small losing year in five, and the alpha over holding did not fade to nothing
  (1.74% a year against 2.82% on the judged years; t 3.20).
- The edge is again the stale NAV: the identical rule on the ETFs made 0.92% (t 0.93).
- Hold 90 was the best form on the judged years and the weakest here (alpha 0.91%, t 1.79). Had the rule been
  switched to hold 90 after the first run it would have looked worse now; the registered hold 30 stands.
- All 13 scored years together: eleven winning years, two losers (2018 -0.4%, 2022 -5.6%). Still not a claim of profit: every
  figure is on funds that exist today, the size is 3% to 4% a year over bills on money that cannot be levered, and
  the test that counts for a rule traded by hand through fund companies is whether the orders are accepted.

What a small account can really do (checked today at the source unless marked):
- Vanguard: no purchase back into a fund for 30 calendar days after selling it, any amount (fund filings). Minimum
  $3,000 a fund (memory).
- T. Rowe Price: the same 30-day block after a sale, but trades of $5,000 or less are exempt (fund filings).
  Minimum $2,500 a fund (memory).
- Fidelity's own funds: a round trip is a sale inside 30 days of the purchase; two in one fund in 90 days block
  that fund for 85 days (fund filings). No minimum (FFRHX shows $0). At a Fidelity brokerage account, other
  families' no-fee funds cost $49.95 when sold inside 60 days; Fidelity's own funds are exempt (Fidelity fee page).
- Schwab: $49.95 on a no-fee fund sold after 90 days or less (Schwab pricing page).
- Fund redemption fees (1% to 2% inside 30 to 90 days) were common until about 2016-19; whether any of the 27 funds
  still has one was NOT checked fund by fund. The fee row shows what one does: it removes the edge.
- So the registered rule (hold more than 30 days, no re-purchase for 30) is inside the stated rules at Vanguard,
  T. Rowe Price and Fidelity for their own funds. Fidelity's seven (SPHIX, FAGIX, FHIFX high-yield; FFRHX loans;
  FTABX, FHIGX munis; FNMIX emerging debt) cover all four groups with no minimum; that subset was not scored.
- Every prospectus also lets the fund refuse any buyer it judges a frequent trader, whatever the stated rule.
  About 3.5 round trips a fund a year is light, but only real orders show whether it is accepted.

What the look's written rule earns: a forward paper test on the no-load funds and the broker question for Mase.
2023 on stays sealed for one last check before money.

Counts: 6 look rows ML0001-ML0006 (look rows are not counted). 2014-18 is now SPENT for these funds; 2023 on
untouched. Nothing bought.
## MF1 at Mase's brokers: Schwab, and a Roth IRA at Vanguard (2026-12-04; `mf1_broker_fit.py` pushed at 9f4f3ea before it ran; AFTER THE FACT, not a test)
Mase (2026-12-04 00:12 UTC): Schwab is his broker; he also has a Roth IRA at Vanguard. What that changes:

Schwab (its public fund pages, read for all 97 funds on 2026-12-04; table `mf1_schwab_funds.csv`):
- 67 of the 97 are in Mutual Fund OneSource: no load (the A shares are load-waived there), no transaction fee, minimum
  $1. Schwab charges $49.95 when a OneSource fund is sold 90 days or less after its purchase.
- The other no-load funds we had counted on (Vanguard's four, Fidelity's seven, Northeast, Payden, Osterweis) are
  transaction-fee funds at Schwab: up to $74.95 on every purchase. Not usable for this rule in a small account.
- Fund redemption fees as Schwab shows them: 0.00% for 96 funds, 2.00% for PAXHX. So NHFIX and USHYX, left out of the
  hold-30 paper book for doubt, show no fee today.
- So at Schwab the registered hold-30 rule costs about 2.7 sales a year inside 90 days x $49.95 = about $136 a year a
  fund position (5.5% a year on $2,500 a fund, 1.4% on $10,000, 0.5% on $25,000): it removes the edge in a small
  account. THE FORM THAT FITS SCHWAB IS HOLD 90: no fee at all, and 63 funds qualify (HY 27, LOAN 14, MUNI 17, EM 5;
  less PRHYX closed, LBHYX bad data, PAXHX fee, and the $100,000-minimum classes). The loan group goes from one
  no-load fund to 14.

Vanguard (fund filings and its fee page, read 2026-12-03/04):
- Vanguard's own funds: no purchase back into a fund for 30 days after selling it; no fee. The registered hold-30
  rule fits. Only four of the 97 are Vanguard's: VWEHX (high-yield), VWAHX, VWLTX, VWITX (municipal). $3,000 minimum
  each. Municipal funds in a Roth give up their tax exemption for nothing, so the Roth book is really VWEHX plus
  three funds one would not otherwise put there.
- Other families' no-fee funds at Vanguard Brokerage cost $50 when sold inside 60 days; hold 90 clears that. Which of
  the 63 are on Vanguard's no-fee list was NOT checked.
- The Roth's advantage: every switch is tax-free. In a taxable account the income is ordinary income and every gain
  on a hold under a year is short-term.

Scored once, after the fact (both windows already seen for the full list; these rows cannot pass or fail anything):

| Book | Window | Funds | Monthly Sharpe | NW t | % a year over bills | Holding the same funds | Alpha over holding (t) | $ a year at $1k honest daily risk | Worst drawdown |
|---|---|---|---|---|---|---|---|---|---|
| Schwab, hold 90, OneSource | 2010-13 + 2019-22 | 63 | 1.19 | 3.34 | 5.06 | 3.66 | 3.78 (3.07) | $18,841 | $35,387 |
| Schwab, hold 90, OneSource | 2014-18 | 63 | 1.07 | 2.61 | 2.90 | 2.89 | 1.10 (2.08) | $17,091 | $16,713 |
| Vanguard, hold 30, own four | 2010-13 + 2019-22 | 4 | 0.52 | 1.44 | 2.34 | 3.99 | 0.22 (0.19) | $8,194 | $43,832 |
| Vanguard, hold 30, own four | 2014-18 | 4 | 1.44 | 3.44 | 3.07 | 3.24 | 1.70 (2.85) | $22,924 | $16,144 |

- Schwab book by year: 2010 +9.2, 2011 +2.7, 2012 +11.0, 2013 +1.9, 2014 +4.7, 2015 +1.3, 2016 +6.5, 2017 +3.9,
  2018 -1.8, 2019 +6.7, 2020 +12.9, 2021 +3.0, 2022 -6.9 (percent over bills). It is the registered hold-90 row
  (5.26% and 2.83%) on two thirds of the funds, and it reads the same. On $25,000: about $1,265 a year over bills on
  the judged years, about $725 on 2014-18, before tax.
- Vanguard book: on the judged years it made LESS than holding the four funds (2.34% against 3.99%) with no alpha;
  on 2014-18 it had alpha. Four funds, three of them municipal, is too thin to carry the rule. Not a book to fund.
- Limits: survivors only; Schwab's list is as of today (a fund can leave OneSource); a fund may refuse a frequent
  trader whatever the stated rule; the review's honest Sharpe of about 0.9 for the lane still stands.

Paper: two books added before any order was written (`runs/paper_p1/PREREG_PAPER_MF1.md`, "the broker books"):
`schwab` (hold 90, the 63 funds) and `vanguard` (hold 30, the four), beside the two existing books.
Counts: MF0025, MF0026 counted (shared count +2); ML0007, ML0008 are look rows, not counted. No slot, no look used.

## F1, ETF flow reversal on tight-spread ETFs (2026-12-03; PREREG_F1.md at 593e560, pushed before any return was read; scored once; ids FL0001-FL0009)
Brown, Davies, Ringgenberg (2021): hold the ETFs with the largest redemptions, short those with the largest
creations, one month. Daily shares outstanding from the public files of iShares, SPDR and ProShares (837 funds
LISTED TODAY; closed funds are missing), prices from Yahoo. Coverage counted first: 63 to 87 funds a month pass the
tight-spread rule (price $20+, $25 million a day) in 2007-13 and 130 to 182 in 2019-22, 9 to 22 of them geared.
Window 2007-07..2013 + 2019-22, 125 months, 2,625 days. Dry run on random returns first, then the one run.

RESULT: NOT CONFIRMED (judged row t 1.11 against the written t >= 2; negative in 2019-22; the ungeared row loses).

| row | Sharpe | t | t at 2x costs | $ a year | drawdown | before 2010 / 2010-13 / 2019-22 |
|---|---|---|---|---|---|---|
| 1 paper's sample, tenths, BEFORE costs (replication) | 0.50 | 1.60 | | 7,873 | 33,218 | 0.74 / 0.69 / 0.23 |
| 2 paper's sample, ungeared only, before costs | 0.02 | 0.06 | | 279 | 46,460 | 0.24 / -0.29 / 0.11 |
| 3 tight funds, fifths, before costs | 0.41 | 1.33 | | 6,528 | 33,338 | 0.61 / 0.65 / 0.05 |
| **4 tight funds, after costs and borrow (JUDGED)** | **0.35** | **1.11** | 0.90 | 5,479 | 33,759 | 0.57 / 0.53 / -0.07 |
| 5 tight ungeared only, after costs | -0.29 | -0.95 | -1.43 | -4,668 | 91,181 | -0.10 / -0.78 / -0.05 |
| 6 tight geared only (thirds), after costs | 0.46 | 1.50 | 1.32 | 7,367 | 34,219 | 0.95 / 0.86 / -0.18 |
| 7 tight ungeared, redeemed fifth minus all (long-only tilt) | -0.32 | -1.03 | -1.31 | -5,080 | 81,615 | -0.26 / -0.58 / -0.15 |
| 8 tight ungeared, all minus created fifth (short side) | -0.18 | -0.56 | -1.07 | -2,778 | 71,122 | 0.08 / -0.77 / 0.05 |
| 9 tight ungeared, WEEKLY, after costs | -0.18 | -0.57 | -2.06 | -2,790 | 49,542 | 0.16 / -0.25 / -0.48 |

Dollars are with one day's standard deviation = $1,000. Row 4 by year, $k: 2007 0, 2008 +22, 2009 +18, 2010 +7,
2011 +8, 2012 +5, 2013 -1, 2019 +3, 2020 +5, 2021 -1, 2022 -9. $1,000 a day needs about $51,000 on each side
(10.8% a year on that at 31% volatility). Costs and borrow take 2.1% a year. Correlation with P 0.01.

The five written checks on row 4: (a) t >= 2 NO (1.11); (b) every sub-period positive NO (2019-22 -0.07);
(c) positive at twice the costs yes; (d) intercept on SPY, EFA, IEF, GLD with Newey-West t >= 2 NO (14.7% a year,
t 1.72; the book ran short stocks and bonds on average, betas -0.35 and -0.44); (e) ungeared row positive NO.

Reading it:
- The paper's effect is in this data only where the paper says most of it is: geared funds. With geared funds in,
  the paper's own sort made 13.8% a year before costs (the published low end is about 10%), though at t 1.60, not
  the published 3 to 4. Without them there is nothing at all, before any cost: 0.15% a year in the paper's sample
  (published: 2.3%), and a loss in the tight funds. So for plain ETFs the flow carries no signal here.
- The geared part is two crash years. 2008 and 2009 are 70% of row 4's dollars. It is a bet against whichever
  leveraged funds people piled into, on about 5 to 7 funds a side, at 69% volatility, and it needs shorting geared
  funds, which a small account can rarely borrow.
- After the paper's sample ends it is gone: every tight row is flat to negative in 2019-22, and the paper's own
  sort drops to 0.23. This is the first reading after 2016 that we know of, and it says the effect has faded.
- Weekly is worse than monthly (the costs triple). The long-only tilt and the short side each lose alone.
- Limits: funds listed today only; three issuers (no Vanguard, Invesco, Direxion); the power line was 12% to 31%,
  so the miss on row 4 alone would be weak evidence. What makes the close firm is rows 2 and 5 together with
  2019-22: the size is not there before costs in the funds a small account can trade.
- The Alpaca spread check (quoted half-spread at 15:50 of the 223 funds eligible in 2019-22, measured by the
  opening-breakout lane, which holds the key): NOT DONE. The request was queued behind that lane's own four-hour
  download and was cancelled on 2026-12-04 00:27 UTC by the coordinator's decision, because it cannot change this
  verdict: row 3 fails before any cost is charged. This is a departure from PREREG_F1.md, which listed the check
  as a description. So the 2.5 bp a side stays an assumption, checked only by arithmetic (the median tight fund
  trades at $60 and $113 million a day, where one cent is 1.7 bp wide, 0.8 bp a side). If this family is ever
  reopened, measure the spreads first (the fund list is etf_flows/eligible_2019_22.csv).

By the written rule the miss closes monthly and weekly flow reversal on tight funds from these three issuers.
Nothing is re-tuned. No look at 2014-18 is asked for. Not built: newly launched theme ETFs (small and wide for
their first years; a different universe and cost).
Counts: 9 rows FL0001-FL0009 (shared count +9: 1,597 to 1,606 if no other lane merged between). Nothing bought. 2014-18 and 2023 on untouched for these funds.

## FM1, strategies traders post on forums, scored once 2026-12-04 (PREREG_FM1.md at d07683a; builders e118f53 pushed before the run; exploratory, no slot, no look)
Asked by Mase ("what about people posting trading strategies on forums like reddit"). Searched r/algotrading,
r/Daytrading, r/LETFs, r/thetagang, QuantConnect, Elite Trader, TradingView, Composer. No post was found with both a
broker-verified record and its rules: the posts with live results keep the rules, the posts with rules show a
backtest. Ten candidates ranked in PREREG_FM1.md; five were complete, new here and testable on free data.
ETF rules: CHOOSE = to 2013 and 2019-22, fills at the signal close, costs 2 to 10 bp a side. Gap short: Alpaca daily
bars 2016-21 with dead tickers. Dollars with one day's standard deviation = $1,000.

| id | row (after costs) | days | Sharpe | t | t at 2x costs | t a day late | alpha t over holding the fund | first period | 2019-22 | $ a year | drawdown |
|---|---|---|---|---|---|---|---|---|---|---|---|
| FM0001 | A1 QQQ dip-buy as posted | 4,735 | 0.83 | 3.61 | 3.49 | 1.94 | 3.55 | 0.88 | 0.64 | 13,212 | 23,968 |
| FM0002 | **A2 QQQ dip-buy, 300-day exit (lead row)** | 4,735 | 0.75 | 3.23 | 3.03 | 2.05 | 2.97 | 0.84 | 0.34 | 11,820 | 24,927 |
| FM0003 | **B In & Out (lead row)** | 2,478 | 1.23 | 3.84 | 3.81 | 3.95 | 3.48 | 1.65 | 0.58 | 19,451 | 38,038 |
| FM0004 | B after it was posted, 2020-11..2022-12 | 545 | -0.72 | -1.05 | -1.07 | -1.06 | 0.10 | | -0.72 | -11,382 | 42,206 |
| FM0005 | **C TQQQ For The Long Term (lead row)** | 1,571 | 2.29 | 5.72 | 5.62 | 2.66 | 5.33 | 1.39 | 2.68 | 36,374 | 16,166 |
| FM0006 | **D Connors RSI(2) on SPY (lead row)** | 6,044 | 0.73 | 3.57 | 3.35 | 3.07 | 3.04 | 0.76 | 0.58 | 11,564 | 37,925 |
| FM0007 | D after the book, 2009..2013 + 2019-22 | 2,266 | 0.46 | 1.39 | 1.27 | 1.51 | 0.62 | 0.39 | 0.58 | 7,353 | 34,468 |
| FM0008 | **E1 short 50%+ gap-ups at the open, day volume $2M+ (lead row)** | 1,511 | 1.07 | 2.61 | -1.73 | | | 0.63 | 1.37 | 16,914 | 17,216 |
| FM0009 | E2 the same, prior 20-day volume $200k+ | 1,511 | 1.27 | 3.12 | -0.72 | | | 1.08 | 1.47 | 20,195 | 16,064 |
(E rows: periods are 2016-18 and 2019-21.)

By the written test (t >= 2, each period positive, positive at twice the costs, alpha t >= 2 over holding the fund,
positive after publication where there are such days): **A2, C and D are LEADS; B and E1 are not.**

Reading it, rule by rule:
- **Every one of them replicates its post.** A1 makes 15.1% a year (posted 14.6%); B 18.7% (posted 20.2%); C 164% a
  year at 72% volatility (Composer shows 155%). So the posters did not invent their backtests. What a backtest of
  the poster's own years cannot say is whether the rule was fitted to them.
- **B (In & Out) is the one rule with years after its post inside CHOOSE, and it failed them.** Posted 2020-10 with
  Sharpe 1.62; since then -9.8% a year, Sharpe -0.72, and 2022 alone lost $33k at $1k risk: its "out" side is long
  Treasuries, which fell with stocks. Out of stocks 62% of days, 87 switches. Not a lead; closed.
- **D (RSI(2), book of 2008) is the same lesson, milder.** Whole sample 0.73 and alpha t 3.04; after the book 0.46,
  t 1.39, alpha t 0.62 (1.4% a year). It kept making a little money; nothing separates it from luck. It holds SPY
  10% of days. A lead by the letter (positive after the book), a weak one.
- **A2 (QQQ dip-buy)**: the posted "2.11 Sharpe" counts only the days it holds QQQ (we get 2.01 that way). On all
  days it is 0.75, alpha 8.7% a year over holding QQQ at a beta of 0.23, in the market 15% of days. 2019-22 is
  0.34 against 0.84 before 2014; losing years 2012, 2019, 2022. A day late it halves (t 2.05): it needs the fill
  at the signal close. Posted 2024-05, so every scored year was in the poster's sample. Correlation with D 0.39.
- **C (TQQQ For The Long Term)**: t 5.72, above the counted bar of 4.14, and that is exactly why it is not
  believed yet: a tree with seven thresholds fitted on 2011-22 and scored on 6.2 of those same years. 84% of days
  it simply holds TQQQ (which made 57% a year here); the rest is 4% of days in UVXY, 5% in SQQQ, 3% in each of TLT
  and TECL, and those few days carry the alpha. A day late t falls from 5.72 to 2.66. Its only honest test is the
  time since it was posted (2023 on, sealed). Composer's own page claims about 62% a year out of sample from
  2023-01-24 at Sharpe about 1.1 with a 57% drawdown; not checked by us.
- **E (shorting small-cap gap-ups)**: the edge before costs is the largest in this lane: 1,835 trades, +5.3% a
  trade, t 6.9, positive every year (3.7% to 6.0%). 74% of trades are not stopped and make 15% on average; 26% hit
  the 30% stop. After the post's own costs (1% in, 1% out, 2% on a stop, 1% borrow: 3.3% a trade) it keeps 2.0% a
  trade, t 2.61; at twice those costs it loses (t -1.73). So it fails the written test on costs, and the true cost
  is the part no backtest has: whether the shares can be borrowed and at what fee. These are liquid on the day
  (median day volume $159M, median open $4.97), so the 1% fills may be harsh; the 1% borrow is probably kind.
  E2, which uses nothing from the day itself, agrees (t 3.12, -0.72 at twice the costs). 2020 is 37% of the trades
  and half the dollars. Not a lead; closed as a backtest. What is left is a measurement, not a re-tune (below).

What follows (recommendations; the coordinator decides):
1. D: ask for this lane's own look at 2014-18. It is after the book, so it is a real test of the oldest forum
   rule. Written pass line: positive after costs with t >= 1 and alpha over SPY positive.
2. C and A2: their only real test is the years after their posts (2023 on for C, 2024-06 on for A2), which are
   sealed. A look there reads daily closes of QQQ and the leveraged funds only (no futures file, no minute file).
   If the coordinator rules that out, the alternative is a forward paper book, which costs nothing and takes months.
   Power is thin for A2 (2.5 years) and fair for C (3.9 years).
3. E: measure the borrow before anything else. Interactive Brokers publishes a free file of shortable shares and
   indicative fees; a forward paper log of the day's 50%+ gappers against that file would answer the one open
   question. No re-test on 2016-21.
4. Not tested and why: 3x funds above the 200-day average (the trend family we hold as S2 and S3); HFEA (borrowed
   buy-and-hold); 0DTE condors and the wheel (options lane closed, chains are paid); Turnaround Tuesday, Double 7s,
   IBS (same family as A and D); the regime-based overnight post (rules not given).

Limits: the TQQQ tree's thresholds are recalled, not re-read today (Composer's page confirms the eight funds and
daily trading; our 164% a year against Composer's 155% says the tree is close). In & Out is filled at the close of
the day the port trades 75 minutes after the open. E has no pre-market volume (two stand-ins), no halts, no locate
list. Reddit was read through search summaries and reposts.
Counts: 9 rows FM0001-FM0009 (shared count +9: 1,606 to 1,615 if no other lane merged between). Nothing bought.
2014-18 and 2023 on untouched for these funds; 2022 on untouched for single stocks.

## FM1, the lane's own looks (coordinator's approval 2026-12-04 00:36 UTC; module pushed at 5f57465 before the run; run once; outside the five holdout looks)
Integrity first: the three rules rebuilt on the look's path equal the registered daily file on every CHOOSE day
(4,735, 1,571 and 6,044 days). Pass lines were written in `look_fm1.py` before the run. Only daily Yahoo bars of the
funds these rules trade were read; no other statistic was formed on 2023 on.

| id | row (after costs) | days | Sharpe | t | t at 2x costs | t a day late | alpha a year over holding the fund (t) | $ a year | drawdown | verdict |
|---|---|---|---|---|---|---|---|---|---|---|
| FK0001 | D Connors RSI(2) on SPY, 2014-18 | 1,258 | 0.35 | 0.79 | 0.65 | 0.24 | 0.4% (0.17) | 5,579 | 24,225 | LOOK FAILED |
| FK0002 | **C TQQQ For The Long Term, 2023-01..2026-12-03** | 984 | **1.04** | **2.06** | 2.00 | 1.90 | 13.0% (0.72) | 16,515 | 15,699 | **LOOK PASSED** |
| FK0003 | A2 QQQ dip-buy, 300-day exit, 2023-01..2026-12-03 | 984 | 0.49 | 0.97 | 0.88 | 1.25 | -1.1% (-0.22) | 7,804 | 16,667 | LOOK FAILED |
| FK0004 | A2 after it was posted (2024-05-21 on) | 637 | 0.30 | 0.47 | 0.41 | 0.81 | -1.1% (-0.16) | 4,733 | 14,448 | |

Reading it:
- **D (RSI(2)) is closed.** After its book it made 2.6% a year in a plain account with nothing over holding SPY
  (alpha 0.4% a year, t 0.17), and a day late it is zero. Together with the 2009-13 and 2019-22 reading (alpha t 0.62)
  that is fourteen years after publication without an edge.
- **A2 (the "2.11 Sharpe" QQQ dip-buy) is closed.** 0.49 on 2023 on and 0.30 since its post, t under 1, and its alpha
  over holding QQQ is below zero in both. It made 10% a year in a plain account only because QQQ rose and it holds
  QQQ 17% of days. (Power was 42%, so the miss alone is weak evidence; the negative alpha is what settles it.)
- **C (TQQQ For The Long Term) passed its line, and what passed is mostly TQQQ.** After its post it made Sharpe 1.04
  (t 2.06, 2.00 at twice the costs, 1.90 a day late): less than half of the 2.29 it showed on its own fitting years,
  and close to what Composer's page claims (about 62% a year, Sharpe about 1.1, 57% drawdown; we get 65.5% a year,
  1.04, 50.8%), so that claim is honest. But it holds TQQQ 90% of days, its beta to TQQQ is 0.84, and its alpha over
  simply holding TQQQ is 13% a year with t 0.72: not distinguishable from zero. The rule's own contribution (the
  UVXY, SQQQ, TLT and TECL days, 10% of days) is unproven. What the look shows is that a 3x Nasdaq fund made a lot
  in 2023-25 and that the tree did not hurt.
- All four forum rules whose posters' years we could get behind lost most or all of their edge after posting
  (B -0.72, D 0.35, A2 0.30 to 0.49, C 2.29 to 1.04). The backtests were honest; the rules were fitted.

C priced for a small account (the audit's terms, PR #401):
- No margin and no borrow: it is 100% in one fund at a time, bought with cash; the 3x funds' own financing and fees
  are inside their prices, so they are already in these returns.
- Costs: charged 5 bp a side on the 3x funds and 10 bp on UVXY, which is above their usual quoted half-spread (about
  1 to 2 bp on TQQQ and SQQQ, 3 to 5 bp on UVXY); 61 switches in 3.9 years (16 a year). Still t 2.00 at twice that.
- Execution: the signal must be read a few minutes before the close and filled at the close. A full day late it
  keeps most of it (t 1.90), so it is not fragile to the fill the way S1 is.
- Size: in a plain account it is 63% volatility with a 51% drawdown (2023 +204%, 2024 +69%, 2025 +63%, 2026 -14% to
  date). $1,000 of daily risk is about $25,000 fully invested: $16,515 a year at that size with a worst fall of
  $15,699 on the daily-sum measure, and half the account on the compounded measure. A slice sized for a 15%
  account drawdown is about 30% of the account.
- Tax: every gain is short-term. In a taxable account that is ordinary income on about 16 round trips a year (and
  wash-sale bookkeeping); in a Roth IRA it is tax-free. Leveraged and volatility funds can be bought in an IRA at
  Schwab and Fidelity; Vanguard has not accepted purchases of leveraged or inverse funds since 2019 (to be confirmed
  at the broker before any money).

What follows (recommendations; the coordinator decides):
1. C earns a forward paper book, as its pass line says: the signal read at 15:50 New York from live prices, the
   fill at that day's close, against holding TQQQ. It is not an edge to add to P: it is a 3x Nasdaq position with an
   unproven overlay, so it would be judged on its alpha over TQQQ, and it is highly correlated with stocks.
2. A2, B and D are closed as posted. Nothing is re-tuned.
3. E (gap-up short): the forward borrow log; see the next section when it is set up.
Counts: 4 look rows FK0001-FK0004 (not counted). 2014-18 is now SPENT for FM-D; 2023-01..2026-12-03 is SPENT for
FM-C and FM-A2 (these rules only; nothing else was read there). The five holdout looks stay 4 of 5.

## FM-E forward borrow log (set up 2026-12-04; coordinator's ruling 00:36 UTC; `runs/paper_gap/`)
The gap-up short is closed as a backtest; what it lacks is whether the shares could be borrowed at the open.
Interactive Brokers publishes shares available and the indicative fee for every US stock, free, but by FTP only,
which the cloud container cannot reach (HTTPS only; the one HTTPS mirror tried did not answer). So the snapshots are
taken on the laptop by Windows Task Scheduler ("IBKR borrow snapshot", every 15 minutes, standard library only, no
Claude session, no key): four files a weekday (before the open, the open in summer and in winter time, near the
close) plus Nasdaq's end-of-day screener, in C:\Users\mason\bottrading\data\ibkr_short\ (not in git, about 3 MB
a day). `PREREG_PAPER_GAP.md` holds the one reading, after 60 trading days (about 2027-03-05), and its line: closed
for good if fewer than half the gap-ups show 1,000 shares at the open; a broker paper book only if at least half do
and their forward return after the posted fills is above zero with t >= 1. The day's gap-ups come later from Alpaca
daily bars (through the thread that holds the key). Not a re-test: 2016-21 stays closed.
Status 2026-12-04 00:47 UTC: the script works on the laptop (20,019 rows from ftp2; ftp3 does not answer there). The
Task Scheduler job itself is waiting on Mase's go-ahead, since it is a standing job on his laptop.

## L1, leveraged-fund rebalancing on single stocks, scored once 2026-12-04 01:28 UTC (pre-registration 29d49cd, PR #394)
Family 5 of the round 2 map. Rule: at 15:30 New York, when the forced closing trade of a stock's leveraged and inverse
funds (L(L-1) x fund size x the day's move) is 1% or more of the stock's normal daily volume, go WITH the move to the
close (leg M), then AGAINST it to the next open (leg F); at most five positions a day. Window 2022-08..2025-12 (849
days; the line is first cleared in 2024, so in effect 2024-25); 2026 sealed and not read. SCREEN: funds listed today,
fund size taken from dollar volume (no free asset history). Dollars with one day's standard deviation = $1,000.

| row | Sharpe | t | t at 2x costs | first half | second half | $ a year | drawdown |
|---|---|---|---|---|---|---|---|
| LR0001 M, before costs | 1.00 | 1.83 | | 0.40 | 2.03 | 15,788 | 23,923 |
| LR0002 M, after costs | 0.35 | 0.64 | -0.56 | 0.03 | 0.86 | 5,512 | 27,623 |
| LR0003 F, before costs | -0.15 | -0.27 | | -0.99 | 0.97 | -2,371 | 45,708 |
| LR0004 F, after costs | -0.29 | -0.52 | -0.77 | -1.08 | 0.74 | -4,536 | 48,067 |
| **LR0005 M then F, after costs (JUDGED)** | **-0.17** | **-0.31** | -0.86 | -0.97 | 0.92 | -2,667 | 50,279 |
| LR0006 control (3%+ move, little forced trading), before costs | -0.78 | -1.43 | | -0.43 | -1.46 | -12,342 | 59,420 |
| LR0007 decided at 15:50, M then F, after costs | -0.03 | -0.05 | -0.63 | -0.83 | 1.01 | -432 | 46,664 |
| LR0008 pressure of 2%+, M then F, after costs | 0.04 | 0.08 | -0.37 | -0.96 | 1.17 | 676 | 38,998 |

NOT CONFIRMED: row 5 fails t >= 2, both halves positive, twice the costs and without-its-best-stock; only the control
check holds (mean event before costs 3.3 bp against the control's -12.6 bp). Neither leg alone reaches t 2, so no lead
under the written rule. The single-stock version is closed at this line and this size proxy. Counted bar: -0.31
against 4.14.

Description (no new row):
- 1,393 events on 400 days (2024: 311, 2025: 1,082), 32 stocks; MSTR 254, COIN 241, TSLA 184, SMCI 127, NVDA 112,
  IONQ 98, RGTI 80. Median move at 15:30 5.0%; median forced trade read as 2.9% of a day's volume; 53% up moves.
- The push into the close is there but small: 6.6 bp an event before costs (median 10.6 bp, 53.8% right, t by day
  1.77), against -0.1 bp for the control. It comes from down days (+14.3 bp; up days -0.3 bp). Costs of 3 to 6 bp
  take most of it: 1.9% a year on the book after costs.
- There is NO give-back overnight: -3.3 bp an event. These stocks rose about 40 bp overnight whatever the day did
  (fading up moves -40.8 bp, fading down moves +38.4 bp), so leg F is a coin flip on the overnight drift and carries
  nearly all of the book's risk (18.5% a year against 5.5% for leg M).
- Decided at 15:50, the last ten minutes continue the move by 7.1 bp an event before costs (57.2% right, t by day
  2.96). It is one of several cuts read after the run and is not a row; at the charged costs (3 bp in the largest
  names, 6 bp elsewhere) about half or less is left. A test of it would be new: its own written rule on the sealed
  2026 months with measured spreads (the coordinator decides).
- The power line said the test could see 20 bp an event; what is there is about 7 bp before costs.
- Book for $1,000 a day: $78,694. Judged row by year at that size: 2024 -$3,047, 2025 -$5,940.
- The spread check was not delivered (the Alpaca queue was full). The judged row is negative before costs too, so it
  does not bear on the verdict. One description field (share of up moves) was corrected by hand after the run; no row
  changed.
- Not built: the index version (closed; S1 holds it), sector funds (need member-stock volumes by date).

## TL1, the tax-loss rebound in municipal closed-end funds, scored once 2026-12-04 01:43 UTC (pre-registration cf1c605 pushed 01:39; builder 6219ab3 pushed 01:43, before the run)
Family 9 of the round 2 map. Rule: on the second-to-last trading day of December, sort the municipal closed-end funds
on the year's price change; buy the lowest third at the close of the last trading day of December, equal dollars,
sell at the close of the last trading day of January. One round trip a year, long-only, a cash account can do it.
Costs 30 bp a side (60 bp for funds trading under $1M a day; the baskets averaged 55 bp a side, 1.1% a round trip).
Window: the Januaries of 1995-2013 and 2020-22 (21 scored; 1999 had 14 eligible funds, one short of the line). SEALED
AND NOT READ: the Januaries of 2014-19 and 2023-26. SCREEN ON SURVIVORS: 68 municipal funds listed today (34 with
prices in the 1990s; baskets of 5 to 9 funds before 2005, 12 to 17 after). The unit is the event: one basket a year.

| row | events | mean a January | sd | event t | positive | worst | 1995-2004 | 2005-13 | 2020-22 |
|---|---|---|---|---|---|---|---|---|---|
| TL0001 all muni funds, before costs, over bills | 21 | 3.07% | 4.48% | 3.14 | 17 | -7.5% | 3.63% | 3.94% | -1.22% |
| TL0002 all muni funds, after costs | 21 | 1.98% | 4.47% | 2.04 | 17 | -8.5% | 2.51% | 2.86% | -2.22% |
| **TL0003 losers, after costs, over bills (JUDGED)** | 21 | **2.80%** | 5.79% | **2.21** | 17 | -6.9% | 2.89% | 3.98% | **-1.03%** |
| TL0004 losers, price minus own NAV, after costs | 17 | 1.75% | 3.94% | **1.83** | 10 | -3.2% | 2.55% | 2.29% | -1.19% |
| TL0005 losers minus winners, before costs | 21 | 1.77% | 3.25% | 2.50 | 19 | -1.8% | 0.93% | 2.46% | 2.25% |
| TL0006 losers hedged with MUB, after costs | 8 | 2.80% | 9.01% | 0.88 | 6 | -6.1% | | 5.20% | -1.20% |
| TL0007 bought ten trading days earlier | 21 | 4.89% | 11.27% | 1.99 | 18 | -6.8% | 4.27% | 7.28% | -0.45% |
| TL0008 sold on the 10th trading day of January | 21 | 1.64% | 4.54% | 1.66 | 16 | -6.5% | 2.06% | 2.06% | -0.85% |
| TL0009 taxable and stock funds, losers, price minus NAV, after costs | 17 | 2.21% | 3.51% | 2.60 | 10 | -2.0% | 3.36% | 2.65% | -1.00% |
| TL0010 taxable and stock funds, losers minus winners, before costs | 21 | 2.21% | 3.52% | 2.88 | 16 | -1.8% | 2.90% | 2.41% | -0.45% |
| TL0011 control: the other eleven months, 12-month losers, price minus NAV, after costs | 201 months | -1.06% a month | 1.80% | -8.35 | 55 | -7.2% | | | |
| TL0012 down years only (the median fund fell) | 6 | 6.46% | 9.22% | 1.72 | 5 | -2.7% | 4.67% | 7.36% | |

NOT CONFIRMED by the written rule: row 3 holds four of the six conditions (event t 2.21; positive at twice the costs,
mean 1.70%, t 1.34; January above the other months; 17 of 21 events positive) and fails two: (b) the 2020-22 events
lose 1.03% on average (January 2022, -6.9%, when the municipal market fell with rates), and (d) the rebound against
the funds' own NAV has t 1.83, under 2. Counted bar: 2.21 against 4.14. By the guard (decisions item 27 b) no look at
the sealed events is asked for this row, and nothing is re-tuned on the seen events.

What the run does show (description, no new row):
- The effect is in the data before costs: the average municipal fund made 3.07% over bills in January (t 3.14; the
  papers: 2.21% in 1990-2000), and the other eleven months show nothing (row 11 is about zero before its 1.1% of
  costs). The year's losers beat the year's winners in 19 of 21 Januaries.
- Costs take over a quarter of it (3.90% before, 2.80% after). January 2009 alone is 23.96%; without it the judged
  row is 1.74% a January, sd 3.26%, t 2.39 on 20 events (after the fact, from the saved event table).
- The losers' discount narrowed in 16 of 17 Januaries (on average from -5.6% to -3.1%). The basket is still a
  leveraged bond fund for a month: in January 2022 the losers' NAVs fell 3.8% and their discount widened too.
- The same rebound against NAV is at least as large in taxable and stock funds (rows 9 and 10, t 2.6 and 2.9); it
  was not the judged row, so it is a finding to test, not a result.
- The three most recent choosing events are the weakest (2020: +2.6%, 2021: +1.3%, 2022: -6.9%). Whether the effect
  has faded is exactly what the 10 sealed events would say.
- Money. Per $10,000 bought each December: +$280 a year on average (median +$205, best +$2,396, worst -$695), $170 at
  twice the costs; $5,876 over the 21 events. At one day's standard deviation = $1,000: $3,784 a year, worst drawdown
  $11,073, on a book of about $144,000 held one month a year.
- Power line said 14% to 46% at half the published size; the effect came in at the full published size, and the
  rule still missed on its recent-years and NAV conditions.

Open, for the coordinator: (1) a forward paper record of this December's basket (formed 2026-12-30, bought 12-31,
sold 2027-01-29) costs nothing and is the only survivor-free evidence; (2) whether the lane's one look at its 10
sealed events may be used for a NEW written row (for example all closed-end fund losers, rows 3 and 9 as one basket)
is a ruling, not a re-run: this file does not ask for it.
Files: `PREREG_TL1.md`, `tl_rules.py`, `portfolio_tl1.py` (do not run again to choose), `results/tl1_*`,
`tests/test_profit_tl1.py` (12). Registry TL0001-TL0012 (12 rows to add to the shared count).

## DV1: dividend pay-date price pressure in single stocks (2026-12-04, thread "Find new strategy ideas, round 3")

Family 1 of the round 3 map (STRATEGY_MAP_ROUND3_2026-12-04.md). The rule: buy a dividend payer at the close before
its dividend is paid, sell at the close of the pay date (market-on-close orders, no commission at Schwab), judged
against the other dividend payers of the same day. Berkman and Koch found +31 to +58 bp on that day in 1996-2009.
`PREREG_DV1.md` (cf0c499, addenda 8514db5 and b0f815f) was pushed before any return; scored once, 2016-21,
1,511 days, 12 rows DV0001-DV0012. SURVIVORS ONLY (both dividend sources list today's names). 2022 on is sealed
for this lane and unread.

NOT CONFIRMED, and the effect does not replicate. The high-yield basket (12,016 events, 781 basket days, median 8
names) made -2.7 bp a basket day before costs against other payers (Newey-West t -1.02) and -8.7 bp after 3 bp a
side: the judged row has Sharpe -1.09, Newey-West t -3.26, negative in each of the six years and in all three
sub-periods; all six written conditions fail. Counted bar: -3.26 against 4.14.

What the run shows (description, no new row):
- Nothing on the pay date in any cut: all payers -2.4 bp a basket day (t -1.5), low yield -0.9 bp, the liquid tier
  -7.9 bp after costs, against the all-stock control -7.4 bp after costs.
- The placebo (the same baskets ten days later) is -2.0 bp a day: high-yield names lagged the other payers all
  through 2016-21. Net of that tilt the pay date is -1.3 bp (t -0.3): zero.
- A faded trace of the mechanism is in the split of the day: +3.0 bp from the prior close to the pay-date open
  (t 2.4) and -5.6 bp from the open to the close (t -2.1). Reinvested dividends seem to be bought at the open and the
  price gives it back by the close. 3 bp is under any cost allowance and was not a judged row; it is not re-tuned.
- The five days after the pay date lose 3.6 bp a day against other payers (t -3.8; about 20 bp an event, roughly
  half of it the high-yield tilt). The paper's reversal without the paper's spike; trading it needs a short.
- The ex-date rows are flat: run-up into the ex-date +0.1 bp a day after costs (t 0.06), the ex-day with the
  dividend +2.1 bp a basket day after costs (t 0.3). First source only (2,400 events), so low power.
- Money: per $10,000 put into each day's basket, -$1,136 a year over 130 basket days.
- Power: the redone line (results/dv1_power.txt) put the 50% point at 9.5 bp before costs; the effect came in below
  zero, so this is a clean miss and not a power miss.

Why it is closed: the paper's sample ends in 2009 and the paper was public from 2013; since then brokers reinvest
at the open and short sellers were already leaning on the day. The pay-date rule is closed on free data; nothing
is re-tuned on 2016-21 (no other entry or exit time, yield line, floor or universe), and no look at 2022 on is asked.

Data notes for later lanes: the Nasdaq dividend calendar lists ONLY Nasdaq-listed securities that exist today
(23,453 rows 2016-21); digrin.com has ex-date, pay date and split-adjusted amounts for NYSE names (27,216 rows, pay
dates agree with the calendar on 99.8% of 6,886 shared events). Both in
/mnt/project-files/mentorship/data/nasdaq_dividends/ (468 KB in all). A close-to-close rule in liquid stocks can
be costed at the closing auction (no spread); that cost model is the reusable part of this lane.
Files: `PREREG_DV1.md`, `dv_data.py`, `dv_rules.py`, `portfolio_dv1.py` (do not run again to choose; `--dry` is
safe), `results/dv1_*`, `tests/test_profit_dv1.py` (10). Registry DV0001-DV0012 (12 rows to add to the shared count).
