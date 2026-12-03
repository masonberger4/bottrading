# Profit lane, Kalshi priced by a forecast model, pre-registration KM1: daily city high temperature
(written 2026-12-03, before any Kalshi price or result was read)

Thread "Price Kalshi contracts with forecast models" (lane 1 of `strategy_map_round2_2026-12-03.md`, family 1).
Brief: price Kalshi's daily city high-temperature contracts with a free forecast archive and trade where the model
and the traded price differ by more than fee plus a margin, as a taker and as a resting order. No account, no
orders: public data only. Registry ids for this lane: prefix KM. Index and coin ranges get their own file (KM2).

When this file was committed, what had been read: the Kalshi series list (names, fee type, source of settlement;
no prices), the favorites lane's pre-registration and code (PR #360), and WEATHER data to 2025-12-31: the forecasts
as issued and the NWS climate reports for eight stations. No Kalshi trade, price, market record or result was in
this container; the tape was still downloading in the other thread. No return, win rate, sign or t of any row
below had been computed.

## 1. What is being tested
Kalshi lists, for each city and day, about six contracts that split the day's high into ranges (two open-ended
ends and 2-degree ranges between). They pay $1 if the high in the NWS daily climate report falls in the range.
Published: takers on Kalshi lose on average and buyers of cheap contracts lose most (Burgi, Deng, Whelan); weather
has a calibration gap of about 1 point (Bartlett, O'Hara). No independent study of a model edge exists. The
question here: does a public forecast, turned into a probability for each range, beat the traded price by more
than the fee, DAY-AHEAD (before any temperature of the day itself has been observed)?

## 2. Periods (same split as the favorites lane, approved by the coordinator)
- CHOOSING: markets whose climate day is on or before 2025-12-30 and that closed before 2026-01-01 UTC. Two halves,
  each must be positive alone for a lead: A = climate days to 2024-12-31, B = 2025-01-01..2025-12-30.
- SEALED: 2026 on. No forecast, climate report, trade or result dated 2026 is loaded (`wx_data.LAST`,
  `wx_model.guidance`, and the tape itself holds nothing from 2026).
- These markets have no years spent anywhere else in the project. The favorites lane's row for weather uses the
  same markets as a maker on favorites; this lane's rows are separate and counted separately.

## 3. Universe
Daily high-temperature series for eight US cities, old and new tickers of the same contract, settled on the NWS
climate report of one station (the station the series record or the old contract names):
New York (KNYC, Central Park), Chicago (KMDW), Miami (KMIA), Austin (KAUS), Denver (KDEN), Philadelphia (KPHL),
Los Angeles (KLAX), Houston (KHOU). A series is in if its ticker is HIGH or KXHIGH plus NY, CHI, MIA, AUS, DEN,
PHIL, LAX, HOU, or one of KXDENHIGH, KXPHILHIGH, KXHOUHIGH, KXHIGHOU. Not in: other cities (no station named in
the record read today; mostly listed in 2026), hourly and directional temperature series, low temperature, rain,
snow, the national high. Block trades are dropped.
A market's range is read from its record (subtitle, else strike type with floor and cap): whole degrees lo..hi,
open at one end for the two end contracts. A market whose range cannot be read, or whose subtitle and strikes
disagree, is dropped and counted. The climate day is the date in the event ticker.
The result used for profit is KALSHI'S OWN result of each market, never the climate report read here. (Printed as
description: how often the two agree.)

## 4. The model (frozen in `wx_model.py` at this commit; weather data only)
- Point forecast: the National Blend of Models station text (NBS) as archived by the Iowa Environmental Mesonet,
  runs of 07, 13, 19 UTC on the day before and 01 UTC on the day. A run's forecast high is the larger of its
  stated daytime maximum and its 3-hourly temperatures inside the climate day (midnight to midnight local standard
  time), so a high at midnight is seen. A run is usable from 3 hours after its run time and only if issued before
  the climate day begins. (NWS notices say these four cycles go out later than the other hours; the exact minutes
  were not confirmed, so 3 hours is a cautious round figure. A stale forecast can only hurt us.)
