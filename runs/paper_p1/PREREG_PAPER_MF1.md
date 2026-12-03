# Paper rules for the bond-fund trend sleeve MF1 (written 2026-12-03, before its first order and before any forward number)

Asked by the coordinator 2026-12-03 22:47 UTC after the lane's look at 2014-18 passed (PR #386, #387;
`runs/profit/PREREG_MF1.md`, row 13). Paper only: no order is ever sent, there is no broker code. Logged apart from P
and from month-end Treasuries. Nothing here changes the registered rule; this file fixes what the rule does not say
about running it day by day.

## What is traded
- The 27 no-load funds of `mf_data.funds()` (HY 15, LOAN 1, MUNI 8, EM 3). Long or flat, no leverage.
- Book as registered: a group's return is the equal-weight mean over its funds of position x excess return; the basket is
  the equal-weight mean of the four groups. Cash earns bills. Trades are at NAV, no spread, no commission.
- Signal R21: the fund's own log excess total return over the last 21 trading days is above zero
  (`mf_trend.momentum`). Hold rule H 30 / B 30: flat, signal on, and more than 30 calendar days since the last sale:
  buy. Long, signal off, and more than 30 calendar days since the purchase: sell.

## The day, in order
1. One cloud run each weekday evening after 18:00 New York, when the day's NAVs are out. It downloads the 27 funds
   (the paper's own copy of the files; the research files are not touched) and the bill yield.
2. It writes the ORDERS FOR THE NEXT TRADING DAY from the NAVs known that evening (NAVs up to "yesterday" as seen from
   the fill day), with the time it wrote them. The order log only grows.
3. An order is filled at the next trading day's NAV and the position earns from the day after the fill, as registered
   (return of day d = position after the fill of d-1 x excess return of d).
4. Positions and the two clocks (last purchase, last sale) come from the paper's own order log, never from a replay.
5. No run, no orders: if an evening run is missed, nothing is ordered for the next day and positions stand.
6. A fund whose NAV of the day is not yet on Yahoo at the run is decided on its last NAV (the registered "the last NAV
   stands"). The count of such late NAVs is reported. While more than half of the 27 are late the evening run writes
   nothing and is run again later; from 08:00 on the fill day it decides on what is known.

## Day one
The book starts flat with clean clocks (the registered "each open period starts flat"). The first orders are written
by the first run after this file is merged: planned for the evening of 2026-12-03, filled at the NAV of 2026-12-04,
first day that earns 2026-12-07. Every fund whose signal is on is bought that first day.

## Income that has not been paid yet (the one estimate)
Most of these funds accrue dividends daily and pay monthly, and Yahoo shows the dividend only on its payment date. The
registered return spreads each payment back over its days, which the live month does not have yet. So, for a fund of
the accrual kind, the days after its last posted distribution are given the recent rate: (median of its last 3 posted
distributions) / (median number of trading days between its last 4 distribution dates), a day, for at most 23 days.
It enters as one distribution on the latest date, so the registered `mf_trend.fund_return` does the spreading.
- The estimate is used for the signal and for the provisional figure of recent days.
- THE LEDGER USES NO ESTIMATE. A day is added to `mf1_daily.csv` once it is final: every fund either is a drop fund,
  or has a posted distribution on or after that day, or 45 calendar days have passed. It is then computed with the
  registered return definition and the positions of the order log, added once, and never rewritten. The ledger
  therefore runs up to about a month behind; the report shows the provisional days beside it, labelled.

## The brokers' rules
- Held more than 30 calendar days before any sale: never a round trip in Fidelity's sense (a sale inside 30 days), so
  its two-in-90-days block cannot trigger. No re-purchase for more than 30 days after a sale: inside Vanguard's and
  T. Rowe Price's 30-day block. The run checks both on every order it writes and stops if one would break them.
- Each sale is logged with its days held, and sales inside 60 and inside 90 days are counted: a Fidelity brokerage
  account charges $49.95 on another family's no-fee fund sold inside 60 days, Schwab inside 90.
- NOT modelled: a fund's minimum purchase; a fund refusing a buyer it judges a frequent trader; a broker's order
  cut-off earlier than 16:00; redemption fees (not checked fund by fund); holding 27 funds at their own families.

## What is reported
- Percent on unlevered capital and dollars at the lane's honest size (monthly standard deviation / sqrt 21 = $1,000 a
  day; $435,331 of capital for these 27 funds), against the registered row: 3.32% a year over bills, monthly Sharpe
  0.91 on the judged years (1.20 on 2014-18). Daily Sharpes of this sleeve are inflated by stale NAVs and are not quoted.
- Funds held, orders, round trips, late NAVs.
- Tracking: the registered `mf_trend.positions` replayed on the final data from day one, against the order log; the
  number of fund-days that differ (late NAVs, the income estimate, Yahoo revisions).

## Limits
Survivors only, as in the lane. Yahoo's NAVs and distributions are one free source. A change of rule is a new counted
try in the search thread, not an edit here. 2023 on stays sealed for the search: the paper reads NAVs before its first
day as signal input only and prints, saves and scores nothing dated before it.
