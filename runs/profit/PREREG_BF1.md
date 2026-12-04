# Profit lane, pre-registration BF1: trend, carry and term structure across 47 futures markets (written 2026-12-03, before any return of a rule was computed in this lane)

Family 8 of `STRATEGY_MAP_2026-12-03.md` (commodity and broad futures), started on the coordinator's note of
2026-12-03 21:55 UTC. An EXPLORATORY SCREEN on a free data set: no confirmatory slot, no look, nothing here can be a
judged claim of an edge. Its job is to say whether a broad futures book is a lead worth exchange data (a Databento
quote) and a look at its own sealed years.

Why breadth: every time-series rule so far ran on 3 to 24 instruments and came in at about half its published size.
This lane has 47 markets and three kinds of signal (trend, carry, the shape of the futures curve), judged as ONE basket.

When this file was committed, what had been read in this lane: the papers below; the free data set's configuration
tables; the first and last three lines of one price file (crude, price levels of 1990 and of 2024-03-28); and the
output of `bf_data.py check` (dates, counts of days, of rolls, of days with two prices, of non-positive prices, of
days beyond ten standard deviations WITHOUT their sign, a formula check, and the cost in bp). No return, mean, sign,
Sharpe or t of any market, signal or rule had been computed or looked at.
What was already known and cannot be un-known: the general history of trend following (poor 2011-13 and 2014-18,
strong 2010, 2014, 2020-22), and that S2 (the same trend rule on 24 ETFs) scored Sharpe 0.84 on these choosing years
and 0.04 on 2014-18. So the trend row is NOT new evidence; the carry and curve rows are the new part.

## What the papers say
- Moskowitz, Ooi, Pedersen, "Time series momentum" (JFE 2012; read for PREREG_P1): 58 futures 1985-2009, side = sign
  of the last 12 months' excess return, each position scaled to 40% volatility, equal weight; Sharpe above 1 before
  costs.
- After 2009: Babbedge and Kerson 2019 (summary read today): the trend-fund index from March 2009 has Sharpe about
  0.1 (standard error 0.3). Kurth, Eisler, Rej, Bouchaud, "Is Trend Still Your Friend?" (arXiv 2607.01550, abstract
  and first part read today; about 100 futures, daily, 1995-2025): Sharpe 0.70 before 2009 against 0.40 after for
  their slowest signal (50-day), 0.84 against 0.12 for the fastest; commodities and bond yields "no appreciable
  degradation", equity indices and currencies "effectively vanished". Hutchinson and O'Brien 2014: trend is weak for
  about four years after a financial crisis.
- Koijen, Moskowitz, Pedersen, Vrugt, "Carry" (JFE 2018, accepted manuscript read today; commodities: 24 futures,
  1980 to 2012-09). Carry = the return if prices do not move; for a commodity (spot - futures) / futures, from the two
  nearest contracts. Weights = rank of carry minus its mean, scaled to $1 long and $1 short, monthly. Commodities:
  Sharpe 0.60 on the current carry, 0.65 on "carry1-12" (the 12-month average of carry, which removes the seasons
  and cuts turnover from 3.6 to 1.1 a year); after one to five half-spreads 0.65 to 0.63. All asset classes
  together 1.20 (1.12 on carry1-12). Carry TIMING (long when carry is above zero, short below): commodities 0.40,
  currencies 0.78, global 0.9; the paper warns that in some classes this is close to simply holding the asset.
- Boons and Prado, "Basis-momentum" (working paper of the J. Finance 2019 article, read today; 21 commodities,
  1959-08 to 2014-02). Basis-momentum = the last 12 months' return of the first-nearby contract minus that of the
  second-nearby. Top four minus bottom four, monthly: 18.4% a year (t 6.73), Sharpe about 0.9; momentum 15.0%
  (t 4.61); basis -10.6% (t -3.88; low basis = backwardation wins); the basis effect "only large and significant
  pre-1986". Their cost estimate: about 2.1% a year at 4.4 bp a half-spread and 12 turns. No sample after 2014.
- From the strategy map (secondary): commodity momentum 0.72, carry 0.60, curve momentum 1.28 (Paschke et al.).
  No study of basis-momentum on 2015 onward was found today.

## Data (free), and its faults
- The price files kept in the open-source pysystemtrade project (`bf_data.py`): for each market the price of the
  HELD contract, the price of the contract next to it on the curve, both contract months, and the back-adjusted
  series of the held contract; Barchart daily closes for the older years, Interactive Brokers snapshots later.
  Downloaded 2026-12-03; ends 2024-03-28. Built files: `/mnt/project-files/mentorship/data/pst_futures/`.
