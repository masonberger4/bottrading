# Paper rules for the bond-fund trend sleeve MF1 (written 2026-12-03, before its first order and before any forward number)

Asked by the coordinator 2026-12-03 22:47 UTC after the lane's look at 2014-18 passed (PR #386, #387;
`runs/profit/PREREG_MF1.md`, row 13). Paper only: no order is ever sent, there is no broker code. Logged apart from P
and from month-end Treasuries. Nothing here changes the registered rule; this file fixes what the rule does not say
about running it day by day.

## Amended 2026-12-03 23:20 UTC, still before the first order (coordinator's ruling after the independent review)
The review (`/mnt/project-files/mentorship/model_reviews/mf1_review_2026-12-03.md`, PR #390) asked for three things;
the section "The two books and their funds" below holds them. Where it differs from the text written earlier today,
the new section wins. No order had been written and no forward number existed when this was added.

## Amended 2026-12-04 00:35 UTC, still before the first order: the broker books
Mase named his brokers (2026-12-04 00:12 UTC): Schwab, and a Roth IRA at Vanguard. Two books are ADDED; the two books
below are unchanged. No order of any book had been written and no forward number existed when this was added.
- **Schwab** (`mf1/schwab/`): R21, sold only after more than 90 days, no re-purchase for 30. Funds: the registered
  funds that Schwab's own fund pages (read 2026-12-04, `runs/profit/mf1_schwab_funds.csv`) show in Mutual Fund
  OneSource (no load, no transaction fee) with no fund redemption fee and a minimum of $3,000 or less, less PRHYX
  (closed), LBHYX (bad payouts) and PAXHX (2% fund fee): 63 funds (HY 27, LOAN 14, MUNI 17, EM 5), minimum $1 each.
  Hold 90 because Schwab charges $49.95 when a OneSource fund is sold 90 days or less after its purchase. Measured
  against broker-fit row MF0025: 5.06% a year over bills on the judged years, 2.90% on 2014-18.
- **Vanguard Roth** (`mf1/vanguard/`): R21, hold more than 30 days, no re-purchase for 30 (Vanguard's own rule is the
  30-day re-purchase block), on Vanguard's own four registered funds: VWEHX (high-yield), VWAHX, VWLTX, VWITX
  (municipal). Two groups only; the basket is the mean of the two, so the one high-yield fund is half of it. Measured
  against broker-fit row MF0026: 2.34% a year on the judged years (alpha over holding 0.22%, t 0.19: no more than
  owning the funds there), 3.07% on 2014-18.
- Both yardsticks were scored AFTER THE FACT on years already seen (`runs/profit/mf1_broker_fit.py`, pushed at 9f4f3ea
  before it ran); they are a description of what these books would have made, not a test.
- Dollars use the registered $435,331 for these books too (the broker-fit capital for $1,000 of honest daily risk is
  $372,387 for Schwab and $350,508 for Vanguard on the judged years).
- The evening run now downloads the union of the four books' funds (78).

## The two books and their funds
Two books run side by side from the same evening run, each with its own order log, clocks and ledger. Neither is P.
- **Hold 30** (`mf1/h30/`): the registered rule (R21, hold more than 30 days, no re-purchase for 30), only on funds
  with no current redemption fee found and open to a new buyer: 23 of the 27 (HY 11, LOAN 1, MUNI 8, EM 3).
  Measured against the registered no-load row (27 funds): 3.32% a year over bills, monthly Sharpe 0.91 (1.20 on 2014-18).
- **Hold 90** (`mf1/h90/`): the same signal, sold only after more than 90 days, no re-purchase for 30
  (`mf_trend.positions(..., 90, 30)`). 26 funds: a 2%-inside-30-days fee cannot bite a 90-day hold, so only the closed
  fund is out. Measured against the registered hold-90 row, which was scored on all 97 funds, not on the no-load ones:
  5.26% a year on the judged years, 2.83% on 2014-18. A sale is never inside Schwab's 90 or Fidelity's 60 days.
- Out of hold 30: NHFIX (2% on shares held under 30 days, 2021 summary prospectus and fund-data sites), PAXHX (2%
  maximum redemption fee on fund-data sites, window not read), USHYX (its own class not confirmed; a 2023 report
  mentions redemption fees). Out of both: PRHYX (closed to new investors on T. Rowe Price's own page).
  LBHYX (Yahoo's payouts about five times too large, per the review) is a load fund and was never among the 27; it is
  named in the code so it cannot come back.
- How the fees were checked, 2026-12-03, by web search: 18 funds have a source naming the fund with no redemption fee
  (fund-data sites: AAII, YCharts, Zacks; filings for the Fidelity and Buffalo removals); 5 rest on the family only
  (VWLTX, VWITX: Vanguard's municipal prospectus table "None"; PRTAX, PRFHX: T. Rowe Price removed its redemption fees
  2019-04-01; FHIGX: Fidelity removed its fees in 2017). The table is `FEE_EVIDENCE` in `paper_mf1.py`. SEC EDGAR could
  not be read from the cloud, so no prospectus fee table was read first hand: check the prospectus before real money.
- Data check each evening, per fund: posted payouts of the last 365 days between 1% and 12% of the NAV, else the fund
  gets no order that evening and is named in the report (the review's check for a bad payout series).
- Each group's return is the mean over the funds of that book (so a group in hold 30 has fewer funds than registered).
  The loan group is one fund (FFRHX) in both books and carries a quarter of the basket.
- Dollars for both books use the registered $435,331 of capital for $1,000 of honest daily risk.

## Amended 2026-12-04 00:40 UTC (19:40 New York on 2026-12-03), still before the first order: where the evening's NAV is read
Found on the first evening: Yahoo stamps the day's NAV on the fund's quote at about 18:50 New York but adds the day
to the daily history only hours later, so an evening run that reads the history alone would wait every night. The
run now reads both: when the history stops before the quote's date, the quote's NAV (and a distribution dated that
day, if Yahoo shows one) is taken as that day's row. Only a quote stamped at or after 16:00 on the next trading day
after the history's last day is used. Every quote used is logged (`mf1/raw/_quotes.csv`), the history replaces it
as soon as it has the day, and the report counts quotes that differ from the later history by more than half a cent.
Same information, same rule: orders from NAVs to the day before the fill.

## What is traded
- The 27 no-load funds of `mf_data.funds()` (HY 15, LOAN 1, MUNI 8, EM 3), less the ones named above. Long or flat, no leverage.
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
  cut-off earlier than 16:00; holding the funds at their own families. Redemption fees: see the amendment above.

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
