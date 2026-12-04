# Kalshi favorites as a maker: note (PREREG_K1.md)

## Counts, written 2026-12-04 00:58 UTC before any return was read (PREREG_K1 section 8)
Tape: every public trade 2021-07..2025-12-31, 598,349 non-combo markets traded; market records for all of them
(14,124 closed in 2026 or are still open: their results are blanked by the loader; 2.7% of lead-band orders, valued
at their last 2025 price). Block trades and KXMVE combos dropped.

| band (price our side pays) | orders (T) | traded through (X) | queue of ten (V) |
|---|---|---|---|
| lead 0.80-0.97 | 338,479 | 223,742 | 223,962 |
| 0.50-0.799 | 297,295 | 234,770 | 234,807 |
| 0.80-0.899 | 245,510 | 180,547 | 180,613 |
| 0.90-0.97 | 258,870 | 160,633 | 160,891 |
| above 0.97 | 177,872 | 69,199 | 74,284 |

Lead band: 1,637 entry days; orders by year 2021 1,070, 2022 9,629, 2023 15,094, 2024 34,543, 2025 278,143; half B
(2025-05 on) holds 222,890 of the 338,479. By category (T / X): Crypto 127,466 / 80,655; Sports 82,846 / 58,822;
Financials and Commodities 56,328 / 32,153; Weather 28,466 / 21,630; Entertainment and Mentions 26,792 / 18,294;
Politics and Elections 9,365 / 7,187; Economics 4,673 / 3,164; other 2,543 / 1,837. 0.03% of orders are in series
the series list no longer carries (counted as other; NASDAQ100* and INX* mapped to Financials by name).
Capacity: after entry, resting orders on our side took enough contracts at our price or through it to fill $1,000
in 32% of orders and $100 in 64%.

Power with these counts: about 1,600 close days. With one position's standard deviation near 0.33 and day
clustering, a mean edge of 1.4% of stake (the published 1.3c) gives t far above 2 for T; the queue of ten is
almost the same set as X (the level rarely trades ten times our size), so V adds nothing to X.

Things to keep in mind when reading the rows (seen in counts, not in returns): 38% of lead orders are hourly and
daily bitcoin and ether range markets, and two thirds of all orders are from the last eight months. The mean over
positions is therefore mostly 2025 crypto and sports; the category rows and the two halves say whether an edge is
broad. KXCITIESWEATHER markets are multi-city bundles without the KXMVE prefix; by the written rule they stay in.

## Result, scored once on 2026-12-04 01:10 UTC (`results/k1_rows.csv`, `results/k1_result.json`; registry KF0001-KF0033)

VERDICT (PREREG_K1 section 7): QUEUE-DEPENDENT. Not a lead. The lead row fails by a wide margin; the
front-of-queue row passes. The edge the papers report is real and it belongs to whoever is first in line.

Lead band 0.80-0.97, positions entered 2021-07..2025-12-31, maker fee charged where the series has one:

| row | positions | mean return a position | t (close day) | half A | half B | cents a contract | win rate / price paid | $ a year at $1k a day | worst drawdown |
|---|---|---|---|---|---|---|---|---|---|
| X, filled only when traded through (LEAD) | 223,742 | -3.75% | -27.4 | -4.54% | -3.35% | -3.26 | 83.7% / 86.7% | -19,243 | -86,726 |
| T, touch (first in the queue) | 338,479 | +1.32% | +13.2 | +0.65% | +1.67% | +1.12 | 88.9% / 87.6% | -1,541 | -16,726 |
| V, queue of ten | 223,962 | -3.74% | -27.3 | -4.53% | -3.34% | -3.25 | | -19,216 | -86,602 |
| T1, touch but one cent worse | 338,479 | +0.17% | +1.7 | -0.48% | +0.51% | +0.12 | | -5,617 | -28,701 |
| every resting fill in the band, per market | 338,479 | +3.19% | +27.2 | | | +1.85 pooled | | | |

The loop's counted bar (t 4.14) is cleared by T and by the all-fills row, in the right direction, and by X in the
wrong one. With the maker fee charged on every series: X -3.97%, T +1.11% (A +0.45%, B +1.46%).

