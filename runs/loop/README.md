# Improvement loop (design: docs/improvement_loop_design_2026-12-02.md)

Mase approved the design and all seven decisions on 2026-12-02 21:07 UTC ("i approve all the decisions. build it").
Historical data only. No engine code or default is changed by anything in this folder.

| file | what |
|---|---|
| `events.py` | builds the event table: every first return of price to a PD array, with a plain trade as the outcome and a random-level control row. `python3 runs/loop/events.py ES` (about 6 minutes a market, 2016-26) |
| `gates.py` | the statistics, the discovery gate, the counted bar and the ledger |
| `stage1.py` | stage 1 (arrays alone): runs the controls, tests every array x timeframe on 2019-22 |
| `enrich.py` | context columns for every event row (opens, premium / discount, liquidity taken, SMT, DXY, news, bias columns, nesting), written beside the event table as `ctx_{SYM}.parquet`. `python3 runs/loop/enrich.py` (about 45 seconds a market) |
| `cycle.py` | runs one cycle's batch file through the controls and the ledger; `--status` shows the count and the stop rules |
| `batches/` | one file per cycle with its hypotheses, committed before it is run |
| `design_log.md` | every change to how the loop works, with its effect on the count |
| `CYCLE.md` | the steps of one scheduled cycle |
| `vol.py` | table `vol`: the `liq` table plus volatility regime columns (20-day range against its last 252 days, VIX at 20 or more), all known before the session starts. Result: `vol_note.md` |
| `stage2_note.md` | what stage 2's first batch showed (cycle 2) |
| `ledger.csv` | one row per hypothesis ever tested. The count N starts at 100 |
| `stage1_note.md` | what stage 1 showed; the next stage starts from this note |

Event tables (not in git, 960 MB): `/mnt/project-files/mentorship/loop/events/{events,ctx}_{ES,NQ,YM}.parquet`, 9.7 million rows.
Tests: `tests/test_loop_gates.py`, `tests/test_loop_events.py`, `tests/test_loop_enrich.py`.

## Rules the loop follows
- Choose on 2019-22 only. 2023-26 gets at most 5 looks in total (`Ledger.test(..., period="holdout")` enforces it);
  2016-18 is the extra check after that. Nothing in 2023-26 or 2016-18 has been looked at by the loop so far.
- Every hypothesis is written to the ledger before its result is known to matter, pass or fail. Near-copies (over 90%
  of the same events) are refused.
- Stop rules: 6 cycles in a row with no gate 1 pass; N = 600 with nothing through the engine gate; 5 holdout looks
  spent; a failed control.
