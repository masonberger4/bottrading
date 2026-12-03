# Independent review of P1 and look 4 of 5 (2026-12-03, thread "Re-check the profitable pair's results")

Asked by the coordinator: re-score P1 and its 2014-18 look from PREREG_P1.md (dc5a992) alone, and check lookahead, costs,
the S1 warm-up days, sealed-year leakage and that the look was run once. Nothing dated 2023 or later was read.

## Verdict
ALL 17 REGISTERED ROWS MATCH. No bug that changes a verdict. One real but small bias (four crash days left out of every
row, below), one wrong number in NOTE.md, two cost cautions for the paper test. Nothing here is a reason to stop paper trading.

## How it was checked
- `rescore.py`: my own S1, S2, S3, scaling and statistics written from the pre-registration's text before I opened
  s1_noise.py / s2_tsmom.py / portfolio.py. It takes only the bar files and the 2014-15 chain (`look_p1.bars_2010_18`,
  data, not a rule) from the lane. `compare_daily.py`: day-by-day against results/p1_daily.csv. `checks.py`: bar clock,
  traded price against the raw file, days dropped as not tradable.
- The frozen scripts were also run once each in a clean checkout: results/p1_rows.csv, p1_result.json, p1_daily.csv and
  look_p1_result.json came out byte for byte the same (git shows no change). The registry is what the frozen code gives.

## Row by row (registered / mine)
| id | row | days | Sharpe | t | t at 2x costs | |
|---|---|---|---|---|---|---|
| PR0001 | S1 sized | 1798 / 1800 | 0.500 / 0.498 | 1.33 / 1.33 | 0.08 / 0.07 | match |
| PR0002 | S1 fixed size | 1798 / 1800 | 0.617 / 0.616 | 1.65 / 1.65 | | match |
| PR0003 | S2 trend | 1798 / 1800 | 0.838 / 0.831 | 2.24 / 2.22 | 2.05 / 2.04 | match |
| PR0004 | S2 long-or-flat | 1798 / 1800 | 0.910 / 0.910 | 2.43 / 2.43 | | match |
| PR0005 | S3 | 1798 / 1800 | 0.722 / 0.720 | 1.93 / 1.92 | 1.90 / 1.90 | match |
| PR0006 | S3 capped | 1798 / 1800 | 0.992 / 0.990 | 2.65 / 2.64 | | match |
| PR0007 | P (JUDGED) | 1678 / 1680 | 1.243 / 1.250 | 3.21 / 3.23 | 2.22 / 2.24 | match, PASS stands |
| PR0008 | P3 | 1678 / 1680 | 1.279 / 1.286 | 3.30 / 3.32 | 2.52 / 2.54 | match |
| PL0001 | S1 sized, 2014-18 | 1247 / 1247 | 0.826 / 0.826 | 1.84 / 1.84 | 0.77 / 0.77 | match |
| PL0002 | S1 fixed size | 1247 / 1247 | 0.868 / 0.868 | 1.93 / 1.93 | | match |
| PL0003 | S2 trend | 1247 / 1247 | 0.035 / 0.035 | 0.08 / 0.08 | -0.13 / -0.13 | match |
| PL0004 | S2 long-or-flat | 1247 / 1247 | 0.079 / 0.079 | 0.18 / 0.18 | | match |
| PL0005 | S3 | 1247 / 1247 | 0.430 / 0.430 | 0.96 / 0.96 | 0.93 / 0.93 | match |
| PL0006 | S3 capped | 1247 / 1247 | 0.559 / 0.559 | 1.24 / 1.24 | | match |
| PL0007 | P (JUDGED) | 1247 / 1247 | 0.694 / 0.695 | 1.54 / 1.55 | 0.57 / 0.57 | match, LOOK PASSED stands |
| PL0008 | P3 | 1247 / 1247 | 0.610 / 0.610 | 1.36 / 1.36 | | match |
| PL0009 | plain mix | 1247 / 1247 | 0.658 / 0.657 | 1.46 / 1.46 | | match |

Dollars a year and drawdowns agree within 1% on every row. Why mine is not identical to the last digit, all three inside
what the text allows: (a) the registered S1 starts one tradable day later in each period (2010-09-23 and 2019-01-24
instead of 09-22 and 01-23) because it does not count the period's first session, which has no previous close, as a
tradable day: 15 days dropped a market, the text says 14; (b) S2 / S3 charge a trade's cost on the day after the trade,
I charge it on the trade day (the two-day sums are equal); (c) the sizing's daily return on a roll day divides by the
old contract's close, mine by the roll-adjusted close (279 days differ, at most 0.002 of a daily standard deviation).
S1 day by day: correlation 1.000000.

