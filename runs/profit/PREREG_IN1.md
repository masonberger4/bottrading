# Profit lane, pre-registration IN1: insider buying in single stocks, a free survivor-data screen (written 2026-12-03, before any price of a single stock was read in this lane)

Family 6 of `STRATEGY_MAP_2026-12-03.md`, the highest-ranked family not yet tested, running or closed. An EXPLORATORY
SCREEN on survivor prices: no confirmatory slot, no look, nothing here can be a judged claim of an edge. Its job is to
say whether insider buying is a lead worth clean data or a forward paper test.

Why this family next: it is the one stock family whose published form is slow and long-only (a few trades a year in
each name, nothing to short but an index ETF), which is what a small account can pay for. The earnings and closed-end
fund screens both found a real effect before costs that 4 to 5 round trips a year in small names ate.

When this file was committed, what had been read in this lane: the papers below; the header, three rows and the row
counts of the insider filings file. No price, return, mean, sign or t of any stock, event or rule had been computed or
looked at, and the price file had not been opened.

## What the papers say
- Cohen, Malloy, Pomorski, "Decoding Inside Information" (NBER 16454, read in full today; Thomson insider filings,
  1986-2007, open-market purchases and sales, monthly portfolios: a stock is held in month t+1 if an insider traded in
  month t). An insider is classifiable with at least one trade in each of the three preceding years; ROUTINE = traded
  in the same calendar month in all three; OPPORTUNISTIC = everyone else. Equal-weighted, a month: opportunistic buys
  2.33% raw, 1.24% over size / value / momentum matched stocks (t 4.99); routine buys 1.65% raw, 0.40% matched
  (t 2.00). Value-weighted opportunistic buys 0.57% matched (t 2.35). 64% of classifiable buys are routine. Event-time
  returns keep rising for six months and do not reverse. Waiting for the legal filing date changes nothing. The paper
  measures no trading costs.
- Zhao, "Insider Purchase Signals in Microcap Equities" (arXiv 2602.06198, summary read today; Form 4 purchases
  2018-2024, 17,237 purchases, market value $30M to $500M, at least $200k traded a day, purchases under $5,000 and
  filings more than 90 days late dropped; return from the day after the FILING): mean 30-day abnormal return 2.3% to
  6.3% across its buckets (three-factor benchmark; the median in the best bucket is 1.9%, so the mean rides on a few
  large winners). The author assumes 3% a round trip in these names and says the study leaves real costs out.
- Alldredge and Blank 2019 (abstract only; 1986-2016): purchases clustered with a colleague's are followed by more
  than 2% abnormal return in the next month. The cluster definition (within two days) is from a secondary summary.
- From memory, not re-read today (two pages refused the fetch): Jeng, Metrick, Zeckhauser 2003, purchases earn more
  than 6% a year abnormal, sales nothing, about half in the first month; Lakonishok and Lee 2001, the effect is in
  small firms. No post-2010 out-of-sample study of the plain rule was found; two insider-buying ETFs closed after
  lagging (memory).
So the published before-cost size for small names is about 5 to 15% a year over matched stocks, earned over months.

## Data (all free), and its faults
- Filings: the Layline Insider Trading Dataset (Balogh, Scientific Data 2023; Harvard Dataverse
  doi:10.7910/DVN/VH6GVH, CC BY 4.0, version of 2026-05-21): every Form 3 / 4 / 5 parsed from SEC EDGAR since 2003.
  Files used: `lit_panel` (transactions) and `lit_reportingowner` (who filed). SEC EDGAR itself refuses the cloud
  container; this copy does not need it. Builder `insider_data.py`.
