# Audit: how ICT's videos become notes, rules and engine logic (2026-12-03)

Asked by Mase: "Review how we extract information from the videos to make sure we're accurate in their teaching."
Tool: `scripts/caption_check.py` (new). Raw outputs: `runs/extraction_audit_2026-12-03/`. Method for future work: `docs/extraction_method.md`.

## 1. The pipeline as it runs today

| Step | What happens | Where |
|---|---|---|
| 1 Captions | YouTube auto-captions per video (yt-dlp). 2023 Mentorship + Core Content as `[hh:mm:ss] text` (217 files, laptop and /mnt/project-files/mentorship/laptop/data/mentorship/captions, not in the repo). All later series as `.vtt` in `data/ict_captions/<playlist>/`. | data/ict_fetch_handoff.md |
| 2 Silent videos | Whole audio checked for speech; 73 videos are digital silence ("no commentary"): 46 Trade Executions, 13 SMC 2026, 8 Lectures 2025, 4 Mentorship 2023, 1 each 2024 and 2022. 4 videos with speech but no captions went through local whisper `small.en` (2024 L15, L34; 2025 L81; 2023 004). | data/ict_no_commentary.txt, data/ict_speech_check.csv |
| 3 Frames | Chart stills kept on the laptop only (`data/mentorship/frames` 217 folders, `data/ict_frames` 427 folders, .webp). | laptop |
| 4 Notes | One note per video. 2023 + Core Content: captions AND frames (2,083 bullets tagged [chart]), paraphrased, timestamp per bullet. 2024, Charter, Trade Executions: captions only, paraphrased, timestamps. 2025 and 2026: captions only, "Rules in ICT's wording" (verbatim quotes), no timestamps. 2022 Mentorship (41) and Emini reviews (3): no notes yet. | mentorship/notes*/ |
| 5 Digests / rulebook | Notes merged by topic into 7 digests and `mentorship_rules.md` (2023 + CC); later series into `*_draft_rules.md`. | mentorship/digests/ |
| 6 Scorecard | Where series disagree: 68 cards, 224 positions, 1,016 evidence rows; the position with the most distinct videos becomes the engine default (`defaults.csv` -> `mentorship/cards.py`). | mentorship/scorecard/ |
| 7 Coverage | 473 sub-rules audited against the code (FULL 18%, SIMPLIFIED 52%, MISSING 26%). | digests/rule_coverage.md |

## 2. Accuracy found

Hand check, seeded random sample, each item read against the raw caption at (or near) its timestamp:

| Layer | Checked | What ICT said is misstated | Out of context | Timestamp wrong by > 5 min |
|---|---|---|---|---|
| Notes (3 x 2023, 2 x CC, 2 x 2024, 1 TE, 1 Charter, 2 x 2025, 3 x 2026) | 14 | 0 | 0 | 2 of 9 with a timestamp |
| Rulebook, draft rules, models digest | 6 | 0 | 0 | 0 of 4 |
| Scorecard evidence rows | 7 | 0 | 1 | 1 of 3 |
| **Total** | **27** | **0 (0%)** | **1 (4%)** | **3 of 16 (19%)** |

With 0 of 27 misstated, the true content error rate is probably under about 10% (95% bound for a sample this size); it is not proven to be zero.

