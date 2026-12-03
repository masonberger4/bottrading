# Profit lane, pre-registration X1: reversal, seasonality and overnight persistence in single stocks, a free survivor-data screen (written 2026-12-03, before any return of any rule below was computed)

Families 7 and 9 of `STRATEGY_MAP_2026-12-03.md`, on the free files the earnings lane built. An EXPLORATORY SCREEN: no
confirmatory slot, no look, nothing here can be a judged row. Its job: say whether any of these families is a clear
enough lead to justify paid data with dead companies in it ($69, Sharadar) or a forward paper test of trading costs.
Nothing is bought here; a lead goes to the coordinator.

When this file was committed, what had been read in this lane: the papers below; bar counts and first/last dates of
four test symbols from Yahoo (IBM, AAPL, ZTS, KO); the Nasdaq screener's row count and sector counts. No return, mean,
sign or t of any stock or rule had been computed or looked at. (E1's results on these symbols are known: EA0001-08.)

## What the papers say (read today; sizes are theirs)
- Dai, Medhat, Novy-Marx, Rizova 2023/24, "Reversals and the returns to liquidity provision" (working paper read;
  US 1973-2021, value-weighted, NYSE quintile breaks, monthly rebalance). Plain one-month reversal: 31 bp a month
  (t 1.68). It is weak because it trades against earnings drift and industry momentum. Industry-relative: 74 bp
  (t 5.40). Industry-relative with the three-day earnings window removed (IRRX): 108 bp (t 9.35). AFTER MAY 2001:
  plain 18 bp (t 0.62), industry-relative 20 bp (t 0.94), IRRX 58 bp (t 3.29; a gross Sharpe of 0.72). Size barely
  matters outside microcaps; higher volatility gives faster reversals (most of a 5-day signal's reversal is in within
  two weeks), lower turnover gives slower, longer ones. No costs in the paper; the authors say trading it actively
  "is certainly less profitable" and recommend it as a trade-timing screen.
- de Groot, Huij, Zhou 2012 (abstract and summaries; US 1990-2009): weekly reversal is not profitable after costs
  when traded naively; restricted to the largest 500 (100) stocks and with a turnover rule (do not sell a stock until
  it ranks in the other half) it earns 30 to 50 bp a week after costs. Sample ends 2009.
- Blitz, van der Grient, Honarvar 2023 (summaries only): the generic reversal premium shrank steadily and nearly
  vanished in the latest decade (negative in big caps); versions that remove industry and factor momentum hold up
  with about twice the risk-adjusted return. Blitz et al. 2023 (FAJ; summaries): short-term signals in large caps
  each lose more than 2% a year after 25 bp a side; a composite with buy/hold bands nets above 6%.
- Keloharju, Linnainmaa, Nyberg, "Return seasonalities" (NBER w20815 read; US 1963-2011): top minus bottom decile by
  the stock's average same-calendar-month return over the prior 20 years, value-weighted: 1.19% a month (t 6.27);
  large stocks (above the NYSE median), fifths: 0.96% (t 5.66). BY DECADE: 1.13, 0.83, 1.89, 1.65, and 0.40% a month
  (t 1.35) in 2003-11. Heston and Sadka 2008: 1.15% a month on the 12-month lag alone (1965-2002). Same weekday:
  top minus bottom by the past 20 years' same-weekday return, value-weighted, 0.11% A DAY (t 13.30); the authors call
  it "infeasible ... due to its high trading costs". Both strategies turn over almost 100% each period.
  No post-2011 figure found; Chan's book (secondary) says the monthly effect disappeared after 2002.
- Lou, Polk, Skouras 2019, "A tug of war" (JFE, read; US 1993-2013, no stocks under $5 or in the bottom NYSE size
  fifth, value-weighted deciles on last month's overnight return): the top decile beats the bottom by 3.47% a month
  OVERNIGHT (t 16.83) and loses 3.02% a month intraday (t -9.74). Open = volume-weighted price of the first half
  hour (robust to the opening midquote). No costs; capturing it means a round trip every day. No post-2013 figure.

## Data (all free), and its faults
- Prices: Yahoo daily bars from 1990 of the earnings lane's 5,212 symbols (`xs_data.py`, same endpoint as
  `earn_prices.py`; the longer history is signal input for the seasonality rows). Events: the Nasdaq earnings
  calendar (`earn_data.py`, 2009 on) for the three-day windows. Sectors: the Nasdaq stock screener's sector of each
  symbol AS LISTED TODAY (12 sectors; `xs_data.py sectors`).
- Fault 1, survivors only (as E1). Every name here is alive today. Effect by family: reversal buys last week's
  losers, and the losers that later died are missing, so the long side is biased UP (small in the most liquid names,
  larger below). Seasonality and overnight are long-short sorts on signals unrelated to survival; bias unknown,
  probably small. No market capitalisation exists here, so liquidity (dollars traded) stands in for size and legs are
  equal-weighted, not value-weighted as in the papers.
- Fault 2, Yahoo's open is the first print of the day, not the papers' first-half-hour price; a bad open moves both
  the overnight and the intraday return. Rule (fixed): a missing or non-positive open is replaced by the previous
  close.
- Fault 3, sectors are today's and coarse (12 against the papers' 49 industries).

