# Profit lane, pre-registration TL1: the tax-loss rebound in municipal closed-end funds (written 2026-12-04, before any return of these rows was computed)

Brief (coordinator, 2026-12-04 01:32 UTC): keep a search running; take the highest-ranked family of the two strategy
maps that is not yet tested, preferring an edge per trade that clearly exceeds a small Schwab account's costs.
Chosen: family 9 of STRATEGY_MAP round 2, "buy the year's losers among municipal closed-end funds in December, sell in
January". Why this one before the others still open: the published effect is percent per trade against 30 to 60 bp a
side, one round trip a year, long-only in a cash account (no margin, no shorts, no commission at Schwab); the data is
already in the shared folder; and the trade date is four weeks away, so an answer is useful now. Families 4 (resting
orders; needs the Alpaca tape another lane is using), 6 (single-stock trend, 19% power) and 8 (machine learning) of
round 2 and family 11 of round 1 (free alternative data, 19%) stay open for the coordinator.

When this file was committed, what had been read: the papers below; from the data, only fund names, and the COUNT of
funds with a price and with a net asset value (NAV) at each December end, 1993 to 2026, and the first and last date
of the bill and MUB files. No price change, return, discount, mean, sign or t of any fund, month or row had been
computed or printed by this lane. (The closed-end fund discount lane, PREREG_CEF.md, scored monthly discount sorts on
the same files for 2005-13 and 2019-22; nothing of it was by calendar month.)

## What the papers say
- Starks, Yong, Zheng, "Tax-Loss Selling and the January Effect: Evidence from Municipal Bond Closed-End Funds"
  (J. Finance 2006; the 2002 working paper read today). 168 funds, 1990-2000, held mostly by tax-sensitive
  individuals. Average January return 2.21% against -0.19% in each of the other eleven months, also after taking out
  the municipal bond index. The January return is larger for funds that fell in the previous year and the year
  before, and for funds with heavy November and December volume; strongest after the loss years (1994, 1999). The
  funds' own NAVs show no such pattern: it is the price against the NAV that rebounds.
- Brauer, Chang (Review of Financial Studies 1990; abstract): closed-end fund prices have a January seasonal, their
  NAVs do not, and the turn-of-year return is negatively related to the previous year's return.
- Carrion, Zhang, "Tax-loss selling and the January effect revisited" (J. Financial Research 47(4), 2024; abstract
  only): the same sample extended by 19 years, "the January effect in municipal bond CEFs has become stronger in
  recent years and is consistent with the tax-loss hypothesis"; the effect in municipal bond ETFs is smaller and not
  explained by tax-loss selling. No size was readable today.
- Against: Cusatis, Tawatnuntachai (Municipal Finance Journal 2011; summary only) confirm the early effect and find
  none after 1993.
- So the published size is about 2.4% for the average fund in January over an ordinary month, more for the losers,
  and the evidence after 2000 is one abstract for and one summary against. The authors of the 2024 paper saw years up
  to about 2019 or later: for them none of this lane's choosing years is unseen. Only January 2021 on can be new.

## Data (in hand; nothing downloaded, nothing bought)
The closed-end fund lane's Yahoo files (`cef_data.py`; /mnt/project-files/mentorship/data/cef/): 302 funds listed
today, daily price bars from 1993 at the earliest, NAVs from about 1999. Bills: ^IRX. MUB from 2007-09.
UNIVERSE M: the funds whose name contains "muni", "tax-free" or "tax-exempt", without the two whose name says
"Taxable Municipal" (BBN, NBB; their holders are not the tax-exempt buyers the papers describe): 68 funds.
UNIVERSE X: the other 234 funds (taxable bond and stock funds), used for two rows.

THE LIMIT OF THIS DATA: only funds listed today. Most dead municipal funds were merged into a sibling at NAV (the
Nuveen, BlackRock and Invesco consolidations), which is not a selection on performance, but the direction of the
bias is not known. Every result is an EXPLORATORY SCREEN ON SURVIVORS and is labelled so. 34 of the 68 funds have
prices in the 1990s; the count of eligible funds per event is printed.

