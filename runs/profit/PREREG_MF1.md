# Profit lane, pre-registration MF1: a trend rule on stale-priced bond mutual funds, traded at net asset value (written 2026-12-03, before any return of these rows was computed)

Brief (coordinator, 22:24 UTC): lane 2 of strategy_map_round2_2026-12-03.md. Trend on high-yield, bank-loan, muni and
emerging-debt mutual funds bought and sold at NAV; free Yahoo NAVs; the brokers' round-trip and hold rules as stated
variants (30, 60, 90 days), redemption fees, the pricing changes after 2003; it must add to S2; own id prefix (MF).

When this file was committed, what had been read: the sources below; from the data, only Yahoo's fund names, row
counts, first and last dates and the number of distributions and splits per file (`mf_data.py check`). No NAV, return,
mean, sign, autocorrelation or t of any fund, ETF or row had been computed or printed.

## What the sources say (and how much of each was read)
- Chalmers, Edelen, Kadlec (J. Finance 2001; the Wharton working paper 06-01 READ IN FULL today). 484 US equity, 139
  foreign equity and 295 BOND funds, 1998-02 to 2000-03. The 0.8% a trade is in foreign and small-cap equity funds,
  NOT bond funds: bond funds' daily autocorrelation is 11%, the same as the 5-year note future (12%); the trade
  triggered by the note future earns nothing significant in bond funds, and the yearly alphas for bonds are
  insignificant. One hint: bond fund returns stay predictable out to three days of lags. The round-2 map quoted the
  0.8% for this lane; that was wrong for bond funds as a whole. Trading limits in 1999 prospectuses: 45% of no-load bond
  funds limit round trips (mode 4 a year), 7% charge a fee (average 1.2%); "seldom enforced" under $1 million.
- Zitzewitz, "Who Cares About Shareholders?" (JLEO 2003): ABSTRACT ONLY (the full text is behind a login). Trading
  on NAV predictability earned 10 to 25% a year in small-cap equity, HIGH-YIELD and convertible bond funds, 35 to 70%
  in international funds, 1998-2001; most funds had not fixed their prices and used partial fixes (fees, limits).
  That figure is for trading every day on a same-day trigger, which the rules below do not allow.
- Choi, Kronlund, Oh, "Sitting Bucks" (JFE 2022): ABSTRACT AND SECOND-HAND SUMMARIES ONLY (paywalled). 4,551 bond
  funds, 1998-10 to 2020-09: NAVs are "extremely stale", fund returns are predictable over days and weeks, most in
  crises and most in municipal and high-yield funds; dilution about $1.2 billion a year. No strategy figure was read.
- Brokers and funds (read today where marked). Fidelity (fund filings, read): a round trip is a sale within 30 days
  of the purchase; two round trips in one fund in 90 days block purchases of that fund for 85 days (older text: four
  across all Fidelity funds in 12 months). Schwab (pricing page, read): $49.95 on a no-fee fund sold after 90 days or
  less. Vanguard and T. Rowe Price (memory, not confirmed today): no purchase of a fund for 30 days after selling it.
  Fund redemption fees of 1 to 2% inside 30 to 90 days were common in high-yield funds until about 2016-19 (memory).
- So what is planned is NOT the papers' daily trade. It is a slow rule that a retail account is allowed to run, and
  its edge, if any, is (a) a few days of stale-price drift at each entry and exit and (b) real momentum in credit.

