# Profit lane, pre-registration CEF: closed-end fund discounts (written 2026-12-03, before any return of these rows was computed)

Brief (coordinator, 21:03 UTC): lane 5 of STRATEGY_MAP_2026-12-03.md. Buy wide-discount closed-end funds, discount
mean reversion, activist and tender events. Papers first, free data, choosing against sealed periods fixed here,
power line, realistic costs and liquidity for a small account, own id prefix in the registry (PC).

When this file was committed, what had been read: the papers below; from the data, only whether Yahoo answers for a
net asset value (NAV) symbol, row counts, first and last dates, the number of distributions and splits per file, and
fund names. No price, NAV, discount, return, mean, sign or t of any fund or row had been computed or printed.

## What the papers say (read today)
- Patro, Piccotti, Wu, "Exploiting Closed-End Fund Discounts" (J. Financial Research 2017; the authors' full working
  paper, CUNY copy, read today). 377 US funds, 1984-08 to 2011-12, monthly, CRSP prices (dead funds included) and
  Bloomberg NAVs. Their BENCHMARK, the rule of Thompson (1978) and Pontiff (1995): each month buy the fifth of funds at
  the widest discount, sell the fifth at the highest premium. 14.9% a year before costs, Sharpe 1.52; turnover 2.3
  times a year. The long fifth alone beats the stock market by 9.3% a year; the short fifth is not different from
  zero. Their regression model on each fund's own discount history: 17.3 to 18.2%, Sharpe 1.9, before costs, with
  turnover 2.9 to 5.8 times. Half-life of a discount 7.7 months. Median bid-ask spread 0.68%, about 2% a year at
  their turnover. Second half of the sample 17.5% against 18.8% in the first. No momentum in fund returns.
  They form the signal and trade at the SAME month-end close, so part of the figure is bid-ask bounce.
- Flynn, "Noise-trader risk: does it deter arbitrage, and is it priced?" (Vassar working paper 69): the excess return
  grows with the size of the mispricing, and so do spreads and volume. The wide-discount funds are the costly ones.
- Pontiff (1996), "Costly arbitrage" (abstract): discounts are widest where the portfolio is hard to replicate, the
  payout is small and the fund is small. The hedge is imperfect by nature.
- Bradley, Brav, Goldstein, Jiang, "Activist arbitrage" (J. Financial Economics 2010; abstract and summaries):
  open-ending attempts cut the discount of targeted funds by about half (10 points); the wider the discount, the more
  likely the attack. Activity peaked in 1999 and 2002.
- After the papers' sample: no study of 2012 on that nets out costs was found today (two searches). The live
  products that select funds by discount (an index fund of 30 high-yield, wide-discount funds since 2012; a
  discount-focused mutual fund since 2012) are not reported as beating a plain closed-end fund index; not verified.
  So the planning size below is half the published figure before costs, as this lane's own replications came in.

## Data (all free; `cef_data.py`)
Yahoo's chart endpoint. A fund with ticker ABC has its daily NAV under XABCX. The list of funds is every US-listed
ticker (Nasdaq screener file, 7,339 names) for which Yahoo has that NAV symbol and the two names match (a second
pass rescues renamed funds by co-movement). CEFConnect and the Nasdaq fund directory refuse automated requests and
were left alone. Nothing is bought.

THE LIMIT OF THIS DATA: only funds listed today are in it. A fund that was merged, liquidated or opened before
today is missing. Which way that leans is not known: a wide-discount fund that was liquidated or opened at NAV paid
its holders the discount (missing it works against the rule); a fund that collapsed is missing too (works for it).
Every result of this file is therefore an EXPLORATORY SCREEN ON SURVIVORS and is labelled so; the count of funds per
year is printed beside the Investment Company Institute's count of listed funds.

## Periods (the lane's seal)
CHOOSE: start..2013-12-31 and 2019-01-01..2022-12-31. SEALED: 2014-18 and 2023 on. A price, NAV or discount of a
sealed date may be read as an input for a position held on a CHOOSE date; no return dated in a sealed year is
printed, saved or scored (`daily_data.guard`). Start = the first month-end on or after 2003-02-28 at which at least
100 funds are eligible (the four oldest hedge funds then have their 126 days; fixed by this rule, not by a result).
Three sub-periods are reported: before 2010, 2010-13, 2019-22.

## Definitions (fixed)
- As-traded price and NAV: Yahoo's close with its own split adjustment taken back out, each file by its own splits
  (Yahoo books rights offerings as small splits, in the price file only). Discount d = price / NAV - 1.
- Bad print: a close (price or NAV) that differs from the close before AND the close after by more than 40%, in the
  same direction, is removed. A day with no price earns nothing; the next price carries both days.
- Total return of a fund: Yahoo's dividend-adjusted close. Total return of its NAV (for the hedge only): NAV change
  plus the price file's distribution on its ex-day over yesterday's NAV.
- Rebalance once a month. SIGNAL DAY s = the second-to-last trading day of the month; TRADE at the close of the last
  trading day (one day later, so that a low closing print cannot both make the signal and be the entry price).
  Returns count from the next day. Weights are set at the trade and then drift (bought and held for the month).
- Eligible on s: a price and a NAV on s; at least 252 earlier days with both (the first year after the offering is
  out); d between -50% and +50%; price at least $2; median daily dollar volume of the previous 63 days at least
  $200,000 (a $5,000 order is then at most 2.5% of a day).