## Events and periods (the lane's seal)
One event a year. Event Y = the January of year Y. For event Y:
- T = the last trading day of December of Y-1 (the trade day). s = the trading day before T (the signal day).
  E = the last trading day of January of Y (the exit day). Y0 = the last trading day of December of Y-2.
- CHOOSE events: Y = 1995..2013 and Y = 2020, 2021, 2022 (22 events at most). SEALED events: Y = 2014..2019 and
  Y = 2023..2026 (10 events). This follows the closed-end fund lane's seal (2014-18 and 2023 on never read for these
  funds); January 2019 is sealed too, because its losers are the losers of 2018 and one row enters in mid-December
  2018. No return dated inside a sealed event's window is computed, printed or saved (`tl_rules.guard_events`), and
  the daily series pass `daily_data.guard`.
- An event is scored only if at least 15 funds of the universe are eligible on s (fixed here, not by a result).
- Sub-periods reported: 1995-2004, 2005-2013, 2020-22.

## Definitions (fixed)
- Prices: Yahoo's close (split-consistent, not dividend-adjusted) for the price change; Yahoo's dividend-adjusted
  close for total returns; both with the closed-end fund lane's bad-print filter (a close more than 40% away from the
  close before and the close after, same direction, is removed). A day with no price earns nothing; the next price
  carries both days.
- G, the year's capital gain as a tax-loss seller sees it: close on s / last close on or before Y0 - 1 (the close
  on or before Y0 must be no older than 5 trading days). No distributions in G: a tax loss is a price loss.
- Eligible on s: a close on s; a G; close on s at least $2; median daily dollar volume over the 63 trading days
  before s (at least 40 of them with a print) at least $200,000 (a $5,000 order is then at most 2.5% of a day).
- LOSERS = the third of the eligible funds with the lowest G (floor(n / 3) funds; ties by ticker). WINNERS = the
  third with the highest G. ALL = every eligible fund.
- The trade: buy at the close of T, equal dollars, hold without rebalancing, sell at the close of E.
- Costs a side: 30 bp of the traded value if the fund's 63-day median dollar volume is $1 million or more, 60 bp
  below (the closed-end fund lane's figures; Schwab charges no commission on these, so this is spread and impact).
  One buy and one sell per fund per event. Twice the costs = both doubled.
- Bills: the ^IRX daily rate of the day before, summed over the hold days.
- NAV total return of a fund over the hold: NAV change plus the price file's distributions on their ex-days (the
  closed-end fund lane's `nav_tr`). DISCOUNT CAPTURE of a fund = its total return minus its own NAV total return over
  the hold: the part of the profit that is the price coming back to the NAV, which is what the papers claim. Only
  funds with a NAV on T and on E enter it; a discount-capture event needs at least 5 such funds in the basket.
- MUB hedge (row 6): beta = least squares of the losers' equal-weighted daily NAV total return on MUB's daily
  return, both over bills, on the 126 trading days ending on s (at least 100). Hedged return = basket return - bills
  - beta x (MUB return - bills) - costs - 2 bp a side on the MUB leg - 0.5% a year on its short value.
- Statistics. The unit is the EVENT (one basket a year; days inside one January are one bet): mean, standard
  deviation, t = mean / (sd / sqrt(n)), number of positive events, worst event, all on the net return of the basket
  over the hold. Beside it, for the registry's columns, the daily series of the hold days (costs booked on the entry
  day and on the exit day) with its Sharpe, plain t and Newey-West t. Dollars: per $10,000 bought each December
  (what a small account does), and at one day's standard deviation = $1,000 as everywhere in this lane.

## Rows (all counted; ids TL0001-TL0012; scored once by `portfolio_tl1.py`)
1. M ALL, before costs, over bills. Replication (the papers: about 2.2% in January, 1990-2000).
2. M ALL, after costs, over bills.
3. **M LOSERS, after costs, over bills. THE JUDGED ROW** (long-only, a cash account can do it), with twice the costs
   beside it.
