# ICT model-series reviews (started 2026-12-03, asked by Mase)

Goal: one review per video series, so nothing is missed about how each ICT trade model is designed and the ORDER of its steps.
Thread: "Review each ICT model series for trade design" (cmsg_01FAHERC1Lsrg2bYtrKuRHmP4X6VibJFkwfo4MEvx6Mfrx).

## What exists already (do not repeat)
- Every series except the 2022 Mentorship has one note per video, and its rules were drafted and scored BY TOPIC (bias, levels, PD arrays, times...), not by model sequence: mentorship/digests/*.md, *_draft_rules.md, mentorship/scorecard/, rule_coverage.md (473 sub-rules), rulebook_gaps/.
- mentorship/digests/models.md (46 KB) lists models 1.1-1.17 from the 2023 Mentorship + Core Content only. It is the closest thing to a model spec; start from it.
- The 2022 Mentorship (41 videos) and Emini Market Reviews (3) were only read for dated calls (PR #127). No notes, no rules. Biggest gap.
- No series has a step-ordered spec checked against the engine's order of operations. That is the new work.

## Series held (repo branch `mentorship`)
| # | Series | Videos | Captions | Notes | Earlier rule work |
|---|---|---|---|---|---|
| 1 | 2016-17 Core Content, months 01-12 | 115 (8,8,8,14,18,8,8,8,8,19,4,4), ~58 h | data/mentorship/captions/ccMM_* | mentorship/notes/ccMM_* | rulebook, digests, rulebook_gaps |
| 2 | 2022 Mentorship | 41 (40 spoken) | data/ict_captions/PLVgHx4Z63paYiFGQ56PjTF1PGePL3r69s/ | NONE | calls only (PR #127) |
| 3 | Emini Market Reviews (Sep 2022) | 3 | data/ict_captions/PLVgHx4Z63pabcuPMu6wlM56iPE10RV81X/ | NONE | calls only |
| 4 | 2023 Mentorship | 102 unique (105 in playlist), ~100 h | data/mentorship/captions/NNN_* and data/ict_captions/PLVgHx4Z63pabpjlduWBaEsn8VMtALhjGV/ | mentorship/notes/NNN_* (103 files) | rulebook, digests, models.md |
| 5 | 2024 Mentorship | 51 (1 silent) | data/ict_captions/PLVgHx4Z63paaM41aubnHOmqfeNjSAoBCV/ | mentorship/notes_2024/ (50) | m2024_draft_rules.md, scorecard |
| 6 | 2025 Lecture Series | 83 (8 silent) | data/ict_captions/PLVgHx4Z63paYf6xk2a8KKuf2CYJ8SX0Wy/ | mentorship/notes_2025/ (76) | m2025_draft_rules.md |
| 7 | 2026 SMC Lecture Series | 144 (13 silent); #144 UdaYNSypleo added 2026-12-03 (PR #184), captions only, NO note yet; it is first in the YouTube playlist | data/ict_captions/PLVgHx4Z63paaja3GW0dYSr6y_V2Sttx4-/ | mentorship/notes_2026smc/ (131) | m2026smc_*_draft_rules.md (10 files) |
| 8 | Charter Content | 34 | data/ict_captions/PLVgHx4Z63paasvEhegIwtiaGalrQphFg3/ | mentorship/notes_te_charter/ (59 with TE) | te_charter_draft_rules.md |
| 9 | Trade Executions | 71 (25 spoken, 46 silent chart videos; corrected from 66 on 2026-12-03: TE 01 to 05 have empty captions and had been left out) | data/ict_captions/PLVgHx4Z63paYhYt0DTyeBBxQomkeCEIq1/ | mentorship/notes_te_charter/ | te_charter_draft_rules.md |
| 10 | OTE Pattern Recognition Series (May-Jun 2020), added 2026-12-03 (PR #196) | 20 (all spoken), 2.7 h; Vol. 01 is 57 min, the rest 2-13 min | data/ict_captions/PLVgHx4Z63paaRnabpBl38GoMkxF1FiXCF/ (meta.txt lists dates and titles) | mentorship/notes_ote_prs/ (20) | review done 2026-12-03 (PR #202): ote_pattern_recognition.md |

## What each review writes
File: docs/model_reviews/<series>.md on a branch off `mentorship` (PR, merge when done), copy to /mnt/project-files/mentorship/model_reviews/.
Work from the notes first (cheap), then open captions only to confirm wording and timestamps. No helper agents.

For EACH named model in the series:
1. Name, videos that teach it (video id + timestamp), market and timeframe ICT uses.
2. Steps IN ICT'S ORDER, each with a short quote and timestamp:
   a. higher-timeframe bias / draw on liquidity  b. day and time window (incl. no-trade conditions)
   c. the liquidity event that must come first  d. displacement / structure shift
   e. the PD array chosen, and which one wins when several exist  f. entry trigger and order type
   g. stop  h. targets and partials  i. management after entry (move stop, time exits, re-entry)
3. Anything ICT says is REQUIRED versus optional, and what invalidates the setup.
4. Where the series contradicts another series (name the other video).

Then a gap table against the code, one row per step: engine module/switch (mentorship/*.py, cards_rules.py, scorecard/defaults.py) and loop hypothesis family (runs/loop/), marked SAME / SIMPLIFIED / MISSING / ORDER DIFFERS, with file:line. "ORDER DIFFERS" is the main thing to hunt: e.g. the engine finds the PD array before the liquidity event, or tests an entry with no bias step.
End with at most 5 concrete backtestable proposals (each a switch), ranked. Do not run backtests in the review thread.

## Method check (added 2026-12-03 by the extraction audit, PR #193)
Follow `extraction_method.md` (same folder; repo `docs/extraction_method.md`). In short: every step needs video + timestamp + verbatim quote; confirm each timestamp with `python scripts/caption_check.py show <caption-file> <h:mm:ss>` and each quote with `... quotes notes <notes-dir> <captions-dir>`; quote marks only for ICT's spoken words; tag a level `[chart]` only if a frame was read, otherwise `[words only]`; keep scope (beginner/experienced, market, per setup/day) with the rule. Audit results: `extraction_audit_2026-12-03.md`.
