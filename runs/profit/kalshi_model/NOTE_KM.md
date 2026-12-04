# Kalshi priced by a model (lane KM): note

Thread "Price Kalshi contracts with forecast models". Pre-registrations: `PREREG_KM1.md` (weather), `PREREG_KM2.md`
(S&P 500, Nasdaq-100, bitcoin). Both were pushed before any Kalshi price, record or result was in the container.
Public data only, no account, no orders. Choosing period to 2025-12-30; 2026 sealed and unopened.

## KM1: daily city high temperature (scored once, 2026-12-04 about 01:40 UTC)

Data: 5,288,694 trades in 32,728 markets of the eight cities (2021-08..2025-12); ranges read for 32,633 markets
from subtitle and strikes without the result fields (6 dropped for no day in the ticker, 5 unreadable, 84 sealed).
1,187,469 trades fall in the day-ahead window with a model price (2021: 10,038; 2022: 60,596; 2023: 62,065; 2024:
179,263; 2025: 875,507), in 30,671 markets on 1,600 days.

Counts before any return was read: lead rule 18,658 positions on 1,594 days (half A 9,129, half B 9,529); resting
bids traded through 31,329.

Dry run (no results): with outcomes drawn from the model, the taker rows earn about their margin and the mechanics
check out. With outcomes drawn from each market's LAST traded price in the window, the taker rows still showed a
gain (row 1: +1.6 cents, t 6.9) and the resting rows a loss. So that draw is not a clean null: prices early in the
window drift toward where the model already is. It was recorded as seen and nothing was changed.

THE RUN (`results/km1_run.txt`, `results/km1_rows.csv`):

| row | what | positions | days | return per dollar | t by day | to 2024 | 2025 | $/yr at $1k a day | drawdown |
|---|---|---|---|---|---|---|---|---|---|
| KM0001 | taker, margin 5c (LEAD ROW) | 18,658 | 1,594 | +11.7% | 7.60 | +19.2% (t 8.68) | +4.5% (t 2.12) | 64,265 | -10,727 |
| KM0002 | same, one cent worse | 18,658 | 1,594 | +6.8% | 4.87 | +14.2% | -0.3% | 46,572 | -11,304 |
| KM0003 | margin 3c | 21,101 | 1,595 | +9.2% | 6.46 | +17.1% | +1.6% | 55,354 | -9,489 |
| KM0004 | margin 8c | 14,837 | 1,582 | +14.7% | 8.29 | +22.9% | +7.0% | 73,814 | -11,674 |
| KM0005 | margin 12c | 10,106 | 1,529 | +20.1% | 8.78 | +31.5% | +9.2% | 99,055 | -12,488 |
| KM0009 | resting bid 3c under, traded through (SECOND LEAD ROW) | 31,329 | 1,597 | -10.4% | -14.79 | -9.4% | -11.5% | -42,754 | -194,042 |
| KM0010 | resting bid 3c under, touch | 33,086 | 1,597 | -9.0% | -13.36 | -7.7% | -10.3% | -37,001 | -169,640 |

Verdict by the written rule (section 9): LEAD on the taker row (t >= 2, both halves positive, one cent worse still
positive overall). The resting-order route failed. Sent to the coordinator, who rules on a sealed 2026 look.

What weakens it, from the same run:
- It fades by year: 2021 +44.8%, 2022 +25.2%, 2023 +28.2%, 2024 +9.8%, 2025 +4.5% (1.4 cents a contract).
  One cent worse, 2025 is -0.3%.
- It sits at the open: trades priced off the 07 UTC run (the first hours after the market opens) earn 5.2 cents a
  contract (t 8.4); off the 13 UTC run 2.2 cents; off the evening runs 1.4 to 1.6 cents (t under 1).
- It is thin: the trade behind an entry covers our order in 4.3% of positions at $1,000 a day and 42% at $100 a
  day. The dollar lines assume every order fills at the taker's price. They are a paper figure.