What the rows say:
- The papers replicate. Resting orders in this band earned 1.85c a contract over $4.4 billion of cost (Bartlett
  and O'Hara: 0.82c to 1.91c). The first resting fill in each market earned 1.12c.
- 66% of the orders are later traded through, and those lose 3.75% (they include every favorite that went on to
  lose). The 34% that are never traded through earn about +11% (they nearly all win). An order that is never
  moved is certain to get the first kind and gets the second kind only if the queue reaches it. Break-even needs a
  fill on 65% of the never-traded-through orders.
- Those good fills are small. At the orders never traded through, resting orders on our side took a median of $33
  at our price after we joined (a quarter under $9; 27% had $100 or more; 3.5% had $1,000). So being filled there
  means being first in line for a few tens of dollars.
- One cent of price is the whole edge: stepping in front by a tick (T1) leaves +0.17%, t 1.7, negative in half A.
- Dollars: T at $1,000 a day LOSES $1,541 a year over the whole period although the mean position is positive,
  because 2021-23 lose (T by year: 2021 -2.65%, 2022 -1.37%, 2023 -0.60%, 2024 +0.80%, 2025 +1.60%) and a
  quiet day's few positions each carry more dollars. In 2025 alone T makes $6,254 on $1,000 a day, about $11k of
  capital tied up on average (peak $24k), positions held a median of two hours. X loses every year
  (2021 -8.3% .. 2025 -3.5%).
- Side: T on NO +1.70% (t 14.6), T on YES +0.44% (t 1.6): the published optimism tax (takers over-buy YES).
- Bands (T / X): 0.50-0.799 +4.63% / -6.00%; 0.80-0.899 +1.87% / -3.57%; 0.90-0.97 +0.84% / -2.65%; above 0.97
  -0.11% / -1.92%. The touch edge is larger at middle prices than at favorites and gone above 0.97. So this is a
  resting-order edge, not a favorites edge.
- Categories (T / X): Crypto +2.37% (t 15.1) / -3.04%; Sports +1.02% (t 4.3) / -3.73%; Entertainment and Mentions
  +1.68% (t 5.5) / -2.14%; Financials +0.29% (t 1.3) / -7.05%; Economics +0.02% / -4.02%; Weather -0.15% / -3.32%;
  Politics -0.06% / -2.82%; other +1.10% (t 1.5) / -2.66%. No category's X row is positive, so none is carried.
- Timing (T): entered under an hour before the close +2.08% (t 14.0); 1h to 24h +0.79%; 1 to 7 days +0.79%; over 7
  days +0.53% (t 1.4). The edge is largest where the market is fastest (hourly crypto, live games), which is where
  a slow account is least likely to be first.
- Series with a maker fee (4% of T orders): T +0.84% (t 2.0), X -4.33%.
- Null check before the run (coin-flip outcomes at the entry price): X +0.09% (t 1.1), T +0.10% (t 1.4),
  T1 -1.04% as built. The scorer does not make an edge.

Limits: no order-book depth exists in the history, so the two fill models bracket the truth instead of measuring
it. "First in the queue" assumes we were the resting order in the first qualifying trade of every market, which
nobody can be. 2.7% of positions were valued at their last 2025 price. The all-fills row weights a market once
however large; pooled by contracts it is 1.85c.

Closed on these years as written: no other band, side or fill rule is tried. 2026 stays sealed and unread.
What would settle it (the coordinator's call): a forward paper test that records the live order book every few
seconds for a fixed list of markets, places simulated resting bids with their real queue position, and counts
fills from the live tape. It needs no account and no orders. A cheaper first step is to measure how often the
best bid on the favorite side has room for a one-tick improvement, since T1 shows a full cent costs the edge but
the 2026 tick is a tenth of a cent in the middle of the range.

Counts: 33 scored rows, KF0001-KF0033. No confirmatory slot, no look. Ledger N unchanged.

## Closed (coordinator, 2026-12-04 01:21 UTC)
"No queue paper test; even first-in-queue loses money a year after costs, so the lane closes." The tape and market
records are kept at /mnt/project-files/mentorship/data/kalshi/ (README there) for the thread "Price Kalshi
contracts with forecast models" (registry prefix KM), which uses the same split.
