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
