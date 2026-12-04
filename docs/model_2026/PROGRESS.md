# 2026 lecture model outline: progress and handoff (updated 2026-12-04 21:12 UTC)

Asked by Mase 2026-12-04 19:27 and 19:28 UTC (thread "Outline an ICT model from the 2026 lectures",
cmsg_01FAHERC1Lsrg2bYtrKuRHmPKDm2CUjt7mQ5Yuk7PWG2Ww). Read `README.md` in this folder first: scope, sources,
extract format, layer tags, batch table.

## Steps
1. Find transcripts and frames: DONE (144 transcripts in the repo; frames for 001-143 on the laptop; 144 has none).
2. Set up the review: DONE (README, `scripts/ict2026_tx.py`, `sheet.py`, extract format).
3. Review every video, one extract each: 23 of 144 done (B01 = 143-139, B02 = 138-129, B03 = 128-121). NEXT: batch B04 =
   videos 120-115, oldest first (120, then 119 ... 115). Batch table in README. Batches run ONE AT A TIME, each in a fresh thread
   (coordinator's ruling 19:41 UTC: no parallel threads; Mase's usage and one-laptop-writer rules).
4. Write `OUTLINE.md` from the extracts (collate by layer tag, then write; later videos replace earlier ones
   where he changes a rule, and both are cited).
5. Section on what the series leaves out (built from every extract's "Left open" list plus the layers no video fills).
6. Trade list `trades.csv` from every extract's "Trades and dated calls" block; final delivery to Mase.

## How a batch thread works (one batch per thread, one thread at a time)
1. Work on your own branch off `mentorship`. Write `docs/model_2026/extracts/NNN.md` for your videos and
   `docs/model_2026/extracts/BATCH_Bxx.md` (model: BATCH_B01.md). At the end mark your batch DONE in the README
   table, update step 3 and the date in this file, and copy this file to
   /mnt/project-files/mentorship/handoff_model2026_2026-12-04.md.
2. `python scripts/ict2026_tx.py dump /tmp/tx2026`, then for each video, oldest first (highest number first):
   read `/tmp/tx2026/NNN.txt` in full, pick the chart passages, view frames, write the extract, then skim
   `mentorship/notes_2026smc/NNN_*.md` and add anything you missed (check it in the transcript first).
3. Frames: the helper is already on the laptop at
   `$HOME/mnt/bottrading/data/ict_frames/_outline_sheets/sheet.py` (device_bash path). Use YOUR batch as the tag so
   parallel threads do not overwrite each other, for example
   `python3 $HOME/mnt/bottrading/data/ict_frames/_outline_sheets/sheet.py list 138 20` then
   `... sheet.py sheet 138 "7:05 11:40 17:30 23:25 26:40 37:00" 2 768 b02s` (six frames per sheet) and
   `... sheet.py sheet 138 "37:00" 1 1152 b02f` (one full-size frame). Stage
   `C:\Users\mason\bottrading\data\ict_frames\_outline_sheets\b02s1.jpg` and Read it from
   `/mnt/user-data/uploads/bottrading/data/ict_frames/_outline_sheets/`. Stage sheets, never single raw frames
   (staging output is long). Typical use: 8 to 14 frames per video; a full-size frame whenever he shows a
   trade he took, because TradingView prints the fills on the chart ("6 @ 25768.75").
   IF MASE IS NOT AT THE LAPTOP (the connect card is declined; this happened in B02): start a Remote Control
   session in `C:\Users\mason\bottrading` and send it the frame list. It runs
   `data\ict_frames\_outline_sheets\sheet_rc.py` (sheet.py with native Windows paths; same arguments; output in
   `_outline_sheets\b02`, use your own tag) with the Python 3.11 that has Pillow. The laptop's permission check
   REFUSES to push frame images anywhere (do not retry or work around it), so that session reads each frame at
   full size and reports text: date tag, on-screen clock, printed prices, labels, order and position markers,
   "unreadable" where so, axis readings marked "~". Ask one numbered question per chart passage and say which
   spoken numbers to look for. Then check every reading against his words: on 133 the reader took a block's
   midline for half gap. Say in each extract's Coverage line that frames were read on the laptop and reported
   as text. Send follow-up question sets by calling start_remote_control again with the same folder and new
   instructions (B03 did this four times, one or two videos per set); have it save each report as text in
   `_outline_sheets` (B03's are `b03_report_NNN.txt`). Ask it to hover or zoom on order markers: at 1280x720 the
   "1 @ price" labels are mostly unreadable, tooltips are readable. Stop the Remote Control session when the batch's
   frames are done.
4. What to hunt for, beyond the layer list: every trade or dated call with entry, stop, partials, exit and
   clock times (the fidelity anchor); every mention, even in passing, of day of week, news or calendar, Fed and
   rates, DXY, bonds or yields, other markets; every "I would not trade when"; every place he says a rule is
   for beginners only; every place he changes or contradicts an earlier rule (say which video).
5. `BATCH_Bxx.md` (under 6 KB): videos done; the five to ten rules this batch adds or changes; conflicts inside
   the batch; a tally of which context topics appeared (day of week, calendar, Fed, DXY, yields) and where;
   anything that could not be read (missing frames, bad captions).
6. Commit and push at least every 30 minutes, open a PR into `mentorship`, merge it when the batch is done
   (docs only), report to Mase in the thread, and ask the coordinator for a fresh thread for the next batch.
   After B13, the coordinator starts the synthesis thread (steps 4 to 6).
7. Laptop: read-only on frames; only `_outline_sheets` is written (git-ignored scratch). Never C:\Users\mason\X.

## Findings so far
See `extracts/BATCH_B01.md` (ten rules, four conflicts, the context-topic tally, two trades with fills on screen)
and `extracts/BATCH_B02.md` (ten rules, seven conflicts, the tally, trades with fills in 137, 136 and 130, and a list of
differences from the old caption notes, which Mase asked for on 2026-12-04 20:16 UTC: keep that section in
every later batch file). 140 and 139 are now cross-checked against the old notes.
`extracts/BATCH_B03.md` (28 Feb to 13 Mar 2026): ten rules (the regular-hours opening range gap graded in eighths as the
day's grid, first presented gap conditions, lunch and afternoon windows, immediate rebalance, event horizon, parent
and propulsion order blocks, wick-midpoint closes), five conflicts, the tally, one trade with full fills (126, MES long)
and marker-only trades in 124, 123 and 122, and the differences from the old notes (no date errors this batch).
Standing warnings: the old notes' inferred dates were wrong for 141, 138, 136 and 135, so read the date tag and
clock off a frame first; silent videos (137, 130 so far) can hold the most complete trades; DXY appears only as a
daily read beside EURUSD and GBPUSD (132, 131, 127, 125, 122, 121; its one rule, the immediate rebalance, is used
to short currency pairs), never tied to an NQ entry; bond yields and Fed policy have not appeared as rules; his
spoken clock times and day names slip against the frames (128, 125, 124, 123), so take times from the frames;
saved frames are sparse on some videos (128, 123) and 121 shows no order markers at all.

## Open decisions
- None.
