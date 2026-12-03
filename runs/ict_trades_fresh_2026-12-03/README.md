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

## Tier B rule
Every call-log row with a live trade, minus rows on the same day and symbol as one of the 45, minus C24-18 (one-contract
drills). Entry time is the log's `ref`; price is the first fill price in the log's trade text.
