# Handoff: fresh dated ICT trades (2026-12-03, thread "Collect more dated ICT trades")

Goal: at least 45 new dated, timed ICT trades, never fitted, for a clean D-FIDELITY test. SEALED: nothing was run through
the engine, no bar data was opened, and nothing may be until the coordinator approves a pre-registered test with the reviewer.

Done (branch claude/project-thread-f7vo9e, folder runs/ict_trades_fresh_2026-12-03/, README there has the detail):
- tier_a_new.csv: 54 brand-new trades (31 ES, 23 NQ; 27 long, 27 short; 2022: 12, 2023: 39, 2024: 3; 42 days). 47 read from the
  chart clock / fill label in his X execution videos, 7 from the text of live X posts. 48 are timed to the minute or a
  window of 2 to 8 minutes; 6 are low confidence (video starts after the entry). 50 have a price. 36 are on days no study
  touched; 18 are on days with a logged call (in prior_use). None shares a day and symbol with the 45.
- tier_b_logged.csv: 84 trades that were already in the call logs (46 Trade Executions, 29 from 2026 lectures, 9 others),
  never in ict_trades.csv and never matched to engine orders; prior_use lists every study that read each row.
- data/ict_captions/fresh_2026-12-03/: captions for 62 of 79 dated index videos on his channel that the corpus did not hold
  (17 have no caption track; list in no_captions.txt; titles and upload dates in meta.txt). List: source_videos.txt.
- Tools in tools/: fetch_all_tw.py (X post text + media from the public embed feed, works in the cloud), xvid.py (video
  download, 1 frame a second, position detector, key frame), build_tier_a.py (the 54 rows with evidence; rerun to rebuild),
  cf.py and scan.py (caption / note search for executions).
- The laptop Remote Control session used for the caption download was stopped; only the untracked folder
  data\ict_captions\fresh_2026-12-03\ was added on the laptop.

Method notes for whoever continues:
- X videos: python3 tools/xvid.py needs tw/<post_id>.json from fetch_all_tw.py (run both from one working folder). The detector
  misses the 2022 paper-account layout and phone-format videos; when it finds nothing, open frames by hand. Read the key
  frame: clock bottom right (UTC-4 / UTC-5 = New York), position label on the left, price tags on the right axis.
- A video that opens with the position already in profit gives the price but not the minute: mark it low confidence.
- Cloud cannot download YouTube captions (bot check, confirmed again today); the laptop can, with the yt-dlp Python library.

Next, in order of yield:
1. Second-reader check of the 54 Tier A rows (one frame each was read once). Then decide with the coordinator / reviewer
   which rows enter the test (suggest: drop the 6 low-confidence rows; treat days with a logged call as a separate stratum).
2. Remaining X videos: x_video_posts.csv, rows with an empty `read` (100) or "frame read, no trade logged" (27). Likely
   another 15 to 30 trades, mostly 2022-23.
3. The 62 new caption files: 2022 session reviews (June to August 2022, choose years) and 2023-24 live tape-reading
   streams. Live streams need the stream's start time to turn caption time into clock time (he often says the time).
4. Recap trades in the 2024 / 2025 / 2026 notes (about 80 videos; tools/scan.py lists them): captions seldom give the
   minute, so this needs the frames on the laptop (data/ict_frames/<playlist>/<NN_id>/), read by a laptop session.
5. Pre-registration draft for the fresh test (gate wording, tolerances, mirror and random controls, which tiers count)
   for the coordinator and reviewer. Not started.

Open decisions for the coordinator: whether Tier B counts as fresh for the engine (never matched to engine orders, but
used in other studies); whether 2023-24 rows may be price-checked against bars before the test (entry minutes only).
