# Fidelity checks: do our rules take ICT's own example trades? (2026-12-03, asked by Mase)

Question: "Our model makes the same entries and exits ICT would on his examples?" Short answer: no, under half.

| Model | Our rule | ICT examples checked | Our rule takes his entry | Source |
|---|---|---|---|---|
| New York OTE (OTE Pattern Recognition Series, 2020) | loop table `ote_ny` (cycles 35-36, PR #213) | 16 trades with prices, on 13 days | **6 of 16** (38%) | `ote_examples_2026-12-03.md`, `runs/fidelity/ote_examples.py` |
| the same, one leg-rule switch (not scored) | `scan_live` in the script | same | 7 to 9 of 16, plus 1 to 2 within 6 pips | Table 3 there |
| Sweep, shift, fair value gap (2023 Mentorship video trades, ES / NQ 2023-24) | the engine, defaults | 41 dated trades | **0 of 41** | PR #69, `runs/ict_replication_2026-11-13` |
| the same, engine told his side and his time | engine + `session_trades`, `mss_on_fvg` | 41 | 20 of 41 | PR #77, `runs/ict_replication_2026-11-16/README.md` |
| 2022 Mentorship model as one chained event | loop table `chain` (cycles 30-32, PR #208), AM rows | 3 dated live trades (ep. 14, 15, 26) | **0 of 3** | below |

## 2022 chain against his three dated 2022 live trades

The only 2022 Mentorship trades with a pinned date, time and price inside 2019-22 are the three live ones logged in
`runs/ict_calls_2026-11-17/calls_2022.csv`. Rows of `/mnt/project-files/mentorship/loop/chain/events_{NQ,ES}.parquet`
(real rows, type `chain`) on those days, prices put back to the contract he traded:

| Call | His trade | `chain` rows that day | Verdict |
|---|---|---|---|
| C22-01, NQ 2022-02-28 (ep. 14) | long about 10:34 near 14,139 after the 10:34 low 14,117.75 | none in the morning (a PM long at 14:49, 14,034) | no trade |
| C22-02, NQ 2022-03-16 (ep. 15) | long 09:33 near 13,630 right after the sell stops at 13,612 went | a short at 10:11, 13,730.75 | opposite side only |
| C22-03, ES 2022-05-11 (ep. 26) | long about 10:11 near 4,006 after equal lows were swept to 4,000.25 | none in the morning (a PM long at 14:10) | no trade |

Three trades is too few for a rate, and the misses were not traced bar by bar here. It agrees with the engine result
above (0 of 41 by default): the entry pattern is findable about half the time once side and minute are given, but the
rules that choose the pool, the side and the moment do not land on his trades.

## Not done
- Core Content OTE and Charter / Trade Executions examples (Trade Executions frames are on the laptop; 46 silent videos).
- Chart frames for the OTE series: none exist. His OTE prices are spoken only.
- Exits trade by trade.
- Bar-by-bar reasons for the three 2022 misses.

## Queue items for the loop (to be pre-registered and scored by the runner under D50; nothing scored here)
1. `ote_ny` leg end: highest 5m high of the last 2 hours when made, instead of the day's high since 00:00; limits stay
   live until filled or the end is exceeded (`scan_live`).
2. The same with the previous-day form A / B test not required (it rejected 3 of his 14 pinned legs).
3. The same with no cap of 2 fills a day (his V11 trade was the third fill).
4. Stop: his is 3 to 7 pips beyond ours on 3 of 4 matched trades; this is review proposal P3 (origin plus half the
   entry-to-origin distance), still unscored.
Fidelity on the 16 examples is a gate, not a score: a variant should be scored only on 2019-22 as usual, and the 13
example days (2020-05-07 to 2020-06-04) sit inside that window, so they are not independent evidence.

## Draws on liquidity: what the engine has (asked by Mase 2026-12-03 03:58 UTC)

| Draw | In the engine? | Default | In the loop? |
|---|---|---|---|
| New week opening gap (Friday close to Sunday 18:00) | yes: `htf.opening_gaps`, `gaps_for_day`, `gap_mode="ict"` (`strategy.py:215`) | on; the last 60 trading days of gaps (`nwog_days`), edges and midpoint as targets; ladders, quarters, bias and regime rules are switches, off | Monday NWOG counts only (nothing found) |
| New day opening gap | yes, same functions (`ndog_min_pts`, `ndog_life`) | on | no |
| Opening range gap (16:15 close to 09:30 open) | yes (`org_days=5`, `org_close=975`) | on as targets; `org_draw`, `org_pools` off | no |
| Higher-timeframe fair value gaps as targets | yes: `htf_targets=("15m","1h","4h","D")` (`strategy.py:227`); weekly as a cap (`htf_resist_cap_tfs`) | on | cycle 23 `htft.py`: nearest untapped 60m / 240m gap as the target, nothing found against the shuffled placebo |
| Monthly fair value gaps / order blocks | yes, behind `monthly_arrays` (`htf.py:272`), for the bias table | off | no |
| New month opening gap | **no**, in neither the engine nor the loop | - | - |

The phrase "new month opening gap" / "monthly opening gap" does not occur in any caption file held in the repo
(`data/ict_captions/`, 0 files), so under rule 5 ("exactly what ICT says") it is not his rule in our corpus. It is
listed for the loop as an optional, low-priority item, labelled "our idea", not as a missing ICT rule.

Whether the engine's chosen draw equals the target ICT names on his dated calls has NOT been checked here. The
nearest evidence is PR #77: on ES 2023, 6 of his 25 trades were missed because the engine had locked the draw on the
other side. That check (his stated target on each of the logged calls against the engine's locked draw that session)
is the next job and needs the engine run, so it is handed to a fresh thread.