## Definitions (fixed)
- Trading days: SPY's. Stocks: Yahoo type EQUITY. r = close-to-close return on adjusted closes; r_on = previous
  close to open; r_oc = open to close (open scaled by adjusted close / close).
- ADV(d) = median of close x volume over the 63 trading days ending d (at least 42 bars, and a bar on d).
  BIG: ADV >= $50M. MID: $10M <= ADV < $50M. LIQ: both. Membership is fixed at each formation.
- Fifths: within the group, at the formation; the top fifth is the highest signal. A book needs at least 20 names.
- Books: each leg is a set of books. A book puts equal dollars in its names when it forms and lets them drift until
  it next forms. A leg's daily return is the average over its live books. Long minus short = the row.
- Costs per side, of the dollars TRADED, by the name's ADV at the formation: BIG 5 bp, MID 10 bp (E1's table).
  A book is charged on the difference between its drifted holdings and its new ones (a name that stays is charged
  only for the re-weighting), on the full book when it opens and when a block ends. The short leg also pays 0.5% a
  year to borrow. No quotes exist here: these are assumptions, twice the costs is printed beside every net row, and
  the break-even cost per side is printed beside every gross row (description, not counted).
- Bad-tick guard (does not depend on the sign): a name is left out of a book if any daily r, r_on or r_oc in its
  signal window or its holding window is beyond a tripling or a two-thirds fall (|log| > ln 3). Rows 1, 9, 11 and 13
  are also printed without it.
- Window: scored days are 2010-01-01..2013-12-31 and 2019-01-01..2022-12-31 (8.0 years). 2014-18 and 2023-26 stay
  sealed: no return dated there is computed, printed or saved (prices there are signal input only). Books open inside
  a block and are closed at the block's last close.

### Reversal (family 7)
- Signal at the close of day d, K days: the sum over days d-K+1..d of (r of the stock minus the equal-weighted mean r
  of the LIQ names of its sector that day), leaving out any day within one trading day of the stock's own earnings
  date (D0-1..D0+1, D0 = the first trading day on or after the calendar date). Needs a bar on each of the K days and
  a sector with at least 10 LIQ names. LOSERS = bottom fifth, WINNERS = top fifth. Long losers, short winners.
- Traded at the OPEN of d+1 and held H = K trading days, to the open of d+1+H. There are H books, one forming each
  day in turn (each book re-forms every H days), so every day's signal is used once.
- Week: K = H = 5. Month: K = H = 21.
- The hold rule (de Groot, Huij, Zhou): when a book re-forms, a name already held stays while its signal is still on
  its own side of the group's median; new names come from the extreme fifth; the book is then equal-weighted again.
- Plain (the control): the signal is the stock's own K-day close-to-close return, nothing removed.

### Seasonality (family 9)
- Month: at the last trading day of month m-1, signal = the mean of the stock's returns in the calendar month of m
  over the prior years (up to the 20 latest, at least 5; a month's return = last adjusted close of the month over
  the previous month's, bars on both month-end days). LIQ names, top fifth long, bottom fifth short, bought at that
  close and held to the last close of m. One book.
- Weekday: at the close of day d-1, signal = the mean of the stock's r on the same weekday as d over its prior
  same-weekday days (up to the 1,000 latest, about 20 years; at least 100). BIG names, top fifth long, bottom fifth
  short, held close d-1 to close d. One book, re-formed daily.

### Overnight persistence (in family 7 of the map)
- At the last trading day of month m-1, signal = the product of (1 + r_on) over that month's days (at least 15
  bars). BIG names. Top fifth long, bottom fifth short, OVERNIGHT ONLY through month m: bought at each close and sold
  at the next open, equal dollars each night (the first night ends at the first open of m). A full round trip a day.

