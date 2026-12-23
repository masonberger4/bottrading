# Tuesday-to-Wednesday ES hold (Mase's rule, 2026-12-23): not shown to make money

Buy one contract at 15:59 New York on Tuesday, sell at 15:59 on Wednesday, no stop. Rule and pass test: `PREREG.md`,
pushed before the run (442b536; sizing changed to contracts before the run on Mase's word). `python3 runs/tuewed/tuewed.py`.

374 trades, 2010-09..2013 and 2019-22. 2014-18 and 2023 on were not read. Schwab costs: $19.80 a round trip on ES, $6.49 on MES.

| after costs | total | a trade | wins | worst trade | largest drawdown |
|---|---|---|---|---|---|
| one ES | $23,082 | $62 (t 0.70) | 55% | -$7,957 | -$17,367 |
| one ES, 2010-13 | -$6,414 | -$38 | 52% | -$2,595 | -$14,439 |
| one ES, 2019-22 | $29,496 | $143 | 58% | -$7,957 | -$17,367 |
| one MES | $621 | $2 (t 0.19) | 52% | -$800 | -$2,285 |

MES did not trade before May 2019; earlier MES figures are ES prices at MES size and cost.
A year ends up or down on one ES as: 2010 (from Sept) $3,488, 2011 -$6,330, 2012 -$1,995, 2013 -$1,577, 2019 $4,172,
2020 $10,858, 2021 $5,633, 2022 $8,833.

**The written test fails on all three counts:** t after MES costs is -0.38 in percent terms (needs 2); 2010-13 is negative; and the
hold makes less than the average of the other weekdays (3.9 bp a trade against 7.0, before costs).

| hold, bp a trade before costs | ES 2010-13 | ES 2019-22 | both (t) | SPY less bills 1993-2010 (t) |
|---|---|---|---|---|
| Mon-Tue | 16.7 | 15.4 | 16.0 (2.47) | 5.1 (1.16) |
| **Tue-Wed** | -1.9 | 8.7 | **3.9 (0.64)** | 3.1 (0.78) |
| Wed-Thu | 13.5 | -1.9 | 5.0 (0.73) | -2.1 (-0.51) |
| Thu-Fri | 11.9 | 5.5 | 8.4 (1.40) | -1.5 (-0.39) |
| Fri-Mon | -2.8 | -0.3 | -1.5 (-0.19) | 6.2 (1.23) |

Monday to Tuesday is the best of five, seen after the fact, so its t of 2.47 overstates it. It is not a tested rule. The
Thu-Fri control leaves out 30 contract-roll days.

Description only: the 50 Fed-decision Wednesdays made 18.7 bp a trade (t 1.05), the other 324 made 1.7 (t 0.25).

Checks: the trades correlate 0.996 with SPY's own Tuesday-to-Wednesday returns (3.9 bp against 3.8). Of 383 Tuesdays, 9
are skipped, each for a full closure on one of the two days: 2012-07-03, 2012-10-30 (storm), 2012-12-25, 2013-01-01,
2013-12-24, 2013-12-31, 2019-01-01, 2019-12-24, 2019-12-31. Two trades end on a 13:00 close.
The limit of the test: with 374 trades only an edge of about 12 bp a trade would stand out, so this is "not shown", not
"proved absent".

Counts: 7 rows TW0001-TW0007 (shared count 1,741 to 1,748). No look, no confirmatory slot.

## Follow-up: short Friday close to Monday close (Mase, 2026-12-23): nothing

`frimon_short.py`, same prices, years and costs. Asked after the Fri-Mon control above was seen. 333 trades.

| after costs | total | a trade | wins | worst trade | largest drawdown |
|---|---|---|---|---|---|
| one ES | $3,044 | $9 (t 0.09) | 47% | -$9,032 | -$49,074 |
| one ES, 2010-13 | $383 | $3 | 48% | -$1,982 | -$4,783 |
| one ES, 2019-22 | $2,661 | $15 | 46% | -$9,032 | -$49,074 |
| one MES | -$1,197 | -$4 (t -0.34) | 44% | -$908 | -$5,201 |

The trade entered 2020-03-13 made $14,718, more than the whole total. In percent terms the short loses after costs
(-0.5 bp a trade on ES), and SPY less bills rose 6.2 bp a trade over the same hold in 1993-2010.
Two more rows, TW0008 and TW0009 (shared count 1,748 to 1,750). `tuewed.py` rewrites `registry.csv` with its own seven rows only.

## Follow-up: short Fri-Mon, long Tue-Wed, long Thu-Fri (Mase, 2026-12-23): no edge shown

`combo.py`, same prices, years and costs; the 30 Thursday-Friday holds that span a contract roll are kept here. 1,068 trades.

| after costs | total | a trade | wins | worst trade | largest drawdown |
|---|---|---|---|---|---|
| one ES | $55,966 | $52 (t 0.95) | 54% | -$9,032 | -$38,507 |
| one ES, 2010-13 | $4,065 | $8 (t 0.28) | 54% | -$2,595 | -$11,614 |
| one ES, 2019-22 | $51,901 | $89 (t 0.91) | 53% | -$9,032 | -$38,507 |
| one MES | $780 | $1 (t 0.13) | 51% | -$908 | -$4,473 |

By leg on one ES: Thu-Fri long $29,840, Tue-Wed long $23,082, Fri-Mon short $3,044. Holding one ES through the same years
made about $110,825 before roll costs ($42,212 and $68,612), with a largest drawdown of $60,338.

The legs were picked after their results in these years were seen. On SPY less bills in 1993-02..2010-08, which did not
suggest the mix, it lost 1.3 bp a trade before costs (t -0.54, 2,544 trades).
Three more rows, TW0010 to TW0012 (shared count 1,750 to 1,753).
