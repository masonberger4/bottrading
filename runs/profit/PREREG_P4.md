# Profit lane, pre-registration P4: the VIX futures basis (written 2026-12-03, before any profit or loss of this rule was computed on our data)

Second part of the exploratory screen of PREREG_P3.md (same brief, same periods, same counting; no confirmatory slot,
no look). P3 listed the VIX futures basis as "no: still no VIX futures data from the cloud". That changed today:
Cboe's public files now answer from the cloud, and a full version of the paper could be read. So it is built.

When this file was committed, what had been read from the new data: counts and dates of the futures files; the hedge
regression of the paper on the paper's own years (2006-2011); and counts of the rule's entries and days in a trade.
No profit, loss, mean, sign or t of any row below had been computed.

## Source
Simon and Campasano, "The VIX Futures Basis: Evidence and Trading Strategies" (Journal of Derivatives 2014; the April
2013 version, read in full). Published (2006-2011, trades 2007-2011): the basis does not forecast the VIX but does
forecast the futures price, so selling the futures when they stand above the VIX and buying them when they stand
below earns the roll. With the stock-index hedge and after costs: 62 short trades, mean $792 a trade (p .003); 40 long
trades, mean $1,018; average 6.4 days; $89,835 in five years on one contract; "robust to transaction costs, out of
sample hedge ratio forecasts and risk management rules".

## Data (all free)
- VIX futures: Cboe's daily files, one per monthly contract, 276 contracts settling 2004-05 to 2027-08
  (`vx_data.py`, raw files at /mnt/project-files/mentorship/data/cboe_vx/raw/). Price = the daily settlement price
  (the close where a file gives no settlement price); prices before 2007-03-26 divided by 10 (the contract was quoted
  at ten times the VIX until then). Every contract month of the choosing window is present.
- VIX: Yahoo's ^VIX daily close. Stocks: SPY daily (total return), the lane's file.
- Periods and seal: as in P3. Prices of sealed years are read as signal and hedge input only; no profit or loss dated
  in a sealed year is printed, saved or scored.

## S8, the rule (the paper's section III, in our words)
- Front contract of a day = the nearest monthly contract with at least 10 trading days to its settlement date and a
  price that day. Days to settlement = trading days after the day up to and including the settlement date.
- Daily roll = (front futures price - VIX) / days to settlement.
- Flat: SELL one contract at the day's settlement price when the daily roll is above 0.10; BUY one when it is below
  -0.10. One trade at a time.
- In a trade: recompute the daily roll of the HELD contract each day. Exit at the day's settlement price when it is
  below 0.05 (short trade) or above -0.05 (long trade); otherwise exit at the settlement of the 9th trading day after
  entry. A new trade can start on the next day at the earliest.
- Hedge (equations 3 and 4): regress the daily change of the front contract's price (the contract that was front the
  day before) on the stock return in percent and on that return times the days to settlement, on all days from
  2006-01-01 to the day before the entry (at least 250 days). The hedge is the dollar amount of SPY whose fitted
  gain for a 1% stock move offsets the futures position's fitted loss: for one short contract,
  (b1 + b2 x days to settlement) x $100,000 of SPY, which is a short position because b1 is negative; a long futures
  trade is hedged with long SPY. Fixed at entry, not adjusted during the trade, closed with the trade.
- One contract is $1,000 a point. The row is in dollars of one contract; statistics use the daily dollars (a flat day
  is zero), and the lane's dollar columns rescale them to $1,000 of daily standard deviation as for every row.
- Costs, the paper's for the futures: $50 a side (half of a 0.10 spread) plus $1.50 brokerage a side. The hedge is SPY
  at the lane's 2 bp a side, and a short hedge pays 0.5% a year. Twice the costs = all doubled.

