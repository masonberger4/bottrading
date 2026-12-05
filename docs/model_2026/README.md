# 2026 lecture series model outline: working folder

Asked by Mase 2026-12-04 (thread "Outline an ICT model from the 2026 lectures"): build a trading-model OUTLINE
from the 2026 Smart Money Concept lecture playlist ONLY (PLVgHx4Z63paaja3GW0dYSr6y_V2Sttx4-, 144 videos, 97 hours,
about 868,000 spoken words, 13 silent). Outline only: no model code, no backtests. Every rule cites video +
timestamp. Anything ICT leaves open is flagged, never filled from other ICT series. Also wanted: a section on
what the series leaves out that a detailed strategy would need.

## Files
- `OUTLINE.md`: the living outline (layers, entries, risk in trade, exits, context switches, gaps). Updated per batch.
- `extracts/NNN.md`: one per video, written after reading the whole transcript and its chart frames.
- `extracts/BATCH_Bxx.md`: short batch digest (what the batch added or changed in the outline, open conflicts).
- `trades.csv`: every trade or dated call ICT shows or makes in the series (the fidelity anchor).
- `PROGRESS.md`: which videos are done, by whom, and the handoff notes.

## Sources per video
- Transcript: `python scripts/ict2026_tx.py dump /tmp/tx2026` then read `/tmp/tx2026/NNN.txt` IN FULL
  (one `[h:mm:ss]` block per 30 s). `... find NNN "<regex>"` searches. Raw captions:
  `data/ict_captions/PLVgHx4Z63paaja3GW0dYSr6y_V2Sttx4-/`.
- Existing caption-only note `mentorship/notes_2026smc/NNN_*.md` (131 of them): use as a cross-check AFTER your
  own read; its quotes are verbatim but it has no timestamps and no frames.
- Frames: laptop only, `C:\Users\mason\bottrading\data\ict_frames\PLVgHx4Z63paaja3GW0dYSr6y_V2Sttx4-\NNN_<id>\tHHMMSS.s.webp`
  (videos 001-143; 144 has none). Read-only use through the folder tools. Staging single frames is costly in
  tool output, so build contact sheets on the laptop side and stage only the sheet:
  1. `device_bash`: write the helper once per session: copy `docs/model_2026/sheet.py` text to `$HOME/sheet.py`.
  2. `python3 $HOME/sheet.py list NNN` prints the frame times (bursts collapsed).
  3. `python3 $HOME/sheet.py sheet NNN "m:ss m:ss ..." [cols=2] [cellw=768] [tag=s]` writes `s1.jpg`, `s2.jpg`...
     (6 frames each; `cols=1 cellw=1152` gives one full-size frame per file) into
     `data/ict_frames/_outline_sheets/` (git-ignored scratch; the same names are overwritten each time).
  4. `device_stage_files` the sheet, then Read `/mnt/user-data/uploads/bottrading/data/ict_frames/_outline_sheets/s1.jpg`.
  Nothing else on the laptop is written. Never touch C:\Users\mason\X or the Silver Bullet paper bot.
- Silent videos (003 009 010 026 033 048 052 061 083 090 094 130 137): frames only; chart examples, never rule sources.
- Order: the playlist runs newest first (143 = 1 Jan 2026 ... 001 = 28 Oct 2026; 144 = 28 Nov 2026 is the newest).
  Work oldest to newest so later statements can be marked as replacing earlier ones.
- Caption mis-hearings: cell side = sell-side; by side = buy-side; in balance = imbalance; "cisd" variants;
  prices lose punctuation. 021 is a machine back-translation: do not quote it. Note dates can be wrong
  (memory/data.md "smc-2026-note-dates"): trust the chart's date axis or the date ICT says.

## Extract format (`extracts/NNN.md`)
```
# NNN <id>: <topic> (<session date + weekday if known>; lecture | live | review; market; h:mm long)
Coverage: transcript read in full; frames viewed at <times>; note cross-checked.
## Trades and dated calls
T1 | date | ET time | long/short | instrument | setup he names | entry (price, array, trigger) | stop | targets, partials |
   management | exit, result | (timestamps) [chart] or [words only]
## Rules
- [Lnn] <rule in plain words, scope kept: who it is for, market, per trade/day> ... "short verbatim quote" (h:mm:ss) [chart|words only]
## Left open or ambiguous in this video
- [Lnn] ...
```
Layer tags (one per bullet, so `grep -h "^- \[L10\]" extracts/*.md` collates a layer):
- L00 scope: instrument, account type, who the rule is for
- L01 long-horizon context: quarterly shifts, seasonals, Fed / rates, DXY, bond yields, other intermarket
- L02 week: weekly profile, day-of-week behaviour
- L03 calendar: news releases, FOMC/NFP/CPI days, holidays, rollover, month/quarter end
- L04 daily bias and draw on liquidity
- L05 session and time windows (when the model may trade, macros, hard stops by clock)
- L06 reference ranges and levels to mark before trading (time-based ranges, opening gaps, prior highs/lows)
- L07 setup prerequisites in order: liquidity event, displacement, structure shift
- L08 which PD array is valid and which wins when several exist
- L09 entry trigger and order type
- L10 stop placement
- L11 targets and partials
- L12 management after entry: stop moves, time exits, re-entries, adds
- L13 no-trade and stand-aside conditions, invalidation
- L14 risk per trade, sizing, daily/weekly limits
- L15 definitions (what a term means in this series, when the definition matters for a rule)

Rules for the extract: quote marks = ICT's spoken words found in the captions; `[chart]` only if a frame was
actually read, with what the frame shows; `[words only]` otherwise; never add a rule from another series; if he
says "you know this from before" without restating it, record it under "Left open".

## Batches (oldest first; about 70,000 words each)
| Batch | Videos | Count | Status |
|---|---|---|---|
| B01 | 143-139 | 5 | DONE 2026-12-04 (extracts + BATCH_B01.md) |
| B02 | 138-129 | 10 | DONE 2026-12-04 (extracts + BATCH_B02.md) |
| B03 | 128-121 | 8 | DONE 2026-12-04 (extracts + BATCH_B03.md) |
| B04 | 120-115 | 6 | DONE 2026-12-04 (extracts + BATCH_B04.md) |
| B05 | 114-107 | 8 | DONE 2026-12-05 (extracts + BATCH_B05.md) |
| B06 | 106-099 | 8 | DONE 2026-12-05 (extracts + BATCH_B06.md) |
| B07 | 098-089 | 10 | DONE 2026-12-05 (extracts + BATCH_B07.md; frames read in the cloud) |
| B08 | 088-074 | 15 | DONE 2026-12-05 (extracts + BATCH_B08.md; frames read in the cloud) |
| B09 | 073-056 | 18 | DONE 2026-12-05 (extracts + BATCH_B09.md; frames read in the cloud) |
| B10 | 055-041 | 15 | DONE 2026-12-05 (extracts + BATCH_B10.md; frames read in the cloud) |
| B11 | 040-026 | 15 | DONE 2026-12-05 (extracts + BATCH_B11.md; frames read in the cloud; two parts, PR 453 and this one) |
| B12 | 025-017 | 9 | DONE 2026-12-05 (extracts + BATCH_B12.md; frames read in the cloud) |
| B13 | 016-001 and 144 | 17 | DONE 2026-12-05 (extracts + BATCH_B13.md; frames read in the cloud; two parts, PR 459 and this one; 144 from its transcript only) |
