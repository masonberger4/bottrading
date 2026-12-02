# Volatility regime filter (batch `c17_vol.json`, 2026-12-02)

Question (Mase 23:48 UTC): the two rules looked at outside 2019-22 made money in 2016 and 2019-22 and lost in calm
2017-18. Do the loop's near-miss rules earn their result on high-volatility days, so a regime filter would help?

**Answer on 2019-22: no.** None of the 9 filtered versions is better than its base's other trades. Nothing passes,
nothing is kept.

## What was fixed before any result
Three measures, all known before the entry's trading day starts (`vol.py`):
- `atr20_hi`: the market's 20-day average daily range is above its median of the 252 days before.
- `atr20_top`: that average is in the top third of its last 252 days.
- `vix_hi`: the VIX closed at 20 or more the day before (free Cboe history).

Three bases: H0188 (15m arrays, liquidity target, liquidity behind the trade taken first), H0080 (15m arrays + daily
draw bias), H0057 (15m fair value gap after a sweep). 3 x 3 = 9 rows, committed in `batches/c17_vol.json` (c747594)
before the run. No other split was looked at.

## Result, 2019-22, $ at $1k risk a trade (no sizing cap)
"vs rest" is the high-volatility trades against the same base's trades on the other days (day-clustered t; 2 needed).

| base | filter | trades | R | t | vs rest | markets | years | $ | drawdown |
|---|---|---|---|---|---|---|---|---|---|
| H0188 | none | 12,436 | +0.157 | 3.56 | | 3/3 | 4/4 | $1,948,834 | $195,312 |
| H0188 | atr20_hi | 4,337 | +0.125 | 1.70 | -0.54 | 3/3 | 3/4 | $540,362 | $217,967 |
| H0188 | atr20_top | 2,756 | +0.095 | 1.01 | -0.75 | 3/3 | 2/4 | $262,124 | $131,623 |
| H0188 | vix_hi | 4,705 | +0.199 | 2.70 | +0.74 | 3/3 | 4/4 | $935,205 | $162,512 |
| H0080 | none | 17,640 | +0.039 | 2.19 | | 3/3 | 4/4 | $691,447 | $158,759 |
| H0080 | atr20_hi | 9,243 | +0.057 | 2.25 | +1.04 | 3/3 | 3/4 | $524,459 | $158,759 |
| H0080 | atr20_top | 6,701 | +0.049 | 1.66 | +0.43 | 3/3 | 4/4 | $327,551 | $156,781 |
| H0080 | vix_hi | 9,904 | +0.054 | 2.35 | +0.95 | 2/3 | 4/4 | $537,507 | $158,759 |
| H0057 | none | 10,382 | +0.060 | 2.65 | | 3/3 | 4/4 | $618,033 | $104,671 |
| H0057 | atr20_hi | 5,400 | +0.038 | 1.33 | -1.00 | 2/3 | 2/4 | $206,579 | $164,048 |
| H0057 | atr20_top | 3,989 | +0.037 | 1.10 | -0.81 | 2/3 | 2/4 | $149,056 | $143,790 |
| H0057 | vix_hi | 5,915 | +0.083 | 2.99 | +1.19 | 3/3 | 4/4 | $492,010 | $71,505 |

These numbers are from a run on a copy of the ledger (controls passed: planted edge found at t 8.6, random levels flat).
The rows become official, and are counted (N +9), when the loop runner runs the same file.

## Reading it
- The largest "vs rest" is 1.19, and four of nine are negative. Two of the three bases did better on calm days by the
  range measure (H0188 +0.174 R calm against +0.125 R wide-range).
- The VIX filter leans the right way on all three bases (+0.7 to +1.2) but nowhere near 2, and it removes about 60% of
  the dollars for no better drawdown except on H0057.
- The range measure does not even describe the losing years: it flags 76 to 93% of 2018 as high volatility (2018 lost)
  and 0 to 11% of 2023.
- So the calm-years story does not hold up inside 2019-22. The 2017-18 losses look like the rules not carrying over,
  not a regime that a filter can step around.

## Limits
- The idea came from seeing 2016-18 by year, so 2016-18 could not be a clean check of it. Nothing outside 2019-22 was
  looked at here, and no look is asked for.
- 2019-22 is itself mostly high volatility by VIX (85% of 2020, 90% of 2022), so the calm side is mostly 2019 and 2021.
- Prices are back-adjusted (D27); the range flags compare a market with its own last 252 days, which is little affected.
