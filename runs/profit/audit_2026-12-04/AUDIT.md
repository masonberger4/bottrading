# Audit of the data and the testing behind P (S1 + S2), S4 and MF1 (2026-12-04, thread "Audit data and backtest trustworthiness")

Asked by Mase: "and we're sure we trust our data and how we're testing these strategies?" An independent, skeptical
pass over the two passed leads. Nothing dated 2023 or later was read (every loader here cuts at 2022-12-31; the
SPY / QQQ minute files and the ES / NQ 2023-26 files were not opened). S4 was scored on its choosing years only. No
strategy code was changed. Everything below is description: no registered row, no new rule, nothing tuned.

Scripts and their outputs are in this folder: `a1_futures.py`, `a1b_s1_detail.py`, `a2_etf.py`, `a3_mf.py`,
`a4_hand_and_p.py`, each with its `*_result.json`.

## The short answer
The DATA can be trusted, and the RULES have no look-ahead. The TESTING is honest about seals and counts but
optimistic about what it costs to trade: priced at what a small account really pays, P keeps roughly half of what
was registered, and on 2014-18 almost none of it. S4 is clean as scored. MF1's numbers stand; its risk is practical.

| | registered | at real E-mini costs + margin interest | on micros + margin interest |
|---|---|---|---|
| P, choosing years: Sharpe (t), $ a year at $1k daily risk | 1.24 (3.21), $19.7k | 0.98 (2.52), $15.5k | 0.77 (1.99), $12.3k |
| P, 2014-18: Sharpe (t), $ a year | 0.69 (1.54), $11.0k | 0.37 (0.83), $5.9k | 0.15 (0.32), $2.3k |

## What is solid
1. **Futures bars.** ES and NQ day returns (15:59 close to 15:59 close, traded prices) against Yahoo's SPY and QQQ:
   correlation 0.986 to 0.9997 in every year 2010-22, difference 3 to 12 bp a day. The yearly drift between them is
   the dividend yield less the bill rate, as it should be (+1.1 to +2.0% a year in 2010-13, -0.5 to +0.9% in 2019-22), and the
   largest gaps are SPY's ex-dividend days. So the roll chain and the traded-price step are right, and back-adjustment
   does not distort percent returns (S1 uses close - adj everywhere).
2. **Clock.** The 09:30 bar has 4 to 8 times the volume of the 09:29 bar in every year, winter and summer, all three
   markets. No daylight-saving shift.
3. **Holes.** Confirmed as listed in memory: ES / NQ 2014-06-12, 06-13, 09-23..25, 12-31; YM 2014-10-03, 2020-02-27,
   2020-02-28. One not listed: **YM 2020-06-30 has regular bars only to 10:10** (41 of 390). All are dropped by the
   380-bar rule; effect on any row is nil. Missing minutes filled forward: under 0.05 a day except in 2010 (NQ 0.1, YM 0.4).
4. **No look-ahead, checked by hand against raw files.**
   - S1: four market-days rebuilt from the vendor's unadjusted bars (ES 2012-05-02 and 2011-08-05, NQ 2021-02-25 and
     2020-09-03): bands, VWAP, decisions, fills and the day's return equal the code to four decimals.
   - S2: GLD's weight decided 2012-08-31, by hand from the raw file, -2.5539; the code holds -2.5539 from 09-05 and
     still holds the old weight on 09-04, the day the trade is made at the close.
   - S4: six months by hand; weight is 0 on the buy day, 1 on the three hold days, 0 after.
   - MF1: VWEHX's 14 trades of 2010-13 rebuilt from its raw NAV file equal the code's, each buy on a signal that
     ends the day before.
5. **S4 has no dividend leakage.** Scored on Yahoo's unadjusted close it gives the identical Sharpe (0.915, t 2.44):
   no IEF distribution falls inside a hold window in the choosing years. Its 2 bp a side is generous for a closing
   auction in IEF.
6. **ETF files (24 ETFs since 2003).** No NYSE day missing, none off the calendar; adjusted return is never below the
   price return; implied yields are plausible (SPY 1.3 to 2.4%, HYG 4 to 11%, GLD / SLV / USO / FXY zero); every move
   over 10% is a real one (2008, March 2020, oil in 2020).
7. **Bond-fund NAVs (97 funds).** No NYSE day missing. Calendar-year returns from Yahoo for VWEHX against Vanguard's
   published figures: 2019 15.83 / 15.79, 2020 5.30 / about 5.3, 2021 3.72 / about 3.7, 2022 -9.04 / -9.06.
