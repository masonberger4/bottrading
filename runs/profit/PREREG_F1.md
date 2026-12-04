# Profit lane, pre-registration F1: ETF flow reversal on tight-spread ETFs (written 2026-12-03, before any return of these rows was computed)

Brief (coordinator, 22:24 UTC): lane 3 of the round 2 strategy map. Brown, Davies, Ringgenberg (2021): short the ETFs
with the largest inflows, hold those with the largest outflows; only ETFs with spreads under 5 bp. Shares outstanding
from issuer files, coverage counted first. Costs from Alpaca quotes through the opening-breakout thread (the key is
not copied). Choose 2010-13 + 2019-22 or a pre-registered split, sealed years untouched. Own id prefix (FL).

When this file was committed, what had been read: the paper's working draft (below); from the data, only file
layouts, row counts, first and last dates, share counts, the number of funds, eligible funds, splits and bad prints
(`portfolio_f1.py --count`), the one-day share-count ratio at the split dates of six funds (with a yes or no on
whether the NAV offset it; no NAV figure), and, by accident while checking file layouts, five recent NAV lines of SSO and one of
BETE (December 2026) and one iShares list entry's performance fields (MCHI). No return, mean, sign or t of any row,
leg or flow sort had been computed or printed.

## What the paper says (working draft of 2018 read today in full for method; published abstract for the size)
- Brown, Davies, Ringgenberg, "ETF Arbitrage, Non-Fundamental Demand, and Return Predictability" (Review of Finance
  25(4), 2021). Bloomberg daily shares outstanding, 2007-2016, 1,707 ETFs, kept when assets are at least $50 million.
  ETFArb = percentage change of shares outstanding over a MONTH (they avoid shorter spans: some funds book creations
  a day late). Each month sort into tenths; next month's return of the most redeemed tenth minus the most created
  tenth: 0.83% to 1.99% a month (equal weights larger and firmer, t 3.2 to 4.0; value weights t 2.0 to 2.2).
  Published abstract: 1.1% to 2.0% a month. 2007-11: 26.1% a year; 2012-16: 18.7%.
- THE PART THAT MATTERS HERE: "our results are largely driven by levered and inverse ETFs". Among unlevered funds the
  created tenth trails the redeemed tenth by about 19 bp a month (2.3% a year), smaller and less firm. No cost is
  charged anywhere in the paper. No study after 2016 was found (round 2 map).
- So the map's planning figure for tight funds (Sharpe 0.4 to 0.6) was too high for ungeared funds; see the power line.

## Data (all free; `flow_data.py`)
- Shares outstanding and NAV, daily, from the issuers' own public files, no account: iShares (484 funds; each
  product page's fund download, tab Historical, from launch), SPDR (188 funds; navhist file, from 2003-12 or launch),
  ProShares (165 funds; one file, from launch; 119 of them geared: Ultra, UltraPro, Short, UltraShort).
  COUNTED BEFORE ANYTHING ELSE (`portfolio_f1.py --count`, no return read): all 837 files answered with no error.
  Funds with a share count: 247 in 2007, 335 in 2010, 424 in 2013, 544 in 2019, 606 in 2022. In the paper's sample
  ($50 million of assets): median month 178 (2007) to 325 (2013) and 430 to 499 (2019-22). Passing the tight-spread
  rule below: 63 to 87 funds a month in 2007-13 and 130 to 182 in 2019-22, of which 9 to 22 are geared. That is
  12 to 36 funds a side in fifths: enough to run, so the lane does not stop at the coverage step.
- The iShares and ProShares files are already restated for share splits (no jump at a split date); the SPDR file is
  as published (41 splits found by the rule below).
- Not covered: Vanguard (does not publish a daily share history), Invesco (QQQ), Schwab, Direxion, VanEck, First
  Trust and the rest. The three issuers hold most of the US funds that trade a cent wide, but not all.
