# Profit lane, pre-registration P7: selling index options (written 2026-12-03, before any return of these rules was computed on our data)

File name: pushed as PREREG_P6.md at 1303e79, before any return was read. Renamed P7 (text unchanged below this
line) because the parallel thread's month-end Treasuries test also took the name P6 and merged first (PR #358).

Mase asked (20:25 and 20:26 UTC): "are we looking into options trading strategies?", "options on futures strategies?
option spreads?". Nothing with options had been tested. The coordinator's brief: start on free data (Cboe's benchmark
indexes and the VIX family); candidates are put-writing (the volatility risk premium), timing short volatility with
the VIX term structure, and hedges that might lift P; be honest about tail risk and whether it can be traded; price
real option chains for what free data cannot answer (spreads on futures options). Same periods and counting as P3 to
P5. No confirmatory slot, no look. A result here is a LEAD for the coordinator, never a confirmed result.

When this file was committed, what had been read from our data: the dates and row counts of each Cboe file and the
day counts of each sleeve below (no level of a sealed year, no return, mean, sign or t of any row).

## What the free data is, and what it is not
Cboe publishes daily total-return indexes of fixed option rules on the S&P 500 (cdn.cboe.com, free). Read from the
PutWrite methodology PDF: each month, on the third Friday, the old option settles at the special opening quotation
and the new one is deemed SOLD at the volume-weighted TRADED price of 11:30 to 12:00 New York; cash sits in Treasury
bills. So an index return already contains a real sale price, not a mid.
- PUTY: sells a one-month S&P 500 put 2% below the market, fully backed by cash. Daily from 1986-06-30.
- PUT: the same at the money. THE PUBLISHED ONE, but our file is daily only from 2007-01-03.
- WPUT: at the money, one week. Daily from 2006-01-31.
- BXMD: holds the S&P 500 and sells a one-month 30-delta call. Daily from 1986-06-20.
- CNDR: iron condor (sells a 20-delta put and call, buys 5-delta ones). BFLY: iron butterfly (sells the at-the-money
  put and call, buys 5-delta ones). These are the DEFINED-RISK SPREADS that free data can speak to. Daily from 1986.
- PPUT: holds the S&P 500 and buys a one-month put 5% below the market. Daily from 1986-06-30.
Limits, stated plainly: every value before an index's launch (PUT 2007, WPUT about 2015, the rest 2015) is Cboe's own
back-calculation; these are S&P 500 index options, not options on ES / NQ futures (same underlying for ES, close
prices; nothing for NQ); verticals, calendars and any strike or expiry choice other than Cboe's cannot be tested on
them at all. That needs option chains (priced separately in this thread; a paid purchase is Mase's decision).

## Periods (unchanged)
CHOOSE: every day before 2014 that a series has, and 2019-22. SEALED: 2014-18 and 2023 on. A hedge ratio may read a
sealed year's closes as input; no return dated in a sealed year is printed, saved or scored. The D88 window is
2010-09..2013 + 2019-22.

## What is already public and weakens this test
- Bondarenko 2019 ("Historical Performance of Put-Writing Strategies", for Cboe; read as Cboe's summary, the paper
  itself is on SSRN, which refuses the cloud): PUT 1986-06..2018-12 Sharpe 0.65 against 0.49 for the S&P 500,
  volatility 9.95% against 14.93%, beta 0.56, alpha 0.2% a month, skewness -2.09; gross of costs.
  Black and Szado 2016 (for Cboe, 1986-07..2015-12): BXMD, PUT and CMBO had the best risk-adjusted returns; BFLY and
  CNDR the lowest returns. Cboe's own pages give worst drawdowns of 47% for BFLY and 19% for CNDR.
- So EVERY choosing day before 2014 is inside the published samples, and the indexes launched in 2015 were chosen for
  launch with that back-history in hand. A good score before 2014 is a replication, not evidence.
- Only 2019-22 is after the 2015 launches, and it is not unread either: the index's calendar-year returns for those
  years are on Cboe's site, and it is common knowledge (the author's memory, no figure checked) that option-selling
  indexes lagged the S&P 500 after about 2012. The hedged, after-cost return of 2019-22 is not known to the author.
- S8 (the VIX futures basis, P4) already read one short-volatility rule on these years: Sharpe 0.62, t 1.69, 1.51 in
  2010-13 and 0.27 in 2019-22. Row 9 below is a cousin of it.

## S10, the rule
For an option index X: every day, long X and short beta x SPY, in excess of the bill rate.
- beta of day t = slope of X's daily return on the S&P 500 price index's daily return over the previous 252 trading
  days (t-252..t-1, at least 126). It is known at the close of day t-1.
- Return of day t = (X - bills) - beta x (SPY total return - bills) - costs.
- Costs, on top of what the index already pays by selling at traded prices: 3 bp of the index value per option roll
  (commission and slippage for a small account; one XSP or MES-sized contract), spread evenly over the year: 12 rolls
  for PUTY, PUT, BXMD, PPUT; 52 for WPUT; 24 for the four-legged CNDR and BFLY. Hedge: 2 bp a side on every change of
  beta and 0.5% a year on the short SPY value. Twice the costs = all doubled.
