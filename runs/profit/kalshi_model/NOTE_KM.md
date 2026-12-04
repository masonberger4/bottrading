# Kalshi priced by a model (lane KM): note

Thread "Price Kalshi contracts with forecast models". Pre-registrations: `PREREG_KM1.md` (weather), `PREREG_KM2.md`
(S&P 500, Nasdaq-100, bitcoin). Both were pushed before any Kalshi price, record or result was in the container.
Public data only, no account, no orders. Choosing period to 2025-12-30; 2026 sealed and unopened.

## KM1: daily city high temperature (scored once, 2026-12-04 01:45 UTC)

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
