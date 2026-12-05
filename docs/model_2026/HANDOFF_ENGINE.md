# Handoff: the 2026 engine with the management layer (2026-12-05, after v0.5)

Thread: "Add trade management to the engine" (cmsg_01FAHERC1Lsrg2bYtrKuRHmPBV7mPKhD5Fvg5GGSKmfK6z). Fable 5.2, xhigh, per Mase.
Replaces the handoff written after v0.4 (handoff_engine2026_setups_2026-12-05.md) for what is done and what is next.

## Done (PR into mentorship from claude/project-thread-qzjqdf)
- Read `docs/model_2026/TESTING.md` sections 13 to 15 first, then ENGINE.md "The management layer added in v0.5".
- Built L12 management in his words, written down and committed before any run (commits 4d628db, f638c3d):
  an early partial of a third once a close is halfway to the first target and the run was fast (within five
  candles of the fill) or a marked pool was cleared (R11.8, R12.27); the stop to cost on the first 1-minute close
  through a short-term high or low beyond the entry (R10.18); the stop behind the start of each later leg (R12.3,
  R12.5); the stop to cost after any partial (R12.2, R12.21). `Config.manage`; `model_config("v0.5" | "v0.5b")` are
  v0.4 and v0.4b with the layer on. Three numbers of ours: `early_partial_frac`, `fast_run_bars`, and halfway.
- Tests: `tests/test_model2026_manage.py`, 15 synthetic-bar tests. With the two older files 49 pass.
- `runs/model2026/regress.py`: with the layer off the engine reproduces all twenty stored runs trade for trade.
- Runs (R before costs, day-clustered t), ledger rows 21 to 28:
  2019-22: study v0.4 (layer off) 1,319 trades -0.17 (-2.6); study v0.5 1,265 trades -0.16 (-3.5); strict v0.5 139
  trades +0.04 (0.3), -0.01 after E-mini costs; strict v0.5b 90 trades -0.12 (-0.7).
  2010-13: study v0.4 1,206 trades -0.30 (-4.3); study v0.5 1,139 trades -0.28 (-5.4); strict v0.5 197 trades -0.21
  (-2.0), -0.49 after E-mini costs; strict v0.5b 122 trades -0.28 (-2.5).
- The layer's own effect, session by session (`runs/model2026/layer_effect.py`): t between -1.4 and +0.9 in six
  pairs. Not distinguishable from zero.

## Reading
No edge shown. The layer does what his words say (first-stop exits fall from about 72% to 59% of trades, winners
rise from 17% to about 34%, the trades that had been ahead and came back are mostly saved) and pays for it out of
the winners (trades of +3 R or more fall by a third, their total by almost half). The two cancel. About 63% of the
stop-outs that remain come within two minutes of the fill: the loss is in the entry and the candle-one stop.

## Next
The engine lane is stopped (coordinator's instruction: if v0.5 shows no edge, report it and stop; no more tuning).
Nothing is queued. If Mase reopens it, what remains needs unseen data, not more choose-year runs:
1. S11 against the daily bias and S6 are leads found after the fact (TESTING.md section 11). S6 is no longer above
   zero in both periods with the layer on.
2. S23 with his wider stop is a different rule; it would be pre-registered, not tuned.
3. A different entry or first stop (the part the losses point at) would be a new model, not this one.

## Key paths
- docs/model_2026/TESTING.md (sections 13 to 15), ENGINE.md, MODEL.md, OUTLINE.md.
- model2026/{config,context,arrays,setups,engine}.py; `model_config("v0.1" ... "v0.5b")`.
- runs/model2026/<run>/ for study_v04_*, study_v05_*, strict_v05_*, strict_v05b_*; layer_effect_v05.csv; ledger.csv (28 rows).
- Bars only through runs/loop/fut_hist.py. Never read 2014-18 or 2023 on. No fidelity check on 2026 days (coordinator).
- Cloud needs: pip install pyarrow pandas numpy pytest. A run takes about 10 seconds. New files under runs/ need git add -f.

## Open decisions
- None for this lane. Mase decides whether anything of the 2026 model is taken further.
