# Profit lane, pre-registration DV1: dividend calendar price pressure in single stocks (written 2026-12-04, before any return of these rows was computed)

Brief (coordinator, 2026-12-04 01:46 UTC): write a third strategy map and start testing its top family. The map is
STRATEGY_MAP_ROUND3_2026-12-04.md; its first family is this one. Why first: the trade is close to close in liquid
stocks through market-on-close orders (no commission at Schwab, no spread), the published effect is tens of basis
points on one day, there are thousands of events a year, the data is in the shared folder, and the paper's sample
ends in 2009, so even the choosing window is after the sample and after publication.

When this file was committed, what had been read: the papers below; from the data, only the column names of the
Alpaca daily file, the count of symbols per year in it, and the dividend calendar's fields on two test dates. No
price change, return, mean, sign or t of any stock, day or row had been computed or printed by this lane. (The
opening breakout lane, PREREG_O1.md, reads the same daily file for its intraday rule; the earnings, insider and
reversal lanes used Yahoo files of other years. None sorted on dividend dates.)

## What the papers say
- Berkman, Koch, "DRIPs and the Dividend Pay Date Effect" (JFQA 52(4), 2017; the 2013 draft read today, pages 1-12).
  All dividend-paying common stocks 1975-2009, focus 1996-2009. On the day a dividend is PAID there is a positive
  abnormal return that is completely reversed over the following days. It is concentrated in high-yield stocks with
  company reinvestment plans (DRIPs) and has become stronger since the 1970s. Buying at the close of day -1 and
  selling at the close of day 0 (the pay date) earned +31 bp abnormal a day for all DRIP stocks, +58 bp for
  high-yield DRIP stocks and +92 bp for high-yield DRIP stocks that are hard to arbitrage, positive in at least 50
  of 56 quarters; 7 to 30 bp a day after subtracting the closing spread. Stocks WITHOUT a company plan show a
  smaller spike (a cumulative 37 bp by day +1 in the hard-to-arbitrage high-yield group), which the authors put down
  to brokers reinvesting for their clients. DRIP firms are large, with low spreads.
- Ogden (1994): +7 bp on the pay date, 20 bp over the next three days, all stocks, no reversal found.
- Hartzmark, Solomon, "The Dividend Month Premium" (JFE 2013; secondary summary): +37 to 53 bp in months with a
  predicted dividend, 1927-2009, attributed to buying pressure before the ex-day. A German replication (Journal of
  Asset Management 2021, abstract) reports +1.79% over the 45 days before the ex-date, also after 2013.
- Henry, Koski (J. Finance 2017, abstract): the ex-day price drop is less than the dividend (institutional trades
  1999-2008); capture is profitable only with execution skill.
- No US test after 2009 was found. What has changed since: every retail broker reinvests dividends automatically
  (larger flow), and the paper is public (short sellers were already active in its sample).
- We have no list of company DRIPs. This lane tests ALL dividend payers and a high-yield group, so the paper's
  non-DRIP figure is the closer guide: plan on 8 to 15 bp before costs on the pay date for the high-yield group.

## Data (free; nothing bought)
- Prices: /mnt/project-files/mentorship/data/alpaca_sip/daily_raw_2016_2021.parquet (the opening breakout lane's
  download: raw daily bars 2016-01-04..2021-12-31 of every ticker that traded, dead names included, with the
  split-adjusted close). Loader `sip_data.load_daily`.
- Dividends: the Nasdaq dividend calendar, one request per weekday (`dv_data.py`, saved to
  /mnt/project-files/mentorship/data/nasdaq_dividends/): symbol, name, ex-date, pay date, record date, announcement
  date, cash amount. Asked only for ex-dates 2016-01-01..2021-12-31.
