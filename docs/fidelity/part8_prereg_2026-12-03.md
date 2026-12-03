# Fidelity, part 8 (2026-12-03): entry timing. Measurement, then the pre-registered switches

Written and committed BEFORE any of the switch runs below. Follows `part7_2026-12-03.md` (PR #297) and the "Entry-timing lane" of
`handoff_fidelity_part7_2026-12-03.md`. Nothing here is scored for profit: entry times and prices only, no exit, P&L or R is read.
BASE is set B of part 7 (coordinator ruling 08:26 UTC, in `runs/fidelity/entry_test.sh`), reproduced here on the part 7 head c1bf52e:
**22 of 45, mirrored 14, lead 8** (price placebo 95th percentile 5; `runs/fidelity/part8/gate_base.txt`).

## 1. Measurement: where the leg's extreme sits relative to his entry (`runs/fidelity/leg_extreme.py`)

For each of the 39 timed trades, 1m contract bars from 45 minutes before his first entry minute up to that minute. "Extreme" = the
lowest low for his long, the highest high for his short. Control = the same numbers for the OTHER side, with the mirrored run.
Table: `runs/fidelity/part8/leg_extreme.txt` / `.csv`.

| | His side | Other side (control) |
|---|---|---|
| Minutes from the extreme to his entry, median (quartiles) | 25 (9.5 to 39) | 16 (3.5 to 31.5) |
| Extreme 0 to 2 / 3 to 10 / 11 to 30 / over 30 minutes before him | 5 / 6 / 10 / 18 | 9 / 5 / 15 / 10 |
| His price from the extreme, ES points, median | 8.9 | 6.2 |
| Rebound off the extreme before his minute, ES points, median | 12.25 | 11.75 |
| His place in that rebound (0 = its far end, 1 = the extreme), median | 0.27 | 0.39 |
| Trades with an engine sweep event before the extreme / at or after it | 24 / 25 | 24 / 27 |
| Trades with an engine fill before the extreme (of those with a fill) | 15 of 31 | 17 of 30 |

Reading:

- The picture "he waits for a deeper run and enters at the turn" fits about a quarter of his timed trades: the extreme is 0 to 10
  minutes before his entry on 11 of 39. On the other 28 the low (high for a short) is already 11 to 45 minutes old. He buys a
  median 9 ES points off it, in the top third of a rebound that has already run 12 points. That is an entry on a shallow pullback
  of a leg that has turned, not an entry at the turn.
- The engine's sweep machine is built for the turn, and that is where it matches him: BASE takes 4 of the 5 trades with the extreme
  0 to 2 minutes before him, 2 of 6 at 3 to 10, 3 of 10 at 11 to 30 and 8 of 18 over 30.
- The engine fills BEFORE the leg's extreme on 15 trades (first sweep a median 7 minutes before the extreme). But it does so as often
  on the other side (17), and 10 of those 15 are taken anyway because, with the cap off, the engine enters again. So "early" is real
  but it is not what separates his side from the wrong side.
- What does differ between the sides: his side's extreme is older (25 against 16 minutes; older than the other side's on 23 of 38)
  and further away. At "the extreme has stood 20 minutes" the count is 24 of 39 on his side and 16 on the other.

## 2. Pre-registered switches (both new, off by default) and one existing-switch row

Each is counted once on the 45 with `gate_compare.py` (GATE_HOLD=1), real and mirrored, on BASE.

1. **`sweep_hold_min=10`** (hold rule): the sweep machine arms nothing (no order block order, no shift, no gap order) until the
   sweep's extreme has stood 10 minutes with no new low. 10 = the lower quartile of the his-side column above, fixed now.
   Sensitivity rows, reported but not chosen from: 5 and 20.
2. **`sweep_second=True`** (second-sweep rule): the first setup the machine arms in a session on a side is not sent; its sweep
   extreme is remembered. After that an order is sent only when its own sweep extreme is beyond the remembered one (a later run took
   the first setup's low).
3. Existing switches, handoff item (c): `ob_entry='post_mss'` + `continuation_entry=True`, `fd1_draw='off'`,
   `reentry_after_exit=2`, `reentry_until_fill=True` (set D of part 7 without the order block entry before the shift).

Both new rules are [our construction]: ICT states no minute count and no "skip the first setup" rule in the dated trades.

## 3. Predictions (from section 1, before running)

- Rules 1 and 2 only remove orders. They can add a take only where an early fill was blocking a later order, which is rare (median
  hold 2 minutes). Expected: takes at or below 22, mirrored below 14.
- Rule 1 puts at risk the 6 takes whose extreme is 0 to 10 minutes before him (E04 E05 E08 E14 N03 L02) unless the order still fills
  inside +10 minutes. Expected takes 17 to 21.
- Rule 2 puts at risk the takes where the window's first sweep comes at or after the extreme (E02 E23 N06). Expected takes 17 to 20.
- Row 3 is the one that can add takes (the continuation trades E13 E18 E19 E24 N02 L01), with more mirrored takes too.

## 4. How the result is read (fixed now)

- "Better than BASE" = takes not below 22 AND lead (takes minus mirrored takes) above 8. "Worth a fresh-trades check" = lead 10 or
  more with takes not below 22.
- Nothing here can be a D-FIDELITY pass: the 45 are fitted (parts 3 to 8). A pass needs fresh dated trades.
- If no row is better than BASE, the lane's finding is section 1 itself: the gap is the pullback entry on an established leg.
