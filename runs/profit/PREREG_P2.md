# Profit lane, pre-registration P2 (written 2026-12-03, before any return of these rules was computed on our data)

Goal (Mase, 2026-12-03 18:45 UTC): "find strategies that can make a profit". P1 (PREREG_P1.md) is settled and is being
paper-traded elsewhere; nothing in P1 is changed here. P2 adds (A) ONE cost-aware execution rule for S1 and (B) three
unrelated published sleeves with a low cost per trade, judged together as one basket.

When this file was committed the only things read from the new data were row counts and dates (and, for the papers, their
own tables). The choosing-years results of S1 and S2 are already known (P1), so no row that contains S1 or S2 is a judged
confirmatory row here.

## Periods (unchanged)
- CHOOSE: 2010-09-01..2013-12-31 and 2019-01-01..2022-12-31 (the D88 window; every judged number is on it).
- SEALED: 2014-01-01..2018-12-31 and 2023-01-01 on. Looks used: 4 of 5. 2014-18 was read once, for P1's rules only.
  Any look for a P2 rule is look 5 of 5, the last, and needs the coordinator's ruling. Nothing here asks for it.
- A daily signal may read closes or policy rates of a sealed year as INPUT. No return dated in a sealed year is printed,
  saved or scored.

## A. S1L: S1 with a resting limit order (execution track; the rule of S1 is otherwise unchanged, word for word)
Reason, known before P1 was scored: S1 makes 1.76 fills a market-day and a market order pays the spread on each; S1 alone
has nothing left at twice the costs. A resting order at the decision price does not cross the spread, but it is filled
only when the price comes back, and misses the moves that run away. Whether the saving beats that is the test.
Rule, at each decision of S1 (the close p of the minutes 09:59, 10:29, ..., 15:29) where S1 changes position:
1. One limit order at p for the whole change (exit, entry, or both for a reversal). It rests for the next 5 one-minute bars.
2. If the next bar OPENS at least one tick better than p (below p for a buy, above for a sell), the order is marketable:
   filled at that open, taker cost. This is S1's own fill.
3. Otherwise, if any of the 5 bars trades at least one tick THROUGH p (low <= p - tick for a buy, high >= p + tick for a
   sell), the order is filled at p, maker cost. A touch of p without a trade through it is NOT a fill.