- By city: Chicago, Miami, Austin, New York carry it; Los Angeles is negative (-6.9%, t -1.35).
- The tape's own takers in the same window lose 4.9% a trade (t -5.9): the rule picks 1.6% of their trades.
- The model alone is as good a forecaster as the first traded price (Brier 0.1416 against 0.1414) and the two
  each carry about half the information (slope on model minus price 0.50, t 22).
- The NWS climate report read here matches Kalshi's result on 99.98% of 30,609 markets.

Limits: fills are inferred from the trade tape, not from the order book; a real order needs depth beyond the
taker's own trade. The forecast availability lag (3 hours) was a cautious guess, not measured per run.

## KM2: S&P 500, Nasdaq-100 and bitcoin ranges (scored once per class, 2026-12-04 about 01:44 UTC)

Data: 8,500,451 trades of the index and bitcoin range series; underlying from SPY and QQQ minutes (variance
inputs only, coordinator's ruling), Yahoo index closes and Coinbase BTC-USD minutes. Our ES/NQ files stayed
unopened. Counts and the dry run: `results/km2_counts_dry.txt`. THE RUN: `results/km2_run.txt`, `results/km2_rows.csv`.

| row | what | positions | days | return per dollar | t by day | to 2024 | 2025 | $/yr at $1k a day | drawdown |
|---|---|---|---|---|---|---|---|---|---|
| KM0016 | index: taker, margin 5c (LEAD ROW) | 15,084 | 483 | +0.6% | 0.31 | -0.0% | +0.7% | -6,307 | -21,859 |
| KM0017 | index: same, one cent worse | 15,084 | 483 | -2.4% | -1.31 | | | -14,537 | -30,328 |
| KM0020 | index: resting bid 3c under, traded through (SECOND LEAD ROW) | 30,414 | 484 | -7.8% | -6.78 | | | -15,739 | -39,282 |
| KM0023 | bitcoin: taker, margin 5c (LEAD ROW) | 30,420 | 569 | +4.9% | 4.45 | +17.8% (t 4.5) | +3.7% (t 3.3) | 26,211 | -4,345 |
| KM0024 | bitcoin: same, one cent worse | 30,420 | 569 | +1.6% | 1.61 | +13.1% | +0.6% | 15,156 | -8,667 |
| KM0026 | bitcoin: margin 8c | 18,429 | 548 | +7.1% | 5.10 | +23.2% | | 40,257 | -5,245 |
| KM0027 | bitcoin: resting bid 3c under, traded through (SECOND LEAD ROW) | 83,326 | 575 | -2.2% | -4.42 | +2.3% | -2.6% | -4,505 | -11,434 |

Verdicts by the written rule (section 9, bar 2.5): index CLOSED. Bitcoin LEAD on the taker row; its resting-order
route failed.

What weakens the bitcoin row, from the same run:
- 27,053 of the 30,420 positions are entered 30 to 60 minutes before the expiry, where the model's price is up to
  a minute old. The takers we buy alongside are most likely fast traders lifting a stale quote; a slower order
  would not get their price. Fill is the open question.
- It fades: 2024 +17.8%, 2025 +3.7% (1.8 cents a contract); one cent worse, 2025 is +0.6%.
- t clustered by month is 2.62 against 4.45 by day.
- The tape's own takers in the window lose 9.1% a trade (t -17.3). The model beats the first traded price as a
  forecaster here (Brier 0.1058 against 0.1111; slope on model minus price 0.83, t 52.6), which again points at
  stale prices more than at a better model.
- Capacity is better than weather: the trade behind an entry covers a $1,000-a-day order in 42% of positions and
  a $100-a-day order in 80%.

For the index the model adds little to the price (slope 0.17, Brier 0.1385 against the price's 0.1353).

## Looks at sealed 2026
Weather: `LOOK_KM1.md` (rule pushed 01:43 UTC, before any 2026 data). Bitcoin: `LOOK_KM2.md` (rule pushed 01:53
UTC). Results are added below when each look has been made once.

Storage: the shared trade tape was deleted on 2026-12-04 at the coordinator's request (it is public and can be
downloaded again; it is not on GitHub). This lane's slices are in `mentorship/data/kalshi/km_slices/`.

### Weather look, counts before any 2026 result was read (2026-12-04 02:05 UTC)
Seven cities have 2026 markets under the pre-registered series (Houston has none, so it is out by the written
universe): 14,112 markets on 336 climate days, 2,781,627 day-ahead trades. 2,439,893 trades have a model price,
on 296 days; lead rule positions 9,223 (about 1,180 to 1,390 a city).
40 days have no model price, 2026-05-07 to 2026-06-15, in every city: in early May 2026 the archive's National
Blend text runs move from 01/07/13/19 UTC to 00/06/12/18 UTC, and the frozen model prices a run hour only once
it has 45 past errors of that same hour ("at least 45 past errors or no trade"). The rule is left as written;
those days simply have no position. The 3-hour availability lag was a guess for the old run hours and is
unverified for the new ones.

### Weather look at sealed 2026: made once, 2026-12-04 02:05 UTC (`results/km1_look.txt`)
| row | positions | days | return per dollar | t by day | cents a contract | $/yr at $1k a day | drawdown |
|---|---|---|---|---|---|---|---|
| KML001 (KM0001 as written) | 9,223 | 296 | +5.2% | 1.90 | 1.9 | 12,476 | -12,171 |
| KML002 (one cent worse) | 9,223 | 296 | +0.2% | 0.08 | 0.9 | -3,339 | -16,870 |

By the written rule: PASSED (positive, t >= 1.5, and the return per dollar one cent worse is still above zero).
It passes by the letter only:
- One cent worse the mean return per dollar is +0.2% (t 0.08) and the dollar line is negative (-$3.3k a year).
- By quarter: 2026 Q1 +6.3% (t 1.3), Q2 +24.7% (t 3.6, 51 days), Q3 -0.5%, Q4 -9.9% (t -1.7). The gain comes from
  the old 07 UTC run (+22%, t 3.9, to 5 May). On the new run hours (from mid June) the rule loses: 06 UTC -2.1%,
  12 UTC -9.4% (t -2.0), 00 UTC -33%, 18 UTC +18%.
- Capped by the contracts actually traded behind each entry (information only): $1,917 a year at $1,000 a day and
  $638 a year at $100 a day. The trade covers a $1,000-a-day order in 2.0% of entries and a $100-a-day order in
  26%. Choosing years, same cap: $2,782 a year at $1,000 a day, $2,068 at $100 a day (2025 alone: $2,665 and
  $1,233). By city in `results/km1_look_capacity.csv`; Los Angeles: +1.3% a dollar, capped -$267 a year at
  $1,000 a day (choosing years: -6.9%, capped -$99).
So the rule is real on paper and too small to matter: the money it can actually reach is about $2k a year.

### Where the lane stands (stopped 2026-12-04 19:01 UTC at Mase's request)
- Weather (KM1): scored, 2026 look made once: passed by the letter, too small to trade (coordinator agreed).
- Index (KM2): closed. Bitcoin (KM2): lead on the taker row; its 2026 look is NOT made. The rule is pushed
  (`LOOK_KM2.md`), the code is `look_km2.py`, the 2026 Coinbase minutes are in `mentorship/data/kalshi_px/coinbase/`,
  and the list of 319,761 traded 2026 bitcoin markets (2,208,676 untraded left out) is saved at
  `mentorship/data/kalshi/km_slices/look_2026/km2_btc_markets_2026.jsonl.gz`. That file carries results; no
  2026 bitcoin trade has been downloaded and no 2026 bitcoin result has been read or scored.
- To finish the bitcoin look: copy that file to `/home/user/km_look2/kalshi/markets_by_ticker.jsonl.gz`, then
  `python -m runs.profit.kalshi_model.look_km2 trades`, `build`, `score` (once).
- Not started: round 3 family 2 (Kalshi contracts settled on public tallies).
