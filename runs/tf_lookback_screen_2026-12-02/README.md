# The two tf_lookback variants, run to the standard (2026-12-02)

Mase (21:57 UTC): run the two `tf_lookback` variants that PR #112 made runnable. Results only: no engine code or
default was changed.

Engine `567139e` (= `mentorship` after PR #116). Same method as `runs/switch_screen_2026-11-30`: 5m fixed-roll bars,
ES + NQ + YM, true $1k risk with no sizing cap (median risk $979), $5 a side, real news calendar, week rule off,
chosen on 2019-22. Run with `runs/bt/run.py`, 48 jobs, 40 minutes on 4 cores, no failures. Table: `screen.py`,
output in `results/`. Trades: `/mnt/project-files/mentorship/runs/tf_lookback_screen_2026-12-02/trades_and_skips.tgz`.

## Answer

**Neither variant has an edge, and neither changes much.** Both lose on all three markets on 2019-22, so the 2023-26
check was not run (rule: check only if something is profitable).

| variant | base | trades | R a trade (t) | total | max DD | ES | NQ | YM | paired t vs base |
|---|---|---|---|---|---|---|---|---|---|
| base `wd_off` (week rule off) | | 1,489 | -0.14 (-4.0) | -$177k | -$215k | -$25k | -$33k | -$119k | |
| `tf_lookback` (D 252, 4h 63, 1h 15, 15m 4 days) | `wd_off` | 1,479 | -0.14 (-3.9) | -$175k | -$210k | -$22k | -$36k | -$117k | +1.1 |
| base `pool_rank` | `wd_off` | 1,590 | -0.14 (-4.1) | -$197k | -$224k | -$27k | -$53k | -$117k | -0.7 |
| `tf_lookback` + `tf_pools` + `pool_rank` | `pool_rank` | 1,588 | -0.15 (-4.3) | -$207k | -$228k | -$25k | -$72k | -$110k | -0.3 |

- `tf_lookback` alone drops 11 of the base's 1,489 trades and adds 1; the other 1,478 are identical. The per-timeframe
  array lives almost never decide a trade.
- With the timeframe pools added, 1,578 of 1,590 trades are the same as `pool_rank`; the 22 that differ make it $9k
  worse (inside noise, paired t -0.3).
- The base matches the 2026-11-30 screen exactly (1,489 trades, -$177k), so the PR #112 engine changes did not move it.
- No wrong-side-stop trades in any of the four runs.

This closes the last two switches the 2026-11-30 screen could not run. Result is the same as there: 0 of 75.
