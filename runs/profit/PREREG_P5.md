# Profit lane, pre-registration P5: the turn of the month in stocks (written 2026-12-03, before any return of this rule was computed in this lane)

Third and last part of the exploratory screen (PREREG_P3.md, PREREG_P4.md): same brief, periods and counting; no
confirmatory slot, no look. P3 left this rule to the coordinator, who ruled at 19:49 UTC: "turn of the month on ETFs is
open: pre-register, count it, score once." After it the search pauses while the paper test collects evidence.

When this file was committed, what had been read in this lane: SPY's dates and the count of turn days (352 on the
window, 88 turns). No return, mean, sign or t of any row below had been computed.

## Source and published size
Lakonishok and Smidt 1988 (Dow Jones, 1897-1986): the last trading day of a month and the first three of the next
return 0.47% together, against 0.06% for an ordinary four days. McConnell and Xu 2008 (US stocks, 1926-2005): the
whole of the market's excess return falls on those four days (about 0.15% a day), in both halves of the sample and in
1987-2005. The loop's count-only screen used 50 bp a turn.

## What is already known and weakens this test (read before writing this file)
- The positive-control thread (`runs/diag_known_edges/README.md`) scored the same four days on ES / NQ / YM futures with
  a 1% stop: 2019-22 +0.061 R a day, t 0.95, Sharpe 0.48 (193 days); and 2016-18 Sharpe 0.22. So the 2019-22 half of
  this window is NOT fresh: its sign and rough size are known, at about half the published size. Only 2010-09..2013
  is unread. That is why P2 called it "already scored".
- It is a long position in stocks on 19% of days, in years when holding stocks paid on every kind of day. The control
  row and the difference between the two groups of days carry the test, as for S4.
- It shares the last trading day of the month with S4 (long IEF over the last three days).

## S9, the rule
Long SPY at weight 1 from the close of the second-to-last trading day of each month to the close of the third trading
day of the next month (it earns four daily returns: the last day and the first three). Flat otherwise. Excess return =
SPY total return - bill rate. Cost 2 bp a side (4 bp a turn). Twice the costs = doubled. The trading calendar is
known in advance, so nothing is decided from prices.
Control (counted): long SPY on ALL OTHER days.

## Rows (all counted; ids PR0035-PR0039)
1. S9, every trading day of the D88 window (1,847; 352 turn days). THE LEAD ROW. With twice the costs beside it.
2. S9 on S1's scored days.
3. Control: SPY on all other days, all days of the window.
4. S9 on its own window (1993-02..2013 and 2019-22, 24.9 years). Reported: 1993-2005 is inside McConnell and Xu's sample.
5. B5 = S1 + S2 + S4 + S9 at equal risk (P1's 126-day rule) on S1's scored days: the trader's view, not evidence.
Printed beside them (description): turn days against other days (mean bp a day, Welch t of the difference), the mean
of a whole turn in bp and the share of turns in profit, S9 against SPY (beta, alpha t), correlations with S1, S2, S4,
dollars by year, B5 against S1 + S2 + S4 on the same days.

## The screen's rule (written before the run)
S9 is a LEAD if row 1 has t >= 2 (plain daily t; Newey-West 5 lags printed), is positive in 2010-13 alone and in
2019-22 alone, is positive at twice the costs, AND turn days beat other days with a Welch t of at least 2 (otherwise
it is only holding stocks for four days). A lead earns only a message to the coordinator. The counted bar (t 4.14 at
ledger N 1,422) is printed beside row 1.
If S9 is not a lead it is closed: no other set of days, market or side is tried.

## Power, honestly
88 turns; a four-day SPY return has a standard deviation of about 2.2%. At the published 50 bp less 4 bp of cost:
expected t 1.96, power 48% (the loop's 74% was on futures with a smaller window spread). At the size the futures
reading suggests (about half): t 1.0, power 16%. For the difference against other days, which also earned in these
years, less still. This is at the 50% line at best. It is built because the coordinator ruled it open and it costs
five counted rows; a "nothing" will not show the effect is absent.

## Counts
Five scored rows in `runs/profit/registry.csv`, ids PR0035-PR0039. Shared count before: 1,482. After: 1,487.
Confirmatory stays 4 of 5; looks stay 4 of 5; ledger N stays 1,422 (bar 4.14).
