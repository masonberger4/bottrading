# KM1, the lane's own look at sealed 2026: rule written before anything dated 2026 was read
(written 2026-12-04 about 01:55 UTC; the coordinator ruled at 01:42 UTC to take the look)

What is looked at: row KM0001 of `PREREG_KM1.md` exactly as written and as scored on the choosing years
(day-ahead taker, model minus price minus fee >= 5 cents, price paid 0.05 to 0.95, first qualifying trade of a
market, held to settlement; same eight cities and series, same frozen model in `wx_model.py`, same fee, same
statistics). Nothing is re-fitted: the model's walk-forward spread simply keeps rolling into 2026.

Window: climate days 2025-12-31 (sealed until now because its markets closed in 2026) to 2026-12-01, markets
that have a Kalshi result. One run.

PASS: row KM0001 on that window is positive after fees with t >= 1.5 clustered by climate day, AND the same
positions paying one cent more (row KM0002) are still positive. Otherwise FAIL, and the weather taker rule is
closed: no other margin, band, window, city set or model is tried on 2026.

Reported beside it as information, never as the pass rule (coordinator's request): dollars a year when each
position's size is capped by the contracts actually traded in the trade behind the entry, at $1,000 and at $100
a day, in total and by city with Los Angeles shown; by quarter; the same capacity table for the choosing years
from the positions already scored.

Data, all free and public: Kalshi's trades and market records of 2026 for the series of PREREG_KM1 section 3;
the National Blend station text and the NWS climate reports for 2026 from the Iowa Environmental Mesonet. At the
time this file was committed none of these had been requested.

Counts: look rows are not counted in the shared total; they are written with ids KML001 and KML002.
If it passes: the proposal to the coordinator is a forward paper test that records the live order book at the
open (size at the offer), since fill size is the real limit. No real orders in any case.
