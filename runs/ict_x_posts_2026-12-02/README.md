# ICT's X posts as a source of fresh timed calls (2026-12-02)

Asked by Mase (2026-12-02, "start both"). Results only: no engine code, default or data changed.

## Short answer

1. **The posts can be read free, with exact times, without signing in. What is missing is a list of them.** X's public
   embed feed (`cdn.syndication.twimg.com/tweet-result?id=...`) returns any single post's text, media and time to the
   second, and the post id itself encodes the time. But it needs the post id, and the one free bulk index of his ids
   (the Wayback Machine's capture list) could not be reached: the cloud connection is reset, the laptop's sandbox blocks
   the host, and the built-in browser was not available to this thread. X's own timeline needs a sign-in, which was not used.
2. **Collected so far: 197 of his posts (he has about 15,500), found through a public thread-unroll site (21 threads,
   165 posts) and web search (32 posts).** `posts.csv` lists every one with its New York time.
3. **Only 4 of the 197 are dated intraday index calls, and only 1 is a clearly stated call at or after 09:30.** Most
   posts are essays, study prompts, or videos of trades posted after the fact. `calls_xp.csv`, `nocall_xp.csv`.
4. **Scored with the fixed rule, the result is a loss, on a sample too small to mean anything:**

| group | trades | winners | R a trade | total | max drawdown |
|---|---|---|---|---|---|
| at/after 09:30, side clearly stated | 1 | 0% | -1.01 | -$1.0k | -$1.0k |
| at/after 09:30, including two posts where the side is only implied | 3 | 0% | -0.71 | -$2.1k | -$2.1k |
| before 09:30 (outside the rule) | 1 | 0% | -0.40 | -$0.4k | -$0.4k |
| other side, the 3 at/after 09:30 | 3 | 67% | +0.99 | +$3.0k | -$1.0k |

Risk is $1,000 a trade; worst trade -1.01 R. Adding these 3 to the 78 calls at or after 09:30 gives 81 trades,
+$55.4k, against +$57.5k before.

| id | date | post time | market | side | what he posted | plain entry |
|---|---|---|---|---|---|---|
| XP-01 | Tue 2023-01-03 | 09:42 | ES | long | daily volume imbalance (3,920 to 3,927) "likely bullish draw, if it can continue" | -1.0 R, stop (ES fell all morning) |
| XP-02 | Tue 2023-01-10 | 10:31 | NQ | short (implied) | "note NQH2023 11138 Sellside" | -0.1 R, flat at noon |
| XP-03 | Wed 2025-03-19 | 09:42 | NQ | short (implied) | "Tapereading 19705.75 Sellside"; 12 minutes later he says it ripped higher instead | -1.0 R, stop |
| XP-04 | Tue 2025-05-20 | 08:10 | NQ | short | "I like the Sellside at 21420 to 21415" | not scored (before 09:30); -0.4 R from 09:30 |

## How far to trust it

- **This is not a fair sample of his posts.** Web search returns whichever posts a search engine indexed for the words
  searched, and the unroll site only holds long threads, which are essays. Neither favours winning or losing calls in
  an obvious way, but 1.3% of his posts is not enough to say what his X calls are worth.
- It is the first set where the calls were **not chosen by him to be shown in a video**, and the first where the
  result is negative. Three trades cannot tell those apart from luck.
- XP-02 and XP-03 name a sell-side level without saying he expects it to trade. They are marked `partly` and reported
  separately.
- Posts longer than 280 characters come back cut off from the embed feed.
- Two of the 7 untimed posts in `../ict_calls_2026-11-17/nocall_x.csv` are now pinned: 2024-10-28 at 08:17 and
  2024-12-05 at 09:14 and 09:17. Neither states a side in text. The other 5 were not found.

## What would finish the job

A list of his post ids. Any one of:
- the Wayback Machine capture list for `twitter.com/I_Am_The_ICT/status/*`, fetched from the laptop's own network
  (one small free download), then `fetch_post.py` reads each post here in the cloud;
- Mase scrolling the profile while signed in and saving the pages, or an X data export if he has access to one;
- X's paid API (needs Mase's OK).

## Files

`posts.csv` (197 posts: id, New York time, how found, first 160 characters), `calls_xp.csv` (same columns as
`../ict_calls_2026-11-17/calls*.csv`), `nocall_xp.csv`, `fetch_post.py` (post ids in, time and text out, via the public
embed feed), `run.py` (needs pandas and pyarrow and the fixed-roll 1-minute files), `summary.txt`, `trades.csv`.
