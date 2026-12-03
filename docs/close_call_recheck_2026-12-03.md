# Close-call scorecard cards re-read against the captions (2026-12-03)

Follow-up to `docs/extraction_audit_2026-12-03.md`, item 3: the 11 cards decided by one video and the 8 ties
(19 cards, 184 evidence rows). Every row was read against that video's captions with `scripts/caption_check.py`
(`show` at the timestamp, `find` when the timestamp was off or missing). No backtests.

## Result

**No engine default changes.** One count winner changed sides (MIN-ROOM), one tie broke against the old pick
(MONDAY), one lead became a tie (UNICORN); in each the default stays, for the reasons below. 173 of 184 rows
hold as written. 10 rows no longer count (kept in `mentorship/scorecard/evidence_excluded.csv` with the reason),
1 row moved to the other position, 2 rows added, 5 timestamps corrected.

| Card | Before | After | Default | What changed |
|---|---|---|---|---|
| MIN-ROOM | B 7, A 6 | A 7, B 5 | **B kept** (experienced version) | 2024 L47 and L49 are daily profit goals, out. 2023 054 (Silver Bullet "minimum trade framework should be 10 points") was filed under FIXED-RR and is a room rule: added to A. SMC 103 (drill target) out of C. A now leads, but A is the version ICT gives new traders: 2023 046 ~34:00 "because you're new ... for the folks that know what they're doing obviously you don't need the 10 handle filter ... find your five handles wherever you can find them". The experienced version is the 5-handle minimum (`min_draw_pts=5`, owner correction #2), which is what B sets in the engine. Note: B's five remaining videos (2024 L07, L10, L28, L29, L31) all say a setup needs 20 NQ handles of room, taught to Caleb; that is about 10 ES points, the same size as A. |
| MONDAY | A 9, B 9 (Mase picked A) | B 8, A 6 | **A kept** (experienced version) | Three of A's Monday trades are NFP-week Mondays (2023-01-30, 2025-01-06, 2025-04-28), which both positions trade: out. 2024 L40 only says he trades the NFP-week Monday: out of B. Five of B's eight videos say "new students"; 2023 065 ~4:12:36: "as a new student learning don't trade on Mondays ... once you know how to trade you can trade Mondays all day long". |
| UNICORN | A 4, B 3 | A 3, B 3 | **A kept** (tie, coordinator decides) | SMC 067 ~21:30 says "I elected to use the unicorn second stage distribution inside of a macro": it does not define the unicorn as an FVG inside a breaker, and the wording fits B as well, so it counts for neither. A is what the engine builds; B needs market maker model stages, which are not built. |
| PYRAMID-WHERE | A 8, B 8 (Mase picked A) | A 8, B 7 | A | 2025 L45 is a fresh entry after the earlier trade was closed, not an add: out of B. |
| AFTER-BIG-DAY | B 4, A 3 | B 5, A 2 | B | 2024 L27 ~21:14 says "you don't trade in the morning session if you're brand new" after a large range day: moved from A to B. |
| FIXED-RR | A 2, B 2 (Mase picked A) | A 2, B 2 | A | 2023 054 moved to MIN-ROOM (see above). 2023 022 ~17:36 added to A ("not that I'm a big fan of risk to reward because I think it's a fallacy"), found by searching every scored video's captions for risk-reward statements. Still a thin card. |
| ORG-SIZE | B 7, E 6 | same | B | All rows hold. D (small gap: wait for 10:00) and E (40+ handles, 75 preferred) are the same 2024 teaching split in two; together they would be 10 videos. B answers a different question (does the gap fill), so the two do not really compete. Left as is. |
| PYRAMID-SIZES | A 5, B 4 | same | A | All caption rows hold. A's fifth video (2023 083) is a silent execution video noted from frames, so it cannot be checked against captions; without it the card is 4 to 4. |
| NDOG-DEF | A 3, B 2 | same | A | Holds. SMC 067 names the 18:00 open but not the 17:00 close; 2025 L06 (B) is weak, as its row already says. |
| INSIDE-DAY | A 3, B 2 | same | A | Holds. |
| HOLIDAY-WEEK | B 2, others 1 | same | B | Holds. |
| TGIF-TIMING | B 5, C 4 | same | B | Holds. C (deferred to Monday) answers "what if Friday does not deliver", not "when can it start", so it does not compete with B. |
| TF-CHOP | A 4, B 3 | same | A | Holds. SMC 123 (B) is a sub-1m entry model, not a response to chop; counted as written. |
| SMT-SET | B 3, A 2 | same | B | Holds. |
| FED-SPEECH | A 3, B 3 (Mase picked A) | same | A | Holds. |
| SHORT-LOCATION | A 1, B 1 (Mase picked B) | same | B | Holds. |
| OVERNIGHT-HOLD | A 3, B 3 (Mase picked B) | same | B | Holds. |
| CONTRACT | A 6, B 6 (Mase picked B) | same | B | Holds. Five of A's six rows only show which chart he has open (the delivery month) for intraday work; B's rows are stated rules for higher-timeframe levels. 2025 L54 shows both in one video: continuous for the weekly, delivery month for the 1m. |
| VENOM-STOP | A 1, B 1 (Mase picked B) | same | B | Holds (2025 L43 ~12:57). |

## Timestamps corrected

MIN-ROOM 2023 059 (10:36 -> 21:06) and 2023 065 (4:07:00 -> 5:46:22); MONDAY 2023 065 (4:12 -> 4:12:36);
TGIF-TIMING 2024 L10 (2:00:00 -> 2:00:53); PYRAMID-WHERE 2023 060 (1:23:00 -> 1:24:00).
Many 2024 rows write an hour mark as "~1:39" (1 h 39 min); they were read that way and left.

## Open for the coordinator

1. MIN-ROOM: keep 5 points under the experienced-version rule (done here), or follow the count to 10 points
   (`SC-MIN-ROOM-A` is already a switch).
2. UNICORN tie: A kept (`RECHECK_PICKS` in `scorecard/defaults.py`).
3. PYRAMID-SIZES rests on one frame-only video; read the 083 frames on the laptop if it matters.