## The checks asked for
1. LOOKAHEAD: none in the rules. S1: the noise width uses the 14 tradable days before today, the sizing the 14 sessions
   before today, VWAP only bars up to the decision minute, the fill is the next minute's open. Bars are stamped by their
   start (the volume jump is in the 09:30 bar), so the bar stamped 09:59 closes at 10:00 as the rule assumes. S2 / S3:
   the weight decided on the last trading day of a month earns from the second trading day of the next month; the bill
   rate is the day before's. P: each sleeve is divided by the standard deviation of earlier days only.
   ONE EXCEPTION, in the day filter, not the trading rule: FINDING 1 below.
2. COSTS: applied as written. Each fill costs half of $10 / (point value x that day's 09:30 traded price), a reversal is
   two fills, the 16:00 exit is a fill, the cost is multiplied by the leverage. Traded price = close - adj equals the
   raw vendor price on every bar of 2019-22 and sits on the tick grid on every bar of 2010-18. S2: 2 or 5 bp a side on
   every weight change, 0.5% a year on shorts. See the cautions below for whether $5 a side is enough.
3. S1 WARM-UP DAYS: the note's statement is right. The scaling rule (pre-registered) drops the first 60 scored days of
   each period, 120 days, on which S1 summed to -22.0 daily standard deviations (S2 +5.4). Plain mix over all days:
   Sharpe 0.96, t 2.58 by my scoring (note: 0.97, 2.59). The pass does not depend on it.
4. SEALED YEARS: results/p1_daily.csv holds no date in 2014-18 or from 2023 on; no result file or registry row carries
   a 2023-26 number; the builders, the loaders and PREREG_P1.md are unchanged since dc5a992. Sealed closes enter only as
   signal input (12-month sums, volatility), which the pre-registration allows. The look printed 2014-18 rows only.
5. LOOK RUN ONCE: git cannot count runs, but the record leaves no room for a second rule: the pass rule was proposed
   18:59:17 and approved 18:59:23 (thread messages), the module was committed 19:00:42 with the rule in its docstring and
   has not changed since, the result was committed 19:01:54, 72 seconds later, and one run takes about 30 seconds.
   The stored result is exactly what the committed module produces.

## Findings
FINDING 1 (real, small; verdict unchanged). "Tradable day = at least 380 of 390 regular bars" can only be known after
the close, and "the window" for every row is S1's scored days. The four circuit-breaker days of March 2020 (03-09,
03-12, 03-16, 03-18; 376 or 377 bars because of the 15-minute halt) are therefore missing from ALL eight choosing-year
rows, including the ETF rows, which traded those days. With them in (threshold 370, everything else the same), by my
scoring: P Sharpe 1.20, t 3.10, 2.11 at twice the costs (from 1.25 / 3.23 / 2.24); S2 0.77, t 2.06; S2 long-or-flat
0.57, t 1.53 (from 0.91 / 2.43); S3 0.66, t 1.75; S1 sized 0.49, t 1.32; S1 fixed size 0.56, t 1.50; plain mix 0.91,
t 2.45. P still passes its written test. 2014-18 has no such day (the only days missing there are the 11 scheduled
half-days), so the look is not touched. For the paper bot: the live rule cannot skip a halt day, so it should trade it
and the weekly comparison should use a threshold that keeps such days.
FINDING 2 (note only). NOTE.md says the look's integrity check covered "all 768 days of 2010-13". The module prints 816.
FINDING 3 (cost caution, not a scoring error). $5 a side is the lane's standing figure. Crossing a one-tick spread on ES
costs $6.25 a side before fees, so a market-order ES trade is nearer $8 a side (1.6x). On the micros the paper test
plans to use, fees of about $0.35 exchange plus the broker's commission and half a tick ($0.625 on MES) come to about
$1.2 to $1.5 a side, which is $12 to $15 a side in ES terms (2.5x to 3x; my estimate, the fee from a web lookup). S1
has nothing left at 2x (t 0.08 and 0.77). The paper test should book real micro fees and the bid / ask, not $5.
FINDING 4 (context). The look's pass rule (t >= 1 and S2 positive alone) is a low bar: a portfolio with no edge passes it
about one time in seven, and S2 met "positive alone" by $2.8k in five years (t 0.08; $2.7k by my scoring).

## Not checked
The Databento 2010-15 purchase and the roll chain themselves (earlier reviews; I only confirmed 4 rolls a year, a
zero step at the 2016 join and tick-grid prices), and whether the published settings were chosen without sight of our
data (the timeline, data downloaded 18:52 and the pre-registration committed 18:57, leaves about five minutes).
