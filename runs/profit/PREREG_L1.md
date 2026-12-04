# Profit lane, pre-registration L1: leveraged-fund rebalancing on single stocks (written 2026-12-03, before any return of these rows was computed)

Brief (coordinator, 22:56 UTC): family 5 of the round 2 strategy map. Leveraged and inverse funds must trade in the
direction of the day's move at the close; trade the underlying into and after the close in the direction of the
forced rebalance (Cheng, Madhavan 2009; Shum et al. 2016; Barbon, Beckmeyer, Buraschi, Moerke). Include the
single-stock leveraged funds. Intraday data from Alpaca through the opening-breakout thread (the key is not copied).
Reuse the ETF flow lane's files. Do not open any 2023-26 ES / NQ futures file. Own id prefix (LR).

When this file was committed, what had been read: abstracts and summaries (below); the Alpaca asset list (names
only); Yahoo daily CLOSE and VOLUME of the 444 funds and 220 stocks (no open), used as inputs; from those, counts only
(`letf_data.py count`): funds, stocks, the median size ratio of seven stocks by year, and how many stock-days would
clear the pressure line if the close-to-close move stood in for the 15:30 move; the assets-to-volume ratios of
ProShares geared funds from the flow lane's files. No 5-minute bar, no open, no return after any decision time, no
mean, sign or t of any row or leg had been read or computed. The Alpaca price files did not exist yet. The scorer was
run only on made-up prices (`portfolio_l1.py --dry`; 40 seeds, mean t of the legs 0.03, -0.09, control -0.07).

## What is published (abstracts and summaries read today; no paper read in full)
- A fund with leverage L and assets A must trade L(L-1) x A x r at the close when its underlying returns r that day:
  always in the direction of the move, for long and inverse funds alike (Cheng, Madhavan 2009). 2x long and 1x
  inverse: 2; 2x inverse: 6.
- Index level: the flow pushes the last half hour in the direction of the day and the push reverts by the next open;
  it is larger than the option-hedging effect; "LETF effects have decreased over time" (Barbon et al., SSRN 3925725,
  2022 revision). The Fed's estimate for 2008-11: a 1% index move adds 6.9 bp to a large stock's close (FEDS 2013-48).
- Single stocks: the funds started in 2022-07 and now number several hundred (Luo, Han, Zhang count 453 to 2026-07;
  flows into them are contrarian). Zhao (arXiv 2608.03703) argues speculators pre-position ahead of the close and
  that Korean stocks tracked by such funds reverse about 75% of a first-day move by the next close. No US study of
  the last half hour of the underlying stocks was found.
- Against it: across US stocks in general the last half hour REVERSES the day (Baltussen, Da, Soebhag 2025; about
  3 bp a day, weaker in the largest names; arXiv 2611.09286 re-tests it and its leveraged-fund test had too few
  stocks). So the control row below matters: a big move alone should not continue into the close.

## Data (all free; `letf_data.py`)
- Fund table: the Alpaca asset list on the shared drive (written by the opening-breakout thread). A single-stock geared
  fund = a name with a multiple and exactly one ticker of another listed common stock; 11 funds named after the
  company are mapped by hand. COUNTED: 444 funds on 220 stocks (407 with L(L-1) = 2, 35 with 6, two odd multiples).
- FUND SIZE IS A PROXY. No free daily history of these funds' assets was found (six issuers; Yahoo's current-assets
  field refused). Assets are taken as K x the fund's median daily dollar volume of the previous 63 trading days (at
  least 5): K = 4 for long funds, 1.5 for inverse funds. Calibration, inputs only: exact assets over the same volume
  measure for the heavily traded ProShares geared funds in the flow lane's files, 2022-08..2025: long TQQQ 5.1, UDOW
  3.6, UPRO 9.0 and the one sizeable ProShares single-stock fund CRCA 3.4; inverse SQQQ 1.6, SDS 2.3, SPXU 2.5 (median
  of all 33 inverse funds 4.4, of all 26 long funds 21, pulled up by quiet funds that are held, not traded).
  A wrong K moves the line up or down for every stock; a wrong ratio of the two K misorders stocks. Stated with
  every result.
- Size ratio of stock i on day t, known before the open: rho = sum over its funds of L(L-1) x K x fund volume / the
  stock's own median daily dollar volume (same 63 days). Medians by year: TSLA 0.25 (2024), 0.78 (2025); NVDA 0.20,
  0.43; MSTR 1.18, 1.60; COIN 0.46, 0.62. So a 3% move in TSLA in 2025 is read as a forced trade of 2.3% of a day's volume.
- Prices that are scored: Alpaca SIP 5-minute bars (15:00 to 15:55 New York) and daily bars, split-adjusted, of
  217 stocks from ten days before their first fund to 2026-11, downloaded by the opening-breakout thread into
  /mnt/project-files/mentorship/data/letf_rebal/alpaca/ (requested 23:10 UTC; not delivered when this was written).
- LIMITS: funds listed today only (a fund closed before today is missing, which understates pressure); dividends are
  not adjusted (the overnight leg is off by the dividend on ex-days; most of these stocks pay none).

## Periods (the lane's seal)
CHOOSE: 2022-08-01..2025-12-31. SEALED: 2026-01-01 on (as the Kalshi lanes). The Alpaca files hold 2026;
`letf_data.tables` returns CHOOSE dates only, drops a day whose next open falls in 2026, and ends with the guard.
The scored window starts on the first day any stock is eligible. By the stand-in count the line is first cleared in
2024, so the test is in effect 2024-25. Halves: split at the median event day of the judged row.

