# Ranking and selection switches, run to the standard (2026-11-30)

Mase (09:28 UTC): more extensive testing of the non-default switches, run in the cloud. Results only: no engine code
or default was changed.

Engine `d68393a` (= `mentorship` after PR #109, so the **real news calendar** `data/mentorship/macro_risk_dates.csv`
is read; earlier cloud runs used the fallback calendar). 5m fixed-roll bars, ES + NQ + YM, true $1k risk with no
sizing cap (median risk $974-$998), $5 a side, chosen on 2019-22, checked on 2023-26. Run with `runs/bt/run.py`;
1,196 jobs, about 4.5 hours on 4 cores.

Files: `variants.py` (every variant and its matched base), `screen.py` (the tables), `results/`
(`screen_2019-2022.txt`, `screen_2023-2026.txt`, the same as `.csv`, `report_all.txt` = the standard `report.py`
with drawdown, years and risk per variant). Trades: `/mnt/project-files/mentorship/runs/switch_screen_2026-11-30/trades_and_skips.tgz`.

## Answer

**No ranking or selection switch has an edge.** Of 73 variants that ran, none is profitable across the three markets
on 2019-22, the picks do not hold on 2023-26, and the best combination is inside luck.

## 1. What is new against earlier runs

- **Real calendar.** The baselines barely move: defaults 2019-26 542 trades, -$34.3k, max drawdown -$62.2k (fallback
  calendar, PR #76: 544, -$35.5k); week rule off 2,890 trades, -$303.7k, max drawdown -$328.4k (was 2,897, -$306.0k).
  The missing calendar did not distort the earlier cloud results.
- **The switches.** These decide *which* candidate is taken (which gap, which entry array and in what order, how many
  timeframes agree, which pool or level is the draw or target, which bias reading and timeframe), not whether to
  trade. The coverage audit (PR #95) lists all but `converge_rank` as "old 2021 screen only" (one year, ES, old rolls,
  capped, pre-rebuild engine) and `converge_rank` as never run. None had been run to the standard.
- **Matched bases.** Every variant has the week rule off (as in PRs #80 and #95, for trade count) and is compared to
  the same settings without the switch: `W` (defaults, week rule off), `WP` (FVG entry after the shift:
  `ob_entry='post_mss'`, `draw_lock='off'`, `htf_resist_cap=False`), `WB` (`ob_entry='both'`), `WC` (`htf_bias='combo'`),
  `WT` (`WP` + combo bias).

## 2. Chosen on 2019-22 (three markets together)

Base `W`: 1,489 trades, -0.14 R a trade (t -4.0), -$177k, max drawdown -$215k. Full table: `results/screen_2019-2022.txt`.

| group | variants | R a trade, range | result |
|---|---|---|---|
| Which gap (`fvg_pick` first / 2022 and its 4 options, `converge_rank`, `unicorn_pref`) | 11 | -0.08 to -0.14 | Same as the base to within a few trades. `fvg_pick='2022'` and its multi-timeframe scan give identical trades; `unicorn_pref=False` changes nothing |
| One extra entry array (`entry_arrays`, 17 kinds) | 17 | -0.07 to -0.13 | None better than the base `WP` (-0.08). `cons_ob_open` and `or_ref` change nothing. OB, OTE, breaker and HTF arrays are worse (paired t -2.0 to -3.0) |
| Several arrays, their order, `entry_pick` | 11 | -0.10 to -0.16 | All worse than `WP`; six arrays together -0.15 (paired t -3.3). `shallowest_unused` loses a little less than "first", still worse than no extra arrays |
| Timeframes that must agree (`conf_min_n` 2, 3, 4) | 6 | -0.02 to -0.28 | On the defaults it makes things worse per trade (-0.23 to -0.28). On the FVG entry, 3 and 4 timeframes are the least-losing (-0.07 on 253, -0.02 on 165 trades) |
| Which pool or level (`pool_rank`, `draw_lock_pick`, `confl_rank`) | 6 | -0.05 to -0.14 | `draw_lock_pick='ordered'`: -0.05 on 1,547 trades, paired t +2.75, the only variant that improves without trading less |
| Bias reading (`htf_bias` react / draw / pd / combo / flip) on `W` and `WP` | 10 | -0.02 to -0.18 | draw and flip least-losing (-0.02 with the FVG entry, about 620 trades); they halve the trade count |
| Bias timeframe, monthly arrays (`htf_bias_tf`, `htf_rank_tf`, `htf_monthly_arrays`, `htf_monthly`, `monthly_frame`) | 8 | -0.08 to -0.16 | Weekly and monthly bias a little better than daily combo, still negative. `htf_rank_tf`, `htf_monthly_arrays` and the monthly targets change almost nothing |

- 0 of 73 variants pass the absolute rule (at least 100 trades, positive R a trade, positive on at least 2 of 3 markets).
- YM loses in every variant; ES and NQ flip sign from variant to variant.
- Picks taken to the check (least-losing, or better than their base with paired t >= 2): `lock_ordered`, `bias_draw`,
  `bias_flip`, `post_bias_draw`, `post_bias_flip`, `post_conf_3tf`, `post_conf_4tf`, and the bases `WP`, `WT`.

## 3. Checked on 2023-26

| variant | 2019-22 trades | R a trade (t) | total | max DD | 2023-26 trades | R a trade (t) | total | max DD |
|---|---|---|---|---|---|---|---|---|
| base `W` (week rule off) | 1,489 | -0.14 (-4.0) | -$177k | -$215k | 1,400 | -0.11 (-2.6) | -$126k | -$147k |
| `WP` (FVG entry after the shift) | 1,106 | -0.08 (-1.6) | -$54k | -$90k | 1,039 | -0.09 (-2.0) | -$73k | -$113k |
| `lock_ordered` | 1,547 | -0.05 (-1.3) | -$71k | -$113k | 1,551 | -0.15 (-3.8) | -$203k | -$222k |
| `bias_draw` | 797 | -0.09 (-1.8) | -$79k | -$129k | 731 | -0.12 (-2.0) | -$77k | -$99k |
| `bias_flip` | 745 | -0.10 (-2.0) | -$63k | -$92k | 755 | -0.09 (-1.7) | -$45k | -$62k |
| `post_bias_draw` | 632 | -0.02 (-0.3) | -$1k | -$41k | 555 | -0.08 (-1.2) | -$37k | -$55k |
| `post_bias_flip` | 615 | -0.02 (-0.3) | -$1k | -$36k | 593 | -0.09 (-1.6) | -$36k | -$59k |
| `post_conf_3tf` | 253 | -0.07 (-0.6) | $0k | -$26k | 241 | -0.04 (-0.4) | +$1k | -$27k |
| `post_conf_4tf` | 165 | -0.02 (-0.1) | +$7k | -$17k | 153 | -0.10 (-0.7) | -$5k | -$22k |

- `lock_ordered`, the one pick that looked like a real improvement, reverses: worse than its base in 2023-26
  (paired t -1.7). It was luck.
- The bias and timeframe-agreement picks stay better than their bases in 2023-26 (paired t +1.2 to +2.1), the same
  pattern as the week rule and the DXY switches: they take fewer of the same losing trades. None is positive.

**Combinations of the least-losing pieces** (chosen after the 2019-22 screen, run on all years):

| combination | 2019-22 trades | R a trade (t) | total | max DD | 2023-26 trades | R a trade (t) | total | max DD |
|---|---|---|---|---|---|---|---|---|
| FVG entry + flip bias + 3 timeframes (`c_post_flip_conf3`) | 146 | +0.06 (0.4) | +$17.8k | -$15.5k | 155 | +0.02 (0.2) | +$10.0k | -$17.8k |
| FVG entry + draw bias + 3 timeframes | 146 | -0.09 (-0.5) | -$1.8k | -$22.7k | 148 | -0.01 (-0.1) | -$0.6k | -$15.4k |
| ordered pick + flip bias | 695 | -0.03 (-0.6) | -$20.0k | -$60.4k | 738 | -0.13 (-2.3) | -$76.9k | -$98.2k |
| ordered pick + draw bias | 838 | -0.02 (-0.3) | -$25.4k | -$81.1k | 836 | -0.17 (-3.0) | -$125.4k | -$133.7k |

- `c_post_flip_conf3` is the only row positive in both halves: 301 trades in 8 years over three markets, +0.04 R a
  trade, +$27.9k with drawdowns of $15k-$18k, t about 0.4. It is the best of 78 variants tried here and its market
  mix flips between halves (ES and YM up then NQ and YM up). That is what luck looks like; it is not a lead.

## 4. Side findings

- `tf_lookback` (a dict) cannot be run through `study._dec_job`: `_bias_cache` uses it in a cache key and fails with
  "unhashable type: 'dict'". The defined variants `new-lookback-per-tf-topdown` and `..._pools` have therefore never
  run in a screen. Small engine fix, needs Mase's OK.
- Two trades in 2023-26 on the FVG-entry variants (and one in the base) have the stop on the profit side of the
  entry even with the stop-side guard on. They are excluded from the tables above; `report_all.txt` counts them
  (`bad_stop`). Worth a look when the engine is next touched.
- Switches with no effect in these runs: `unicorn_pref=False`, `entry_arrays` `cons_ob_open` and `or_ref`,
  `fvg_pick='2022'` with `leg_tfs`, `htf_monthly_arrays` with or without the monthly targets, `htf_rank_tf`.

## 5. What this means

This closes the one kind of switch the coverage audit had not bounded: choosing a different candidate from the same
stream does not help, because the candidates themselves carry no direction. It agrees with PRs #76, #80, #83, #85
and #95. Further switch screens are unlikely to find anything; the remaining lead is still short-term direction on
the morning window (PRs #97, #101, #105).
