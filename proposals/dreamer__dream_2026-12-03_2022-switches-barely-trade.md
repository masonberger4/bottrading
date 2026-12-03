<!-- proposal by dreamer at 2026-12-03 05:17:10Z; target: dream_2026-12-03_2022-switches-barely-trade.md; reason: On-resolve dream report; link: cmsg_01FAHERC1Lsrg2bYtrKuRHmPEB6z2geMwrk3PqHpmoSedd; status: closed (R40, L13 applied 2026-12-03; F1 to F4 are the coordinator's) -->
# Dream report, on-resolve: "Find why the 2022 switches barely trade" (2026-12-03 05:20 UTC)
| ID | Priority | File | What | Uplift |
|---|---|---|---|---|
| R40 | HIGH | results.md | Engine bug (post-shift orders cancelled one bar later) fixed in PR #214; default rules that gate the model; trade counts for 11 presets; file paths | closes the engine question from cycles 30/32 |
| L13 | MED | lessons.md | Print the order funnel before scoring a preset; list inherited default rules; look up the current runner before sending | would have saved cycles 30 and 32 |
Both factual.
Flags for the coordinator:
- F1 MISDELIVERED HANDOFF: the presets went to loop runner part 11 (cmsg_...D27khXDU4XZkeYmjfNPGTA), resolved at 03:31 UTC. The current runner (part 15 or later) has probably not seen them, and the message may have reopened part 11. Please forward it and re-resolve part 11.
- F2 the engine default changed (run_cancel_fresh=True). Every stored engine baseline was made on the old engine: H0080 paper code, the defaults' 277-trade control, the ICT-calls runs, the fidelity entry test (22 of 45). The thread says defaults barely move on 2019-22, but the fidelity counts on 2023-24 were not re-run. Fidelity part 4 should re-run its baseline on 8db1e4a or pin run_cancel_fresh=False and say which.
- F3 the laptop working copy runs the old engine until it pulls mentorship; laptop_ops.md may want a line. No proposal written, since I do not know the laptop's state.
- F4 the weekly rule and the 08:30 draw lock block most days. They are existing scorecard defaults (Mase's decisions), so they stay; but under D-FIDELITY they are testable: does ICT stop for the week on his dated trades? A fidelity count, not a profit test.
Not reviewed: PR #214, README, notes.md.
