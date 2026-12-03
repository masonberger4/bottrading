# How ICT picks his side, read from his charts (2026-12-03)

Asked by Mase ("Start all three", 06:37 UTC). Nothing here is scored for profit and no price bar was read: this is a log of
what is on ICT's charts at his 45 dated trades (`../ict_trades.csv`), and four side rules written from it BEFORE any count
(`prereg_chart_side_2026-12-03.md`). The fidelity thread counts them.

## What was read
- 40 chart frames, read-only from the laptop (`data/mentorship/frames`, `data/ict_frames/<2024 playlist>`): one to three per
  video, the higher-timeframe chart where the video shows one, else the execution chart. 34 of the 45 trades have at least one
  frame read here; 7 rest on the frame-based notes only (E10, E15-E17, E19, E20, N04); 4 have no frames (2022 trades L01-L03:
  no frames are held; N17 not read). The six 2024 rows (N11-N16) rest mainly on caption notes plus one frame each.
- The frames agree with the 2023 notes on every level checked. They add no new kind of mark: what he draws is the same
  short list each time (below).

## What he marks before a trade (`side_log.csv`, one row per trade)
1. **A named draw, and it is usually a gap, not a high or low.** Of 39 trades with a readable target: 27 are gaps
   (10 opening gaps: new week / new day / opening range; 13 daily or weekly gaps, volume imbalances or wick midpoints;
   4 intraday hourly or London gaps), 11 are highs / lows (liquidity pools), 1 an old daily close. On the chart the draw is a
   shaded box extended right, several times labelled "Draw On Liquidity".
2. **Price runs the other way first.** Of 41 trades with a readable lead-in: 30 enter just after a run through a nearby high
   or low on the side AGAINST the trade (longs after a run under a low, 20 of 25; shorts after a run above a high, 10 of 16),
   5 enter after price tags a gap or higher-timeframe array from the far side, 6 are continuations with no run (E03, E12,
   E19, E20, E24, N05). The pool that is run is local (the 09:20 lows, the lunch low, the pre-open range), made in the 1 to 2
   hours before, not the session's extreme.
3. **Higher-timeframe bias is rarely the decider on the chart.** Only about a third of the videos show a daily or weekly chart
   at all. Where one is shown, the trade goes toward the nearest daily / weekly gap that price has not yet reached, and once
   it is reached he flips or stands aside (Jan 17 to 18: long to 4030, then short to the daily gap below). E01 is a long taken
   against his own stated weekly bias. Fridays he fades the week (E23, N07, N10) unless a weekly gap is still open (E19, E20).

So on his charts the side is: toward the nearest open gap, taken only after the pool on the other side has been run.
This is his own stated order (2023 Mentorship video 067: weekly draw, time window, raid against the bias, shift, entry).

## Why earlier rules may have missed it
`side_rules.py` tested the pieces one at a time and coarsely: "the session's last extreme" (since 18:00, not a local pool),
"against the last hour", "nearest gap level" from all the engine's marks (60 days of gaps, quarter levels). None used a local
run in the minutes before his call, and none required the run and the gap to agree.

## Limits
- The charts are his own after-the-fact markup, so a run before entry is easy to see in hindsight; a mechanical version can
  score lower. That is what the count is for.
- 45 trades from about 30 videos, mostly 2023; coding of "raid / tag / none" is one reader's judgement from one to three frames.
- 2022 (L01-L03) has no frames; getting them needs a video download on the laptop. Not done.
