# Fresh dated ICT trades for a clean D-FIDELITY test (2026-12-03, thread "Collect more dated ICT trades")

SEALED. Do not point `ICT_TRADES`, `entry_test.sh`, `compare.py`, `gate_compare.py` or any engine or loop run at the
files in this folder until the coordinator has approved a pre-registered test with the reviewer. Nothing here was run
through the engine, and no outcome was read for any row. The 45 fitted trades stay in `runs/fidelity/ict_trades.csv`.

## Files

| File | What |
|---|---|
| `tier_a_new.csv` | Trades first extracted in this thread: never in any repo file before, so never seen by any fit or study |
| `tier_b_logged.csv` | Trades that were already in the call logs (`runs/ict_calls_2026-11-17/calls_*.csv`) but never in `ict_trades.csv` and never matched against engine orders. `prior_use` lists every earlier study that read the row |
| `source_videos.txt` | 79 dated index-futures videos on ICT's channel that the corpus did not hold (captions fetched on the laptop into `data/ict_captions/fresh_2026-12-03/`) |

Columns (pipe-separated, same core as `ict_trades.csv`): `id|tier|kind|src|date|sym|side|t_entry|time_src|entry|price_src|stop|exits|setup|evidence|prior_use`.
`kind`: `live` (taken on a stream or recording as it happened) or `recap` (taken by him, shown or described afterwards).
`time_src` says how the New York entry time is known; `entry` is blank when no price is spoken or legible.

## Counts (2026-12-03 10:50 UTC)

| Set | Trades | Years | Notes |
|---|---|---|---|
| Tier A, `tier_a_new.csv` | **54** (31 ES, 23 NQ; 27 long, 27 short; 42 days) | 2022: 12, 2023: 39, 2024: 3 | 47 from the chart clock or fill label of an X execution video, 7 from the text of his live X posts. 30 have the entry minute, 18 a window of 2 to 8 minutes, 6 are marked low confidence (XT-02, XV-11, XV-17, XV-27, XV-34, XV-43: the video starts after the entry). 50 have a price. 36 are on days no earlier study touched; 18 are on days where an X-post or stream call was logged (direction scored, no trade logged), listed in `prior_use` |
| Tier B, `tier_b_logged.csv` | **84** | 2023: 16, 2024: 36, 2025: 3, 2026: 29 | 46 Trade Executions trades (used to fit the loop's `lrb` table and the `pmr` gate, parts 2, 3, 5), 29 from the 2026 lectures, the rest from the 2023-25 call logs. All 84 were in call scoring; 44 were in the entry-minute study; none was ever matched against engine orders |

No Tier A or Tier B row shares a day and symbol with one of the 45.

## How Tier A was read
1. `runs/ict_x_posts_2026-12-02/posts.csv` lists 3,415 of his X posts. The full text and media list of each came from X's public embed feed (`tools/fetch_all_tw.py`, works from the cloud). 174 of his posts carry a video; `x_video_posts.csv` lists them with a `read` column.
2. `tools/xvid.py` downloads the video file, cuts one frame a second, flags frames where a position label is on screen, and writes a narrow key frame (left label strip plus the right half with the price axis and the chart clock).
3. One key frame per video was read by eye: chart clock (New York time, shown as UTC-4 or UTC-5), position size and price, stop order, fill label or order toast. The entry time is the clock at the first frame with the position, or the candle under the buy/sell arrow. One reader, one pass, no second check yet.
4. XT rows come from the text of posts he wrote as it happened ("taking a long here for 3996"); the post time is the entry time or bounds it.
5. No bar data was opened for any row. Prices were not checked against our bars, so contract (roll weeks) and price agreement are untested.

## Part 2 (2026-12-03, thread "Collect more dated ICT trades, part 2")

Still SEALED: nothing was run through the engine. Bars were read only for the entry-minute price check (coordinator ruling b).

| File | What |
|---|---|
| `tier_a_part2.csv` | 38 more Tier A trades from the X videos part 1 had not read (`tools/build_part2.py`; ids XW-01 to XW-38; 18 high, 15 medium, 5 low) |
| `tier_a_checked.csv` | All 92 Tier A rows with `conf` (high / medium / low / contract) and `second_read` (what the check found) |
| `test_primary.csv` | **77** rows, conf high or medium: the primary set of the pre-registration (44 part 1 rows with a second reading, 33 part 2 rows) |
| `test_lowconf.csv` | 15 rows: entry minute not shown (12) or a contract month our bars do not hold that day (3). Sensitivity set |
| `test_tierb.csv` | 81 Tier B rows (the YM row and 2 rows the price check puts far outside are left out). Secondary set |
| `x_video_posts.csv` | All 174 video posts with what each gave (`read`): 47 logged in part 1, 33 in part 2, 32 read with no usable row (reason given), 57 with no position or order in the sampled frames, 5 removed from X (`dmca_videos.txt`) |
| `second_read_blind_notes.txt` | Notes of the blind second reading of 20 part 1 rows |

Second reading of the 54 part 1 rows (`tools/second_read.py`): 20 video rows read blind, 27 against the cited frame, 7 post-text rows against
the full post text. One price was wrong (XV-19: 3994.50, part 1 had the 50-lot average), two prices and about a dozen minutes were
tightened, one row moved to low confidence. Price check (`tools/price_check.py`, entry minutes only): 72 of 74 priced primary rows are
inside the range of his minute(s), 2 are outside by half a point; 4 ES rows on a contract month our bars do not hold are in the sensitivity set.

How part 2 rows were read: `tools/ocr_frames.py` reads the text of sampled frames of every video (rapidocr; one process is faster than
several), `tools/ocr_summ.py` prints a timeline of order, position and fill text, `tools/ocr_fine.py` reads every frame around a hit, then
the entry frame is read once by eye. Two part 2 minutes were corrected from their frames after the price check flagged them (written in the rows).

Pre-registration: `docs/fidelity/prereg_fresh_trades_2026-12-03.md`. Test script (refuses to run without the file `APPROVED` in this
folder): `runs/fidelity/fresh_test.sh`. Not run.

## Not done
- A blind second reading of the 33 part 2 primary rows.
- 57 video posts where the sampled frames (every 15th second) show no position or order: a trade shown only between samples would be missed.
- Caption lane: the 62 new caption files rarely give the entry minute. Candidates that need frames on the laptop: 2022-07-25 ES short
  (10 contracts), 2022-09-08 ES long (YouTube fVbJ5vCA-XM, he says "10 22" about 8 minutes in), 2023-10-06 NQ long 14775.00.
- Recap trades in the 2024, 2025 and 2026 notes (about 80 videos mention an execution): need the frames on the laptop.

## Tier B rule
Every call-log row with a live trade, minus rows on the same day and symbol as one of the 45, minus C24-18 (one-contract
drills). Entry time is the log's `ref`; price is the first fill price in the log's trade text.
