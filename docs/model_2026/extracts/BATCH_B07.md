# Batch B07: videos 098 to 089 (Mon 20 Apr to Wed 13 May 2026)

Eight transcripts read in full; 094 and 090 are silent. All ten videos' frames read in the cloud. Dates by the time-axis tags or taskbar: 098 Mon 20 Apr, 097 and 096 Tue 21, 095 Wed 22, 094 Thu 23, 093 Fri 24, 092 Tue 28, 091 Wed 29 (FOMC), 090 Mon 11 May, 089 Wed 13 May.

## What this batch adds or changes
1. At all-time highs (098): switch the contract adjustment until an old high sits near price, take the longest wick and grade it; its midpoint (26,745.00) is the week's pivot (096 0:05:04). Trade the index nearest its old high (098 0:58:00).
2. TGIF carried over (098 0:12:00, 0:29:01): 20 to 30% of an up week's range back from its high; if not met Friday, look Monday; dropped after Tuesday. Used as an upside draw from below in 092 and 091 (0:05:30).
3. Three days of opening range gaps are the whole grid (096 0:31:32). Extreme gap: "gap and go" after a quarter (091 0:05:01); entry at three quarters (092 0:01:01); a close below the lowest octant after the midpoint means no fill (098 0:21:02); a body beyond the gap means more that day (096 0:22:30), unless a Fed speaker is due (097 0:22:00).
4. Wicks and gaps graded by bodies: premium and discount sensitivity (097); a wick as an inversion gap, entry from its midpoint to the close (098 0:22:30); the gray pool between two wick midpoints (092 0:12:00); the longest wick is the gap (091 1:09:01).
5. First utilization (096 0:07:02; 097 0:27:31): a gap acts first in its own direction; an inversion needs a body beyond and a return (097 0:32:00); a failed inversion reverts; a gap used both ways is a kept level.
6. Defensive arrays (098 0:44:00; 096 0:19:01): bolo and balanced price range guard a stop, are not entries; if one fails, the next array the other way is the entry.
7. Management in a hand-driven tape: stop left wide until proof, though the frames show it lowered (092); exits as stacked limits under the pool (095, 098); half off on a body beyond a graded wick (095 0:23:32); a partial at each new extreme (093 0:23:31; 089 1:06:30) and at the event horizon (092; 089); a touched, unfilled limit taken by market (095 0:44:30); no re-add near a partial (098 0:48:01); split stops (089 0:47:01).
8. Time tests: "two or three more candles" (092 0:23:30); the second leg in fewer candles (089 0:36:01); too many candles inside a gap means a deeper retrace (095 0:32:01).
9. Re-entry planned before the stop is hit (089 0:10:01); not in a trader's first year (089 1:16:30); never after a failed bolo (098 0:44:32).
10. Stand aside: Fed chair at 10:00 (097); FOMC day, done by 10:30, no bias (091); a 07:00 run ends the morning (093 0:41:43); no weekend holds (093); not through lunch (089 1:05:00). Order block open: last candle if largest or smallest, first if uniform (097 0:42:32).

## Trades on screen (frames)
- 098 Mon: short in the day's gap, sells ~09:57 to 10:27, covered by limits to ~10:51; stop said 26,806.75; no dollar figure.
- 097 Tue: short before 09:30, stopped in profit; the 26,695 target came after the stream (096).
- 095 Wed: 30 micros short, average ~26,887.50, stop over the 26,901.75 high, lowered twice; last 10 stopped at 26,853.50; about $3,185 by the marks.
- 094 and 093 Thu: 30 micros short ~27,146 over Wednesday's high, stop 27,149.25 then 27,054.75; the X-posted 26,805 reached ~13:39.
- 092 Tue 28 Apr: MNQ 6 @ 27,225.00 and US 100 CFD 10 @ 27,091.0; event-horizon partials; MNQ take profit 27,069.25; about $1,732 and $1,460 by arithmetic.
- 091 FOMC: no trade; his two upside targets met (27,250.75, 27,288.25).
- 090 Mon 11 May: 20 micros short, stop 29,419.25, target 29,279.25, 5 covered (~$516); the video ends before the result.
- 089 Wed 13 May: T1 30 long stopped at 29,136.25 (~$2,394 loss); T2 24 long re-entry, partials; net ~$2,828 at 10:54 (his "2850 ... 2800"), day ~$4,317.

## Conflicts
- Opening gap: midpoint or full fill (098), gap and go after a quarter (091), sell at three quarters (092), 70% in 30 minutes (113).
- Contract adjustment "the secret" (098); levels move with it, and both versions are used in one week.
- 097 gives T1's result two ways; a body beyond the gap trusted in 096, not in 097.
- "No bias" on FOMC day, yet only the upside is watched (091).
- Re-entry allowed (089), refused after a bolo (098) and for beginners (089).
- TGIF measured down from the high (098), used as an upside draw (092, 091).
- 091 and 092 disagree on the 28 Apr open (27,161.25 on 091's grid, "27,184.25" said in 092); 091 and 093 draw Friday's box differently.

## Context topics Mase asked about
- Day of week: Monday TGIF carry-over, Tuesday cut-off (098); Thursday highs into the afternoon (093 0:10:00); no weekend holds (093).
- Calendar: Fed chair at 10:00 (097); consumer sentiment at 10:00 (093); FOMC protocol (091); the 08:30 candle's high as a target (089).
- Fed and rates: "I never try to predict that stuff" (091 0:17:02). No rate rule. DXY and bond yields: not mentioned.
- Other markets: ES against NQ by distance from the old high (098); Dow dismissed (098 1:01:31); a US 100 CFD traded beside MNQ on paper (092).

## Method notes
- Run `scripts/ict2026_quotecheck.py /tmp/tx2026 <extract>` before each commit; quote on-screen text only inside `[chart ...]`.
- He speaks prices without the thousands ("805", "227.75"). Clock offsets differ per video; read the axis tag, not his words.
