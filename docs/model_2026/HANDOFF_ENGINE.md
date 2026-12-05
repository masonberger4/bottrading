# Handoff: trading engine from the 2026 lecture model (2026-12-05)

Thread: "Build the trading engine from the 2026 model" (cmsg_01FAHERC1Lsrg2bYtrKuRHmPHX2Y6bYsC1JEUe1pitwamb).
Asked by Mase 2026-12-05 18:13 UTC: "Let's move forward with building the trading engine based on the outline."

## Done
- `model2026/` on branch claude/project-thread-e1g6hh, PR 472 into `mentorship`. Read `docs/model_2026/ENGINE.md` first:
  layer-to-code map, every "our interpretation" number, fill and cost rules, what is and is not built.
- Layers L00-L14 and L16 are named gates (config.GATES), scored and logged on every trade, enforced or logged only
  (`Config.soft`). Setups built: S1, S4, S5, S11 (simple form), S20.
- `tests/test_model2026.py`: 10 tests on synthetic bars (calendar, gap detection, sealed-year guard, accounting,
  strict enforcement, no-lookahead, determinism, loss study). All pass.
- Loss study tooling: `report.loss_study` cuts the trade log by every gate, weekday, calendar tag, setup, time
  window and feature third, with a day-clustered t against the rest. `python -m model2026 run` writes it.

## STOP: testing is paused
- Coordinator ruling 18:32 UTC: Mase's pause on strategy testing (decisions items 49/51) covers 2019-22 too. NO run on
  market data until Mase says so. Synthetic-data work is fine.
- One study run was made at 18:33 UTC, seconds after that ruling was written and before it reached the thread:
  `runs/model2026/study_2019_22/`, ledger row in `runs/model2026/ledger.csv` (counts as one scored try).
  Headline only was read: 999 trades / 971 sessions, 16% winners, -0.22 R gross (t -3.0), -0.27 R E-mini costs,
  -0.61 R micro costs. Study mode takes trades the model's own layers forbid, so this is not the model's score.
  The loss-study table and the trades were NOT examined. The strict run was NOT made.

## Next, once Mase lifts the pause
1. Check the engine before trusting any number: a 16% win rate may be a fault. Look first at same-bar stop-outs
   (the unkind rule that a position can be stopped on its entry bar, harshest on S5 stop entries), at stop distance
   after the minimum-stop widening, and at exits by reason per setup (summary.md has the tables, unread).
2. Read the loss study (summary.md, loss_study.csv), then the strict run (every gate enforced).
3. Refine by layer from what the losers share (Mase's method), logging every run in the ledger.
4. Any tuned result needs unseen data; the last free look at 2023-26 is reserved, so ask the coordinator.
5. Fidelity gate (decisions item 25) is not run: his 101 positions are 2026 dates in sealed years.

## Next, allowed now (no market data)
- More setups with synthetic tests, in this order: S19, S12, S22, S6, S21, S23, S18, S9 adds with L16d, S15.
- ES/NQ divergence (R1.6), structure-based stop trail (R12.3), S11's fuller two-touch form (C29).
- 2010-13 calendar: CPI, PPI and payroll dates from BLS archives (free download) so the early choose years can run.

## Key paths
- Model: docs/model_2026/MODEL.md, OUTLINE.md, trades.csv (mentorship branch).
- Engine: model2026/{config,cal,data,context,arrays,setups,engine,report,__main__}.py
- Bars: only via runs/loop/fut_hist.py (guard: 2010-09..2013 and 2019-22; 2014-18 and 2023 on raise Sealed).
- Calendar: data/mentorship/macro_risk_dates.csv (2016 on) + PPI list in mentorship/calendar.py.
- Cloud needs: pip install pyarrow pandas numpy pytest.

## Open decisions
- Mase: lift the testing pause for this engine? (the coordinator is asking him)
- Coordinator: fidelity check on 2026 example days (entries only, item 25h) yes or no; which unseen data a tuned
  result may use.
