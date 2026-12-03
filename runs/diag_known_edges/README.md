# Can the loop's scoring find a known edge? (positive-control check, 2026-12-03)

Diagnostic only. Nothing here is a candidate, nothing was written to `runs/loop/ledger.csv`, and no bar from 2023 on was
read. Script: `known_edges.py` (build / score / plant / costs). Prints: `score_print.txt`, `plant_print.txt`,
`costs_print.txt`. Table: `/mnt/project-files/mentorship/loop/diag_known_edges/`.

Everything goes through the loop's own parts: `events.simulate` (trades), $5 a side (costs), `gates.evaluate`
(day-clustered t), `gates.gate1` at the ledger's count (N = 1,407, bar t 4.13) and `gates.keep_track` (t 2.0).

## Answer

1. **The pipeline measures correctly.** A planted edge is recovered at the planted size (about 0.014 R a basis point with a
   0.5% stop, the rest is clipped by the stop), and buy-and-hold close to close 2019-22 comes out at +0.033 R a day at a
   1% stop, which is the index's real rise.
2. **The bar only sees very large edges.** To clear t 4.13 on 2019-22 a daily rule needs about +0.15 to +0.18 R a trade
   after costs on every day (10 bp a day passes half the time, 12 bp 19 of 24, 15 bp always). That is a yearly Sharpe of
   about 2 or more. A rule that trades half the days needs 15 to 20 bp. The keep track (t 2, every year, every market)
   catches about half of 6 to 8 bp edges (Sharpe about 1.2 to 1.6).
3. **Every published effect fails, by a wide margin.** They are real but small here: Sharpe 0.2 to 0.5 on 2019-22.
   So "1,407 tries, 0 pass" says there is no very large edge. It does not say there is no edge of the published kind.
4. **Costs and fills are not harsh.** $10 a round trip is about 0.8 tick on ES; a real market-in, stop-out trade costs
   more. Fills are slightly kind: a coin-flip day trade makes +0.015 R before costs (64 draws). What does hurt is tight
   stops: the zone-stop trade on 1m to 15m arrays pays 0.10 to 0.27 R a trade in costs, against 0.023 R for the 0.20% stop.

## Published effects, ES + NQ + YM pooled by day, $1k risk, stop 1% (r_a), net of costs

| effect | 2019-22 R | t | Sharpe | vs coin t | 2016-18 R | t | Sharpe | gate 1 |
|---|---|---|---|---|---|---|---|---|
| overnight (16:00 to 09:30), long | +0.008 | 0.46 | 0.23 | 1.56 | +0.021 | 1.71 | 0.99 | fail |
| intraday (09:30 to 15:59), long | +0.017 | 0.80 | 0.40 | 1.15 | -0.001 | -0.05 | -0.03 | fail |
| close to close, long (equity premium) | +0.029 | 1.07 | 0.53 | 1.08 | +0.023 | 1.21 | 0.70 | fail |
| turn of month (last day + first 3) | +0.061 | 0.95 | 0.48 | 0.45 | +0.017 | 0.38 | 0.22 | fail (193 days) |
| other days | +0.021 | 0.71 | 0.36 | 1.55 | +0.025 | 1.16 | 0.67 | fail |
| 12-month trend sign, long or short | +0.010 | 0.40 | 0.20 | -0.34 | +0.028 | 1.18 | 0.68 | fail |

Signs agree with the literature (overnight drift strong 2016-18 and intraday flat; turn-of-month days about three times an
ordinary day on 2019-22), sizes are a tenth to a quarter of the bar. 12-month trend on the 11 HistData markets was the
loop's own cycle 57 (+0.003 R, t 0.11) and is not repeated here.

## Planted edge in the real 1-minute bars, 2019-22 (24 draws of days and sides a row)

A drift of X bp of price is added between the 09:30 open and the 15:59 close, up or down by coin flip, same days on all
three markets. The rule trades the planted side at 09:30, stop 0.5%, no target, flat 15:59.

| planted bp a day | net R | mean t | gate 1 pass | keep or pass |
|---|---|---|---|---|
| every day: 0 | +0.007 | 0.17 | 0/24 | 0/24 |
| 4 | +0.063 | 1.71 | 0/24 | 6/24 |
| 6 | +0.090 | 2.43 | 1/24 | 10/24 |
| 8 | +0.119 | 3.20 | 3/24 | 13/24 |
| 10 | +0.148 | 3.93 | 10/24 | 19/24 |
| 12 | +0.177 | 4.67 | 19/24 | 23/24 |
| 15 | +0.223 | 5.83 | 24/24 | 24/24 |
| half the days: 8 | +0.117 | 2.20 | 0/24 | 7/24 |
| 12 | +0.174 | 3.25 | 4/24 | 16/24 |
| 15 | +0.220 | 4.09 | 11/24 | 19/24 |
| 20 | +0.293 | 5.33 | 20/24 | 22/24 |

For scale: 10 bp a day on every day is about +$148 a trade at $1k risk, about $440k over the four years on three markets.

## Costs, from the ledger's own 2019-22 rows (1,271 rows with a usable t)

- Cost a trade: median 0.023 R, 90th percentile 0.024 R, largest 0.419 R.
- After costs: mean +0.002 R, 99 rows at t 2 or more (29 expected by chance, but the rows overlap heavily), 0 at the bar.
- Before costs: mean +0.028 R, 228 rows at t 2 or more, 13 at the bar. All 13 are the 15m promoted arrays with a
  day filter (H0100, H0113, H0115) or H0188 exit variants; H0188 already failed outside 2019-22.
- ES event table, fixed 0.20% stop, before costs: real arrays +0.014 to +0.019 R a touch on 1m to 15m, random levels
  -0.023 to +0.001 R. So the arrays carry about 0.02 to 0.04 R before costs and the 0.023 R cost takes it.

## What follows (for the coordinator to decide)

- The count-corrected bar is right for a search over 1,400 loosely chosen rules. It is the wrong test for one rule with
  strong outside evidence. Such a rule, pre-registered alone, could be judged at t 2 on 2019-22 plus a repeat on 2016-18,
  as cycle 56 did.
- More power needs more independent days or markets, not more rules: every new rule lifts the bar and none adds data.
- Data note: the back-adjusted ES file sits about 800 points above the real contract in 2019, so a "0.5% of price" stop
  is about 29% wider than 0.5% of the real price. R and cost maths are unaffected.
- Caveat: the +0.015 R coin-flip result may be kind fills (a stop gapped through is filled at the stop price) or real
  intraday trend; this check does not separate them.
