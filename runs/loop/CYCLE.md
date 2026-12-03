# How to run one cycle of the improvement loop

Mase approved a cycle each weekday (2026-12-02 21:07 UTC), then at 21:48 UTC said "Keep the loop running until we reach a
usage limit": cycles now run back to back, with an hourly scheduled task as the restart. A cycle is about 2 minutes of compute.
Start from this file, `ledger.csv` and the newest `stage*_note.md` only. Do not re-read old threads.

1. Setup: branch from the latest `mentorship` (or keep the open loop PR's branch), `pip install pyarrow`.
   Event and context tables: `/mnt/project-files/mentorship/loop/events/{events,ctx}_{ES,NQ,YM}.parquet`
   (rebuild only if missing: `events.py SYM` about 6 minutes a market, then `enrich.py`).
2. `python3 runs/loop/cycle.py --status`. Since Mase's 21:48 instruction the 6-cycle and 600-idea rules are reported but
   do not stop the loop (`stop` lists them under `noted`). A failed control or a spent holdout budget still stops it:
   tell Mase and ask the coordinator to pause the scheduled task.
3. Propose at most 20 hypotheses from the newest stage note's queue. Each needs an ICT source, a parent id and a pandas
   query on the event + context columns (see `enrich.py` for the columns). Follow the ledger rules: extend survivors,
   retire a layer that failed alone and in two pairings, no near-copies. Give every hypothesis its `parent` id (or ids joined by `/`) so `t_vs_rest` is filled. A layer on a base that is new in the same batch gets `"needs": "<base name>"` and is skipped, uncounted, if the base loses and does not beat random levels, or loses more than 0.10 R (D16, D23). Write them to `batches/cNN_<stage>.json` and
   **commit and push that file before running it**.
4. `python3 runs/loop/cycle.py runs/loop/batches/cNN_<stage>.json`. It runs the controls first and stops if one fails.
5. Add the result to the stage note (or start the next stage's note), commit and push the ledger and note, and keep one
   open PR into `mentorship` for the loop. Threads may merge once the work is done and checks pass (Mase 2026-12-02).
6. A gate 1 pass, or a `keep` (consistent small edge, `gates.keep_track`): check its neighbours (gate 2: one timeframe up or down, one condition loosened; these count as tries),
   then build it as an engine variant, off by default, and run `runs/bt/run.py` on 2019-22 (gate 3, at most one a cycle,
   as a background job under 2 hours).
7. Never look at 2023-26 or 2016-18 without asking Mase first, each time. `Ledger.test(period="holdout")` allows 5 looks.
   A kept child whose layer does not add to its parent (`t_vs_rest` below 2) is inherited, not a new candidate (design
   log D13): do not extend it, and do not count it separately for an engine run or a holdout look.
   No layers on a parent that failed a look outside 2019-22 (D40; `cycle.py` skips them). Only the runner thread writes
   the ledger; other threads send it batch files (D41).
8. **After every cycle (Mase 2026-12-02 21:48 UTC): check it ran as expected and look for a design improvement.**
   Health: `cycle.py` prints a `health:` line (controls passed, every hypothesis written, counts moved by the number run,
   no empty or NaN result, context tables in step). Anything wrong is fixed before the next cycle.
   The review thread ("Review each loop round and improve the design") also runs `python3 runs/loop/audit.py --recompute 8`
   after each cycle and sends design changes as PRs into the loop branch: pull before each cycle.
   Design: ask what this cycle showed about the loop itself (wasted tries, a weak control, a missing column, a slow
   step). Apply a sensible change and log it in `design_log.md` with the date, the reason and its effect on the count.
   A design change never resets or lowers N, never re-tests an old idea without counting it, and never touches the
   holdout limit or the choose-on-2019-22 rule; those need Mase.
9. Update the checklist after every cycle. Reply to Mase only for a gate 1 pass, a blocker, or a summary about every 5
   cycles. When context gets large, write a handoff and ask the coordinator for a fresh thread.

Rules that do not change: 2019-22 only for choosing; per-trade R at $1k risk with day clustering; every breakdown looked
at is a try and goes in the ledger; no helper agents; no engine default is changed by the loop.
