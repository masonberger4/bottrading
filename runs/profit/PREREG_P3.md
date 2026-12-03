# Profit lane, pre-registration P3: an exploratory screen (written 2026-12-03, before any return of these rules was computed on our data)

Goal (Mase, 2026-12-03 18:45 UTC): "find strategies that can make a profit". P1 (S1 + S2) is being paper-traded
elsewhere; P2 left one lead (S4, month-end Treasuries). Carry and limit orders for S1 are closed. The coordinator's
brief for this thread: an EXPLORATORY SCREEN of low-cost, published, unrelated sleeves on data we have, scored on the
choosing years only, every scored row counted, each with a power line. Confirmatory slots are 4 of 5 and looks 4 of 5:
nothing here uses either. A screen result is a LEAD for the coordinator's ruling on the last slot, never a result.

When this file was committed, what had been read from our data for S7: row counts and dates of SPY and IEF, and the
summary statistics of the two SIGNALS on CHOOSE dates (below; a signal is a function of past closes, not a return of
the rule). No return, mean, sign or t of any row below had been computed.

## Periods (unchanged)
- CHOOSE: 2010-09-01..2013-12-31 and 2019-01-01..2022-12-31 (the D88 window). An ETF's own longer window is every
  CHOOSE day it has (first bar..2013 and 2019-22).
- SEALED: 2014-01-01..2018-12-31 and 2023-01-01 on. A signal may read closes of a sealed year as input; no return dated
  in a sealed year is printed, saved or scored.