- LIMITS, printed with the result: the calendar may list only names that exist today (to be counted before the run:
  calendar symbols with no bar, and the share of calendar symbols that are inactive in Alpaca's asset list). The
  statistic is one day's return against other dividend payers on the same day, so a missing dead name removes an
  event but does not push the mean one way. Dividend dates are as the calendar shows them today (a later correction
  by the company would be in them).

## Periods (the lane's seal)
- CHOOSE: trade days 2016-01-01..2021-12-31 (6.0 years). SEALED, this lane's own window: 2022-01-01 onward. No
  dividend with an ex-date after 2021-12-31 is requested, and no return dated 2022 on exists in the price file.
  A look at the sealed window would need a new price and calendar download and the coordinator's ruling.
- Sub-periods reported: 2016-17, 2018-19, 2020-21.

## Definitions (fixed)
- Trading days: the dates with at least 3,000 symbols in the price file.
- Return of a stock on day d: split-adjusted close of d over the split-adjusted close of the trading day before,
  minus 1. A stock-day with a missing bar on either day, or an absolute return above 50%, is dropped.
- UNIVERSE S (common stocks): calendar rows whose name contains "Common Stock", "Common Shares" or "Ordinary Shares"
  and none of "Fund", "ETF", "Trust Preferred", "Portfolio", "Municipal", "Depositary". (Closed-end funds, ETFs,
  preferreds and ADRs are out: their prices are held by arbitrage or their dividends differ.)
- A dividend EVENT: a calendar row of universe S with a cash amount above zero, an ex-date and a pay date, pay date
  after the ex-date. Day 0 = the first trading day on or after the pay date. EX = the first trading day on or after
  the ex-date. Day 0 must be at least 2 trading days after EX (no ex-day inside the pay-date hold). Duplicate rows
  (same symbol and ex-date) count once, with the amounts added.
- Signal day s = the second trading day before the first return day of the row (the order for the entry close is
  placed on the day before entry, with what is known at the close of s). For the pay-date rows the entry is the
  close of day -1 and s = day -2.
- Eligible on s: a close on s of at least $5; median daily dollar volume (close x volume) over the 63 trading days
  ending on s, at least 40 of them present, of at least $5 million (a $5,000 order is at most 0.1% of a day).
  LIQUID tier: at least $20 million.
- YIELD of the event = amount / close on s. Events with a yield above 5% are dropped (special dividends trade with
  due bills). ALL = yield at least 0.1%. HIGH = yield at least 0.5% (2% a year for a quarterly payer). LOW = 0.1% to
  under 0.5%. Fixed here, not from the data.
- CONTROL on day d: the equal-weighted return of every universe S symbol with a dividend in the calendar that is
  eligible on the second trading day before d (same price and volume floors) and is not, on d, inside its own
  days 0..+5 of a pay date or days EX-5..EX of an ex-date. ALL-STOCK control (row 11): every symbol in the price
  file passing the same floors.
- EXCESS of a basket on d = the equal-weighted return of its events on d minus the control's return on d. A day
  with fewer than 5 events in the basket is flat (zero) and is counted as a day.
- Costs: a market-on-close order at Schwab pays no commission and no spread. Charged anyway: 3 bp of the traded
  value a side (6 bp a round trip) for impact and regulatory fees on sales. Twice the costs = 6 bp a side. The
  control is a benchmark and pays nothing.
- Statistics: on the daily series of the basket's excess over all CHOOSE trading days: mean, annualised Sharpe,
  plain t, Newey-West t (5 lags), the share of positive days among days with a basket, and the pooled event mean.
  Dollars at one day's standard deviation = $1,000, and per $10,000 put into each day's basket.

## Rows (all counted; ids DV0001-DV0012; scored once by `portfolio_dv1.py`)
1. PAY ALL: bought at the close of day -1, sold at the close of day 0. Excess, before costs. Replication.
2. PAY HIGH, before costs.
3. **PAY HIGH, after costs. THE JUDGED ROW** (long only, no margin, a cash account can do it), twice the costs
   beside it.
4. PAY HIGH, LIQUID tier only, after costs.
5. PAY HIGH, days +1..+5 held as one position (bought at the close of day 0, sold at the close of day +5), excess
   before costs. The paper says this is negative and offsets row 2. A mechanism check, not a trade.
6. PAY HIGH, the night only (close of day -1 to the open of day 0), excess over the control's night, before costs.
7. PAY HIGH, the day only (open of day 0 to its close), excess over the control's day, before costs.
8. EX RUN-UP HIGH: bought at the close of EX-5, sold at the close of EX-1 (four return days, no dividend inside),
   excess after costs. s = EX-6. The event must have been announced on or before s.
9. EX DAY HIGH: bought at the close of EX-1, sold at the close of EX; the return includes the dividend
   (amount / close of EX-1); excess after costs. s = EX-2, announced on or before s.
10. PLACEBO: row 2 with day 0 moved 10 trading days later. Excess before costs. Should be zero.
11. PAY HIGH after costs against the ALL-STOCK control.
12. PAY LOW, before costs (the paper: the effect rises with the yield).
Printed beside (counts, not rows): events and symbols per year by tier, calendar symbols without a bar, median
basket size, the share of events with a pay date on the 1st or 15th.

## Power line (before building)
About 12,000 common-stock dividends a year in the US; after the floors perhaps 4,000 to 6,000 HIGH events a year,
so 15 to 25 names on a typical day and about 1,500 trade days. One event's excess has a spread of about 1.2% a day;
a 20-name basket against the control about 0.35% (sector tilt included). The standard error of the daily mean on
1,500 days is then about 0.9 bp.
- At the plan size for stocks without a company plan, 10 bp before costs (4 bp after): t about 4.4, power above 95%.
- At 8 bp before costs (2 bp after): t about 2.2, power about 58%. Below 7 bp before costs the judged row cannot
  pass, by construction of the cost.
- Above the 50% line down to a quarter of the paper's DRIP figure. A miss therefore means the pay-date effect is
  under about 8 bp in tradable names in 2016-21, which closes it.

## The written rules (before the run)
- "The effect replicates" if row 2 has a Newey-West t of at least 2.
- Row 3 PASSES if all hold: (a) Newey-West t >= 2; (b) positive mean in each of the three sub-periods; (c) positive
  mean at twice the costs; (d) the placebo, row 10, has |t| < 2 and a mean below row 2's; (e) row 4 (LIQUID) has a
  positive mean after costs; (f) row 11 (the other control) has a positive mean.
- What a pass earns: a message to the coordinator asking for this lane's own look at 2022 on (a look at a lane's
  own window, not one of the five; it needs daily bars and the calendar for 2022-26), the frozen row 3 only, and a
  forward paper book. Nothing is traded before that. It is not a claim of profit. The counted bar (t 4.14) is
  printed beside row 3. No row here is a confirmatory row.
