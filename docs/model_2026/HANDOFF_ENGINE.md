# Handoff: the 2026 engine with all fourteen setups (2026-12-05, after v0.4)

Thread: "Add the missing engine setups" (cmsg_01FAHERC1Lsrg2bYtrKuRHmP7hSurnVYZiZrhVtDKhAAah). Fable 5.2, xhigh, per Mase.
Replaces handoff_engine2026_tests_2026-12-05.md for what is done and what is next.

## Done (PR into mentorship from claude/project-thread-bdvw1f)
- Read `docs/model_2026/TESTING.md` sections 8 to 12 first, then ENGINE.md "The nine setups added in v0.3".
- Built the nine missing setups: S19, S12, S22, S6, S21, S23, S18, S15 (detectors in `model2026/setups.py`) and S9
  adds with L16d (`add_signal`, carried by the engine). Every number of ours is a `Config` field and a row in ENGINE.md.
- Tests: `tests/test_model2026_setups.py`, 22 synthetic-bar tests (each setup to the tick, one missing condition
  each, adds, L16d, no look-ahead with all fourteen). With the old file 34 pass.
- `runs/model2026/regress.py`: the changed engine reproduces all ten stored v0.1 / v0.2 runs trade for trade.
- Runs, rules written and committed before each period (R before costs, day-clustered t):
  study v0.3 2019-22 1,341 trades -0.19 (-2.9); strict v0.3 119 trades +0.12 (0.5); strict v0.3s (every gate) 89
  trades -0.24 (-1.3). 2010-13: study 1,243 trades -0.32 (-4.6); strict v0.3 183 trades -0.07 (-0.4); v0.3s 130
  trades -0.18 (-1.2).
- v0.4 by the frozen rule (section 9): S23 as built set aside (pooled t -2.1; its stop of one tick beyond a 1-minute
  gap was hit on the fill bar 40 times in 60); L04 side, L04 bias, L03 calendar logged only; January enforced again.
  Strict v0.4: 2019-22 137 trades +0.00 R (t 0.0), -0.05 E-mini, -0.38 micro; 2010-13 201 trades -0.03 R (t -0.2),
  -0.30 E-mini. v0.4b (every gate): -0.23 and -0.16.
- Ledger `runs/model2026/ledger.csv`: 20 rows, rows 11 to 20 from this thread (shared count +10, sent to the coordinator).

## Reading
The fuller model shows no edge on either choose period, before or after Schwab costs. It does not earn a look at
unseen data. The calendar layers still mark the worse days (Holy Week, eve of a big release, L16a). The losing
trades share this: half of all stop-outs come within two minutes, and 22% to 30% of them had been ahead by one
stop or more first, with the first target a median four stops away and nothing managed before it.

## Next (the coordinator decides; in this order if it goes on)
1. v0.5: build L12 management in his words (a partial after a fast run R11.8, the stop moved on closes R10.18, a
   structure trail R12.3), write every number down first, synthetic tests, then run whole on both periods. In-sample.
2. Leads that need unseen data, not more choose-year runs: S11 against the daily bias; S6.
3. S23 with his wider stop is a different rule; it would be pre-registered, not tuned.

## Key paths
- docs/model_2026/TESTING.md (sections 8 to 12), ENGINE.md, MODEL.md, OUTLINE.md.
- model2026/{config,context,arrays,setups,engine}.py; `model_config("v0.3" | "v0.3s" | "v0.4" | "v0.4b")`.
- runs/model2026/<run>/ for study_v03_*, strict_v03_*, strict_v03s_*, strict_v04_*, strict_v04b_*; pooled_cuts_v03.csv.
- Bars only through runs/loop/fut_hist.py. Never read 2014-18 or 2023 on. No fidelity check on 2026 days (coordinator).
- Cloud needs: pip install pyarrow pandas numpy pytest. A run takes about 10 seconds.

## Open decisions (coordinator)
- Whether to go on to v0.5 (management layer) or stop the engine lane here.