8. **Reproduction and seals.** The registered S1, S2 and S4 series reproduce to 1e-16 on this machine. Commit order is
   pre-registration 18:57, score 18:58, look module 19:00, look result 19:01. The earlier looks (1 to 3) were of ICT
   rules; no S1 or S2 number for 2014-18 existed before the look.

## What is a real risk, ranked by size
1. **S1's cost is too low (the largest item).** $5 a side does not cover one ES tick ($6.25 for half the spread)
   plus fees (about $2.25). At ES $8.50 and NQ / YM $6 a side, and on micros at $12.50 / $8.70 in E-mini terms:

   | S1 Sharpe | 2010-13 | 2014-18 | 2019-22 | all 12 years (t) |
   |---|---|---|---|---|
   | registered, $5 | -0.12 | 0.83 | 1.05 | 0.64 (2.2) |
   | real E-mini | -0.38 | 0.65 | 0.97 | 0.47 (1.6) |
   | micros | -0.85 | 0.35 | 0.83 | 0.17 (0.6) |
   | no cost | 0.64 | 1.31 | 1.27 | 1.12 (3.9) |

   The 2019-22 edge survives because the index is higher (the same dollars are a third of the 2010 bp). A small
   account must use micros. YM adds nothing: 0.5 to 1.9 bp gross a round trip, below its cost in every period.
2. **S1's fill.** The score fills at the first print of the minute after the decision. One minute later, at $5:
   12-year Sharpe 0.64 -> 0.41; with real E-mini costs 0.24. A third of the edge sits in that first minute, and
   everyone who trades this published rule acts at the same :00 and :30. One-minute bars cannot settle it; only a
   broker's paper account or tick data can.
3. **S2's financing is not charged.** S2 holds 2.5 times equity long and 1.6 times short (4.1 gross; a Reg T account
   allows 2). It is scored as if borrowing and lending were at the bill rate. On a small IBKR account (bills + 1.5%
   on borrowed money, nothing paid on short proceeds under $100k): 3.7% a year on 16.9% volatility. S2's 12-year
   Sharpe 0.46 -> 0.24; 2014-18 0.06 -> -0.18. The drag grows with the bill rate.
