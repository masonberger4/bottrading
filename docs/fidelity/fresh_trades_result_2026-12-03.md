# Fresh-trades D-FIDELITY test: result (2026-12-03)

Pre-registration: `docs/fidelity/prereg_fresh_trades_2026-12-03.md`, approved as written by the coordinator at 11:45 UTC.
Run by an independent reviewer (thread "Run the fresh-trades fidelity test"), 11:52 to 12:04 UTC, on merge commit `fd92d7b`.
Outputs: `runs/fidelity/fresh_2026-12-03/` (entries-only engine files, gate text).

## Verdict: FAIL

The three numbers of section 6, primary set (77 rows, read once):

| Rule | Needed | Got | |
|---|---|---|---|
| 1. Takes at least half | 39 of 77 | **26 of 77 (34%)** | fail |
| 2. Takes above the mirrored run | above 27 | **26 against 27 mirrored** (lead -1) | fail |
| 3. Priced takes above the placebo 95th percentile | above 3 | **24** (placebo median 1, 95th percentile 3) | pass |

All three were required, so the result is a fail. Two of the three rules fail on their own.

## What it means

- Told ICT's side and minutes, BASE takes a third of his fresh trades. Told the WRONG side in the same minutes it "takes" just as
  many (27). On the 45 fitted trades the same count was 22 against 14 mirrored; that lead of 8 is gone out of sample.
