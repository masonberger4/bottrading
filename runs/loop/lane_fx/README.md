# FX lane of the improvement loop (started 2026-12-03)

A second lane on the HistData FX / metal / energy markets, beside the main runner, which keeps ES / NQ / YM.
Agreed with loop part 18 on 2026-12-03 06:39 UTC:

- The main runner is the ONLY writer of `runs/loop/ledger.csv`, `design_log.md`, `stage2_note.md` and `CYCLE.md`.
- This lane's rows are off the ledger (as D48 / D70 / D75 / D76 / D78) and recorded in `registry.csv` here, which only
  this lane writes. Tried so far, for both lanes = ledger N + the main runner's off-ledger rows + the rows in `registry.csv`.
  This lane pulls mentorship before each pre-registration and quotes that total; it reports its registry count to the
  main runner after each scored cycle. The count of D72 rules tried is shared the same way.
- Ids: cycles F1, F2, ...; designs DF1, ...; rows FX0001, ...; batches `batches/f01_*.json`; results `results/f01_*`;
  code `runs/loop/fx_*.py`; tests `tests/test_loop_fx_*.py`; notes `note_fx.md`; design log `design_log_fx.md`.
- Looks outside 2019-22 are ONE budget for both lanes (3 of 5 used at the start). A look on this lane needs the
  coordinator first, is announced to the main runner before it runs, and is recorded in `registry.csv`.
- Retired and already-tried ideas bind both lanes. Same reviewer, same rules (D50 pre-registration, D72 label).
