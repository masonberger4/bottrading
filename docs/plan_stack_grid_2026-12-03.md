# Plan: stacked layers and parallel loops (2026-12-03, for Mase's OK; nothing is built)

Asked by Mase 2026-12-03 00:25 and 00:27 UTC: (1) layers may only work when all are stacked, not added one at a time
after each shows a gain; (2) run several loops at once, each optimizing one parameter.

## How the loop works now, and where Mase's point lands
- It scores an event alone (an array touch, a sweep, a gap tap...), then adds ONE layer at a time. Rules D16 and D23
  skip every layer whose base loses. So an edge that exists only when four or five layers line up can never be seen:
  the base loses, and its layers are never run. Mase's criticism is correct about the design.
- State: cycles 1-22, N = 394, bar t 3.83, 0 passes, 3 keeps (2 retired after failing 2016-18), looks used 2 of 5.

## Recommendation
**Do not run several independent one-parameter loops. Run one "stack grid" instead, and use parallel threads only to
build its parts.**

Why separate one-parameter loops are the wrong shape:
1. A loop that tunes one parameter with the others left open is the one-layer-at-a-time search again. It is exactly
   what the stacking idea says cannot work.
2. The best choice in one slot depends on the others (the right exit depends on the entry). Loops tuning them
   separately chase each other and never settle.
3. They share one count and one holdout budget whatever we do. About 2% of meaningless tries come out as a "keep"
   (D10). Five loops make five times the false keeps, all competing for the 3 looks that are left.
4. Two threads writing the ledger at once already caused a renumbering mess (D41).

## The stack grid (one cycle, written down before it runs)
1. **Slots and choices, fixed in advance from ICT's teaching, not from results.** About five slots with 2 to 4
   choices each, roughly 150 to 300 full stacks:
   - PD array: fair value gap / order block / breaker or inversion gap (5m and 15m)
   - Entry: first tap / the array's midpoint (CE) / 61.8-78.6% of the leg (OTE)
   - Exit: 2R / previous day's high or low / the swing beyond (opposite end of the range)
   - Time: AM session Tue-Thu / AM session any day / any session
   - Bias: daily draw agrees / discount-premium agrees / a sweep came first / none
2. **Score every stack in one pass** on the tables already on disk. No stack waits for a smaller one to win.
3. **Pick honestly: leave one year out.** Choose on three of the four years 2019-22, score on the fourth, rotate
   through all four. The four out-of-sample pieces stitched together are the test, and the only claim the grid makes.
   The pick is fixed before scoring: rank stacks by day-clustered t, with at least 150 days in the three training
   years, and trade the top 5 equally weighted (the single best is mostly winner's luck with four folds).
4. **Luck check (reviewer's amendment):** shuffle the day-level results across days within each market and year,
   keep every stack's membership, and rerun the whole pick-and-stitch a few hundred times. The real result must sit
   in the top 5% of that spread. The mirrored / made-up-level control is reported as a second line only: those rows
   lose by construction, so beating them proves nothing.
   **Pass rule, written first:** stitched result positive after costs and at twice the costs, at least 3 of 4
   held-out years positive, shuffle p under 0.05. Each fold and the stacks it picked are reported; if the four folds
   pick unrelated stacks, the result is called unstable even if the stitch is positive.
5. **Full grid with "none / any" in every slot.** The grid then also holds the 2 and 3 layer stacks, which have
   1,000+ days of trades and can prove a small edge (0.05 to 0.1 R), so small consistent edges can still pass. The
   swap-one-slot table (which layers carry the result; Mase's per-parameter idea applied to a full stack) is read
   straight off the grid at no extra tries. It is description only and cannot change which stack goes to a look.
6. **The stack that would go to a look is named in advance:** the one the same rule picks on all of 2019-22. The
   stitched result tests the picking procedure, not that one stack.
7. **Already-seen choices.** Leave-one-year-out does not undo 22 cycles of looking at 2019-22, and H0080 / H0188 have
   already failed on 2016-18. If the pick shares more than 90% of its trades with either retired idea (the loop's
   near-copy rule), it gets no 2016-18 look; the only look open to it is 2023-26, if Mase approves, with the note
   that percent rules sit on back-adjusted prices (D27).
8. **New columns.** CE and OTE entries are limit orders: filled only when price trades through the level by a tick,
   checked against the 1m bars for look-ahead. Exits at a level give different R sizes per trade, so trades, win
   rate, $ at $1k risk and drawdown are reported beside mean R.

## Where parallel threads do help
Building, not scoring. Some slot choices are not columns on the main event table yet (CE and OTE entries, the swing
exit). Up to three threads can each build one slot's columns at the same time, each with a look-ahead test, and hand
them to the runner. Only the runner scores and writes the ledger (D41 stays).

## Count and holdout looks
- **One count.** Every stack in the grid is a counted row (N from 394 to about 650, bar from t 3.83 to about 3.95),
  and the stitched result is one more try. Single stacks cannot earn "keep" or a look on their own: at the 2% false-keep
  rate the grid would otherwise hand out 3 to 6 false keeps.
- **The real limit is sample size.** Counted on the event table (no results read): 15m fair value gap + AM session +
  draw agrees + Tue-Thu + sweep first leaves 807 trades on 290 days in 2019-22; the 5m version 2,097 trades on 379
  days. On that many days only an edge of roughly 0.2 R a trade or more can be proven. That fits the idea being
  tested: if stacking is what makes it viable, the effect should be large. A small stacked edge cannot be told from luck.
- **One look budget.** 3 looks left, shared by everything. The grid can earn at most one: its out-of-sample winner on
  2016-18, approved by Mase. 2023-26 stays untouched unless 2016-18 holds.

## Stop rule and honest odds
- If the stitched out-of-sample result is not positive after costs and inside the top 5% of the luck check, the stacking idea is
  recorded as tested and closed. No second grid with different choices.
- The engine's coded setups (PRs #72-93) were already full stacks and lost at $1k risk, on about 70 trades a year. The
  grid is a fairer and much larger test of the same idea, not a likely win.

## Steps if approved
1. Runner and reviewer agree the slot list and the pass rule; committed before any score (D43/D44).
2. Build the missing slot columns (parallel threads allowed), reviewer checks each for look-ahead.
3. Runner scores the grid, leave-one-year-out and luck check; reviewer audits.
4. Read the swap-one-slot table off the grid, or close the idea.
5. Report to Mase; a look request only if step 3 holds.

Amended 2026-12-03 00:35 UTC and 00:40 with the loop reviewer's nine objections, all accepted.