- Prices, volumes, dividends, splits: Yahoo's chart endpoint (as in the closed-end fund lane).
- THE LIMIT OF THIS DATA: only funds listed today. A fund that was closed before today is missing. Funds that trade
  $25 million a day are rarely closed, so the lean is small for this universe, and it is stated with every result.

## Periods (the lane's seal)
CHOOSE: start..2013-12-31 and 2019-01-01..2022-12-31. SEALED: 2014-18 and 2023 on. A share count, NAV or price of a
sealed date may be read as an input for a position held on a CHOOSE date; no return dated in a sealed year is printed,
saved or scored (`daily_data.guard`). Start = the first month-end on or after 2007-01-31 (the paper's first year) at
which at least 50 funds are eligible. Sub-periods reported: before 2010, 2010-13, 2019-22.
By the count: the first such month-end is 2007-07-31; 125 scored months, about 10.4 years.

## Definitions (fixed)
- Share split: a one-day change of the share count of more than 20%, by a round ratio (1.5, 2, 2.5, 3, 4, 5, 6, 7,
  8, 10, 12, 15, 20, 25, 30, 40, 50 or one over these, within 1%), that the NAV per share offsets (assets unchanged
  within 10%). Taken out of the flow. Found inside the issuer's file, so both numbers carry the same date.
- Bad print: a share count (or a price) that differs from the value before AND after by more than 40% in the same
  direction is removed.
- Flow F of a period = the growth of the share count, splits out, from the previous signal day to this signal day.
- Timing: SIGNAL DAY s = the second-to-last trading day of the month; the share count dated s is on the issuer's
  site before the next close. TRADE at the close of the last trading day T. Returns count from the next day. Weights
  are equal at the trade and then drift for the month.
- Eligible on s (all from data dated s or earlier): a share count within the last 5 trading days at s and at the
  previous s; at least 126 earlier days with a share count; assets (shares x NAV) of at least $50 million (the
  paper's filter); and THE TIGHT-SPREAD RULE: as-traded close of at least $20 (one cent is then at most 5 bp) and a
  median daily dollar volume over the previous 63 days of at least $25 million. Quotes do not exist for us before
  2016, so the rule is written on price and volume and CHECKED against Alpaca's quotes in 2019-22 (below).
- The sort: eligible funds ordered by F; OUT = the fifth with the lowest F (most redeemed), IN = the fifth with the
  highest F (most created); ties by ticker. The book is long OUT, short IN, each side equal-weighted. Fifths, not
  the paper's tenths, because a tenth of this universe is under ten funds in the early years.
- Geared = a ProShares fund named Ultra, UltraPro, Short or UltraShort. iShares and SPDR have none.
- Costs: 2.5 bp a side of the traded value on every fund (half of a 5 bp spread, the widest the universe allows;
  no commission at today's brokers), charged on every change of weight at a rebalance, drift included, and on the
  full entry at the start of each CHOOSE period. Borrow on the short side: 0.5% a year for ungeared funds, 3% a year
  for geared funds. Twice the costs = spread and borrow doubled.
- The Alpaca check (description, through the opening-breakout thread, which holds the key): the quoted half-spread
  at 15:50 New York of each fund ever eligible in 2019-22, on a sample of days. Reading written now: if the median
  eligible fund's half-spread is above 2.5 bp, the cost above is too low and the result is restated at the measured
  cost; if a fund's own median spread is above 5 bp it is listed. It does not change the rows or the judged rule.
- Statistics: daily, after costs; plain t and Newey-West (5 lags) t; dollars with one day's standard deviation =
  $1,000; worst drawdown at that size; the capital on each side that size needs.

## Rows (all counted; ids FL0001-FL0009; scored once by `portfolio_f1.py`)
"Tight" = passes the tight-spread rule. "Paper's sample" = every fund with $50 million of assets and a price.
1. Paper's sample (any spread, geared included): redeemed TENTH minus created TENTH, monthly, BEFORE costs. The
   paper's own sort on these three issuers' funds: does the signal exist in this data at all?
2. Paper's sample, ungeared funds only: tenths, before costs (the paper: 2.3% a year).
3. Tight funds (geared included): OUT minus IN, fifths, monthly, BEFORE costs.
4. **Tight funds: OUT minus IN, fifths, monthly, after costs and borrow. THE JUDGED ROW**, twice the costs beside.
5. Tight ungeared funds only: OUT minus IN, fifths, after costs and borrow.
6. Tight geared funds only: redeemed third minus created third, after costs and borrow (flat in a month with under
   three funds a side).
7. Tight ungeared: OUT minus all tight ungeared funds at equal weight, after OUT's costs (what the tilt adds for
   someone who only holds).
8. Tight ungeared: all tight ungeared funds minus IN, after IN's costs and borrow (the short side alone).
9. Tight ungeared: OUT minus IN, WEEKLY (s = second-to-last trading day of the week, trade at the week's last
   close, one-week flow, one-week hold), after costs and borrow. The paper avoids short spans; the map asks for it.
Rows 1 and 2 hold funds that cost far more than 2.5 bp to trade; they test the signal, not a tradable book.
Printed beside (description, not rows): funds by year; turnover; the median flow of each leg; the share of geared
funds in each leg; rows by sub-period; the judged row by year in dollars; its correlation with P.

## Power line (before building)
2007-07..2013 plus 2019-22: 10.4 years. t = Sharpe x sqrt(years); power = Phi(t - 2).
- Row 1 (replication, before costs): published 10% to 24% a year, t 3.2 to 4.0 on ten years. Planned at half on
  about the same number of years: t about 1.6 to 2, power 35% to 50%.
- Row 4 (judged): the published size comes mostly from geared and small funds; the tight universe keeps 9 to 22
  geared funds and no small ones. Planned at a quarter to a half of the published low end, 3.5% to 6.5% a year
  after about 1.5% of costs and borrow, on a long-short volatility of 12% to 18% (geared funds on both sides):
  Sharpe 0.25 to 0.45, t 0.8 to 1.5, POWER 12% to 31%.
- Row 5 (ungeared): published 2.3% a year before costs; about 1.1% a year of costs at 90% monthly turnover of each
  side; on 6% to 8% volatility: Sharpe 0.15 to 0.2, t 0.5 to 0.7, power under 10%.
- Both are far below the 50% line. Built anyway because the data is free and in hand, the family was never touched
  here and the brief asks for it. A miss is weak evidence against the family; what this run CAN show is whether the
  published size is there before costs, after 2016, in funds a small account can trade for a cent.

## The written rules (before the run)
- "Signal replicates in the paper's sample" if row 1 has t >= 2. If it does not, either the effect has faded or
  these issuers' funds differ from the paper's 1,707, and the rest is read with that in mind.
- "Signal exists in tight funds before costs" if row 3 has t >= 2.
- Row 4 PASSES if all hold: (a) t >= 2 (plain daily t on the whole CHOOSE window); (b) positive in each sub-period
  that has at least 252 scored days; (c) positive at twice the costs; (d) the intercept of row 4 on the excess
  returns of SPY, EFA, IEF and GLD of the same day and the day before is positive with a Newey-West t of at least 2
  (the profit is not a standing market position); (e) row 5's mean is positive (it is not only a bet in geared
  funds, which a small account can rarely short).
- What a pass earns: a message to the coordinator asking for this lane's own look at 2014-18 (these rows' sealed
  years have never been read), and the Alpaca spread check must hold. It is not a claim of profit. The counted bar
  (t 4.14) is printed beside row 4. No row here is a confirmatory row.
- A miss closes monthly and weekly flow reversal on tight funds from these three issuers. Nothing is re-tuned on the
  seen years. A dry run on random returns comes before the one real run.

## Not built, and why
- Newly launched theme ETFs (the map's second half): they are small and wide for their first years, so none passes
  the tight-spread rule; a different universe and a different cost. Left for a lane of its own.
- The paper's stock-level rule (stocks bought by creations): needs holdings history; not free.
- Value weights: the paper finds them weaker, and a small account has no reason to hold SPY-sized weights.