## Rows (all counted; ids XS0001-XS0015 in `runs/profit/registry.csv`)
1. Week reversal, BIG, no costs. THE REVERSAL LEAD ROW (does it exist in liquid survivors after 2010).
2. Row 1 after costs (twice the costs beside it).
3. Week reversal, BIG, with the hold rule, after costs. The tradable form in the literature.
4. Week reversal, MID, no costs.
5. Week reversal, MID, with the hold rule, after costs.
6. Month reversal, BIG, no costs.
7. Month reversal, BIG, after costs.
8. Plain week reversal, BIG, no costs (control: the papers say close to zero).
9. Same-calendar-month seasonality, LIQ, no costs. THE SEASONALITY LEAD ROW.
10. Row 9 after costs.
11. Same-weekday seasonality, BIG, no costs.
12. Row 11 after costs.
13. Overnight persistence, BIG, no costs.
14. Row 13 after costs.
15. Basket: rows 3, 7 and 10 (the three slow tradable forms, after costs), each scaled to the same daily standard
    deviation over the scored days and added.
Printed beside them (description, not counted): names per leg, turnover per formation, each leg's return against the
equal-weighted group, the break-even cost per side, dollars by year, the correlation of rows 3, 7 and 10, rows 1, 9,
11 and 13 without the bad-tick guard.

## The screen's rule (written before the run)
Statistics are on daily returns (the day is the cluster; plain t, Newey-West 5 lags printed); dollars with one day's
standard deviation = $1,000; drawdown in the same dollars; the counted bar (t 4.14) is printed beside the lead rows.
- Reversal is a LEAD if row 1 has t >= 2 and is positive in 2010-13 alone and in 2019-22 alone, AND row 3 is
  positive in each period at the stated costs.
- Seasonality is a LEAD if row 9 has t >= 2 and is positive in each period, AND row 10 is positive in each period.
- The weekday rule is a LEAD if row 12 has t >= 2 and is positive in each period; the overnight rule if row 14 does.
  (Their gross rows are expected to be large; only the net rows can make a lead.)
- The basket is a LEAD if row 15 has t >= 2 and is positive in each period.
A lead earns one thing: a message to the coordinator recommending the next step (the Sharadar purchase and a fresh
pre-registration on data with dead companies in it; for a cost-bound rule, a forward paper test of its fills). It is
not evidence of an edge. Not a lead: closed on these data; because of fault 1 that is "no reason to pay", not "shown
absent". No other window, threshold, group, horizon or signal is then tried on these data for these families.

## Power, honestly (planning numbers; power = Phi(Sharpe x sqrt(8) - 2))
- Row 1: unknown size after 2010. If 15 bp per five days on about 7% a year of spread volatility: Sharpe 1.1,
  t 3.1, power 87%; at half that, 33%.
- Rows 2-3: each leg turns over up to 100% a week, so the naive form pays up to 20 bp a week at 5 bp a side: more
  than the planned gross. Row 2 power under 5%. Row 3 depends on how much the hold rule saves; under 25%.
- Rows 6-7: IRRX after 2001 has a gross Sharpe of 0.72 value-weighted; plan 0.5 gross (power 28%), 0.3 to 0.45
  after about 2.3% a year of costs (power 13% to 24%).
- Rows 9-10: 2003-11 was 0.40% a month, a Sharpe of 0.45 gross; plan 0.3 to 0.45 gross (12% to 23%), less net.
- Rows 11-12: the published gross Sharpe is about 1.9; at half, power 76% gross. Net at 5 bp a side the daily cost
  (about 15 bp) exceeds the published 11 bp: power under 5%. The break-even cost is the useful output.
- Rows 13-14: published 3.47% a month is about 16 bp a night; a round trip on both legs costs 20 bp at 5 bp a side.
  Gross power over 90% if it persisted; net under 5% at the stated costs. Again the break-even cost is the output.
- Row 15: three sleeves at 0.3 to 0.4 net, two of them related: about 0.45 to 0.55 together, power 22% to 33%.
So no tradable row clears the 50% line at the stated costs. The lane is built anyway because it is free, the gross
rows do clear it, and what it measures (how large the effects still are in liquid names and what cost each could
bear) decides whether paid data or a paper test of auction-order fills is worth anything.

## Counts
Fifteen scored rows, ids XS0001-XS0015 (this lane's own prefix; other lanes append to the same file, keep-both
merges). Shared count before: 1,519 plus whatever other lanes add; this lane adds 15. Confirmatory stays 4 of 5;
looks stay 4 of 5; ledger N stays 1,422.
