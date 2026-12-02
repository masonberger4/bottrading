# How to run one cycle of the improvement loop

Mase approved a cycle each weekday (2026-12-02). A cycle is short: about 2 minutes of compute and one short update.
Start from this file, `ledger.csv` and the newest `stage*_note.md` only. Do not re-read old threads.

1. Setup: branch from the latest `mentorship` (or keep the open loop PR's branch), `pip install pyarrow`.
   Event and context tables: `/mnt/project-files/mentorship/loop/events/{events,ctx}_{ES,NQ,YM}.parquet`
   (rebuild only if missing: `events.py SYM` about 6 minutes a market, then `enrich.py`).
2. `python3 runs/loop/cycle.py --status`. If `stop` is not empty, do not test anything: tell Mase which stop rule hit and
   ask the coordinator to pause the scheduled task.
3. Propose at most 20 hypotheses from the newest stage note's queue. Each needs an ICT source, a parent id and a pandas
   query on the event + context columns (see `enrich.py` for the columns). Follow the ledger rules: extend survivors,
   retire a layer that failed alone and in two pairings, no near-copies. Write them to `batches/cNN_<stage>.json` and
   **commit and push that file before running it**.
4. `python3 runs/loop/cycle.py runs/loop/batches/cNN_<stage>.json`. It runs the controls first and stops if one fails.
5. Add the result to the stage note (or start the next stage's note), commit and push the ledger and note, and keep one
   open PR into `mentorship` for the loop. Only Mase merges.
6. A gate 1 pass: check its neighbours (gate 2: one timeframe up or down, one condition loosened; these count as tries),
   then build it as an engine variant, off by default, and run `runs/bt/run.py` on 2019-22 (gate 3, at most one a cycle,
   as a background job under 2 hours).
7. Never look at 2023-26 or 2016-18 without asking Mase first, each time. `Ledger.test(period="holdout")` allows 5 looks.
8. Reply in the thread in one short paragraph: tried, passed, N and the bar, cycles without a pass, next batch. On
   Fridays add the week's summary. After two weeks of cycles, write a handoff and ask the coordinator for a fresh thread.

Rules that do not change: 2019-22 only for choosing; per-trade R at $1k risk with day clustering; every breakdown looked
at is a try and goes in the ledger; no helper agents; no engine default is changed by the loop.
