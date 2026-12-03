# Fresh-trades D-FIDELITY test: pre-registration (for the coordinator's approval, 2026-12-03)

Status: **approved as written by the coordinator, 2026-12-03 11:45 UTC, under Mase's AUTONOMY rule
(cmsg_01FAHERC1Lsrg2bYtrKuRHmP5DKbfDWRC6V2HSFAExcogb).** Both recommendations adopted: the 33 part 2 rows stay in the primary set
(77 rows, half = 39), and the same-leg test is kept on sealed days (section 7). Nothing below this line was changed after approval.
The text was written before any engine run, any bar after an entry minute, or any outcome was read for the fresh trades.
Gate file `runs/ict_trades_fresh_2026-12-03/APPROVED` written by the independent reviewer (thread "Run the fresh-trades fidelity
test") after the hash and entry-only checks of section 11 passed; `runs/fidelity/fresh_test.sh` refuses to start without it.

## 1. Question

D-FIDELITY (decisions.md item 25): an "ICT model" rule must take at least half of ICT's dated examples, checked without looking at
profit, and must beat wrong-side and random controls. The current BASE (set B of part 7: 22 of 45, mirrored 14) was fitted on the 45
trades of `runs/fidelity/ict_trades.csv` over parts 3 to 8, so its 49% is not evidence. This test asks once, on trades no fit or
study has seen: **told his side and his minutes, does the BASE entry model take at least half of ICT's fresh dated trades?**

## 2. Trade sets (frozen in section 9 by file hash)

| Set | File | Rows | Role |
|---|---|---|---|
| Primary | `runs/ict_trades_fresh_2026-12-03/test_primary.csv` | 77 | Tier A: trades first extracted on 2026-12-03 from his X execution videos and live X posts, low-confidence rows removed: 44 part 1 rows confirmed by a second reading, and 33 part 2 rows from videos part 1 had not read (machine text read plus one eye reading of the entry frame, no blind second reading; reported as its own stratum). 65 days; 41 ES, 36 NQ; 38 long, 39 short; 22 in 2022, 40 in 2023, 8 in 2024, 7 in 2025. The pass rule is read on this set only |
| Sensitivity | `test_lowconf.csv` | 15 | Tier A rows where the video or the posts do not show the entry minute (coordinator ruling c). Reported, never part of the pass |
| Secondary | `test_tierb.csv` | 81 | Tier B: trades already in the call logs, never in `ict_trades.csv` and never matched to engine orders (coordinator ruling a). Reported separately; cannot make or break the pass |

Row rules, fixed now:
- A row is in the primary set only if it has a side, a New York entry minute or a window of at most 10 minutes (one post-text row, XT-01, has 23) read from the chart
  clock, a fill label, an order toast or a post written as it happened, and the second reading agrees on date, symbol, side and time
  (within 2 minutes) and, where a price is read, on the price. Disagreements were settled from the frame, never from bars
  (column `second_read` of `tier_a_checked.csv`). The 33 part 2 rows had one eye reading on top of the machine text read; the
  coordinator may rule that they wait for a blind second reading, in which case the primary set is the 44 part 1 rows (half = 22).
- Data-quality price check (ruling b): `tools/price_check.py` reads only the 1-minute bars of his stated entry minute(s) and says
  whether his price is inside their range. A row that is outside by more than the gate's own tolerance (4 ES / 16 NQ points) after a
  re-read of its frame cannot be matched by construction (a different contract month or a misread that the frame cannot settle): it
  is moved to the sensitivity set. A row outside by less stays. Result of the check: section 9.
- No row shares a day and symbol with one of the 45.
- Strata that will be reported (not chosen from): year, symbol, side, source (part 1 video XV / post XT / part 2 video XW), exact minute against window, with and
  without a price, and days with an earlier logged call against days no study touched.

## 3. Engine, settings, data

- Engine code and BASE exactly as on the commit in section 9: the `BASE=` string of `runs/fidelity/entry_test.sh` (set B of part 7:
  no session cap, `fomc_no_reentry=False`, a limit fills on the touch), no switch added or changed.
- Entry test as before (`ICT_ORACLE=1`): the sweep / shift / entry scan runs only on his days, on his side, from 45 minutes before
  his entry to 15 minutes after it. The mirrored run (`ICT_MIRROR=1`) gives the engine the other side in the same minutes.
- 1-minute bars, fixed-roll files of 2026-11-10 (`/mnt/project-files/mentorship/data/fixed_roll_2026-11-10/`), the symbol-years of
  each file.

## 4. What counts as a take (unchanged from the 22 of 45)

`runs/fidelity/gate_compare.py`, defaults: an engine trade on his side, filled inside his stated minutes plus or minus 10, on the
same leg (the engine trade's stop is not traded between the two entries), and, when he gives a price, inside 4 ES / 16 NQ points
of it. A row with no price skips the price test (counted, and shown separately in the strata).

## 5. Controls (unchanged)

1. **Wrong side:** the mirrored run's takes counted the same way (engine told the other side in his minutes).
2. **Random:** the price placebo of `gate_compare.py`: his price moved by a random 5 to 30 ES points (x4 for NQ) up or down, 200
   draws, seed 20261203; the 95th percentile of the takes among rows with a price.

## 6. Pass rule (all three, on the primary set, read once)

1. Takes are at least half of the primary rows (39 of 77).
2. Takes are above the mirrored takes.
3. Takes among rows with a price are above the 95th percentile of the price placebo.

Anything else is a fail. Reported with it, and not able to turn a fail into a pass or a pass into a fail: the day-clustered
bootstrap of the take share and of the lead (`runs/fidelity/fresh_day_boot.py`, standing rule 10; trades on one day are one
cluster), the strata of section 2, the sensitivity and secondary sets, and two tolerance rows (plus or minus 5 and 15 minutes).

## 7. Sealed years: what may be read (coordinator ruling 2026-12-03 10:53 UTC)

55 primary rows and every Tier B row fall in sealed 2023-26. On those days the test reads only whether the engine took his
trade: side, entry time, entry price, matched or not, and the two controls. No exit, P&L, R or anything after the entry. The same
limit is applied to the 2022 rows so that one code path serves all. Enforced in code:

- `ICT_ENTRY_ONLY=1` (set by `fresh_test.sh`): `rep_run.py` writes only the engine's entries on his own days with the columns date,
  side, entry time, entry price, stop (and setup name), then exits. No exit time, exit reason, P&L, R, add list, skip or funnel file
  is written, and no trade on any other day.
- `gate_compare.py` refuses to run if a trade file has an outcome column, or if `GATE_HOLD` or `GATE_ADDS` is set (the HOLD count
  needs exit times, so it is not produced).
- One point for the coordinator to rule on: the same-leg test reads 1-minute highs and lows between the engine's fill and his entry
  minute. When the engine fills after him, that is up to 10 minutes of bars after his entry. It is part of the take definition that
  gave 22 of 45, it reads no result of any trade, and dropping it can only raise the count. **Recommended: keep it**, so the fresh
  count is like for like with the 22 of 45; the alternative is to drop it on sealed days and say so.

## 8. Predictions and power (before the run)

- BASE takes 49% of the trades it was fitted on, and 3 of those 22 takes are rows with no time. Every fresh primary row is timed.
  Expected takes on the primary set: 30% to 45% (23 to 35 of 77), mirrored 20% to 30%. Expected verdict: **fail on the
  half rule**, with a positive lead over the mirrored run. My probability of a pass: about 15%.
- Power of the half rule at 77 rows (binomial, trades taken as independent, so slightly optimistic; 65 days): a true take rate of 40%
  passes about 4% of the time, 45% about 19%, 50% about 50%, 55% about 81%, 60% about 96%. So a pass is good evidence the true rate is near or
  above half, and a fail is weak evidence against a true rate of exactly half.
- This is a fidelity count, not a profit look: it does not use one of the shared holdout looks or a confirmatory slot. The
  coordinator rules if it sees that differently.

## 9. Frozen inputs

- Commit of the trade files, tools and test code: `d35af1d` on branch `claude/project-thread-19c5i5` (this text is the next commit).
- sha256 of the trade sets:
  - `test_primary.csv` (77 rows): `157acaaee82aa1f515621f8be9a485cc9de5ea11b9610b66e4a311af52a8204a`
  - `test_lowconf.csv` (15 rows): `6d15e943b0fb650bf8edef2e91c1f6b4b4dfde1f043f6457ac4afd50345de2b2`
  - `test_tierb.csv` (81 rows): `9f6523d6091b0a50c9753dba3bf3ee24dc01f641f114e0beb5f3487114a77c92`
- Test code (first 16 hex of sha256): `entry_test.sh` 32e7f3991d9b319c, `gate_compare.py` 7fc86808b3859845, `fresh_test.sh`
  57b2647bd03d1ded, `fresh_day_boot.py` 5ef796ac2cc082e7, `rep_run.py` 97f79d149135a53f.
- How the rows were made: `tools/build_tier_a.py` (part 1, 54 rows), `tools/second_read.py` (second reading and routing),
  `tools/build_part2.py` (38 rows from the videos part 1 had not read), `x_video_posts.csv` (what each of the 174 video posts gave).
- Price check done before freezing (ruling b, entry minutes only, `tools/price_check.py`):
  - Primary: 72 of 74 priced rows inside the range of his minute(s); 2 outside by 0.5 point (XV-12, XV-46), kept.
  - Part 2 rows: 36 of 38 inside on the first pass. The 2 outside (XW-10 by 3.00 ES points, XW-34 by 1.25 NQ points) were re-read from
    their frames and the minute was corrected from the frame (the arrow sits two candles before the minute first written; a cut-off
    axis label had been used). Both corrections are written in the rows. After them 38 of 38 are inside.
  - Moved to the sensitivity set by the rule of section 2: XV-22, XV-33, XV-34, XV-35 (17.5 to 33.75 ES points outside: he trades a
    contract month our bars do not hold on those days). Tier B: 31 of 39 priced rows inside; CTS-05 (211 points) and CTS-36 (42.5)
    removed, 6 rows outside by 1 to 5 points kept.
- Known limits, stated before the run: 37 of the 77 primary rows carry a window, not one minute (the gate allows plus or minus 10
  minutes around the window, so a window is easier to take; the exact-minute stratum is reported). 6 primary rows are before 08:30
  New York time. 16 primary rows are on days with an earlier logged call (direction only). The price check used bars, so a row with a
  wrong minute and a price that happens to fit would not be caught.

## 10. After the run

- One run. The result is written to `docs/fidelity/fresh_trades_result_2026-12-03.md` whatever it is, with the three numbers of
  section 6 first.
- After the run the fresh trades are spent: a rule changed in the light of them cannot claim a D-FIDELITY pass on them.
- Pass: the entry model is faithful once side and minutes are given; the open question stays which side and which leg he takes.
  Fail: the 49% did not hold out of sample; BASE is not a faithful copy of his entries, and ICT-model rules stay gated.

## 11. For the reviewer

- Check the commit and hashes of section 9 against the checkout before the run.
- Check that no file under `runs/ict_trades_fresh_2026-12-03/` was named in any engine, loop or gate command before the approval
  (`git log -S` on the folder name; the run logs).
- Check `test_primary.csv` against the `evidence` and `second_read` columns for a sample of rows (the frames can be rebuilt with
  `tools/xvid.py` from the post id in `src`), and that the low-confidence rows are not in it.
- Run only `runs/fidelity/fresh_test.sh primary OUT`, then `lowconf` and `tierb`. Do not open the trade files of the engine by hand
  beyond what the gate prints.
