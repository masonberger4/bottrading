# ICT's morning calls outside the original 63, same plain entry (2026-12-02)

Asked by Mase (2026-12-02, "check ICT's morning calls on unseen dates"). Results only: no engine code, default or data changed.

PR #97 found that ICT's 63 clearly-stated morning calls, traded with a plain entry (his side at 09:30 or at the call
time if later, stop 0.25% NQ / 0.21% ES, 2R target, flat 12:00, $1,000 risk, no cap), made +$29.0k with a $5.0k
drawdown. This run applies exactly that entry to every logged morning call that was **not** in the 63.

## Short answer

1. **There are 46 such calls, and they made money, but less cleanly: +$14.8k, drawdown -$8.6k, +0.32 R a trade (t 1.7).**
   The original 63: +$29.0k, -$5.0k, +0.46 R (t 2.7). `run.py` reproduces the 63 to the dollar first.
2. **Hit rate held up: 74% right at his horizon on the 46, against 78% on the 63.** Plain-entry winners 50% against 56%.
3. **The part that repeats almost exactly is calls made at or after the 09:30 open.** New: 28 trades, +0.68 R (t 2.8),
   +$19.1k, drawdown -$2.1k. Original: 47 trades, +0.69 R (t 3.6), +$32.4k, -$2.0k. The other side loses 0.86 R a trade
   in both groups.
4. **Calls made before 09:30 lose with this entry in both groups** (new 18 trades -0.24 R; original 16 trades -0.21 R).
   Entering at 09:30 is not his trade there: his move is often over by the bell.
5. **The edge is in his minute.** On the new calls, entering 15 or 30 minutes late gives -0.06 R and -0.04 R (all 46)
   and +0.24 R and -0.05 R (after 09:30 only). On the original 63 a late entry still paid, but those call times were
   estimates. The new call times are pinned to his fills, so this is the better reading.