Automatic check, whole corpus (does each quoted passage really occur in that video's captions; word 3-gram match):

| Set | Quotes | Found | Partly | Not matched |
|---|---|---|---|---|
| 2026 SMC notes | 1,729 | 1,670 (97%) | 34 | 25 |
| 2025 Lecture notes | 1,377 | 1,231 (89%) | 85 | 61 |
| Scorecard evidence | 570 | 527 (92%) | 22 | 21 |

The unmatched ones read by hand (4) were all real statements; they fail to match because the captions write times as "250 to 310", because a chart label was put in quote marks, or because a paraphrase was put in quote marks. No invented quote was found. The 2023, Core Content, 2024, TE and Charter notes are paraphrased by design, so this check does not apply to them; they rest on the hand sample.

## 3. Systematic problems, largest first

1. **Charts are missing from most of the corpus.** Only the 2023 and Core Content notes looked at frames. The 2024, 2025, 2026, Charter and Trade Executions notes (314 videos, about 270 hours) are captions only, while ICT points at the chart ("this candle", "right here", "this low") 50 to 80 times per hour in every series. One frame checked from 2024 L05 at 53:00 shows the exact levels the caption-only note cannot have (NDOG 18,550.25 to 18,558.50, initial buy side 18,574, initial sell side 18,527.75). The frames are still on the laptop for every series.
2. **Silent videos are an unread source.** 63 of the 73 silent videos have frames on the laptop and no notes (41 Trade Executions, 13 SMC 2026, 8 Lectures 2025, 1 Mentorship 2024). Six more (Trade Executions 01-05, 2022 episode 28) have neither frames nor notes; the four 2023 ones were noted from frames. They are ICT's own executions, which is exactly the entry, stop and target detail the model reviews need.
3. **Vote counting is fragile at the margin.** 11 of 68 engine defaults were decided by one video, 8 more were ties. The one out-of-context row found is on such a card: MIN-ROOM default B leads A by 7 to 6, and two of B's seven rows (2024 L47, L49) are about a daily profit goal, not room per setup. Without them A would lead 6 to 5.
4. **Timestamps drift.** About one in five timestamps points more than 5 minutes away from the passage (8, 14 and 17 minutes in the three found). The content was right each time, but a reviewer who opens the caption at the stated time will not find it. 2025 and 2026 notes carry no timestamps at all.
5. **Caption mis-hearings are frequent but did not cause errors in the sample.** "sell-side" is written "cell side" in 17% of its uses in the 2023 + CC captions and 42% in 2024; "buy-side" as "by side" 19% and 7%; "volume imbalance" as "volume and balance"; BISI/SIBI as "bizzy/cybie"; prices and times lose their punctuation ("350 50" for 3950.50, "250 to 310" for 2:50 to 3:10). The note-takers read through these correctly in all 27 items. Numbers are the real risk, and only frames can confirm them.
6. **Two caption files are not ICT's words.** 2026 SMC 021 (= Trade Executions 64) is a machine back-translation of a dubbed track; the note says so. The four whisper `small.en` transcripts are lower quality than YouTube's captions.
7. **Quote marks are used three ways** (ICT's speech, on-chart labels, our paraphrase), a few percent of evidence quotes are paraphrases. This makes automatic checking noisier than it needs to be.
8. **2022 Mentorship has no notes** (already assigned to the model review thread).

Not found: rules invented by the note-taker, reversed direction (buy/sell swapped), or a rule lifted from a sentence where ICT was describing what other people do. Single-remark rules that became engine switches (for example B24) are labelled "one source, judgment" and "[our interpretation]" in the rulebook, which is the right treatment.

## 4. Fixes

Applied in this PR:
- `scripts/caption_check.py`: `show` (caption text around a time), `find` (search a caption), `quotes` (verify every quote in notes or scorecard evidence), `check` (timestamps past the end of the video), `jargon` (mis-hearing counts).
- `docs/extraction_method.md`: the rules every note, review and scorecard row now follows.
- Three wrong timestamps corrected (2024 L42 breakaway gap, Charter 28 entry timing, scorecard MIN-ROOM 2023-058).
- The two MIN-ROOM rows that are daily-goal statements are marked as such in `evidence.csv`. The default itself is NOT changed here.

Recommended next, in order of value:
1. Re-verify the evidence on the 19 one-vote and tied cards against captions (about 200 rows, one thread, no backtests) and recount; change a default only where the recount changes it.
2. Frame pass for trade examples only: for each model the series reviews write up, read the frames at the cited timestamps from the laptop and record entry, stop, target and the array used. Start with the 25 spoken and 41 silent Trade Executions videos that have frames.
3. Add timestamps to the 2025 and 2026 notes automatically (the `quotes` matcher can return where each quote sits).
4. Re-fetch SMC 021 captions as the original-language track (`yt-dlp --sub-langs en-orig`), and redo the four whisper videos with a larger model when the laptop is free.