4. M LOSERS, discount capture, after costs (the anomaly itself, without the municipal market's own January).
5. M LOSERS minus M WINNERS, before costs (does the size of the loss sort the rebound).
6. M LOSERS hedged with MUB, after costs (events from the first December at which MUB has its 126 days).
7. Early entry: M LOSERS formed and bought ten trading days earlier (signal on the 12th-to-last trading day of
   December, bought at the close of the 11th-to-last), sold at E; after costs, over bills.
8. Early exit: M LOSERS bought at T, sold at the close of the 10th trading day of January; after costs, over bills.
9. X LOSERS (taxable and stock funds), discount capture, after costs.
10. X LOSERS minus X WINNERS, before costs.
11. Control, the other eleven months: at each month-end that is not a December, M funds sorted on the price change
    of the previous 12 months (close on s over the close 252 trading days before s), lowest third bought at the close
    of the month's last trading day, sold at the close of the next month's last trading day; discount capture after
    costs. Only months whose whole hold lies in CHOOSE dates (before 2014, and 2019-01..2022-12); at least 15
    eligible funds; the unit is the month.
12. Down years only: row 3 on the events where the median eligible M fund has G below zero.
Printed beside (description, not rows): eligible funds, basket size, the median G of ALL and of the losers, and each
row's net return, by event; the mean discount of the losers on T and on E; the share of row 3 that is NAV return.

## Power line (before building)
At most 22 CHOOSE events for the price rows (1995-2013, 2020-22), about 17 for the NAV rows (NAVs from 1999).
t = (mean / sd of the yearly result) x sqrt(events).
- Row 3 (judged): published about 2.4% over an ordinary month for the average fund, more for losers. Planned at half,
  1.2 to 1.8%, less 0.6 to 1.2% of costs: 0.6 to 1.2% net an event against a yearly spread of about 3% for one month
  of a leveraged municipal fund basket. t 0.9 to 1.9 on 22 events: POWER 14% to 46%. At the full published size
  (net 1.5 to 2%): t 2.3 to 3.1, 62% to 86%.
- Row 4 (discount capture): about 1.8% before and 0.9% after costs at half size on a spread of about 2%: t 1.9 on
  17 events, 46%; at full size about 85%.
- Below the 50% line at the half size and above it only if the effect is as large as published. Built anyway: no
  data cost, a few hours, never touched here, and the trade date is 2026-12-31. A miss is therefore weak evidence
  against the effect, and says mainly that it is not big enough to show on 22 Januaries after costs.

## The written rules (before the run)
- "The effect replicates" if row 1 has an event t of at least 2.
- Row 3 PASSES if all hold: (a) event t >= 2; (b) positive mean in each of the three sub-periods; (c) positive
  mean at twice the costs; (d) row 4, the discount capture, has an event t >= 2 (the profit is the rebound against
  NAV, not the municipal market's own month); (e) row 4's mean per event is above row 11's mean per month (January
  is different from the other months); (f) at least 60% of the events are positive.
- What a pass earns: a message to the coordinator asking for this lane's own look at the 10 sealed events (2014-19,
  2023-26; a look at a lane's own window, not one of the five), the frozen row 3 only, and, pass or not at that
  look, nothing is traded before it. It is not a claim of profit. The counted bar (t 4.14) is printed beside row 3.
  No row here is a confirmatory row.
- A miss closes the calendar tax-loss rule on municipal closed-end funds on free data. Nothing is re-tuned on the
  seen events (no other entry day, exit day, fraction or universe).
- Either way the list of this December's losers can be printed on 2026-12-30 for a paper record; that is a forward
  log, not a test, and only the coordinator adds it to the paper lane.

## Not built, and why
- The papers' volume measure (November and December volume against the rest of the year) as a second sort: one more
  parameter on 22 events.
- The 40 or so municipal closed-end funds listed today that the closed-end fund lane's name match did not find:
  coverage, not a selection on results; a download of more Yahoo files is not needed for a first answer.
- Tax-loss rebounds in small stocks: needs prices of dead companies (paid).