- Fault 1: not an exchange file. A hobbyist's collection; the last observation of each day is used.
- Fault 2: the held contract is not always the front one. Crude is held in the December contract only (one roll a
  year), corn and wheat in December, soybeans in November; the others roll along their usual cycle weeks before
  expiry. Returns and carry are measured at that point of the curve.
- Fault 3: the second price is missing on some days (silver, natural gas, Kansas wheat, cocoa most; the equity
  indices DOW, SP400, DAX have it on under a third of days). Rules below state how many days they need.
- Fault 4: the files end 2024-03, so a later look at 2023-26 needs other data (the Databento quote).
- Fault 5: costs are today's half-spread estimates applied to past prices (twice the costs beside every row).
- Check output before this file: 2,032 scored days for every market; 5 market-days beyond ten standard deviations;
  no non-positive price; the back-adjusted series matches the held contract's own changes (2 exceptions, crude).

## Universe (fixed here, by rule, before any return)
Every market of the source that had a price before 2009, is the main contract of its market (not a mini or micro
copy), is not a short-rate contract (pinned at zero in 2010-13) and is not one of three thin ones (oats, rice,
orange juice). 47 markets:
- Commodities (22): CRUDE_W GAS_US HEATOIL GASOILINE / GOLD SILVER COPPER PLAT PALLAD / CORN WHEAT REDWHEAT SOYBEAN
  SOYMEAL SOYOIL / LIVECOW LEANHOG FEEDCOW / COFFEE SUGAR11 COTTON2 COCOA.
- Rates (10): US2 US5 US10 US20 BUND BOBL SHATZ GILT JGB CAD10. Currencies (8): EUR JPY GBP AUD CAD CHF NZD MXP.
- Equity indices (7): SP500 NASDAQ DOW SP400 DAX FTSE100 HANG.
Left out for lack of history before 2009: Brent, Euro Stoxx, Nikkei, Russell, Ultra bond, BTP, OAT, KOSPI, SMI.
SMALL (24 markets with a micro or mini contract, or a full-size contract with a small daily move): SP500 NASDAQ DOW /
GOLD SILVER COPPER / CRUDE_W GAS_US HEATOIL GASOILINE / CORN WHEAT SOYBEAN SOYMEAL SOYOIL / EUR JPY GBP AUD CAD CHF /
US2 US5 US10. Its 12 commodities are SMALL's commodity set. (Micro grains exist only since 2025-02; the Treasury
notes are full size.)

## Definitions (fixed)
- Days: business days on which at least 20 of the 47 markets have a price. A market's daily return = change of its
  back-adjusted price / the held contract's price the day before; 0 on its own holiday. These are excess returns
  (a futures position needs no cash), so no bill rate is subtracted.
- Timing (the same as S2, `s2_tsmom._held`): a signal is read at the close of the LAST trading day of a month; the
  position goes on at the close of the FIRST trading day of the next month and earns from the day after, for a month.
- Volatility of a market: sqrt(252) x exponentially weighted standard deviation of daily returns, centre of mass 60.
- Carry of a day = (nearer contract's price / farther contract's price - 1) / years between the two contract months,
  from the last row of the day on which both have a price. Positive = backwardation = a long earns it.
  CARRY SIGNAL = mean of the daily carry over the last 252 days, at least 126 of them present ("carry1-12").
- BASIS-MOMENTUM SIGNAL = exp(sum of the nearer contract's daily log returns) - exp(sum of the farther contract's),
  over the last 252 days, using only pairs of consecutive two-price days with the same two contracts, at least 126.
- MOMENTUM SIGNAL = sum of the market's last 252 daily returns (all 252 present).
- Rank weights (Koijen et al., eq. 19): among the commodities with a signal that month (at least 8), weight =
  z x (rank - mean rank), z set so the longs sum to +1 and the shorts to -1. No volatility scaling inside.
- Costs, one side, in bp of the traded value, from the price traded that day: the source's half-spread estimate plus
  $2.50 a full-size contract (0.2 bp for a contract not quoted in dollars), never less than 0.5 bp. Charged on every
  change of weight, and twice on the whole position on each day the held contract rolls. The check printed 0.5 to
  1.5 bp for rates, currencies and the big index contracts, 1 to 6 bp for most commodities, 12 to 17 for cocoa.
- Equal risk: a sleeve is divided by the standard deviation of its own previous 126 computed days (at least 60),
  then the scaled sleeves are averaged. Computed days are 2009 (warm-up, never scored) and the CHOOSE days; the sealed
  gap is skipped, so early 2019 is scaled by late 2013. No scored day is dropped.
