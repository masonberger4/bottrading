# Handoff: testing the 2026 engine (2026-12-05, after the first tests)

Thread: "Test the 2026 trading engine" (cmsg_01FAHERC1Lsrg2bYtrKuRHmPMaRuby9nM6bGgx2AAAc9Pn).
Mase lifted the testing pause for this engine on 2026-12-05 18:39 UTC ("1. Start it"). Fable 5.2, xhigh, per Mase.
Replaces handoff_engine2026_2026-12-05.md for what is done and what is next.

## Done (PR 475 into mentorship)
- Read `docs/model_2026/TESTING.md` first: engine check, every run, the loss cuts, how v0.2 was chosen.
- Engine check: first run reproduces exactly, 14 trades match the bars by hand, the 16% win rate is the arithmetic
  of targets 3 to 10 R away. One defect fixed (fill on a bar that opened beyond the stop; never triggered).
- 2010-13 now runs: `data/mentorship/macro_risk_dates_2010_13.csv` (ALFRED + Fed pages), builder
  `runs/model2026/build_cal_2010_13.py`. Periods run separately: `--period late` (2019-22), `--period early`.
- Runs (R before costs, day-clustered t): study v0.1 2019-22 999 trades -0.22 (-3.0); strict v0.1 2019-22 80 trades
  -0.16 (-0.7); study v0.1 2010-13 817 trades -0.41 (-5.3); strict v0.1 2010-13 95 trades -0.28 (-1.6).
- Loss cuts that hold in both periods (pooled t): eve of CPI/PPI/payrolls -3.1; L01 regime -2.7; L16a -2.3; L13
  calendar -2.1. All already gates. Setup and clock cuts from 2019-22 did not repeat. L04 side points the wrong way
  in both (+2.0).
- v0.2 (`model_config("v0.2")`; rule written before 2010-13 was run; no number re-tuned): L04_side, L03_calendar,
  L01_january logged only; S5 enters on a close (`s5_entry="close"`). Strict v0.2: 2019-22 96 trades +0.22 R (t 0.9),
  2010-13 134 trades +0.03 R (t 0.1). In-sample, not distinguishable from zero. After Schwab micro costs it loses in
  both; E-mini row +0.17 R on 2019-22, -0.25 R on 2010-13. v0.2b keeps his calendar and January gates: +0.13 / +0.04.
- Ledger `runs/model2026/ledger.csv`: 10 rows, 9 from this thread (shared count +9, reported to the coordinator).

## Reading
The calendar and regime layers work as filters; the entries (return into a 1-minute gap, stop behind candle one)
reach the first target about as often as a coin flip. No edge is shown. Nothing here earns a look at sealed years.

## One lead, not a result
S11 against the daily bias with every other layer on: +1.68 R (17 trades) in 2019-22 and +0.81 R (29) in 2010-13;
with the bias -0.82 R (10) and -1.22 R (12). Found after the fact on 46 trades. It is a purge of a pool on the bias
side and a reversal. It needs unseen data before it means anything.

## Next (in this order)
1. Build the missing setups with synthetic tests: S19, S12, S22, S6, S21, S23, S18, S9 adds with L16d, S15. Five of
   fourteen are built, so the model is not yet tested whole. Then rerun study and strict on both periods (log each).
2. Fidelity on his 2026 example days, entries only (decisions item 25h). It touches sealed dates, so the coordinator
   must say yes first, and the tool must print matches only, never an outcome.
3. Only if the fuller model is above zero in both choose periods: ask the coordinator which unseen data a
   pre-registered v0.3 may use.

## Key paths
- docs/model_2026/TESTING.md, ENGINE.md, MODEL.md, OUTLINE.md (mentorship branch).
- model2026/{config,cal,data,context,arrays,setups,engine,report,__main__}.py; tests/test_model2026.py (12 pass).
- runs/model2026/<run>/ (trades.csv, days.csv, summary.md, loss_study*.csv); signals.csv only for the first two runs.
- Bars only through runs/loop/fut_hist.py. Never read 2014-18 or 2023 on.
- Cloud needs: pip install pyarrow pandas numpy pytest. A run takes about 10 seconds.

## Open decisions (coordinator)
- Fidelity check on 2026 days, entries only: yes or no.
- Whether the 9 scored runs count as 9 in the shared count (they are one model's study, strict and ablation rows).