- Rows 8 and 9 are reported; if either has a Newey-West t >= 2 after costs it is named as a candidate for the same
  look, not as a pass.
- A miss closes the pay-date rule on free data. Nothing is re-tuned on the seen years (no other entry or exit day,
  yield line, liquidity floor or universe).
- Before the one real run: `portfolio_dv1.py --dry` on random returns (plumbing), and a test that a planted +20 bp
  on day 0 is recovered and that the placebo is not.

## Not built, and why
- A company DRIP list (the paper's main sort): no free history found; brokers now reinvest for every stock.
- The dividend month premium as a monthly sort: row 8 is its tradable core (the days before the ex-date).
- Shorting the reversal (row 5 as a trade): borrow, and not possible in the Roth.
- ETFs and closed-end funds on their pay dates: arbitrage holds ETF prices; closed-end funds cost 10 to 30 bp a side.

## Addendum 1 (2026-12-04, after the calendar download, before any return was computed)
What the download showed (counts only; still no price change, return, mean, sign or t computed or printed):
- The Nasdaq calendar holds only securities LISTED ON NASDAQ, and only names that exist today: 23,453 rows, 1,123
  symbols for 2016-21; 12,044 rows and 632 symbols pass the universe S name test, 630 of them active today. Its own
  history page says "Dividend History for Non-Nasdaq symbols is not available". The NYSE payers are missing.
- SECOND SOURCE, free, for the rest: the dividend tables at digrin.com (robots.txt allows the stock pages; one
  request per symbol, 4 at a time): ex-dividend date, payable date, cash amount. Only these three fields, only for
  ex-dates 2016-01-01..2021-12-31 and only amounts in USD, are parsed and kept. The pages also show prices and later
  years; those columns and rows are not parsed, and the raw pages are never saved.
- Symbols asked: the 2,518 symbols that are eligible on at least one day of the panel (price and volume floors) and
  whose name in the Nasdaq screener file (nasdaq_screener/sectors_2026-12-03.csv, the stocks listed today on
  NYSE, AMEX and Nasdaq) passes the universe S name test. The name of an event is the calendar's name, else the
  screener's.
- Where both sources have the same symbol and ex-date the Nasdaq calendar row is used. Digrin rows carry no
  announcement date, so they do not enter rows 8 and 9 (which need one); every other row uses both sources.
- CHECK BEFORE THE RUN (dates only): on the events both sources have, the share whose pay dates agree. If it is
  under 95%, Digrin is not used and the run is on the Nasdaq-listed names alone.
- LIMIT, stronger than written above: both sources list only names that exist today, so every result is on
  SURVIVORS, although the price file itself has the dead names. The statistic is a one-day excess over other payers
  on the same day, which survival does not obviously push one way; it is labelled on every row.
- The power line is redone from the event and basket-day counts of the dry run (random returns), printed in
  results/dv1_power.txt before the real run. The pass rule is unchanged.

## Addendum 2 (2026-12-04, after the second download, before any return was computed)
Dates and amounts only were compared (no price change, return, mean, sign or t):
- Second source: 27,216 rows on 1,300 of the 2,518 symbols asked. Cross-check on the 351 symbols both sources
  have: 6,886 events match on the ex-date and 99.8% of them have the same pay date, so the second source IS used.
- 16% of the matched amounts differ, by split ratios (AAPL 2016: $0.57 in the calendar, $0.1425 in the second
  source): the second source's amounts are split-adjusted to today. For its events the yield is therefore the
  amount over the SPLIT-ADJUSTED close on s (the same ratio as the amount as paid over the raw close); calendar
  events keep the raw close. Nothing else changes.
