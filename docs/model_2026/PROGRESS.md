# 2026 lecture model outline: progress and handoff (updated 2026-12-04 19:50 UTC)

Asked by Mase 2026-12-04 19:27 and 19:28 UTC (thread "Outline an ICT model from the 2026 lectures",
cmsg_01FAHERC1Lsrg2bYtrKuRHmPKDm2CUjt7mQ5Yuk7PWG2Ww). Read `README.md` in this folder first: scope, sources,
extract format, layer tags, batch table.

## Steps
1. Find transcripts and frames: DONE (144 transcripts in the repo; frames for 001-143 on the laptop; 144 has none).
2. Set up the review: DONE (README, `scripts/ict2026_tx.py`, `sheet.py`, extract format).
3. Review every video, one extract each: 2 of 144 done (143, 142). Batch table in README.
4. Write `OUTLINE.md` from the extracts (collate by layer tag, then write; later videos replace earlier ones
   where he changes a rule, and both are cited).
5. Section on what the series leaves out (built from every extract's "Left open" list plus the layers no video fills).
6. Trade list `trades.csv` from every extract's "Trades and dated calls" block; final delivery to Mase.

## How a batch thread works (one batch per thread; no shared files, so parallel threads cannot collide)
1. Work on your own branch off `mentorship`. Write ONLY `docs/model_2026/extracts/NNN.md` for your videos and
   `docs/model_2026/extracts/BATCH_Bxx.md`. Do not edit README, PROGRESS, OUTLINE or another batch's files.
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
4. What to hunt for, beyond the layer list: every trade or dated call with entry, stop, partials, exit and
   clock times (the fidelity anchor); every mention, even in passing, of day of week, news or calendar, Fed and
   rates, DXY, bonds or yields, other markets; every "I would not trade when"; every place he says a rule is
   for beginners only; every place he changes or contradicts an earlier rule (say which video).
5. `BATCH_Bxx.md` (under 6 KB): videos done; the five to ten rules this batch adds or changes; conflicts inside
   the batch; a tally of which context topics appeared (day of week, calendar, Fed, DXY, yields) and where;
   anything that could not be read (missing frames, bad captions).
6. Commit and push at least every 30 minutes, open a PR into `mentorship`, merge it when the batch is done
   (docs only), report to Mase in the thread, tell the coordinator.
7. Laptop: read-only on frames; only `_outline_sheets` is written (git-ignored scratch). Never C:\Users\mason\X.

## Findings so far (2 videos; not yet an outline)
- 143 (1 Jan lecture): draw first, no draw no trade; first presented gap after a turtle soup carried forward
  20 days; overnight low 00:00-07:00 as the bearish draw; opening range 09:30-10:00 first presented gap; macros
  09:50-10:10 and 10:50-11:10; pre-market read decides whether he trades the open or waits for 10:00.
- 142 (Fri 2 Jan live short): full trade with fills read off the chart (sold 6 @ 25,768.75 and 3 @ 25,762.50
  about 10:01-10:03, bought 3 @ 25,606.50 and 6 @ 25,566.75 at half the opening range gap). Stop never stated.
  Management rules: partial before target, roll the stop after it, trail under each new swing, "never let a
  stop loss go stale".

## Open decisions
- None for Mase. For the coordinator: how many batch threads to run at once (see the message sent 19:50 UTC).
