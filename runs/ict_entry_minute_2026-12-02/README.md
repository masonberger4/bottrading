# What ICT's entry minute has in common (2026-12-02)

Asked by Mase (2026-12-02, "start both"). Description only: no engine code, default or data changed, and no rule was
tested here. The hypotheses at the end go to the improvement loop, which counts and tests them on 2019-22.

The 78 morning calls ICT made at or after 09:30 earn +0.74 R a trade with a plain entry at his minute
(`runs/ict_calls_oos_2026-12-02` on master). This run measures the market at each of those 78 minutes with the loop's
event table (first touches of PD arrays from the engine's detectors) and plain 1-minute features, everything written
from his side, and compares it with two kinds of control minute:
- **time**: the same minute, market and side on the 20 neighbouring trading days (the cleaner control);
- **day**: every other minute 09:30-11:29 of the same day, same side (flattered by hindsight: on a day he is right,
  later minutes sit higher in his direction).

## Short answer

1. **His minute is the turn, not a PD array.** In 36% of entries price made a new 60-minute extreme *against* him in the
   5 minutes before he entered (26% at the same minute on other days, 12% at other minutes that day). The median entry
   is 11 minutes after the 60-minute low (for a long) and 0.64 of a stop above it, so the plain 0.25% stop sits under
   that low. Five to fifteen minutes later new lows against him almost stop (18%, 12%, 9% against a normal 21%).
2. **He does not chase.** A new 60-minute extreme in his favour in the 10 minutes before entry: 9 to 12%, against a
   normal 21% (t -3.0 to -3.4). After his entry it is 37 to 41% (normal 23%).
3. **The arrays on his side are not what marks the minute.** A 5m-or-higher array on his side was first touched at his
   minute in 47% of entries, 53% on control days. What is more common is price trading back *through arrays against
   him* (15m or higher: 41% against 28%, t 2.4; mitigation block 19% against 8%): the snap-back after the run on stops.
4. **Not shared: SMT (19% against 18%), displacement and structure shift as coded (no difference from the same time on
   other days), the daily bias columns (agree about half the time), premium / discount (weak).**
5. **How much is the minute worth.** His side at a random other minute of the same morning: +0.16 R. His minute and side
   on neighbouring days: -0.01 R. Entering 1 to 20 minutes *before* him is about as good as his minute (+0.55 to
   +0.78 R); entering after decays at once (+5 min +0.43, +10 +0.33, +30 +0.17). So about +0.16 R is the day's
   direction and the rest is being in near the low before the move leaves.
6. **Within his own trades the sweep entries are the good ones:** +1.13 R (28 trades) against +0.52 R (50). It holds
   for long and short, NQ and ES, and for the 24 calls whose times are pinned to his fills (+0.95 against +0.81).
7. **Time of day:** 40% of entries are 09:30-09:44 (+0.90 R), 29% are 09:50-10:10, only 2 of 78 are 10:50-11:10.

## How far to trust it

- **Nothing here clears a multiple-comparison bar.** About 130 features were compared; against the time-matched
  control the largest t values are 2.4 to 3.4. The sweep / no-chase reading is one family of correlated measures that
  all point the same way, which is why it is the one written up, but it is a description of 78 trades he chose to show.
- A turn entry needs the direction. He supplies it; a coded rule has to get it from the sweep itself (fade it). The
  loop's earlier note that random levels after a sweep earn about +0.03 R is the realistic size to expect.
- 54 of the 78 call times are estimates (within a few minutes). The window for "array hit at his minute" is 3 minutes
  before to 1 minute after for that reason.
- 75 of the 78 calls are in 2023-26, so 2019-22 is a clean test of anything below. A later 2023-26 look would include
  these 78 minutes among many thousands of events.

## Hypotheses for the loop (not tested here)

Written for `runs/loop` (event table = first touch of a PD array, trade in the array's direction). They need three new
context columns in `enrich.py`, all known before the touch bar and aligned with the trade's direction:

- `lsw60`: in the 5 one-minute bars before the touch, price traded beyond the adverse extreme of the 60 bars before
  those (a new 60-minute low for a long).
- `ext60_age`: minutes from the adverse extreme of the last 60 bars to the touch.
- `brk60_10`: in the 10 bars before the touch, price traded beyond the favourable extreme of the 60 bars before those.

| id | hypothesis | query (sketch) | from |
|---|---|---|---|
| E1 | An array touched 09:30-10:30 right after a fresh 60-minute low (long) / high (short) | `mod >= 570 and mod < 630 and lsw60 == 1`, by timeframe 1m / 5m / 15m | points 1 and 6 |
| E2 | Neighbour of E1: the 60-minute extreme is at most 15 minutes old | `mod >= 570 and mod < 630 and ext60_age <= 15` | point 1 |
| E3 | The check on E1: the same arrays when price has just broken out in the trade's direction should be worse | `mod >= 570 and mod < 630 and brk60_10 == 1` | point 2 |
| E4 | E1 only in his two busy windows | E1 and (`mod < 585` or `mod >= 590 and mod <= 610`) | point 7 |
| E5 | The sweep as the event, his plain trade: 09:30-10:30, a new 60-minute low is made and a 1-minute bar closes back above the old low within 5 minutes; buy the next open, stop 0.20% away, 2R, flat 12:00 | needs the event-table addition already queued in the stage 2 note ("the sweep as the event") | points 1, 5 and 6 |
| E6 | Low priority: skip a long once the overnight high has already been taken (his own trades: +0.06 R on 15 against +0.90 R) | needs `on_swept_opp`; layer on E1 | extras.txt |

E1 to E4 count as 6 tries (E1 on three timeframes), E5 and E6 one each.

## Files

`analyze.py` (features and both controls, about 4 minutes), `extras.py` (the local low, which pool was taken,
sub-groups), `calls_930.csv` (the 78 calls), `features.csv` (one row per call), `compare.csv` and `summary.txt` (every
feature against both controls), `timing.csv` (plain entry at offsets), `extras.txt`.