- Window: CHOOSE = 2010-01-01..2013-12-31 and 2019-01-01..2022-12-31 (8.0 years, 2,032 days). 2014-18 and 2023 on
  stay sealed: weights are set to nothing outside 2009 and CHOOSE before any rule return is formed, so no return of a
  rule dated there is computed, printed or saved (prices of sealed years feed the signals only).

## Rows (all counted; ids BF0001-BF0008 in `runs/profit/registry.csv`), every row after costs, twice the costs beside it
1. T, trend, 47 markets: side = sign of the MOMENTUM SIGNAL; weight = side x 40% / volatility; mean over the markets
   that have a weight. (The published rule, the same as S2, on futures.)
2. C, commodity carry, 22 commodities: rank weights on the CARRY SIGNAL.
3. BM, commodity basis-momentum, 22 commodities: rank weights on the BASIS-MOMENTUM SIGNAL, held in the held contract.
   (The paper sorts into top four minus bottom four; rank weights are used so rows 2 to 4 differ only in the signal.)
4. M, commodity cross-sectional momentum, 22 commodities: rank weights on the MOMENTUM SIGNAL.
5. CA, carry timing, every market with a CARRY SIGNAL: side = sign of the CARRY SIGNAL; weight = side x 40% /
   volatility; mean over the markets with a weight. Printed with its beta to holding the same markets long.
6. TS = C + BM at equal risk (the commodity curve alone: what S2 and the paper test do not hold).
7. **BF = T + C + BM at equal risk. THE LEAD ROW.**
8. BFs, the small-account basket: T on SMALL (24), C and BM on SMALL's 12 commodities (at least 6 with a signal), at
   equal risk, at THREE times the costs (a micro contract costs about three times as much per dollar traded; the
   project's own figure from the paper test). Six times beside it.
Printed beside them (description, not counted): markets and days per sleeve, mean gross exposure and turnover, costs
a year, T's gross dollars by asset class, the correlation table of the sleeves, the correlation of each row with S2
and with P (`results/p1_daily.csv`) and the alpha t of BF against P and against S2, BF as a plain mean of sleeves
each divided by its whole-window standard deviation, dollars by year, the five extreme market-days set to zero, and
for BFs the number of micro contracts a market at $1,000 of daily risk on the last CHOOSE day.

## The screen's rule (written before the run)
The broad futures book is a LEAD if row 7 (BF) has t >= 2 (plain daily t; Newey-West 5 lags printed), is positive in
2010-13 alone and in 2019-22 alone, is positive over the whole window at twice the costs, AND row 6 (TS, the part
that is not trend) is positive in each period alone. Statistics are on daily returns (the day is the cluster);
dollars with one day's standard deviation = $1,000; drawdown in the same dollars. The counted bar (t 4.14) is
printed beside row 7.
A lead earns one thing: a message to the coordinator recommending (a) the exact Databento quote for daily bars and
definitions of these markets, to rebuild the rows on exchange data, and (b) one look at this lane's sealed years
with BF and its pass rule written first. It is not evidence of an edge. BFs is read only if BF is a lead: it then
says whether a small account can hold it.
Not a lead: the family is closed on free data ("no reason to pay", not "shown absent"). No other universe,
lookback, weighting, basket or window is then tried on these data.

## Power, honestly
Planning sizes after costs, at about half the published figures: T 0.4 (the post-2009 literature), C 0.3, BM 0.45,
pairwise correlation about 0.2. BF = (0.4 + 0.3 + 0.45) / sqrt(3 + 6 x 0.2) = 0.56. On 8.0 years t = 1.6, power
= Phi(1.6 - 2) = 34%. At the published sizes (T 0.5 after 2009, C 0.6, BM 0.9): 0.98, t 2.8, power 78%.
So this screen is UNDER the project's 50% line at the haircut size, as the map said (20 to 40%); it runs on the
coordinator's instruction, on free data, and a miss will not show the effects absent. The 8 rows add to the shared
count. TS alone: (0.3 + 0.45) / sqrt(2.4) = 0.48, t 1.4, power 27%.

## What could fool us
- The choosing years were kind to trend (2010, 2020-22), and that was known. T is expected to look like S2 (the
  correlation is printed); the lead rule therefore also asks the non-trend half to be positive in both periods.
- CA in rates and equity indices is close to holding them long in years when both rose; it is outside the basket
  and is printed with its beta for that reason.
- Costs are estimates; the source's prices are not settlement prices; one bad tick on a 40-times-levered two-year
  note can move a day. The five extreme days are printed set to zero.
- The universe keeps today's liquid markets (a small survivorship lean); weights have no cap, as published.