4. **"Sealed" is not "never seen by anyone".** S1's paper was built on SPY from May 2007 to April 2024, which covers
   all three of our windows, 2014-18 included. The look passed only through S1 (0.83); S2 made 0.04. So the look
   shows the paper was coded faithfully more than it shows the edge persists. With micros and financing the look
   would have scored t 0.32 against its own (low) line of 1. The only data nobody has fitted is after April 2024
   and the forward paper test. S4 is better placed (2019-22 is after its paper's sample) but was the best of three
   sleeves, chosen after the score. MF1's stale pricing is documented by others through 2020.
5. **S1 is ten days.** The best 10 of 3,060 days are 55% of the 12-year profit (2018-10-10 +8.3%, 2020-09-03,
   2021-02-25, 2016-09-09, ...): days of up to 4 times leverage after a calm stretch, when spreads are widest. A
   missed day, a halt or bad fills on those days cost more than the average says.
6. **MF1 (adds to PR #390, which stands).** Yahoo has **no April 2010 distribution for 63 of the 97 funds** (19 of
   the 27 no-load ones; VWEHX's 2010 comes out 11.76%; its Admiral class is published at 12.53%). It understates 2010 and works
   against the rule, so no verdict changes, but it shows the payout record has holes that the paper test's 1%-to-12%
   yearly check will not catch. Survivorship still cannot be measured. The edge is 3 to 4% a year over bills,
   unlevered, and depends on the fund companies accepting the orders.
7. **Small.** October 2012: the exchange closed two days for the hurricane, so the backtest's S4 bought on the 24th
   (+68 bp) where a live trader would have bought on the 26th (+41 bp): one month of 88. The four March 2020 halt
   days (PR #347). The YM hole above.

## What to expect, honestly
- **S4:** as scored on its choosing years (Sharpe about 0.9, $14.5k a year at $1k daily risk). No data or cost issue
  found. Unread on 2014-18 and 2023 on.
- **P:** about half the registered figure. Sharpe 0.8 to 1.0 on the choosing years and 0.15 to 0.4 on 2014-18, which
  is $2k to $6k a year at $1k daily risk instead of $11k. Most of what is left is S1 in 2019-22.
- **MF1:** as reviewed (honest Sharpe about 0.9). Nothing new against it except the Yahoo payout holes.

## Suggested fixes (reported, not made)
1. Paper test: make the micro-cost column the headline for S1, and add a financing line to S2 (bills + 1.5% on
   borrowed money, nothing on short proceeds), or size S2 to at most 2 times gross.
2. Get S1's real fills: a broker paper account that returns fill prices, or a month of tick data around :00 and :30.
3. Judge the last look (2023-26) at micro costs with financing, written into the pass rule before the run, and
   report May 2024 onward on its own line (the only stretch after S1's paper).
4. Bond funds: check each evening's payout against the fund's own monthly count, not only the yearly 1%-to-12% band.
5. Data notes: add the YM 2020-06-30 hole and Yahoo's missing April 2010 distributions.

## Not checked
Tick-level spreads (no quote data for futures or ETFs here; the stored Alpaca files hold stocks for 2016-21 and no
key is on this machine). Survivorship in the fund list. Anything dated 2023 or later.

Sources for costs and the paper's sample: [IBKR margin rates](https://www.interactivebrokers.com/en/trading/margin-rates.php),
[IBKR interest on short proceeds](https://www.interactivebrokers.co.uk/en/accounts/fees/interestPaid_Example2.php),
[Zarattini, Aziz, Barbon (SFI 24-97)](https://www.sfi.ch/de/publications/n-24-97-beat-the-market-an-effective-intraday-momentum-strategy-for-s-p500-etf-spy),
[Vanguard VWEHX](https://investor.vanguard.com/mutual-funds/profile/portfolio/vwehx). Futures fees ($2.25 a side
E-mini, $0.62 micro) are my figures from memory of IBKR's schedule, not looked up today.

## Addendum, 2026-12-04 01:07 UTC: Schwab's costs (Mase: "e-mini should be $4.5 round trip. we're on charles schwab")
`a5_schwab.py`. Schwab charges $2.25 a contract a side, so $4.50 a round trip is right for the COMMISSION. On top
come the exchange and regulatory fees (about $1.40 a side on an E-mini, $0.37 on a micro; from memory, CME's schedule
could not be fetched today) and the spread a market order crosses (one tick on ES is $12.50 a round trip; NQ and YM
$5). Schwab charges the same $2.25 on a micro, which is a tenth of the size.

| S1 Sharpe | round trip, ES / NQ / YM | 2010-13 | 2014-18 | 2019-22 | 12 years (t) | $ a year at $1k daily risk |
|---|---|---|---|---|---|---|
| backtest, $5 a side | $10 | -0.12 | 0.83 | 1.05 | 0.64 (2.2) | 10,141 |
| Schwab commission only | $4.50 | 0.30 | 1.09 | 1.17 | 0.90 (3.1) | 14,296 |
| commission + exchange fees | $7.30 | 0.08 | 0.96 | 1.11 | 0.77 (2.7) | 12,180 |
| E-mini all in (with half the spread) | $19.80 / $12.30 / $12.30 | -0.46 | 0.60 | 0.94 | 0.41 (1.4) | 6,580 |
| micros, commission + fees (E-mini terms) | $52.40 | -3.20 | -1.19 | 0.10 | -1.35 | -21,373 |
| micros all in (E-mini terms) | $64.90 / $57.40 / $57.40 | -3.70 | -1.54 | -0.07 | -1.68 | -26,721 |

- Schwab's fees alone are below the backtest's $10. The spread is the larger part, and with it the E-mini figure is
  a little worse than the audit's first estimate (0.41 against 0.47).
- **Micros at Schwab do not work**: the fixed $2.25 is ten times the cost per dollar traded.
- **Size.** At $1k of daily risk S1 alone is a $131k account, and the rule then wants a median of 0.5 ES, 0.3 NQ and
  0.6 YM contracts (2019-22 prices; fewer at today's higher index). One whole E-mini at the median size needs about
  $264k (ES), $452k (NQ), $212k (YM), and following the rule's 1-to-4 times sizing in whole contracts needs several
  times that. So a small account cannot hold E-minis for S1, and at Schwab its only other choice, micros, loses.
  A broker that prices micros by size (about $0.25 to $0.60 a micro) is the audit's "micros" row: 0.17 on 12 years,
  0.83 on 2019-22.
