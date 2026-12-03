# Profit lane, pre-registration P6: month-end Treasuries (S4) on long free histories (written 2026-12-03, before any return of these rows was computed)

Brief (coordinator, 20:24 UTC): while the paper test runs, use longer free histories; years before the papers' samples
can serve as fresh out-of-sample for S4 "without spending the reserved 2023-26 look; propose that use to the
coordinator before reading". Proposed and approved: A1 at 20:30 UTC, "S4 abroad" at 20:35 UTC. No confirmatory slot,
no look; every row counted; scored once.

When this file was committed, what had been read: row counts, first dates and holes of the four curve files, and the
largest gap between our Svensson formula and the Fed file's own 7-year yield on CHOOSE dates (0.0003 percent, so the
formula is the file's). A yield is an input, not a return. No return, mean, sign or t of any row below had been
computed for any date.

## Why S4, and what is new
S4 (Hartley and Schwarz 2019, PREREG_P2.md): long 7-to-10-year Treasuries over the last 3 trading days of each month.
On IEF: Sharpe 0.92 on the D88 window, 0.84 with t 3.31 on IEF's own 15.4 choosing years; hold days +7.7 bp against
-1.3 bp on other days. It is the lane's one lead and is on paper since PR #349. Its choosing years are all seen and
the last look is reserved, so the only new evidence that costs nothing sealed is data the paper and we never used:
- the paper's sample is 1990-2018; the Fed curve it is built from starts 1961-06;
- the paper has no test outside the United States (read today: the Wharton working-paper copy, November 2019). Its
  cause, index funds and life insurers buying at month-end when bond indexes take in new issues and lengthen, is not
  an American one. The paper controls for Treasury auctions and the month-end effect stays.

## Periods (the lane's seal, applied to every market)
CHOOSE: first date..2013-12-31 and 2019-01-01..2022-12-31. SEALED: 2014-18 and 2023 on. A yield of a sealed date may
be read as an input; no return dated in a sealed year is printed, saved or scored (`daily_data.guard`).

## The instrument: a constant-maturity 7-year government note, built each day from that day's and yesterday's curve
(IEF's duration is about 7.5 years; 7 years is the longest maturity the Fed curve fits before 1971.)
- US: Fed curve (Gurkaynak, Sack, Wright), zero-coupon, continuous compounding. Buy a 7-year zero at yesterday's
  7-year yield; sell it today, shorter by the calendar days between, at today's yield for that maturity from the
  file's Svensson parameters. Cash: the one-month bill a trading day (Ken French's RF).
- UK: Bank of England nominal spot curve (zero-coupon, taken as continuously compounded), from 1979-01-02. Same
  note; today's yield for the aged maturity on the straight line between the 7-year and 6.5-year yields.
- Germany: Bundesbank Svensson zero-coupon yields (yearly compounding), 7 and 6 years. Starts 1999-01-01 (the file
  starts 1997-08; the euro-area policy rate we have for cash starts 1999).
- Japan: Ministry of Finance constant-maturity PAR yields (half-yearly compounding), 7 and 6 years, from 1974-09-24.
  Buy at par a note whose coupon is yesterday's 7-year yield; sell at today's dirty price at the aged yield.
- Cash abroad: yesterday's central bank policy rate (BIS file of P2) x calendar days / 365.
- A day whose previous curve is more than 7 calendar days old earns nothing (a hole, not a return).

## The rule: S4's, unchanged (`s4_s6.month_end` is called as it is)
Weight 1 on the last 3 trading days of each month of the curve's own calendar, flat otherwise. Excess return = note
return - cash. Cost 2 bp a side (4 bp a month), as for IEF. Twice the costs = doubled. Control: weight 1 on ALL OTHER
days. Nothing is chosen from prices; no other count of days, maturity or market is tried.

## Rows (all counted; ids PR0040-PR0052)
A1, United States:
1. US 1990-01..2002-07: VALIDATION. Inside the paper's sample, before IEF existed. The paper says 0.88 to 1.04.
2. Control for row 1 (all other days).
3. US 1961-06..1989-12: THE FRESH ROW (lead row of A1), with twice the costs beside it.
4. Control for row 3.
5. Proxy check: the same note on IEF's own choosing days (2002-07-31..2013 and 2019-22), where IEF made 0.84. With
   the correlation of its daily excess return with IEF's.
S4 abroad, each on its own choosing years:
6. UK (1979-01..2013 and 2019-22). 7. Its control.
8. Germany (1999-01..2013 and 2019-22). 9. Its control.
10. Japan (1974-09..2013 and 2019-22). 11. Its control.
12. ABROAD = the three at equal risk: each country's daily net return divided by the standard deviation of its own
    previous 126 scored days (P1's rule, `portfolio.scaled`), then the mean over the countries that have a row that
    day. THE LEAD ROW of S4 abroad, with twice the costs beside it.
13. The same basket of the three controls.
Registry columns "sharpe_2010_13" and "sharpe_2019_22" hold "before 2014" and "2019-22" for these long windows.
Printed beside them (description, not rows): hold days against other days (mean bp a day, Welch t) for every market
and window; every row by decade (Sharpe, t, hold bp, other bp); gross figures; rows 3 and 6-11 at equal risk through
time (`portfolio.scaled`, because the 1980s moved three times as much as the 1960s); ABROAD as a plain mean, on the
D88 window and from 1990 on; monthly correlations between the four markets' S4 returns (US = IEF's S4 on its window);
dollars by decade at $1k risk a day.