- Distribution: reported high = forecast + error, error Student-t with 8 degrees of freedom, no bias term, spread
  = root mean square error of the same city and run hour over the trailing 365 days ending at D-2 (the report for
  D-1 is not final while D trades), times the square root of (this run's own spread figure / its trailing mean).
  At least 45 past errors or no trade. Reports are whole degrees: P(lo..hi) = F(hi + 0.5) - F(lo - 0.5).
- How it was chosen: on the weather score alone (mean log probability of the reported degree, New York, Chicago,
  Miami, 2021-10..2025): the blend alone over GFS, NAM or an average of the three (average miss 1.83 F against
  2.32, 2.65, 2.00 in New York); no bias term (it raised the error); 365 days over 90 and 180; t(8) over normal,
  t(5), t(12); power 0.5 over 0 and 1. Its central 50 / 80 / 90 / 98% ranges held the report 48 / 81 / 92 / 98%
  of the time. That choice used the same years the trades are scored on, but only weather: it makes the model a
  better forecaster, it cannot have been fitted to prices. Nothing in the model changes after this commit.
- The model knows nothing the market does not. Traders also see the European model, the hourly rapid-refresh
  models and the forecasters' own numbers. The honest prior is that the price is the better forecast.

## 5. When we may trade
For the market of climate day D: from the later of the market's opening and 10:00 UTC of D-1 (first usable run)
to the start of the climate day (midnight local standard time, 05:00 to 08:00 UTC of D). Nothing is entered once
the day has begun, because from then the price follows the thermometer, which this model does not read. At a
trade at time t the model uses the latest run usable at t.

## 6. The two ways to trade (same model, same window)
Prices from the tape: a trade where the taker bought YES at y shows YES was on offer at y; a trade where the
taker bought NO shows NO was on offer at 1 - y. q = the model's probability of the side in question.

- A, TAKER (THE LEAD). At the first trade in the window where the taker bought side s at price p with
  q_s - p - fee(p) >= m and 0.05 <= p <= 0.95, we buy side s at p alongside. One position per market, held to
  settlement. Margin m = 0.05 (5 cents after the fee). Fee: 0.07 x p x (1-p) a contract, rounded UP to a cent
  on the whole order (order = that day's equal share of $1,000), charged in every year.
  Stress (row 2): the same positions paying one cent more.
- B, RESTING ORDER. From each usable run until the next (and until the window ends) we rest a bid on BOTH sides
  of every market at b_s = q_s - m, rounded down to a cent, if 0.05 <= b_s <= 0.95. Margin m = 0.03. Each side of
  a market is filled at most once and not quoted again.
  - X, traded through (the hard case, the one the tape guarantees): filled only when a taker SELLS our side at a
    price strictly below our bid while it rests. Every such fill is followed at once by a worse price.
  - T, touch (front of the queue, the easy case): filled when a taker sells our side at our bid or lower.
  Fee: none (the series are typed `quadratic`, no maker fee). Printed beside: the same with the taker fee
  charged, which also covers a bid that would have crossed the offer when posted.

Net return of a position per dollar paid: r = (payoff - cost - fee) / cost.

## 7. Statistics
- Unit: one position. Lead statistic: mean of r, equal weight, standard error clustered by CLIMATE DAY (all
  cities and ranges of one day share the weather), t = mean / se. Printed beside: positions, days, win rate
  against average price paid, cents a contract, average q - p at entry, t clustered by city-month.
- Dollars: each climate day risks $1,000, split equally over that day's positions; from the daily series: dollars
  a year, total, worst drawdown, yearly Sharpe (365 days), t.
- Capacity (description): contracts in the trade that set each entry, share of positions where that covers our
  order at $1,000 a day and at $100 a day, positions a day.
- The loop's counted bar (t 4.14 at ledger N 1,422) is printed beside the lead rows.

## 8. Rows (all counted; ids KM0001 onward, in this order)
Taker, band 0.05-0.95:
1. A, m 0.05 (THE LEAD ROW). 2. Row 1 paying one cent more. 3. m 0.03. 4. m 0.08. 5. m 0.12.
6. Row 1, YES bought only. 7. Row 1, NO bought only. 8. m 0.05, band 0.02-0.98.
Resting order, band 0.05-0.95:
9. B-X, m 0.03 (THE SECOND LEAD ROW). 10. B-T, m 0.03. 11. B-X, m 0.05. 12. B-T, m 0.05. 13. B-X, m 0.08.
14. Row 9, YES bids only. 15. Row 9, NO bids only.
Printed beside the rows as description, never rows and never carried into a look: by city, by year, half A
against half B, by run hour, by price bucket; whether the model adds to the price (result regressed on the first
traded price in the window and on the model's q, clustered by day); the tape's own taker return in the window.

## 9. The rule for a verdict (written before the run)
- LEAD: row 1 has t >= 2 by climate day, is positive in half A and in half B, and row 2 (one cent worse) is still
  positive. Or: row 9 has t >= 2.5 (the second try), is positive in both halves and stays positive with the taker
  fee charged. A lead earns a message to the coordinator, who decides on a 2026 look; the rule carried is the
  row as written.
- QUEUE-DEPENDENT: neither, but row 10 (touch) has t >= 2.5, positive in both halves. Not a lead: the edge would
  belong to whoever is first in the queue, and only a forward paper test that records the live book can say.
- CLOSED: none of these. No other margin, band, window, city set or error model is tried on these years.

## 10. Power, honestly
A position bought near 50 cents has a return standard deviation of about 1 per dollar; near 20 or 80 cents about
2 or 0.5. If the model were right about its 5-cent margin, each independent position would add about 0.1 to t and
400 would clear t 2: power is not the limit. If the true edge is 1 cent a contract (2% of the stake at 50 cents),
t 2 needs about 10,000 independent positions; the strategy map's planning line (about 1,000 days, 5 independent
bets a day) gives t 1.4 and 27% power at 1 cent, t 2.8 and 79% at 2 cents. Positions inside a day are not
independent (one forecast miss moves every range of a city), which the day clustering charges for. Position
counts are added to the note before any return is read.

## 11. Order of work
1. This file and the model are pushed (git add -f; git show --stat checked).
2. When the tape arrives: read market records WITHOUT their result fields, build positions, print counts.
3. Dry run of the whole scorer on outcomes drawn at random from the traded price (the null: every row should
   lose about the fee).
4. THE RUN, once: join Kalshi's results, write the rows, the registry and the note.

## 12. Counts
Up to 15 scored rows in `runs/profit/registry.csv` with ids KM0001-KM0015 (own prefix; the shared count rises by
the rows actually scored, reported to the coordinator). No confirmatory slot and no look is used. Ledger N
unchanged.