4. Otherwise the order is cancelled and filled at the open of the 6th bar, taker cost.
5. The position (and so the day's return) changes at the fill, not at the decision. The 15:59 close-out is S1's own:
   the close of the 15:59 bar, taker cost.
6. Costs: taker $5 a side a contract (the project's cost, unchanged). Maker $2.50 a side a contract: commission and
   fees only (a retail all-in fee for ES is about $2.25: $0.85 commission, $1.38 exchange, $0.02 regulatory), no spread.
   Ticks: ES 0.25, NQ 0.25, YM 1.00, of the TRADED price. Everything else (bands, VWAP, sizing, warm-up) is S1.
Rows (counted): S1L sized; S1L with EVERY fill at $5 (shows the fill-price effect alone, the cost saving removed).
TEST (execution track of D80, not a confirmatory slot): D = S1L - S1, the daily net return difference of the sleeves on
the same days. PASS = mean of D > 0 with t >= 2 (daily), and D positive in 2010-13 alone and in 2019-22 alone. Printed
beside it: the share of fills that are maker / marketable / chased, the mean price given up on chased fills, and the
maker cost a side at which S1L equals S1 (break-even). What a pass can and cannot show: the fill rule is exact for a
trade THROUGH the price on 1-minute bars; the $2.50 holds for E-mini contracts only. On micro contracts the fees alone
are about $6 a side for the same size (10 micros at about $0.62), so S1L does not help an account that trades micros.
A pass makes S1L the execution for forward (paper) fills to confirm; it does not re-open P1's result.
Power: the difference is paired, so its noise is small. Expected saving if 70% of fills are maker: 1.76 x 0.7 x $2.50
a market-day, about 0.7 bp (2010-13) and 0.25 bp (2019-22) a day before the price given up on chased fills, which is
unknown and is the point of the test. No published size exists for it; no power figure is claimed.

## B. Three new sleeves (daily ETF closes, `daily_data.py`; all trade about once a month)

### S4. Month-end Treasuries (Hartley and Schwarz 2019, "Predictable End-of-Month Treasury Returns")
Published (Treasury notes 1990-2018): excess returns are positive in the last few trading days of a month and about
zero on other days; a long position over the last 3 trading days has a yearly Sharpe of 0.88 at 10 years (1.04 at 5),
"around 1" after costs; 10-year futures make +0.17% over the last 3 days of a month. Reported weaker in 2015-18.
Our 2010-13 is inside their sample; only 2019-22 is after it.
Rule: long IEF (7 to 10 year Treasuries) at weight 1 from the close of the 4th-to-last trading day of each month to the
close of the last trading day (it earns the last 3 daily returns of the month). Flat otherwise. Excess return = IEF
total return - bill rate. Cost 2 bp a side (4 bp a month).
Control (counted): long IEF on ALL OTHER days (the paper's own comparison); printed with the day-level t of the
difference between the two groups of days.

### S5. Currency carry, six currencies (Jurek 2014; Koijen, Moskowitz, Pedersen, Vrugt 2018; Lustig, Roussanov, Verdelhan 2011)
Published: G10 carry, yearly Sharpe 0.57 for 1990-2008 with the 2008 crash in (0.88 to 0.94 before it); reported much
weaker since 2008.
Universe fixed here: FXA (AUD), FXB (GBP), FXC (CAD), FXE (EUR), FXF (CHF), FXY (JPY). An ETF's total return already
holds the currency's deposit interest.
Rule: on the last trading day of each month rank the six by their central bank policy rate (BIS policy-rate file, the
value of the day before). Weight = (rank - 3.5) x 2 / 9, ties share their mean rank: long the high-rate currencies,
short the low-rate ones, sum of weights 0, gross 2. Put on at the close of the first trading day of the next month and
held a month (S2's timing). Return = sum of weight x ETF total return. Cost 5 bp a side on every change of weight; a
short pays 0.5% a year.

### S6. Dollar carry (Lustig, Roussanov, Verdelhan 2014, "Countercyclical Currency Risk Premia")
Published (1983-2010): go long a basket of foreign currencies when their average interest rate is above the US rate and
short it otherwise; yearly Sharpe above 0.50, higher than the high-minus-low carry trade and not explained by it.
Rule: same six ETFs, same dates. Signal = mean of the six policy rates - US policy rate (the day before). Above zero:
long all six at 1/6 each. Below zero: short all six at 1/6 each. Exactly zero: flat. Excess return = side x (mean ETF
total return - bill rate). Cost 5 bp a side on changes; a short pays 0.5% a year.

### Looked at and NOT registered (so nobody re-proposes them without the missing piece)
- Treasury auction cycle (Lou, Yan, Zhang 2013): the published Sharpe of 1.08 is a duration-matched 2-year trade; the
  outright 10-year difference is 24 bp with t 1.78 on 29 years. Too weak for IEF on 7 years.
- VIX futures basis (Simon and Campasano 2014): the paper's thresholds and sizes could not be read from the cloud, the
  ETN version is not the published trade, and its worst day (February 2018) is in the sealed years.
- Turn of the month, pre-holiday, overnight drift, pre-FOMC, FOMC weeks, close location, last half hour: already scored
  or ruled out in the loop (results.md). Cross-sectional ETF momentum: the same family as S2.

## The judged row: basket Q = S4 + S5 + S6 at equal risk (confirmatory rule 4 of 5 under D80)
- Window: the D88 window, on S1's scored days, so Q can be added to P day for day. P1's rule unchanged: each sleeve's
  daily return (zero on a flat day) is divided by the standard deviation of its own previous 126 scored days (at least
  60, inside the same CHOOSE period); Q = the mean of the three on the days all three exist.
- PASS (written before the run): mean daily net return of Q with t >= 2 (plain daily t; Newey-West 5 lags printed),
  positive in 2010-13 alone and in 2019-22 alone, and positive at twice the costs. A pass earns ONLY a request to the
  coordinator about the last look. The counted bar (t 4.14 at ledger N 1,422) is printed beside it.
- Printed beside it (description, not the judged number): the plain mix over all days of the window, each sleeve divided
  by its whole-window standard deviation. P1's note showed the 126-day rule can move t by 0.6 by luck.
- Also counted, reported: Q on its own longer window (every CHOOSE day on which all three sleeves have a return:
  2007-03..2013 and 2019-22; see the correction at the end); and B = S1L + S2 + S4 + S5 + S6 at equal risk on the D88 window (what a
  trader would hold; it contains P1's seen sleeves, so it is not evidence).
- Dollars: each row scaled so one day's standard deviation is $1,000; total, per year, drawdown. Q against SPY (beta,
  alpha t) and the correlations of the sleeves with each other and with S1 and S2 are printed.

## Power, honestly (sizes from the papers, costs ours; 7.33 years)
- S4: 0.88 before costs; 4 bp a month against about 17 bp takes it to about 0.67. Expected t 1.8, power 43% alone.
  At half the size: t 0.9, 14%.
- S5: about 0.5 after costs at the published full-sample size. Expected t 1.35, power 26%. Half: 9%.
- S6: about 0.5. Expected t 1.35, power 26%. Half: 9%.
- Q, if the three are independent: (0.67 + 0.5 + 0.5) / sqrt(3) = 0.96. Expected t 2.6, POWER 73% at the published
  sizes, 24% at half of them. BELOW D80's 80% line: a "nothing" here would not show the effects are absent. On Q's own
  longer window (10.8 years) the same sizes give t 3.2, power 88%; that row is reported, not judged, because 2007-08 sits
  inside the papers' own samples.
- Stated before the run. Scored only on the coordinator's go.

## Counts
Nine scored rows (S1L, S1L all-taker, S4, S4 control, S5, S6, Q, Q own window, B) in `runs/profit/registry.csv`, ids
PR0009-PR0017. Q is the only confirmatory row (4 of 5); S1L is judged on the execution track. Shared count before:
1,456. After: 1,465. Ledger N stays 1,422 (bar 4.14).

## Correction before scoring (2026-12-03, after the coordinator's go at 19:14 UTC, still before any return was read)
The first version (67e30c5) said the own-window row starts 2006-08-01. The row count of FXY shows its first bar is
2007-02-13, so the six-currency sleeves have their first weights at the end of February 2007 and the own window is
2007-03..2013 plus 2019-22 (10.8 years, not 11.4). Nothing else is changed; the judged row and its window are as pushed.
