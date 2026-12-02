<!-- proposal by dreamer at 2026-11-23 06:07:04Z; target: dream_2026-11-23.md; reason: Dream report 2026-11-23 (first weekly pass); link: cmsg_01FAHERC1Lsrg2bYtrKuRHmP6Di4q8jRmLoNTesYPP2rGt; status: closed (T1, L1, S1 applied v183-v185; A1 and flags F1-F4 put to Mase 2026-12-02) -->
# Dream report 2026-11-23 (first weekly pass)
Reviewed: list_threads since 2026-11-16 06:06 UTC (31 threads), CHANGELOG v133-v177, status.md, threads.md, ACL.json, the Active Rules Digest, the newest 4-5 messages of the three open threads, GitHub PRs and branches, scheduled tasks. Not reviewed: the bodies of the 26 result threads closed 11-16 to 11-18 (the curator already recorded their results in v139-v177, checked against the PR bodies), and the project chat after 2026-10-18 (the read returned oldest-first and was too large to page).
Previously merged, still recurring? Q1, Q2, S2 (approved 2026-11-16 17:29 UTC) are marked merged. No re-asks seen this week.
| # | ID | Change | Needs Mase? | Uplift |
|---|----|--------|-------------|--------|
| 1 | T1 | threads.md: standing threads table names three closed threads; replace with the three successors and their scheduled task ids (dreamer__threads.md) | no, factual | HIGH: a new thread following the table would message closed threads |
| 2 | L1 | laptop_ops.md: LAPTOP SESSION DROPS line names the deleted hourly schedule and its closed thread (dreamer__laptop_ops.md) | no, factual | MED |
| 3 | S1 | status.md: one sentence, idle since 11-18, what waits on Mase (dreamer__status.md) | no, factual | MED |
| 4 | A1 | ACL.json: remove closed curator parts 2 and 3 from writers (dreamer__ACL.json) | yes | LOW |
Flags for Mase (not proposals):
- F1 usage: the hourly laptop check has fired about 155 times since 2026-11-16 19:12 UTC while no laptop work has run since 2026-11-17 19:41 UTC. Pausing it until laptop work restarts would save those runs. His call.
- F2 size: results.md is 55 KB, decisions.md 47 KB and CHANGELOG.md 41 KB, against the routine's ~8 KB guide. Suggest moving results before 2026-11-13 and the superseded decision sections into results_archive.md and decisions_archive.md, keeping the Active Rules Digest where it is. Exact text to follow only if he wants it.
- F3 carried from 11-13: no decision line records Mase approving the cloud backtest runner (PR #71), while digest rule 11 still says "don't re-offer cloud stage tests". The other 11-13 flag ($1k risk against the $400k cap) is closed by his 2026-11-16 17:20 UTC decision.
- F4 minor: the hourly check's stored prompt skips threads named "Run memory curator" and "Daily memory dreaming pass"; the dreaming thread is now "Weekly memory dreaming pass".
Approve with: apply T1,L1,S1,A1
