# Stage 1 note: arrays alone (cycle 1, 2026-12-02)

Question: does price react at each PD array, taken alone, more than at a random level, and is that worth trading?

Data: ES + NQ + YM, fixed-roll 1m bars, 2019-22 only. 3.3 million rows in the period (arrays and their controls).
Arrays from the engine's detectors in `mentorship/levels.py` on 1m, 5m, 15m, 60m, 240m and daily bars, plus the previous
day's and week's high and low and the opening gaps. Trade: limit at the array's near edge on its first touch (02:00 to
15:30), stop 0.20% away, target 2R, flat at 16:00, $5 a side. Statistics are per trade at $1k risk, with trades on the
same day treated as one cluster.

## Controls (gate 0): passed
- Planted signal (a fake layer right 5 points more often): found, t = 21.0.
- Random levels scored as if they were arrays: -0.033 R a trade, t = -9.1. Not positive, as it should be.

## Result: 44 hypotheses, 0 pass gate 1 (N is now 144, bar 3.58)

- **No array is profitable on its own.** The best is the 15m breaker: +0.019 R a trade after costs on 4,657 trades,
  t = 0.9 (bar 3.5), and it is negative at 2x costs. Every other array is between +0.01 and -0.25 R.
- **Price does react at some arrays more than at random levels.** Better than their own control with t above 3:
  5m and 15m inversion gaps (4.2, 4.0), 15m volume imbalance (4.1), 60m inversion gap (3.7), 5m and 15m fair value gaps
  (3.7, 3.3), 15m order block (3.3), 5m breaker (3.1), 1m gaps (3.1 to 3.7). The size of the advantage is about 0.015 to
  0.075 R a trade over the control: real, but the arrays still only break even after costs.
- **No sign of a reaction:** 240m and daily arrays of every kind, rejection blocks and mitigation blocks on every
  timeframe, order blocks at 60m and above, the previous day's and week's high and low, the opening gaps. Rejection
  blocks are clearly negative (5m -0.035 R, t -6.5; 15m -0.052 R, t -6.2).
- Old highs and lows lose when faded (-0.15 to -0.25 R, t about -2.8). That is the direction ICT would expect (they
  are liquidity to be run, not levels to fade), but as a stand-alone trade the other way it was not tested here.

## What stage 2 starts from
- Stop rule 1 (no array beats random levels) is **not** triggered, so the loop goes on.
- Promoted (best three that beat their control, by R a trade): **15m breaker, 15m inversion gap, 15m fair value gap.**
  Stage 2 adds one condition to each: bias columns, premium / discount, session, liquidity taken, SMT, DXY.
- Retired from stage 2 unless a later note revives them: rejection blocks, mitigation blocks, daily and 240m arrays as
  entry arrays. They can still be used as a *condition* (for example a 15m gap inside a daily array).
- The honest bar: a condition has to add about +0.10 R a trade to a base near zero, on at least 300 days, to pass.

## Limits of this stage
- The random-level control is touched later than the real array (median 34 minutes after it is known against 2), since
  real arrays form next to price. So "beats random levels" partly measures entering soon after a fast move. Stage 2
  should add a second control matched on time of day and minutes since the move.
- Order block here is the last opposite candle before the candle that made a gap [our interpretation]; the engine's
  setup-specific order block rules are narrower.
- The first run of this stage used day-averaged R, which overstated arrays that trade little on bad days (15m breaker
  showed t = 3.35). It was corrected to per-trade R with day clustering before anything was promoted; the ledger holds
  the corrected numbers. The 44 tries are counted once.
- Plain-trade results are before the engine: fills are at the limit price on a 1m touch, with no queue or slippage
  beyond the $5 a side.