## The written rules (before the run)
- The proxy is GOOD if row 1 has a Sharpe of at least 0.5 (the paper's own data over part of its own sample). If it
  is not, row 3 says nothing either way and A1 is closed as "proxy failed".
- A1: "S4 is older than its paper" if row 3 has t >= 2 (plain daily t; Newey-West 5 lags printed), hold days beat
  other days with a Welch t of at least 2, and it is positive at twice the costs.
- S4 abroad: "S4 holds abroad" if row 12 has t >= 2, hold days beat other days with a Welch t of at least 2
  (day-clustered: each country's daily excess return over its previous-126-day standard deviation; per date the
  mean over countries on a hold day and the mean over countries on another day; Welch between the two sets of
  dates), it is positive at twice the costs, and at least two of rows 6, 8, 10 are positive alone.
- What a pass earns: a message to the coordinator. For A1, more weight on S4 in the reserved "P + S4" decision. For
  abroad, the right to pre-register Bund, gilt or JGB sleeves on futures prices and futures costs; these curve rows
  are not tradable returns. No row here is a confirmatory row. The counted bar (t 4.14) is printed beside rows 3 and 12.
- If a rule fails, that market or period is closed for S4: no other window of days, maturity or sub-period is tried.

## What weakens these tests (known before the run)
- BEFORE THE 1980s there were few bond index funds (the first bond index fund is from 1986; the Lehman indexes from
  1973) and Treasury notes were not auctioned on a monthly calendar until the 1970s. If the paper's cause is right,
  1961-89 should show little. So a zero in row 3 says "a modern effect", not "S4 is false"; a pass says the effect
  is older than its supposed cause and the cause is something else (month-end cash needs, window dressing).
- Fitted curves, not traded prices. The Fed and Bundesbank curves are smooth fits; a month-end squeeze in a few
  bonds may be smoothed away, or a fit error may look like one. The paper found the effect on this same Fed curve.
- Costs of 2 bp a side are today's. In the 1960s to 1980s a Treasury note cost several times that; gross is printed.
- Japan: before the late 1980s the JGB market traded little and yields were partly administered; from 2016 the
  central bank held the 10-year yield near zero (2019-22 is in the window). Its row is the weakest evidence.
- The UK file's compounding is taken as continuous; if it is half-yearly every UK return is scaled by about
  1 / (1 + y / 2), which does not move a Sharpe or a t.
- Cash is a policy rate, not a repo rate. The note is held about 36 days a year, so a 1% error in the rate is 0.1%
  a year; the hold-against-other-days comparison does not depend on it.
- The 13 rows are one idea and are not independent: the three countries move together, and the US rows share the idea.

## Power, honestly
- Row 3: 28.5 years. At IEF's size (0.84): t 4.5. At half: t 2.2, power 60%. At a quarter: 20%.
- Row 12: about 43 years with one to three markets. At the US size: t above 5. At half: about 2.7, power 75%. At a
  quarter: 28%. Each country alone at half size: UK (39 years) 2.6, Japan (43) 2.7, Germany (19) 1.8.
Both clear the 50% line at half the published size, which the lane's own IEF reading supports (it matched the paper).

## Candidates on long histories that are NOT built (so they are not re-proposed)
| candidate | free long data | why not |
|---|---|---|
| Sector / industry momentum (Moskowitz, Grinblatt 1999), Ken French industries from 1926, sector ETFs from 1998 | yes | Arnott, Clements, Kalesnik, Linnainmaa 2018 ("Factor momentum"): industry momentum "stops working around year 2000". The long history only re-reads the part before the sector ETFs existed. |
| Pre-holiday days in stocks (Ariel 1990), Ken French daily market from 1926 | yes | Reported greatly diminished after 1987 and gone for large firms; the loop's reviewer already ruled it may not be proposed at the old sizes (results.md, cycle 64). |
| Treasury auction cycle (Lou, Yan, Zhang 2013: 5-year notes +22.5 bp, t 3.67, 1980-2008), Treasury's auction file from 1979 | yes | Fleming, Liu, Nguyen (New York Fed Staff Report 1188, 2026): the multi-day effect is "most pronounced during 2007-2014 and weakens markedly in 2015-2024"; Somogyi, Wallen, Xu 2025: yields no longer fall after auctions since 2010. At today's size: about 33% power, and a pass would be 2010-13. |
| S2 (trend) before 1985 | partly (4 to 6 assets) | Trend is documented on 1880-2013 by its own authors; the open question is after 2009, which only forward data answers. Coordinator agreed 20:30 UTC. |
| Low beta, quality, value, stock momentum (Ken French / AQR factor files) | yes | Long-short stock portfolios of hundreds of names: not tradable in this account; the ETF versions start 2011-13 and are long-only. The strategy map (STRATEGY_MAP_2026-12-03.md) lists them under single-stock data. |
| Country-ETF momentum (17 iShares countries from 1996) | yes | 22 choosing years at a haircut Sharpe of 0.3: t 1.4, 29%. |

## Counts
Thirteen scored rows in `runs/profit/registry.csv`, ids PR0040-PR0052. Shared count before: 1,487 plus the options
thread's 11 rows (PO0001-PO0011, coordinator 20:35 UTC) = 1,498. After: 1,511. Confirmatory stays 4 of 5; looks stay
4 of 5; ledger N stays 1,422 (bar 4.14). 2014-18 and 2023 on are not read for any market.