| group | trades | winners | right at horizon | R a trade (t) | total | max drawdown |
|---|---|---|---|---|---|---|
| original 63 (PR #97) | 63 | 56% | 78% | +0.46 (2.7) | +$29.0k | -$5.0k |
| **all 46 new** | 46 | 50% | 74% | +0.32 (1.7) | +$14.8k | -$8.6k |
| new: sets 1-4 marked partly or unclear | 8 | 50% | 88% | +0.46 (0.9) | +$3.6k | -$2.0k |
| new: set 5, spoken Trade Executions and X posts | 10 | 70% | 90% | +0.68 (1.6) | +$6.8k | -$3.0k |
| new: set 6, silent Trade Executions trades | 28 | 43% | 64% | +0.16 (0.7) | +$4.4k | -$6.3k |
| new, call at or after 09:30 | 28 | 61% | 75% | +0.68 (2.8) | +$19.1k | -$2.1k |
| original, call at or after 09:30 | 47 | 66% | 72% | +0.69 (3.6) | +$32.4k | -$2.0k |
| new, call before 09:30 | 18 | 33% | 72% | -0.24 (-0.9) | -$4.3k | -$7.4k |
| original, call before 09:30 | 16 | 25% | 94% | -0.21 (-0.6) | -$3.3k | -$7.3k |
| new, other side | 46 | 26% | | -0.36 (-2.1) | -$16.4k | -$16.4k |
| all 109 together | 109 | 53% | 76% | +0.40 (3.2) | +$43.9k | -$10.6k |

New calls by year: 2023 15 trades +$13.5k; 2024 27 trades +$0.1k (drawdown -$8.6k); 2025 1 trade -$1.0k; 2026 3 trades
+$2.2k. NQ 36 trades +$6.7k, ES 10 trades +$8.2k. Risk is $1,000 a trade by construction; worst trade -1.01 R.
`summary.txt` has every row; `trades.csv` every trade.

## How far to trust it

- **These are not unseen dates in the strict sense.** The 46 are calls logged after the 63 was tested (sets 5 and 6,
  PRs #104 and #107) plus the 8 calls PR #97 set aside as partly or unclear. No new video was read here.
- **The "after 09:30" split was noticed in this run.** It holds in both groups at the same size, which is the reason
  to take it seriously, but it was not fixed in advance.
- 38 of the 46 are trades he chose to publish (Trade Executions). 2024 was flat (27 trades).
- 46 trades, t 1.7: on its own not distinguishable from luck. With the 63: 109 trades, t 3.2.
- Still not a system: the calls exist only as his videos, and no coded rule reproduces them (PR #93, #101).

## Update 2026-12-02 (later): the 2022 Mentorship and three Emini reviews, read for new calls

The laptop fetched captions for the 2022 ICT Mentorship (41 videos, 40 with captions) and three Emini Market Reviews
(Sep 1, 2 and 6, 2022); PR #126. These are the first calls read after the test above, so the rule was fixed before
reading: **count only calls made at or after 09:30, same plain entry.**

- **Only 3 dated morning calls exist in the 44 videos, all live trades, all at or after 09:30, all right.** The series is
  evening lectures and after-the-close reviews. Episodes 14, 15 and 26 are short live recordings in which he says the
  side and the target as he enters. Logged in `../ict_calls_2026-11-17/calls_2022.csv` (C22-01 to C22-03).
- **Plain entry: 3 trades, 3 targets, +$6.0k, no drawdown.** The other side: 3 stops, -$3.0k. Entering 15 minutes late:
  1 target and 2 stops, $0.0k; 30 minutes late: -$1.3k. Same pattern as the 46: the edge is in his minute.

| id | date | call time | market | side | his target | plain entry |
|---|---|---|---|---|---|---|
| C22-01 | Mon 2022-02-28 | 10:34 | NQ | long | 14,220 (hit 10:43) | +2.0 R, target |
| C22-02 | Wed 2022-03-16 (FOMC day) | 09:33 | NQ | long | 13,680 (hit 09:38) | +2.0 R, target |
| C22-03 | Wed 2022-05-11 (CPI day) | 10:11 | ES | long | 4,036.25 (hit 10:22) | +2.0 R, target |

| calls at or after 09:30 | trades | winners | R a trade (t) | total | max drawdown |
|---|---|---|---|---|---|
| original 63 | 47 | 66% | +0.69 (3.6) | +$32.4k | -$2.0k |
| the 46 | 28 | 61% | +0.68 (2.8) | +$19.1k | -$2.1k |
| 2022 (rule fixed first) | 3 | 100% | +1.99 | +$6.0k | $0 |
| all | 78 | 65% | +0.74 (5.0) | +$57.5k | -$3.1k |

All 112 morning calls with the plain entry: +$49.8k, drawdown -$10.6k, +0.45 R (t 3.5). Calls before 09:30 (34 trades):
-$7.6k, drawdown -$13.8k.

Caveats: 3 trades prove nothing by themselves, and they are trades he chose to publish as demonstrations. Dates for
C22-01 and C22-03 are not said in the video; they were found by matching the prices he reads out to the 1-minute file
(the fit is exact on the levels listed in the log). The stop is 0.25% / 0.21% of the back-adjusted price, as in PR #97,
which for 2022 is about 0.32% of the traded price on NQ.

Not logged (`../ict_calls_2026-11-17/nocall_2022.csv`): episode 23 (live after the 14:00 FOMC release on 2022-05-04,
two legs, afternoon; both legs happened), and several evenings where he says he called the morning on X without a
quoted time (one of those, a morning draw to 4,070 on ES, he says was not reached). The 5 extra Trade Executions videos
(1 to 5) are silent with no frames. The X posts themselves remain the one untapped source.

## What is left to log (as of the first pass)

Every playlist in the corpus has been logged. What remains:
- Trade Executions videos 1 to 5 (Nov 20 to 30, 2023): no frames on the laptop, a free download would add up to 5.
- 7 X posts quoted without a clock time (`../ict_calls_2026-11-17/nocall_x.csv`): need the posts themselves.
- Videos published after 2026-11-06 are not downloaded, and the price files end 2026-10-16.
- The 2022 Mentorship playlist is not in the corpus.

## Files

`run.py` (standalone, needs only pandas, pyarrow and the fixed-roll 1-minute parquet files), `summary.py`,
`summary.txt`, `trades.csv` (variants: his, opp, his_late15, his_late30), `calls_used.csv` (the 109 calls and their group).
