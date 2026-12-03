# ICT's X posts as a source of fresh timed calls (2026-12-02)

Asked by Mase (2026-12-02, "start both"). Results only: no engine code, default or data changed.
First pass (197 posts, PR #131) is superseded by this one.

## Short answer

1. **Collected 3,415 of his roughly 15,500 X posts, free and without signing in, each timed to the second.** The post ids
   came from the Wayback Machine's capture list (fetched over the laptop's network; the cloud cannot reach it) plus a
   thread-unroll site and web search. Text and time came from X's public embed feed. `posts.csv`.
2. **Read every one of his own posts made between 09:30 and 11:30 New York time on a weekday: 568 posts on about 150
   mornings. 27 are dated index calls** (he names a side or a level the market is drawn to, before it happens):
   13 with the side clearly stated, 14 where he only names a level ("note 3916 Buyside"). `calls_xp.csv`.
3. **With the rule fixed in advance, these calls lost money:**

| calls at or after 09:30 | trades | winners | R a trade (t) | total | max drawdown |
|---|---|---|---|---|---|
| side clearly stated | 13 | 15% | -0.48 (-1.8) | -$6.2k | -$6.2k |
| side implied by a named level | 14 | 29% | -0.28 (-1.0) | -$4.0k | -$5.2k |
| **all 27 X-post calls** | 27 | 22% | -0.38 (-1.9) | -$10.2k | -$11.4k |
| other side, all 27 | 27 | 44% | +0.03 | +$0.8k | -$4.1k |
| 15 minutes late, all 27 | 27 | | -0.38 | -$10.2k | |
| 30 minutes late | 26 | | -0.08 | -$2.2k | |
| for comparison: the 78 video calls at or after 09:30 | 78 | 65% | +0.74 (5.0) | +$57.5k | -$3.1k |
| the 78 and the 27 together | 105 | 54% | +0.45 | +$47.3k | |

   Risk is $1,000 a trade by construction; worst trade -1.01 R. By year: 2022 10 trades -$5.1k; 2023 13 trades -$4.4k;
   2025 2 trades -$0.7k; 2026 2 trades $0.0k. 23 ES trades, 4 NQ.
4. **His named level was reached before noon on 9 of the 23 calls that name one (39%).** The video calls were right
   at his horizon 72% to 78% of the time.
5. **The likely reading: the video calls were a selected sample.** These posts are the first calls not chosen by him
   afterwards for a video or a recap, only one of the 22 days overlaps a logged video call, and the same fixed rule
   that made +0.74 R on the videos makes -0.38 R here. 27 trades is still a small sample (t -1.9), so this weakens
   the +$57.5k finding a lot but does not prove his calls lose.

## How far to trust it

- **Logging needed judgement.** His live posts are tape-reading commentary: he flips side within minutes
  (2022-05-19, 2023-02-28), hedges ("if it wants"), and often tells students not to trade. The rule used: one call
  at the first post of each run that names a side or a level; `yes` if that post states an expectation, `partly` if
  it only names a level. A different reader would log a somewhat different 27.
- **The plain entry's stop is tight for commentary of this kind** (0.21% of ES, about 8 points). On several days the
  level was reached after the stop (2022-06-22, 2023-03-10). That is the rule fixed in advance, so it stands, but
  it means "the level was reached" (39%) is the fairer measure of the calls and the dollars measure the rule.
- **Coverage is partial and uneven:** 1,944 posts from 2022, 1,153 from 2023, 318 from 2024 to 2026. Posts he deleted,
  or that the archive never captured, are missing. The archive does not favour winners or losers in any way I can see.
- 568 posts were read once by one reader. Posts before 09:30 were not read (outside the rule); XP-04 is the only
  one logged. Posts over 280 characters come back cut off.
- Raw contract prices were used to check levels; one day (2023-03-10) was posted in the expiring contract.

## What is left

- 341 of his own weekday posts between 07:00 and 09:30 are collected but not read (outside the rule).
- About 12,000 posts are not in the archive list. Getting them needs X itself (sign-in or paid API, both Mase's call).

## Files

`posts.csv` (3,415 posts: id, New York time, how found, first 160 characters), `calls_xp.csv` (same columns as
`../ict_calls_2026-11-17/calls*.csv`), `nocall_xp.csv`, `wayback_ids_*.txt` (the archive's capture lists),
`fetch_post.py` and `fetch_all.py` (post ids in, time and text out, via the public embed feed), `run.py` (needs
pandas, pyarrow and the fixed-roll 1-minute files), `summary.txt`, `trades.csv`.