## The candidates and their power lines (standing rule 15: build only at 50% power or more at the published size)
7.33 years; a net yearly Sharpe of 0.74 gives t 2 half the time (loop cycle 64's figure for this window).

| candidate | published size | our expected net | expected t, power | built? |
|---|---|---|---|---|
| S7 trading ahead of stock and bond rebalancers (Harvey, Mazzoleni, Melone 2025) | Sharpe 1.11 before costs, 1997-2023; 0.90 without 2008-09 and March 2020; "close to 1" after costs | 0.90 (costs about 1.9% a year against 10.2% at 9.2% volatility) | t 2.4, 67% (0.70 if the crisis-free size is the true one: t 1.9, 46%; half size: 22%) | YES |
| Cross-asset value, 5-year reversal on the 24 ETFs (Asness, Moskowitz, Pedersen 2013) | about 0.3 to 0.4 alone outside stocks (from memory of the paper) | 0.3 | t 0.8, about 12%; half the ETFs lack 5 years of history in 2010 | no: power |
| Option-expiration week (Stivers, Sun 2013) | on single large stocks picked by option volume, 1996-2008; no index-level size could be read | at +0.25% a week over other weeks (assumed), 88 weeks | t about 1.0, 17% | no: power, and the index version is not the published trade |
| Days of large dividend payments (Hartzmark, Solomon 2025) | about +5 bp on the top 50 days a year (secondary summaries) | Sharpe about 0.25 | about 10% | no: power, and no daily dividend-payment data |
| Index short-term reversal (Baltussen, van Bekkum, Da 2019) | about 0.6 after 1999 (from memory) | 0.5 | t 1.4, 26% | no: power; and the loop's stored 2019-22 reading of buying a low close is zero (H1318) |
| Macro announcement days (Savor, Wilson 2013) | 11 bp a day against 1 bp | n/a | under 50% on 2019-22 alone | no: release dates before 2016 cannot be fetched (bls.gov refuses); the loop's news-day rules read nothing |
| Low-volatility ETFs against high-beta ETFs (Frazzini, Pedersen 2014) | 0.78 on US stocks 1926-2012 | 0.4 on SPLV / SPHB from 2011-05 | t 1.0, 17% | no: power |
| Trend on bitcoin and ether (the S2 rule on a new asset) | above 1 | n/a | 4 years only | no: Yahoo history starts 2014-09, so only 2019-22 could be scored, and what bitcoin did in 2019-22 is public knowledge: a score there is not a test |
| VIX futures basis (Simon, Campasano 2014) | high | n/a | n/a | no: still no VIX futures data from the cloud (as in P2) |
| Turn of the month in stocks | 74% pooled by the loop's count-only screen | | | no: P2 listed it as already read (2019-22 futures, t 0.95). Whether the ETF version on 2010-13 + 2019-22 is open is the coordinator's ruling |
| S1 decided hourly | | | | no: not a new sleeve; a change to S1 on years already seen |

So one sleeve is built. A screen with one sleeve passing the power line is what the list gives; nothing was added to
make the screen look wider.

## S7. Trading ahead of stock and bond rebalancers
Source read in full from the cloud: NBER working paper 33554 (March 2025, revised January 2026), section 1.2, section 4
and appendix B. Published (S&P 500 futures minus 10-year Treasury note futures, daily, 1997-09-10 to 2023-03-17): when
stocks have run ahead of bonds, funds that hold a fixed mix sell stocks and buy bonds, and stocks return 17 bp less
than bonds over the next day; the trading rule below makes 10.2% a year at 9.2% volatility (Sharpe 1.11, skewness 5.2),
"close to 1" after costs, 0.90 without September 2008 to March 2009 and March 2020; alpha t above 4.
OUR WHOLE CHOOSING WINDOW IS INSIDE THE PAPER'S SAMPLE. A good score here is a replication with our instruments and
costs, not new evidence. The only days after the paper's sample are 2023-03-18 on, which are sealed.

Instruments: SPY for stocks, IEF (7 to 10 year Treasuries) for the 10-year note; daily adjusted closes (`daily_data`).

Signals, at the close of every day t (appendix B, read literally):
- A 60/40 portfolio drifts: w(t+1) = w(t)(1 + R_SPY) / [w(t)(1 + R_SPY) + (1 - w(t))(1 + R_IEF)].
- Threshold signal for a range d: the weight of day t+1 is set back to 60% when |w(t) - 60%| >= d, otherwise it drifts
  with day t+1's returns; signal = w - 60%. The Threshold signal is the mean over the 26 ranges d = 0%, 0.1%, ..., 2.5%
  (equation 2; with d = 0 the term is always zero, as the formula gives). The paper writes the one-sided "w - 60% >= d"
  and describes a range around the target; we use the absolute deviation.
- Calendar signal: the weight of day t+1 is set back to 60% when day t is the last trading day of a month, otherwise
  it drifts; signal = w - 60%. (So it is zero at the close of the first trading day of a month.)
- Start: both portfolios at 60% on SPY and IEF's first common day (2002-07-30).

Position (section 4), decided at the close of day t, earning day t+1's return of (SPY - IEF):
- a(t) = - Threshold(t) / 1.5%.
- c(t) = sign(- Calendar(t)) when t is one of the last 5 trading days of its month; c(t) = sign(Calendar(t - 4)) when
  t is the first trading day of a month (the reversal; our reading of the paper's "sign Calendar Signal -4" as the
  signal four trading days earlier, needed because the signal itself is zero that day); c(t) = 0 on every other day.
- w(t) = [a(t) + c(t)] / 2. Return of day t+1 = w(t) x (R_SPY - R_IEF).
- Costs: 2 bp a side on each ETF for every change of w (so 4 bp x |change of w| on the pair), charged on the day the
  new weight starts to earn; the short leg pays 0.5% a year. Twice the costs = both doubled.
- Timing assumption, stated plainly: the weight uses the same close it trades at. To trade it, the signal is computed a
  few minutes before the close and filled in the closing auction (or on futures just after 16:00). Row 6 shows what is
  left when the whole position is a day late.

Check of the reading before any return (signals only, CHOOSE dates, 3,884 days; the paper's Table C.1 in brackets):
Threshold: mean x 252 0.52 [0.49], sd x sqrt(252) 0.073 [0.08], first autocorrelation 0.66 [0.61], skewness -0.95
[-0.98], excess kurtosis 2.42 [2.69]. Calendar: 0.13 [0.18], 0.174 [0.16], 0.91 [0.91], -1.56 [-1.43], 8.53 [6.27].
A Calendar position is held on 28.6% of days (6 of 21). The literal reading reproduces the paper's signals, so no
other reading is tried. Mean daily change of weight 0.17, which is where the cost estimate above comes from.

## Rows (all counted; ids PR0018-PR0026)
"All days" = every trading day of the D88 window (about 1,847). The lane's earlier rows used S1's scored days (1,798),
which the P1 review showed drop the four circuit-breaker days of March 2020. ETFs traded those days and the paper
names March 2020 as one of its two best stretches, so the lead row keeps them and row 7 removes the whole month.
1. S7, all days. THE LEAD ROW. With twice the costs beside it.
2. S7 on S1's scored days (so it can be added to S1, S2 and S4 day for day).
3. S7a, the Threshold part alone (weight a), all days.
4. S7b, the Calendar part alone (weight c), all days.
5. Placebo for S7b: the same Calendar rule with its windows moved 10 trading days earlier in the month (positions
   decided on the 15th-to-last to 11th-to-last trading days, the reversal on the 10th-to-last). If month-end
   rebalancing is the cause, this should make nothing.
6. S7 a day late: the weight decided at the close of day t earns day t+2.
7. S7 without March 2020, all days.
8. S7 on its own window: every CHOOSE day from 2002-08 (2002-08..2013 and 2019-22, about 15.4 years). Reported; 2002-09
   holds 2008, the paper's best stretch.
9. B3 = S1 + S2 + S4 + S7 at equal risk (P1's 126-day rule) on S1's scored days: what a trader would hold. It contains
   three sleeves whose choosing years were already seen, so it is NOT evidence; printed for the dollars and drawdown.
Printed beside them (description): gross figures, turnover and cost a year, mean weight, S7 against SPY (beta, alpha
t), correlations of S7 with S1, S2 and S4, the Calendar part split into the last-week days and the first-day reversal,
dollars by year, the plain mix of the four sleeves, B3 against SPY.

## The screen's rule (written before the run)
S7 is a LEAD if row 1 has t >= 2 (plain daily t; Newey-West 5 lags printed), is positive in 2010-13 alone and in
2019-22 alone, is positive at twice the costs, and row 7 (no March 2020) is still positive. A lead earns only a message
to the coordinator about how to spend the last confirmatory slot and the last look. No row here is a confirmatory row.
The counted bar (t 4.14 at ledger N 1,422) is printed beside row 1.
If S7 is not a lead it is closed on these ETFs: no other range, scale, window, instrument or timing is tried here.

## Power, honestly
As in the table: 67% at the published size net of our costs, 46% at the paper's own crisis-free size, 22% at half.
Above the 50% line for an exploratory build at the published size, below the 80% line of a confirmatory rule. A
"nothing" would weaken the paper's claim on ETFs without closing it; a pass is a replication inside the paper's sample.

## Counts
Nine scored rows in `runs/profit/registry.csv`, ids PR0018-PR0026. Shared count before: 1,465. After: 1,474.
Confirmatory stays 4 of 5; looks stay 4 of 5; ledger N stays 1,422 (bar 4.14).
