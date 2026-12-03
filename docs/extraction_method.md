# How to take rules from ICT's videos (method, 2026-12-03)

Applies to notes, series model reviews, draft rules and scorecard evidence rows. Background: `docs/extraction_audit_2026-12-03.md`.

1. **Every rule or step carries three things:** the video (series key + video id), a timestamp, and a short verbatim quote. A paraphrase alone is not enough for an engine rule.
2. **Check before you finish.** From the repo root:
   - `python scripts/caption_check.py show <caption-file> <h:mm:ss>` prints what ICT says around that time. Use it to confirm each timestamp.
   - `python scripts/caption_check.py find <caption-file> "<regex>"` finds where he says something.
   - `python scripts/caption_check.py quotes notes <notes-dir> <captions-dir>` and `quotes evidence <captions-dirs...>` list quotes that do not occur in that video's captions. Clear or explain every "LOW" line you added.
   Caption paths: 2023 Mentorship and Core Content in `/mnt/project-files/mentorship/laptop/data/mentorship/captions/` (laptop: `data/mentorship/captions/`); every other series in `data/ict_captions/<playlist>/`.
3. **Quote marks mean ICT's spoken words only.** Write on-chart text as `[chart label: ...]` and our own wording without quote marks.
4. **Keep the context with the rule:** who it is for (beginner or experienced), which market (ES, NQ, forex), and what the number measures (per setup, per day, per week). A scorecard row only counts for a position if it says the same thing in the same scope. A daily profit goal is not a minimum-room rule.
5. **One-vote decisions get a second look.** If a scorecard default leads by one video or is a tie, re-read every row on that card against the captions before the default is used in a test.
6. **Charts.** When the caption says "this candle / right here / this low", the rule is not complete from words. Read the frame from the laptop (`data/ict_frames/<playlist>/<NN_videoId>/tHHMMSS.s.webp`, or `data/mentorship/frames/<IDX_videoId>/hh-mm-ss.jpg` for 2023 and Core Content), record the prices, times and the array, and tag the line `[chart]`. If no frame was read, tag it `[words only]` so nobody treats the level as confirmed. Prices and times in captions lose punctuation ("350 50" = 3950.50, "250 to 310" = 2:50 to 3:10); confirm them on the frame.
7. **Silent videos** (`data/ict_no_commentary.txt`) are chart examples, never rule sources. Notes on them come from frames and say so on the first line.
8. **Known caption mis-hearings:** cell side = sell-side; by side = buy-side; bizzy / bisi = BISI; cybie / sibi = SIBI; volume and balance = volume imbalance; in balance = imbalance; consequent encouragement = consequent encroachment. 2026 SMC 021 (= TE 64) captions are a back-translation: do not quote them.
9. **Order matters.** For a model, write the steps in the order ICT gives them and quote the sentence that fixes the order (for example "the entry must be taken between 10 and 11; the fair value gap could occur before 10").