- Prices: the same Yahoo daily bars as E1 (`earn_prices.py`, 5,212 of today's symbols plus SPY and IWM, 2008-06 on).
- Fault 1, survivors only. A company that was bought, delisted or went bankrupt has no prices, so its insider
  purchases are missing. Any long-only return is biased UP. Insiders buy beaten-down stocks, and among beaten-down
  stocks the survivors are the ones that recovered, so the bias is larger here than for an average stock. The control
  leg below (survivors of the same size and the same past return) is built to take most of it out; it cannot take
  out all of it, and purchases before a takeover are missing too (bias the other way).
- Fault 2, the ticker link. A filing is tied to a price series through the issuer's SEC number: the issuer's ticker
  is the one on its latest filing, and only issuers that filed in 2025 or later are used (so a dead company whose old
  ticker another company now holds is not matched). Issuers that are alive but not in the price file are lost.
- Fault 3, no quotes. Costs are the same assumptions as E1, with twice the costs beside every net row.

## Definitions (fixed)
- Trading days: SPY's. Engine: `earn_event.py` as it stands (market, leg, spread, hedged, costs).
- Issuer link: issuerCIK -> the symbol on its latest Form 3 / 4 / 5, upper case; kept if that filing is dated
  2025-01-01 or later and the symbol is a Yahoo EQUITY in the price file. All the issuer's filings use that symbol.
- QUALIFYING PURCHASE FILING: form type 4 (amendments excluded); the filer is an officer or a director (a filer who
  is only a 10% holder or "other" is excluded); rows of the non-derivative table with transaction code P, acquired,
  no equity swap, price > 0 and shares > 0; the filing's P rows sum to $5,000 or more (shares x price); the latest
  such transaction date is on or 0 to 10 calendar days before the filing date.
- D0 = the first trading day on or after the filing date. Nothing is traded before the open of D0+1 (the filing has
  been public for at least one night).
- Event streams (each thinned the same way: an event day is kept if the same symbol had no event day of that stream
  in the previous 30 calendar days):
  - ALL: a day with at least one qualifying purchase filing.
  - CLUSTER: a day on which qualifying purchase filings of the last 30 calendar days (filing dates, that day
    included) come from 3 or more different reporting owners.
  - OPPORTUNISTIC (the paper's rule, on filings): a day with a qualifying purchase filing by an owner who had at
    least one open-market purchase or sale (codes P or S, non-derivative, any form 4) in that issuer in each of the
    three preceding calendar years, and no calendar month in which they traded in all three. Transaction dates.
- Eligible event (as E1): bars on D0-1, D0, D0+1; at least 55 bars in D0-61..D0-2; ADV = median close x volume over
  D0-61..D0-2; ADV >= $0.5M. SMALL: ADV < $10M. BIG: ADV >= $10M. D0+1 inside a CHOOSE period. No price floor.
- A position: $1 bought at the open of D0+1, held without rebalancing to the close of D0+H. H = 63 trading days (the
  main form: the papers' drift runs for months, and 4 turns a year is what the costs allow), 21 and 126 as rows.
  Closed earlier at the symbol's last bar or on the last day of the CHOOSE period. A leg is in on a day with at least
  10 open positions, otherwise the row is flat (0) that day.
- The control leg (survivors like the bought stock): on the first trading day of each month every EQUITY symbol
  with at least 55 bars in the previous 60 days and a bar 127 days back is put in an ADV tier (the four cost tiers,
  from the median of the previous 60 days) and, inside the tier, in a fifth of its return over the previous 126
  trading days. For each kept event, 3 symbols are drawn (seed 20261203) from the same tier and fifth in the month of
  D0, excluding the symbol itself and symbols with an ALL event day in the 90 calendar days before D0; each is a $1
  position bought and held exactly like the event's. An event whose symbol has no tier and fifth that month, or
  fewer than 3 candidates, is dropped from every row.
- Costs per side of the traded value by ADV at the event: $0.5-2M 50 bp, $2-10M 25 bp, $10-50M 10 bp, above 5 bp,
  paid at entry and exit; the hedge (IWM short) 2 bp a side when the leg goes in or out and 0.5% a year borrow.
- Data filter (does not depend on the sign), as E1: a position is dropped if any daily move in D0-1..D0+H is more
  than a tripling or a two-thirds fall. Row 1 is also printed without it.
- Window: CHOOSE = 2010-01-01..2013-12-31 and 2019-01-01..2022-12-31 (8.0 years). 2014-18 and 2023-26 stay sealed:
  no return dated there is computed, printed or saved (prices of sealed years feed the monthly tiers only).
  Filings of every year are read (they are not returns).

## Rows (all counted; ids IN0001-IN0008 in `runs/profit/registry.csv`)
1. SMALL, ALL, 63 days: bought names minus the control leg, no costs. THE LEAD ROW (does the effect exist here).
2. SMALL, ALL, 63 days: bought names hedged with IWM, after costs. THE TRADABLE FORM (twice the costs beside it).
3. SMALL, CLUSTER, 63 days: minus the control leg, no costs.
4. SMALL, CLUSTER, 63 days: hedged with IWM, after costs.
5. SMALL, OPPORTUNISTIC, 63 days: minus the control leg, no costs.
6. SMALL, ALL, 126 days: hedged with IWM, after costs (the slow form: 2 turns a year).
7. SMALL, ALL, 21 days: minus the control leg, no costs (how much of it comes in the first month).
8. BIG, ALL, 63 days: minus the control leg, no costs (the papers say smaller).
Printed beside them (description, not counted): events per year and stream, share of qualifying filings that find a
price series, names per leg, each leg against IWM, the control leg against IWM (how much a matched survivor earns by
itself), the mean abnormal return per position clustered by month, dollars by year, the largest position-day, row 2
unhedged over nothing (the long leg's own return after costs), and the correlation of row 2 with P if its daily
file is at hand.

## The screen's rule (written before the run)
Insider buying is a LEAD if row 1 has t >= 2 (plain daily t; Newey-West 5 lags printed), is positive in 2010-13
alone and in 2019-22 alone, AND row 2 is positive in each period at the stated costs and positive over the whole
window at twice the costs. Statistics are on daily returns (the day is the cluster); dollars with one day's standard
deviation = $1,000; drawdown in the same dollars. The counted bar (t 4.14) is printed beside row 1.
A lead earns one thing: a message to the coordinator recommending a forward paper test and a fresh pre-registration
on data with dead companies in it (the paid single-stock prices quoted in the map). It is not evidence of an edge.
Not a lead: the family is closed on free data ("no reason to pay", not "shown absent"). No other window, threshold,
group, holding period or stream is then tried on these data.

## Power, honestly
Row 1 at half the paper's size for all classifiable buys (about 0.7% a month over matched stocks, so about 1% per
63 days, 4% a year) on a spread volatility of about 8% a year: Sharpe 0.5, t 1.4 on 8 years, power 28%. At the full
published size (8% a year): Sharpe 1.0, t 2.8, power 79%. Row 2: the same 4 to 8% a year less 4 round trips at 50 to
100 bp (2 to 4% a year) on about 10% of tracking error against IWM: Sharpe 0.1 to 0.5, power under 30%, and its long
leg is biased up by fault 1. So the lane is under the 50% line at a haircut size and above it only at the published
size. It is built because the data is free, it is the next family on the map, it costs eight counted rows, and its
cost profile is the best fit to a small account of any stock family left.

## Counts
Eight scored rows, ids IN0001-IN0008 (this lane's own prefix; other lanes append to the same file). The shared count
rises by 8. Confirmatory stays 4 of 5; looks stay 4 of 5; ledger N stays 1,422.