- Rule 3 passing only says the engine fills near the market price in his minutes. The mirrored engine does that too, so it is not
  evidence that the engine finds his entry [reviewer's reading].
- By section 10: the 49% did not hold out of sample. BASE is not a faithful copy of his entries, ICT-model rules stay gated, and
  the fresh trades are now spent (no rule changed in the light of them can claim a D-FIDELITY pass on them).
- Against the predictions of section 8: takes 30% to 45% was right (34%); mirrored 20% to 30% was wrong (35%); "fail on the half
  rule with a positive lead" was half right, the lead is not positive.

## Day-clustered read and strata (primary; reported, cannot change the verdict)

- 77 trades on 65 days. Take share, day bootstrap 5th / 50th / 95th percentile: 25% / 33% / 42%; draws at or above half: 0%.
- Lead per trade: -0.12 / -0.01 / +0.11; draws with a lead above 0: 38%.
- Rows taken by both runs 10, real only 16, mirrored only 17, neither 34.

| Stratum | Takes | Mirrored |
|---|---|---|
| Part 1 (XV + XT, second reading) | 17 of 44 | 17 |
| Part 2 (XW, one eye reading) | 9 of 33 | 10 |
| Source XV / XT / XW | 15 of 38 / 2 of 6 / 9 of 33 | 13 / 4 / 10 |
| 2022 / 2023 / 2024 / 2025 | 9 of 22 / 13 of 40 / 3 of 8 / 1 of 7 | 8 / 16 / 2 / 1 |
| 2022 / sealed 2023-25 | 9 of 22 / 17 of 55 | 8 / 19 |
| ES / NQ | 14 of 41 / 12 of 36 | 18 / 9 |
| Long / short | 11 of 38 / 15 of 39 | 18 / 9 |
| Exact minute / window | 17 of 40 / 9 of 37 | 16 / 11 |
| With a price / no price | 24 of 74 / 2 of 3 | 24 / 3 |
| Untouched day / day with an earlier logged call | 22 of 61 / 4 of 16 | 19 / 8 |
| High / medium confidence | 21 of 55 / 5 of 22 | 21 / 6 |
| Before 08:30 / 08:30 on | 0 of 6 / 26 of 71 | 0 / 27 |

No stratum reaches half, and the part 1 and part 2 rows agree (39% and 27%, neither above its mirrored count). Had the primary
set been the 44 part 1 rows only (half = 22), it would also fail: 17 against 17.

Tolerance rows: plus or minus 5 minutes 20 of 77 (mirrored 17, lead 3); plus or minus 15 minutes 31 of 77 (mirrored 32, lead -1).
The 1-point count is 9 of 77.

## Sensitivity and secondary sets (never part of the pass)

| Set | Takes | Mirrored | Priced takes vs placebo 95th | Day bootstrap of the take share |
|---|---|---|---|---|
| Low confidence (15 rows, 12 days) | 2 (13%) | 6 | 2 vs 2, not above | 0% / 13% / 31% |
| Tier B (81 rows, 76 days) | 32 (40%) | 30 | 13 vs 2, above | 31% / 40% / 49%; 3% of draws at half |

Tier B, by year: 2023 3 of 14 (mirrored 3), 2024 13 of 35 (16), 2025 1 of 3 (0), 2026 15 of 29 (11). Tolerance rows: plus or
minus 5 minutes 25 (mirrored 19), plus or minus 15 minutes 36 (mirrored 36). Same picture: under half, no real lead.

## Reviewer checks before the run (section 11)

- sha256 of the three trade files and the five code files match section 9 on the PR head, on the merge commit and again after
  the runs.
- Entry-only enforcement, tested on the old, spent 2022 trades (`runs/fidelity/ict_trades.csv`, ES and NQ, not sealed): with
  `ICT_ENTRY_ONLY=1` the runner wrote one file per symbol-year with the columns date, side, entry_time, entry, stop, setup, only
  on his days, identical to the entries of a full run, and no skips, funnel or orders file. `gate_compare.py` refused a trade
  file with outcome columns, and refused `GATE_HOLD` and `GATE_ADDS`. `fresh_test.sh` refused to start without the gate file.
  After the runs: all 34 engine files in the three output folders carry those six columns and nothing else.
- No engine, loop or gate output for the fresh sets existed before approval (git history of the folder name, tracked files,
  shared runs folder). No primary row shares a day and symbol with the 45; ids do not repeat across the three sets.
- Row format: 77 rows, 65 days, 41 ES / 36 NQ, 38 long / 39 short, 40 exact minutes and 37 windows (longest 22 minutes, XT-01),
  74 priced, no low-confidence row in the primary set. 8 sampled rows read against their `evidence` and `second_read` text and
  found consistent. I did not rebuild frames.

## Deviations and findings (for the record)

1. **`fresh_test.sh` does not wait for its engine jobs.** They are started inside `echo "$YS" | while read ...`, a pipe subshell,
   so `wait` returns at once. On the primary call the gate lines ran on an empty folder and printed "takes 0 of 0" (kept as
   `primary/gate_fresh_primary_VOID_script_did_not_wait.txt` and `primary_stdout.txt`): a script error, not a look, since no
   engine entry had been written. The real and mirrored jobs then ran together, 12 at once, and the kernel killed one for memory
   (2023 ES mirrored). The 11 surviving jobs finished; I re-issued the killed command unchanged and ran the script's own gate
   lines once on the finished files. No frozen file was edited. Lowconf and tierb ran through
   `runs/fidelity/fresh_2026-12-03/run_set.sh`, the same lines with the loop fed by a here-string so that `wait` works (real,
   then mirrored). The engine is deterministic, so this is the run the script describes.
2. The gate's refusal list names `mfe` and `mae`, but the engine's columns are `mfe_pts`, `mae_pts` (and `min_to_exit`,
   `first_exit_kind`, `capture`, `final_hit`, `rr_final` are not listed). The runner's guard is what held (six columns only).
   If the entry-only path is reused, make the gate an allow-list.
3. The engine simulates exits internally on sealed days (it must, to know when a position is flat); nothing of that is written.
   It also writes a higher-timeframe array cache (`runs/mentorship/htf_table_*.pkl`, bar structure only, git-ignored).
4. The "earlier logged call" stratum of section 2 is not printed by `fresh_day_boot.py`; it is computed here from the printed id
   lists and the `prior_use` column. The part 1 / part 2, sealed, confidence and before-08:30 rows were made the same way.
5. No re-run, switch or tolerance was tried after the result.
