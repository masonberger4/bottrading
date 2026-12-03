# Profit lane, pre-registration E1: earnings events in single stocks, a free survivor-data screen (written 2026-12-03, before any price of a single stock was read)

Lane A of `STRATEGY_MAP_2026-12-03.md` (family 1). An EXPLORATORY SCREEN: no confirmatory slot, no look, nothing here
can be a judged row. Its one job is to say whether the paid survivorship-free data ($69, Sharadar) is worth buying
for this family. The coordinator agreed at 20:44 UTC: the purchase waits on this result.

When this file was committed, what had been read in this lane: the papers below; the Nasdaq calendar's row counts on
six dates and its fields; from Yahoo, only the number of bars of six test symbols. No price, return, mean, sign or t
of any stock or rule had been computed or looked at.

## What the papers say (read today; sizes are theirs)
- Martineau 2022, "Rest in Peace Post-Earnings Announcement Drift" (read in full; CRSP / I/B/E/S 1984-2019, drift =
  buy-and-hold abnormal return over days 2 to 60, announcement = the date and the next day). Outside microcaps (above
  the NYSE 20th size percentile) the surprise decile has NOT predicted days 2-60 since 2006 (coefficient -0.001,
  0.000, -0.002 in 2006-10, 2011-15, 2016-19). In microcaps it is 0.003 a decile in 2011-15 (significant) and 0.002 in
  2016-19 (not significant): top fifth minus bottom fifth about 2.4% and 1.6% per 59 days, before costs. What is left
  sits in the first days (2 to 5) and in names with few or no analysts.
- Novy-Marx and Velikov 2016 (1973-2013, value-weighted deciles, costs from effective spreads): drift on the earnings
  surprise 0.72% a month gross, 0.26% net (t 1.60); drift on the three-day announcement return 0.91% gross, 0.34% net
  (t 2.41). Costs take 60%, in a sample whose first three decades had a far larger drift than today's.
- Subrahmanyam 2025 (secondary summary): 2001-24, t 2.18 on all stocks, 1.43 without microcaps.
- Da, Wang, Zeng 2026 (abstract): the value-weighted top-minus-bottom spread earns 4.1% a year under Democratic and
  15.3% under Republican presidents, 1984-2023. Noted, not used: it is a split found after the fact.
- Announcement premium: Frazzini and Lamont 2007 (1972-2004): holding stocks in their expected announcement month
  earns about 7% a year over non-announcers (t over 5, Sharpe 0.94), 18% in high-volume names. Heitz, Narayanamoorthy,
  Zekhnini 2020: the premium has disappeared in the US since 2004 (announcement-week return 24 bp lower than before).
So the map's "Sharpe 0.5 to 0.8 long-only in small caps" is more than the papers support. See the power section.

## Data (all free), and its three faults
- Events: Nasdaq earnings calendar (`earn_data.py`), every weekday 2009-01-01..2026-12-03. Fields used: date, symbol,
  % surprise against the consensus, number of estimates.
- Prices: Yahoo daily bars (`earn_prices.py`), every calendar symbol plus SPY and IWM, 2008-06 on.
- Fault 1, survivors only. The calendar is keyed to today's tickers and Yahoo to today's listings. Companies that
  were bought, delisted or went bankrupt are missing; on 2010-02-03 the calendar has 85 rows against roughly 300 real
  announcers. Effect: any long-only return is biased UP. The spread between good-news and bad-news names is biased
  toward zero if anything (survival selects harder on the bad-news names), size unknown. A handful of old rows belong
  to a company whose ticker another now holds; they drop out because the new holder has no bars then.
- Fault 2, no time of day. Every historical row says "time not supplied". Following Martineau, the announcement
  window is the calendar date and the next trading day, and nothing is traded before the open of the day after that.
- Fault 3, the surprise is as stored today, not as known then (later corrections to actual earnings are in it).
  The announcement return is exact; the surprise is not. Row 4 uses the announcement return alone for that reason.

## Definitions (fixed)
- Trading days: SPY's. D0 = the first trading day on or after the calendar date. Dn = n trading days later.
- Eligible event: Yahoo type EQUITY; no other row of the same symbol in the previous 30 calendar days; bars on D0-1,
  D0, D0+1, D0+2 and at least 55 bars in D0-61..D0-2; D0+2 inside a CHOOSE period.