Where we differ from the paper, stated before the run:
1. Prices. The paper fills at quotes in the last 15 minutes of trading and takes the VIX at that moment. We have daily
   settlement prices (16:15 New York) and the VIX close, and both the signal and the fill use them. Row 6 fills every
   entry and exit one day late.
2. Hedge instrument. SPY (close 16:00) instead of the mini S&P future at the fill minute. SPY costs more than the
   paper's $7.75 a side a contract.
3. Our equation 3 on 2006-2011 has the paper's 1,511 observations but not its coefficients: b1 -1.07, b2 0.021,
   R-squared 0.73, against -0.72, 0.011, 0.45. Ours fits better, so our hedge is about 40% larger at 10 days to
   settlement (0.86 points for 1% against 0.61). We could not find the cause (the paper's futures prices are intraday
   quotes). The rule keeps the paper's procedure with our estimates; row 5 shows the trades without any hedge.
4. Counts of entries on the paper's trading years 2007-2011 by our rule: 65 short, 33 long, 6.0 days in a trade on
   average (the paper: 62, 40, 6.4). Close, not identical, as expected from (1).

## What is known before the run and weakens a good score
- 2010-09..2011 is inside the paper's sample; 2012 on is after it (the paper was circulated in 2012-13).
- On the D88 window the rule makes 114 short entries and 20 long ones and is in a trade on half the days. So it is
  mostly a hedged sale of volatility, and it is public knowledge that selling volatility paid in 2012-13, 2019 and
  2021 and was hit in March 2020. The worst day for this trade, 5 February 2018, is in the sealed years. A good
  score here is a lead at most; the test that matters is 2014-18, which this rule has never been shown.

## Rows (all counted; ids PR0027-PR0034)
"All days" = every trading day of the D88 window (1,847).
1. S8 hedged, both sides, all days. THE LEAD ROW. With twice the costs beside it.
2. S8 on S1's scored days.
3. S8 short trades only (hedged), all days.
4. S8 long trades only (hedged), all days.
5. S8 without the hedge, all days.
6. S8 a day late (every entry and exit filled at the next day's settlement), all days.
7. S8 on its own window: every CHOOSE day from 2007-01 (2007..2013 and 2019-22). Reported: mostly the paper's sample.
8. B4 = S1 + S2 + S4 + S8 at equal risk (P1's 126-day rule) on S1's scored days: the trader's view; holds three
   sleeves already seen, so it is not evidence.
Printed beside them (description): before-cost figures, cost a year, number of trades, mean dollars a trade and share
of winners by side (against the paper's $792 and $1,018), the worst trades, the row without its best short and best
long trade, S8 against SPY (beta, alpha t), correlations with S1, S2 and S4, dollars by year, 2010-09..2011 against
2012-13, the plain mix, B4 against SPY.

## The screen's rule (written before the run)
S8 is a LEAD if row 1 has t >= 2 (plain daily t; Newey-West 5 lags printed), is positive in 2010-13 alone and in
2019-22 alone, is positive at twice the costs, and stays positive without its best short trade and its best long
trade (the paper's own check). A lead earns only a message to the coordinator about the last confirmatory slot and the
last look. The counted bar (t 4.14 at ledger N 1,422) is printed beside row 1.
If S8 is not a lead it is closed on these data: no other threshold, hold, contract, hedge or timing is tried here.

## Power, honestly
From the paper's own figures a short trade has mean / standard deviation of about 0.38 (62 trades, p .003) and a long
one about the same. With 134 trades on the window: expected t 4.4 at the published size (power above 95%), 2.2 at half
(58%), 1.1 at a quarter (18%). In yearly terms about Sharpe 1.6 at the published size. Above the 80% line at the
published size. The published size is from 2007-2011, which holds 2008.

## Counts
Eight scored rows in `runs/profit/registry.csv`, ids PR0027-PR0034. Shared count before: 1,474. After: 1,482.
Confirmatory stays 4 of 5; looks stay 4 of 5; ledger N stays 1,422 (bar 4.14).
