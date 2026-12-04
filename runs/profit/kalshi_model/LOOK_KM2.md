# KM2 bitcoin, the lane's own look at sealed 2026: rule written before anything dated 2026 was read for it
(written 2026-12-04 about 02:10 UTC; the coordinator ruled at 01:47 UTC to take the look after the weather look)

What is looked at: row KM0023 of `PREREG_KM2.md` exactly as written and as scored on the choosing years (bitcoin
hourly and daily ranges and levels, series BTC, BTCD, KXBTC, KXBTCD; taker, model minus price minus fee >= 5
cents, price paid 0.05 to 0.95, first qualifying trade of a market, entered within the 12 hours before the expiry
and not in its last 30 minutes, held to settlement; the frozen model of `px_model.py` on Coinbase BTC-USD
1-minute candles; same fee; same statistics). Nothing is re-fitted: the variance profile and the walk-forward
scale simply keep rolling into 2026. The index class is closed and is not looked at.

Window: expiries on New York dates 2025-12-31 to 2026-12-01, markets that have a Kalshi result. One run.

PASS: row KM0023 on that window is positive after fees with t >= 1.5 clustered by expiry day, AND the same
positions paying one cent more (row KM0024) are still positive. Otherwise FAIL, and the bitcoin taker rule is
closed: no other margin, band, window, series or model is tried on 2026.

Reported beside it as information, never as the pass rule (coordinator's request, to gauge the stale-quote risk):
- the row restricted to entries where the model's price is under 10 seconds old (the entry trade falls less than
  10 seconds after the close of the Coinbase minute the model used);
- the row restricted to entries whose trade was not part of a burst (no other trade in any market of the same
  expiry within the same clock second);
- both restrictions together; the same three lines for the choosing years from the positions already scored;
- dollars a year with each position capped by the contracts traded behind its entry, at $1,000 and $100 a day;
  by quarter; by minutes to expiry.

Data, all free and public: Kalshi's 2026 market records and trades of the four series (only markets whose record
shows traded volume; trades between 12 hours and 30 minutes before each expiry, which is the whole entry
window), Coinbase BTC-USD 1-minute candles of 2026. At the time this file was committed none of these had been
requested.

Counts: look rows are not counted in the shared total; ids KML003 and KML004.
If it passes: it joins the weather rule (if that passed) in one forward paper book that records the live order
book, since a fill at the taker's price is the open question. No real orders in any case.
