# Handoff: fresh dated ICT trades, part 2 (2026-12-03, thread "Collect more dated ICT trades, part 2")

State: the fresh trade sets are frozen and SEALED. Nothing was run through the engine. Bars were read only for the entry-minute
price check (coordinator ruling b). The coordinator's note of 2026-12-03 11:45 UTC says the pre-registration is approved as written,
with both recommendations. This thread did NOT create runs/ict_trades_fresh_2026-12-03/APPROVED: a permission guard stopped it from
opening the gate on a test it built itself. The file has to be written by the coordinator, the reviewer or Mase before
fresh_test.sh will run. The one run belongs to the reviewer thread "Run the fresh-trades fidelity test"; this thread ran nothing.

Done (branch claude/project-thread-19c5i5, folder runs/ict_trades_fresh_2026-12-03/, README there has the detail):
1. Second reading of the 54 part 1 Tier A rows (tools/second_read.py): 1 price fixed (XV-19), about a dozen minutes tightened,
   1 row to low confidence. 44 primary, 10 sensitivity (7 low, 3 on a contract month our bars do not hold).
2. 127 unread X videos read (machine text read of sampled frames, then the entry frames by eye): 38 new trades, tier_a_part2.csv
   (XW-01 to XW-38; 18 high, 15 medium, 5 low). x_video_posts.csv says what each of the 174 video posts gave.
3. Test files: test_primary.csv 77 rows (65 days; 41 ES, 36 NQ; 38 long, 39 short; 2022: 22, 2023: 40, 2024: 8, 2025: 7; 55 in
   sealed 2023-26), test_lowconf.csv 15, test_tierb.csv 81. Price check: 72 of 74 priced primary rows inside his minute(s).
4. Pre-registration: docs/fidelity/prereg_fresh_trades_2026-12-03.md (pass = at least 39 of 77 takes, above the mirrored run, priced
   takes above the 95th percentile of the price placebo; sealed-years rule enforced by ICT_ENTRY_ONLY=1). Hashes in its section 9.
5. Test code, NOT RUN: runs/fidelity/fresh_test.sh SET OUTDIR (SET = primary | lowconf | tierb). It refuses to start without the
   file runs/ict_trades_fresh_2026-12-03/APPROVED (put the approving message id in it). rep_run.py writes entries only under
   ICT_ENTRY_ONLY; gate_compare.py refuses outcome columns; fresh_day_boot.py gives the day-clustered summary and strata.
6. Caption lane (62 new files): captions rarely give the minute; candidates listed in the README ("Not done").

Open points for the coordinator (in the pre-registration):
- The 33 part 2 primary rows had a machine text read plus one eye reading, no blind second reading. Recommended: keep them in the
  primary set and report the part 1 / part 2 strata; the alternative is a primary set of the 44 part 1 rows (half = 22).
- Same-leg test reads 1-minute highs and lows up to 10 minutes after his entry when the engine fills after him (section 7).
  Recommended: keep it, like for like with the 22 of 45.

Next:
1. Someone other than this thread writes the APPROVED file (the approving message id or time in it); the reviewer checks hashes and runs
   runs/fidelity/fresh_test.sh primary OUT, then lowconf and tierb; result to docs/fidelity/fresh_trades_result_2026-12-03.md.
2. Optional before the run: blind second reading of the 33 part 2 rows (frames rebuild with tools/fetch_all_tw.py + tools/xvid.py
   from the post id in src; about 1 hour).
3. More trades if wanted: the 57 video posts with no hit in sampled frames (finer sampling), and recap trades that need laptop frames.

Method notes: X videos download in the cloud from the public embed feed (cdn.syndication.twimg.com/tweet-result?id=<id>&token=a).
rapidocr: one sequential process is about 2.4 times faster than four parallel ones. A fill label can appear later than the fill
(executions display toggled on), so take the minute from the arrow's candle, not from the frame where the label first shows.
On phone videos measure the axis from fully visible labels. 5 videos are removed from X (dmca_videos.txt).