## The rule (fixed; `letf_rules.py`)
- Eligible stock-day: at least one fund with a trailing volume; yesterday's close at least $5; the stock's trailing
  dollar volume at least $100 million a day. 13:00-close days are skipped.
- DECISION at 15:30 New York. Move r = last trade before 15:30 (close of the 15:25 bar) over yesterday's official
  close, minus 1. PRESSURE phi = rho x |r|: the forced closing trade as a share of a normal day's volume.
- EVENT: phi >= 1% (THETA). At most 5 events a day, the highest phi first; each is a fifth of the book; idle slots
  earn nothing.
- Leg M (with the move): enter at the first trade at or after 15:30 (open of the 15:30 bar) in the direction of r;
  exit at the official close (closing auction).
- Leg F (against the move): at the official close take the opposite side; exit at the next official open.
- Costs: the 15:30 market order pays half a spread, 2 bp when the stock trades $2 billion a day or more, else 5 bp;
  each auction order 1 bp a side; a night's borrow of 2 bp when the overnight leg is short. M costs 3 or 6 bp, F costs
  2 or 4 bp. Twice the costs = all of these doubled.
- Spread check (description; asked of the opening-breakout thread as second priority, it may not come): quoted
  half-spread at 15:30 on month-end days. Reading written now: if the median event stock's half-spread is above the
  figure charged, the result is restated at the measured cost. If it does not come, the result is reported with the
  check outstanding and the twice-the-costs column read as the cautious case.
- Statistics: daily book return on every trading day of the window (0 on a day with no event); plain t and
  Newey-West (5 lags) t; dollars with one day's standard deviation = $1,000; worst drawdown at that size; the book
  that size needs. Event-level means with t clustered by day are printed as description.

## Rows (all counted; ids LR0001-LR0008; scored once by `portfolio_l1.py`)
1. Pressure events, leg M, BEFORE costs: does the stock keep going into the close?
2. Leg M after costs.
3. Pressure events, leg F, BEFORE costs: does the close give it back by the open?
4. Leg F after costs.
5. **M then F, after costs. THE JUDGED ROW**, twice the costs beside.
6. Control, before costs: stock-days with a fund, |r| >= 3% and phi under 0.5% (a big move with little forced
   trading), largest moves first, same five slots, M then F.
7. Decided at 15:50 instead of 15:30 (move to 15:50, entry at 15:50), M then F, after costs.
8. Pressure of 2% or more, M then F, after costs.
Printed beside (description, not rows): events, days and stocks; events by year; share of up moves; median move and
pressure; legs by direction of the move; the most frequent stocks; the judged row by year in dollars.

## Power line (before building)
Stand-in count (close-to-close move in place of the 15:30 move; the true count will be somewhat lower): 1,427 events
on 406 days in CHOOSE (2024: 321, 2025: 1,106), 97 stocks; 1,160 events on 232 days in the sealed 2026.
Assumed: an event's M + F has a standard deviation of 2.8% (half an hour plus a night in stocks that move 4% to 10% a
day), 3.5 events a day, correlation 0.3 inside a day: the book's day has a standard deviation of about 1.4%.
t = 0.7 x e / 1.38% x sqrt(406), with e the edge per event after costs; power = Phi(t - 2).
- e = 10 bp: t 1.0, power 16%. e = 20 bp: t 2.0, 52%. e = 30 bp: t 3.1, 86%.
- No published size exists for single stocks. The index-level effect was a few bp when funds traded well under 1% of
  volume; here the forced trade is read as 1% to 10% of a day's volume, so 10 to 30 bp an event is the planning range.
  THE TEST CAN SEE AN EDGE OF 20 BP AN EVENT OR MORE AND CANNOT SEE 10 BP. Costs are about 8 bp an event, so anything
  worth trading is in the range it can see. Built because the data is free and no one has tested it.

## The written rules (before the run)
- Row 5 PASSES if all hold: (a) t >= 2 (plain daily t on the whole window); (b) positive in each half of the event
  days; (c) positive at twice the costs; (d) the mean event before costs is above the control's mean event (it is
  the forced trading, not just a big move); (e) positive after removing the one stock that contributes most.
- What a pass earns: a message to the coordinator asking for this lane's own look at 2026-01..2026-11, with the
  spread check held or stated as outstanding. It is not a claim of profit. The counted bar (t 4.14) is printed beside
  row 5. No row here is a confirmatory row.
- If row 5 misses but row 2 or row 4 alone has t >= 2, that leg is reported as a LEAD, not a pass; it would need its
  own written test on the sealed months, which the coordinator decides.
- A miss closes the single-stock version at this line and this size proxy. Nothing is re-tuned on the seen months.

## Not built, and why
- The index version (S&P, Nasdaq, Dow funds): the project's last-half-hour index test is closed, S1 already trades
  intraday momentum in ES / NQ / YM, the published effect has decayed, and index prices of 2023-26 are reserved for
  the last holdout look.
- Sector funds (semiconductors, biotech, gold miners, small caps): the pressure needs the dollar volume of each
  index's member stocks, which is not free by date. A lane of its own if single stocks show anything.
- Pre-positioning earlier in the day (Zhao): a different rule; left unless this one earns a look.
- Exact fund assets: no free history; see the proxy above.