- What it is in a brokerage account: one cash-backed short put a month (SPX, XSP, SPY or ES / MES options), plus a
  short stock-index position of about half the put's notional that is reset slowly. NOT a daily delta hedge: after a
  fall the put's delta rises toward 1 while the hedge stays near 0.5, so the position loses in a crash. That is the
  risk the premium pays for, and the tail figures below measure it.

## Rows (all counted; ids PO0001-PO0011 so they cannot collide with the parallel thread's PR ids)
"Own window" = every CHOOSE day the hedged series has: 1993-08-02..2013 + 2019-22 (6,148 days, 24.4 years) for the
indexes with history from 1986 (SPY starts 1993-01-29; 126 days for the first beta).
1. Hedged PUTY, own window. THE LEAD ROW. With twice the costs beside it.
2. Hedged PUTY on the D88 window (1,847 days): the years after the papers' main samples and the lane's common window.
3. Hedged PUT (at the money), own window 2007-07..2013 + 2019-22 (2,643 days).
4. Hedged WPUT (weekly), own window 2006-08..2013 + 2019-22 (2,873 days).
5. Hedged BXMD (call selling), own window (6,147 days).
6. Hedged CNDR (iron condor), own window (6,147 days).
7. Hedged BFLY (iron butterfly), own window (6,147 days).
8. The put overlay: PPUT minus SPY, less the roll cost, own window 1993-02..2013 + 2019-22 (6,274 days). What a
   standing 5% protective put adds to a stock holding. Expected NEGATIVE (it buys what rows 1 to 7 sell); printed to
   answer "hedges that might lift P".
9. Timing: hedged PUT held on day t only when the VIX closed below the three-month VIX on day t-1, flat otherwise
   (3 bp plus the hedge's side cost per switch), D88 window. Beside it: the mean of hedged PUT on days after
   contango closes against days after backwardation closes, with the Welch t of the difference. (The three-month
   VIX file starts 2009-09-18; 169 flat days and 100 switches in 2009-09..2013 + 2019-22.)
10. Unhedged PUTY in excess of bills, own window: what a put seller with no hedge holds. Mostly stock exposure;
    reported for the dollars, the drawdown and the worst day.
11. B6 = S1 + S2 + S4 + hedged PUTY at equal risk (P1's 126-day rule) on S1's scored days: the trader's view. It
    holds three sleeves whose choosing years were already seen, so it is NOT evidence.
Printed beside them (description, every row): beta (mean, range), alpha t of the unhedged index against SPY, gross
figures, cost a year, dollars by year, and the TAIL: worst day and worst calendar month (date, percent, dollars at
$1k of daily risk), skewness, the deepest drawdown and the drawdowns inside 2007-10..2009-03 and 2020-02-19..2020-04;
the unhedged indexes on 1987-10-19 and in October 1987 beside the S&P 500 (before SPY, so price index only);
correlations of rows 1 and 8 with S1, S2, S4 and with P; P's own mean on the overlay's 20 best days; B6 against
S1 + S2 + S4 on the same days.

## The screen's rule (written before the run)
S10 is a LEAD if row 1 has t >= 2 (plain daily t; Newey-West 5 lags printed), is positive in each of 1993-08..2010-08,
2010-09..2013 and 2019-22, and is positive at twice the costs. Row 9 is a lead of its own if the timed rule beats the
untimed one in both 2010-13 and 2019-22 and the Welch t of contango days over backwardation days is at least 2. A
lead earns only a message to the coordinator. The counted bar (t 4.14 at ledger N 1,422) is printed beside row 1.
If row 1 is not a lead, hedged index-option selling by Cboe's rules is closed on these data: no other index, hedge
window, strike or timing signal is tried here. What stays open is what these indexes cannot test (other structures,
futures options, intraday and short-dated options), and only with chain data.

## Power, honestly (standing rule 15)
Published: alpha 2.4% a year at a residual volatility of about 5.4% (9.95% total, beta 0.56 on 14.93%), so 0.44 a
year before our costs; after them (0.36% for the rolls, about 0.3% for the hedge) about 0.32, and PUTY is assumed to
earn what PUT does per unit of residual risk. Row 1, 24.4 years: expected t 1.6, power about 34% (57% at the gross
size). Row 2, 7.33 years: t 0.9, 13%. Row 9: no published size for timing a put-writer could be read; under the line.
ALL UNDER THE 50% LINE. It is built anyway because Mase asked whether options are being looked at and the coordinator's
brief names these rules; the cost is eleven counted rows. A "nothing" will not show the premium is absent, and a pass
would be a replication inside the published sample. The tail figures and the correlation with P are the useful output
either way.

## Counts
Eleven scored rows in `runs/profit/registry.csv`, ids PO0001-PO0011. Shared count before: 1,487 (as of the P5
handoff; the parallel thread "Find more strategies on long free histories" adds its own rows, the coordinator sums).
This file adds 11. Confirmatory stays 4 of 5; looks stay 4 of 5; ledger N stays 1,422 (bar 4.14).