## Data (free; `mf_data.py`)
Yahoo's chart endpoint, daily NAV and distributions. The candidate list (117 symbols in four groups, typed from memory
before any download) is in the module; a candidate is kept when Yahoo has a mutual fund of that symbol, the name fits
the group and the first NAV is on or before 2008-12-31. Kept: 97 funds = 45 high-yield corporate (HY), 15 bank loan
(LOAN), 24 municipal (MUNI: 18 high-yield, 6 national), 13 emerging-market debt (EM). 27 of them are no-load investor
classes a small account can buy directly (HY 15, LOAN 1, MUNI 8, EM 3). One share class a portfolio. Group ETFs
(already in the lane's Yahoo folder, plus BKLN): HYG, BKLN (HYG stands in before BKLN has 64 days), MUB, EMB.
THE LIMIT OF THIS DATA: funds that exist today and that came to mind. A merged or closed fund is missing. For a rule
that times a whole group this matters less than for a rule that picks funds, but every row is labelled survivors only.

## Periods (this lane's seal)
JUDGED: 2010-01-01..2013-12-31 and 2019-01-01..2022-12-31. EARLY (separate rows, not judged): 2000-01-01..2004-12-31
(before the SEC's market-timing and fair-value rules took effect in December 2004) and 2005-01-01..2009-12-31.
SEALED: 2014-18 and 2023 on. Before 2000: not used. A NAV of a sealed date may be read as signal input for a position
on an open date; no return dated in a sealed year is printed, saved or scored (`mf_data.open_only`).

## Definitions (fixed)
- NAV: Yahoo's close. Missing day: the last NAV stands. Bad print: a NAV that differs from the NAV before AND after
  by more than 5%, in the same direction, is removed.
- Total return. A fund is a DROP fund if, over its distributions, the median of (minus the NAV change on the
  distribution's date) / distribution is 0.5 or more; else an ACCRUAL fund (dividends declared daily, paid monthly,
  the usual case). Drop fund: return = (NAV change + distribution) / yesterday's NAV. Accrual fund: a distribution is
  spread evenly over the trading days after the previous distribution up to its own date (at most 31 days back);
  a SPECIAL distribution (more than 2.5 times the median of the fund's previous 12 distributions, or a second one
  inside 10 calendar days) is added on its date as in a drop fund.
- Bills: the 13-week yield / 252, known the day before (the lane's `^IRX` rule). Excess return = return - bills.
- TIMING (the point of the test). A fund order placed before 16:00 on day t is filled at day t's NAV, which is
  published that evening. So the decision for day t uses NAVs up to t-1 only, and the position bought at NAV(t) earns
  from t+1. Return of day d = position decided on d-1 (from NAVs up to d-2) x excess return of d.
- Signal R(L): the fund's own excess total return over the last L trading days ending t-1 is above zero. L = 21 is
  the judged form (one month, the short end of time-series momentum); L = 5 and 63 are reported.
- Signal E(L): the same on the group's ETF (traded price, so not stale), close of t-1. "Same-day" E uses the ETF close
  of day t as a stand-in for its price at 15:55 (five minutes of look-ahead; labelled an upper bound).
- Hold rule H / B, per fund: long or flat. Flat and signal on and more than B calendar days since the last sale: buy.
  Long and signal off and more than H calendar days since the purchase: sell. Each open period starts flat with clean
  clocks and ends flat. H = 30 (Fidelity's round trip), 60, 90 (Schwab's fee; the old redemption fees). B = 30 (the
  30-day re-purchase block) in every variant except the one row that drops it. "No rule" = H 0, B 0.
- Book: each group's return is the equal-weight mean over its live funds (a fund is live after 64 trading days of
  NAV) of position x excess return; the basket is the equal-weight mean of the groups that have a live fund. No
  leverage (mutual funds cannot be bought on margin), cash earns bills. No spread, no commission: trades are at NAV.
- ETF-traded comparison: the E(21) rule with H 30 / B 30 on the four ETFs themselves at the close, 2 bp a side on HYG
  and 5 bp on the others; a group is in once its ETF has 64 days.
- Statistics. Stale NAVs smooth the daily series, so the plain daily t and Sharpe flatter every row here. JUDGED on
  the Newey-West t with 20 lags; the MONTHLY Sharpe (calendar-month sums inside each period, x sqrt 12) is printed
  beside the daily one. Dollars: the lane's rule (one day's standard deviation = $1,000) AND the honest size (monthly
  standard deviation / sqrt 21 = $1,000), with the worst drawdown at each. Also: capital needed, percent a year on it.
- Alpha against holding: the row's excess return on the held basket's excess return of the same day; intercept with
  Newey-West (20) t. Alpha against S2: the same on S2's daily return (results/p1_daily.csv) of the same day and of
  each of the five days before (the funds report late). Against the ETF-traded row: mean difference, Newey-West t.
- Staleness, printed as description by period and group: first-order autocorrelation of daily excess returns of the
  median fund, the share of days with an unchanged NAV, and the slope of fund return on the ETF's return of the day
  before. This is how the change after 2003-04 (fair-value pricing) is shown, beside the EARLY rows.

## Rows (all counted; ids MF0001-MF0024; scored once by `portfolio_mf1.py`; judged window unless said)
1. Held: the basket, always in. The benchmark.
2. R21, no rule (H 0, B 0): the effect itself; a retail account may not trade this.
3. **R21, H 30 / B 30. THE JUDGED ROW.**
4. R21, H 60 / B 30.   5. R21, H 90 / B 30.   6. R21, H 30, no re-purchase block (re-enter through a sister fund).
7. R5, H 30 / B 30.    8. R63, H 30 / B 30.
9. Row 3 paying a 1% redemption fee on every sale 90 days or less after its purchase (the old fee regime).
10. E21 (ETF signal, close of t-1), H 30 / B 30.   11. E21 same-day ETF close, H 30 / B 30 (upper bound).
12. The ETF-traded comparison, after costs.
13. Row 3 on the 27 no-load funds only (what a small account can buy).
14-17. Row 3 on each group alone: HY, LOAN, MUNI, EM.
18-20. EARLY 2000-04: held; R21 no rule; R21 H 30 / B 30.   21-23. EARLY 2005-09: the same three.
24. S2 + row 3 at equal risk (`portfolio.combine`), on the judged days both have. Holds a seen sleeve; reported.
Printed beside (description, not rows): funds live by year; round trips a year and share of days invested per row;
each row by period and by year; the staleness table; the drop / accrual counts; correlation of row 3 with S2 and P.

## Power line (before building)
Judged window: 8 years. t = Sharpe x sqrt(8) = 2.83 x Sharpe, on the monthly (unsmoothed) Sharpe.
- Row 3 over bills: planned 0.6 to 0.8 (the map's 0.5 to 0.8 plus credit's own premium while invested): t 1.7 to 2.3,
  power 38% to 61%.
- Row 3's alpha against holding the same funds (the test that it is more than owning credit): planned 1.5% a year
  (about three round trips a year x two sides x 25 bp of stale drift) plus what the trend avoids, on about 3% of
  leftover risk: 0.5, t 1.4, POWER ABOUT 28%; 50% only if the true figure is 0.7.
- So the judged test is below the 50% line at the planned size. The map's "68% to 84%" assumed 25 years; 8 are open
  here. Built anyway: the data is free, the family was never touched, the brief asks for it, and the EARLY rows add
  ten years of description. A miss is weak evidence against; the write-up will say so.

## The written rules (before the run)
Row 3 PASSES if all hold: (a) Newey-West (20) t of its excess return at least 2; (b) positive in 2010-13 and in
2019-22 alone; (c) alpha against holding (row 1) positive with Newey-West t at least 2; (d) alpha against S2 positive
with Newey-West t at least 2, and row 24's monthly Sharpe above S2's on the same days; (e) rows 4 and 5 (H 60, H 90)
positive, each with a positive alpha against holding; (f) row 13 (no-load funds) positive.
- "The effect is there" (description): row 2 beats row 1 with a positive alpha, Newey-West t at least 2.
- What a pass earns: a message to the coordinator asking for this lane's own look at 2014-18 (never read for these
  funds), the broker question for Mase, and a paper test. Not a claim of profit. The counted bar (t 4.14) is printed.
- A miss on (c) or (d) with (a) true means "it is owning credit, which S2 and the ETFs already do": closed.
- Nothing is re-tuned on the seen years. Rows 7, 8, 10, 11 are reported, not candidates for a second judged row.

## Not built, and why
- The papers' daily trade on a same-day trigger: the brokers' rules forbid it for a retail account; row 2 and row 11
  bound what it would have been.
- Convertible and small-cap equity funds (Zitzewitz): outside the brief.
- Picking funds by their own staleness: needs the judged years to estimate; a second study if row 3 is a lead.
- NAVs before 2000: Yahoo has them for the oldest funds; the brief starts at 2000 and distribution records thin out.