- Signals: L = -d (the level; the papers' benchmark). Z = -(d - mean) / standard deviation of the fund's own d over
  the previous 252 trading days (at least 200), the "against its own history" rule. C = the mean of the two
  cross-sectional percentile ranks of L and Z among eligible funds. Higher = cheaper.
- Fifths: eligible funds sorted on the signal; Q5 = cheapest fifth, Q1 = richest fifth; equal weights.
- Costs a side: 30 bp of the traded value when the fund's 63-day median dollar volume is $1 million or more, 60 bp
  below (commission included). Charged on every change of weight at a rebalance, drift included, and on the full
  entry at the start of each CHOOSE period. Short fund legs pay 3% a year to borrow. Twice the costs = all doubled.
  Printed beside (description): the median fund's spread estimated from daily high, low and close (Abdi and Ranaldo
  2017) by sub-period, to check the 30 / 60 bp against the bars.
- Hedge: six liquid ETFs, SPY, EFA, IEF, LQD, HYG, MUB, each used once it has 126 days of history on s. Betas =
  least squares of the daily NAV total return of the funds about to be held (equal weights) on the ETFs' daily
  returns, both in excess of bills, over the 126 trading days ending on s. Held for the month. Hedged excess return
  = fund portfolio return - bills - sum of beta x (ETF return - bills) - costs. Hedge costs: 2 bp a side on each
  change of beta, 0.5% a year on the short value.
- Statistics: daily, after costs; plain t and Newey-West (5 lags) t; dollars with one day's standard deviation =
  $1,000; worst drawdown at that size. Beside the judged row: the long capital that size needs, and the same result
  as percent a year on the long capital (what a $25,000 account would make).

## Rows (all counted; ids PC0001-PC0012; scored once by `portfolio_cef.py`)
1. L: Q5 minus Q1, BEFORE costs. Replication of the papers' benchmark (they report Sharpe 1.52).
2. L: Q5 minus Q1 after costs and borrow.
3. L: Q5 hedged, after costs.
4. Z: Q5 minus Q1 after costs and borrow.
5. Z: Q5 hedged, after costs.
6. C: Q5 minus Q1 after costs and borrow.
7. **C: Q5 hedged, after costs. THE JUDGED ROW**, with twice the costs beside it.
8. C: Q5 minus all eligible funds at equal weight, after Q5's costs (what choosing the cheap funds adds for someone
   who holds closed-end funds anyway).
9. Control: C, Q1 (the richest fifth) hedged, after costs.
10. Control: all eligible funds at equal weight, hedged, after costs.
11. C: the 20 cheapest funds hedged, after costs (the size a small account can hold).
12. C: Q5 unhedged, in excess of bills, after costs (a long-only holder; mostly the market).
Rows 2, 4, 6 need fund shorts that a small account often cannot borrow; they test the signal, not a tradable book.
Printed beside (description, not rows): number of funds and of eligible funds by year; the mean change of d over the
next month by fifth; turnover; the betas; rows 3, 5, 7 by sub-period and by year; the correlation of row 7 with P.

## Power line (before building)
Years: about 2003 to 2013 plus 2019-22, 14 to 15 years, about 3,600 days. t = Sharpe x sqrt(years).
- Rows 1, 2 (long-short): published 1.52 before costs and with the same-close bounce; planned at half, 0.75 before
  and about 0.5 after costs: t 1.9 to 2.9, power 46% to 81%.
- Row 7 (judged): published long side +9.3% a year over the market; planned at half, about 4.5%, less about 1.5% of
  costs, on a hedged volatility of 6 to 8%: Sharpe 0.4 to 0.5, t 1.5 to 1.9, POWER 31% to 46%; 60% if the true
  figure is 0.6. That is below the 50% line at the planned size and at it only if the hedge is tight. Built anyway:
  the data is free, the family was never touched here, and the brief asks for it. A miss is therefore weak evidence.

## The written rules (before the run)
- "Signal replicates" if row 1 has t >= 2. If it does not, the data or the dating differs from the papers' and the
  rest is read with that in mind.
- Row 7 PASSES if all hold: (a) t >= 2 (plain daily t on the whole CHOOSE window); (b) positive in each of the three
  sub-periods alone; (c) positive at twice the costs; (d) the intercept of row 7 on the six ETFs' excess returns of
  the same day and the day before is positive with a Newey-West t of at least 2 (the profit is not leftover market
  exposure); (e) row 7's mean is above row 9's (cheap beats rich under the same hedge).
- What a pass earns: a message to the coordinator asking for this family's own look at 2014-18 (these funds' sealed
  years have never been read) and, because of the survivor limit, a forward paper test. It is not a claim of profit.
  The counted bar (t 4.14) is printed beside row 7. No row here is a confirmatory row.
- A miss closes the simple discount rules on free data. Nothing is re-tuned on the seen years.

## Not built, and why
- Activist and tender events: no free event list answers from the cloud (the filings are on SEC EDGAR, which
  refuses requests without a declared contact). The paper's evidence is 1988-2003. Left for a lane with EDGAR access.
- The papers' per-fund regression models: more turnover for 2 to 3 points before costs; the authors doubt it
  survives costs. Z and C are the simple form of the same idea.
- Funds without a three-letter ticker whose NAV symbol does not follow the pattern: not in the list (coverage, not
  a selection on results).