- ADV = median of close x volume over D0-61..D0-2. SMALL: $0.5M <= ADV < $10M. BIG: ADV >= $10M. No price floor
  (Yahoo's past prices are split-adjusted, so a floor would select on later splits).
- EAR = adjusted close D0+1 / adjusted close D0-1 - 1, minus the same for IWM.
- SURP = the calendar's % surprise (needs at least one estimate).
- Ranks: in each calendar quarter and size group, fifths of EAR and of SURP with breakpoints from the eligible events
  of the PREVIOUS calendar quarter in that group (signal input only when that quarter is sealed). Composite = SURP
  fifth + EAR fifth (2 to 10). TOP: composite >= 9. BOTTOM: composite <= 3.
- A position: $1 bought at the open of D0+2 (open x adjclose / close), held without rebalancing to the close of D0+60
  (59 daily returns; the published window), or to D0+6 for the short window. Closed earlier at the close of D0-2 of
  the same symbol's next event, at the symbol's last bar, or at the last day of the CHOOSE period.
- A leg's daily return = sum of open positions' dollar gains / sum of their values at the previous close (entry day:
  at the open). A leg is in on a day with at least 10 open positions, otherwise the row is flat (0) that day.
- Costs per side, of the traded value, by ADV: $0.5-2M 50 bp, $2-10M 25 bp, $10-50M 10 bp, above $50M 5 bp, paid at
  entry and exit; the hedge (IWM or SPY, short) 2 bp a side when the leg goes in or out and 0.5% a year borrow. No
  quotes exist here: these are assumptions, and twice the costs is printed beside every net row.
- Data filter (does not depend on the sign): an event is dropped if any daily move in D0-1..D0+60 is more than a
  tripling or a two-thirds fall (|log return| > ln 3), as a bad-tick guard. Row 1 is also printed without it.
- Window: CHOOSE = 2010-01-01..2013-12-31 and 2019-01-01..2022-12-31 (8.0 years; 2009 feeds breakpoints only).
  2014-18 and 2023-26 stay sealed: no return dated there is computed, printed or saved.

## Rows (all counted; ids EA0001-EA0008 in `runs/profit/registry.csv`)
1. SMALL, composite, days 2-60: TOP minus BOTTOM, no costs. THE LEAD ROW (does the drift exist in our data).
2. SMALL, composite, days 2-60: TOP hedged with IWM, after costs. The tradable form (twice the costs beside it).
3. SMALL, SURP alone (top fifth minus bottom fifth), days 2-60, no costs.
4. SMALL, EAR alone (top fifth minus bottom fifth, events without a surprise included), days 2-60, no costs.
5. SMALL, composite, days 2-6: TOP minus BOTTOM, no costs (Martineau: what is left is in the first days).
6. BIG, composite, days 2-60: TOP minus BOTTOM, no costs. Control: the papers say zero.
7. Announcement premium, BIG: every eligible event (D0-1 inside CHOOSE) held from the close of D0-2 to the close of
   D0+1, hedged with SPY, no costs. Uses the actual date, which a trader knows only once the company confirms it:
   slightly optimistic.
8. Row 7 after costs (twice the costs beside it).
Printed beside them (description, not counted): events per year and per group, share of calendar rows that are
eligible, average names per leg, each leg's return against IWM, the mean 59-day abnormal return by composite fifth
(event-level, clustered by D0 month), dollars by year, the largest single position-day.

## The screen's rule (written before the run)
Drift is a LEAD if row 1 has t >= 2 (plain daily t; Newey-West 5 lags printed), is positive in 2010-13 alone and in
2019-22 alone, AND row 2 is positive in each period at the stated costs. The premium is a LEAD if row 8 has t >= 2
and is positive in each period. Statistics are on daily returns (the day is the cluster); dollars with one day's
standard deviation = $1,000; drawdown in the same dollars. The counted bar (t 4.14) is printed beside row 1.
A lead earns one thing: a message to the coordinator recommending the Sharadar purchase and a fresh pre-registration
on data with dead companies in it. It is not evidence of an edge.
Not a lead: the purchase is not recommended for this family. Because of fault 1 that is "no reason to pay", not
"shown absent". No other window, threshold, group or signal is then tried on these data.

## Power, honestly
Row 1 at Martineau's microcap sizes (2.4% and 1.6% per 59 days, about 10% and 7% a year) with a spread volatility of
about 9% a year (about 75 small names a leg): Sharpe 0.75 to 1.1, t 2.1 to 3.1 on 8 years, power 55% to 87%. But our
SMALL group is analyst-covered and larger than his microcaps, where he finds less, and half that size gives t 1.3,
power 24%. Row 2: half the spread (the long leg, about 4% a year) less about 3% a year of costs (4 round trips at
70 bp) on about 7% tracking error: Sharpe about 0.15 to 0.3, power under 15%, and its long leg is biased up by fault 1.
Rows 7-8: at Heitz's post-2004 size (about 10 bp an event) against 10 to 20 bp of round-trip cost the expected net is
zero or less. So only row 1 is near the 50% line; the lane is built because it is free, costs eight counted rows and
decides a $69 purchase.

## Counts
Eight scored rows, ids EA0001-EA0008 (this lane's own prefix; other lanes append to the same file). Shared count
before: 1,487 plus whatever other lanes add; this lane adds 8. Confirmatory stays 4 of 5; looks stay 4 of 5; ledger N
stays 1,422.
