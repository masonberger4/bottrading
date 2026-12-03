# Continuous improvement loop: how to layer PD arrays and daily bias (DRAFT design, 2026-12-02)

Asked by Mase (2026-12-02 20:57 UTC): a recursive improvement system that runs continuously, uses the engine and data
we have, and discovers how to layer ICT's PD arrays and daily bias for the most profitable outcome.

This is a design only. Nothing is built or running, and no engine code, default or data was changed.

## 1. Short version

- The loop does not search engine switches. That has been done (PRs #72 to #110) and found nothing, because the
  switches only pick among trades that carry no direction.
- Instead it works one level lower: it measures **what price does after it meets each PD array, in each bias
  context**, from one table built once by the engine's own detectors. Layers are added one at a time, and only a
  layer that adds measurable edge is kept.
- Each cycle tests a small written-down batch of ideas, records every one in a ledger, and uses the ledger to pick
  the next batch. The bar for "real" rises with the number of ideas ever tried, so the loop cannot drift into luck.
- A layering that survives is then built as an engine variant, run to the standard ($ at $1k risk, no sizing cap,
  drawdown, chosen on 2019-22), and gets **one** look at 2023-26.
- It runs in the cloud as short background jobs, one cycle per weekday, with a weekly summary for Mase. The laptop
  is not needed.
- Honest expectation: the earlier results say the chance of finding a real edge this way is low. The loop is built so
  that it ends with either a layering that passed every gate or a bounded "no" after a fixed number of cycles,
  and never with a lucky backtest.

## 2. What earlier work tells the design

| finding | source | what the loop does about it |
|---|---|---|
| No coded rule or setup is profitable at true $1k risk on ES + NQ + YM | PRs #72 to #93 | Does not re-run setups; studies the pieces under them |
| 0 of 73 ranking and selection switches profitable on 2019-22; best combination is inside luck | PR #110 | No switch grids |
| 30 codable bias readings call the day's direction no better than chance (best about 52%) | bias direction study, 2026-11-16 | Bias is tested as a *condition on a PD array reaction*, not as a stand-alone call. If no layer shows edge at stage 2 the loop stops early |
| Trade count is the limit, not compute (about 2,500 trades needed for t = 2 at $27 a trade) | backtest method note, 2026-11-13 | Events, not trades, are the unit: thousands of array touches a year instead of about 70 trades |
| The best of N noisy results looks good by chance | same note | Every idea is counted and the bar rises with the count |
| 2023-26 has been looked at many times | same note | Strict holdout budget, 2016-18 as an extra check, paper trading as the final test |
| ICT's own dated calls are right about 69% of the time | PRs #92 to #107 | Used as a second yardstick: a layering that agrees with his calls more than chance is worth more attention |

## 3. Search space

Three kinds of layer. Every item is something the engine already detects; names are the engine's.

**A. PD arrays (the level price reacts at), by timeframe (1m, 5m, 15m, 60m, daily, weekly):**
fair value gap (and its CE), inversion gap, order block (and mean threshold), breaker, volume imbalance, wick CE,
OTE zone, opening gaps (NWOG, NDOG, opening range gap), old highs and lows (previous day, week, session, relative
equal highs and lows).

**B. Bias and context (the condition):**
the 20 engine bias columns from `htf.table` (react, draw, pd, combo, flip, ordered draw, daily and weekly candle
draw, 20-day premium / discount, order flow, weekly bias, and so on), the 10 simple readings of the bias direction
study (midnight open, 08:30 open, weekly open, previous day's high / low taken, COT), premium or discount of the
dealing range, which side of liquidity was taken last, session and time window (London, AM, lunch, PM, macros),
day of week and news day (real calendar).

**B2. Intermarket layers (added 2026-12-02 after Mase asked):**
- SMT between ES, NQ and YM: at the moment price meets the array, did one index take its high or low while another
  did not? Built from the 1m bars of all three, so it is available at every timeframe and for 2016-26.
- DXY: SMT against the dollar (inverse) and the dollar's own bias, from the DXY bars on disk. These are 1 hour and
  daily only, 2019-26, so DXY layers work at 60m and above and cannot be checked on 2016-18.
- Bonds (ZN, ZB): daily bars only, 2016-26, so they can be a daily bias layer but not an intraday SMT. Intraday bond
  SMT would need a data purchase and is left out unless Mase approves one.
- Earlier result to beat: as engine switches the DXY and bond filters only removed losing trades and SMT is a
  qualifier only (PR #72). Here they are tested as conditions on an array reaction, which has not been done.

**C. Layering and order:**
1. array alone (does price react at it at all?),
2. array + one bias or context layer,
3. array + array (stacked or nested arrays, for example a 5m gap inside a 60m order block),
4. sequence (sweep of liquidity, then structure shift, then return to the array),
5. up to four layers deep, never more.

The raw space is large (about 15 arrays x 6 timeframes x 40 conditions x orders). The loop never enumerates it; see
section 5.

## 4. The event table (built once, reused every cycle)

One row for every time price first returns to a PD array, per market (ES, NQ, YM), 2016 to 2026, from the fixed-roll
1m and 5m bars and the engine's own detectors:

- what: array type, timeframe, direction, size, age, whether it is nested in or stacked with another array;
- context known at that moment: every bias column, premium / discount, liquidity taken, session, day type;
- outcome with a plain fixed entry (enter at the array, stop beyond it, 2R target, flat at the session end, the same
  costs as the standard runner, 1x and 2x): R result, best and worst excursion, time to result. Also the plain
  30, 60 and 120 minute move in the array's direction.

Why a table: a layering idea becomes a filter on this table and is answered in seconds in pandas, so a cycle can
test 20 ideas without 20 engine runs, and every test is cheap to count. The plain entry keeps entry, stop and target
choices out of the search, which is where earlier screens leaked luck.

Two controls are built in:
- **random level:** the same measurement at levels shifted a random distance from the real array. An array type
  only counts if it beats its own random levels.
- **planted signal:** a fake layer that is right 5% more often than chance must be found by the gates, as in the
  bias direction study. If it is not found, the test is too weak and the cycle stops.

Build cost: a one-off, split by market and year so each background job stays under 2 hours. Estimated at 3 to 6
hours of cloud compute in total; to be measured on the first year built.

## 5. Search method (one cycle)

1. **Propose.** Up to 20 hypotheses, written to the ledger *before* any is run. Each has an ICT source (video or
   note), the layers, the direction it predicts, and its parent in the ledger if it extends an earlier idea.
2. **Test on 2019-22** from the event table (section 6, gate 1).
3. **Record** every result, pass or fail.
4. **Promote** at most 3 survivors to the next depth (add one layer), and at most 1 per cycle to an engine run.
5. **Report** in one short message: what was tried, what passed, the running count, what the next batch is.

The order of stages is fixed, so cheap broad questions come first:

- Stage 1, arrays alone: about 60 tests (array x timeframe, pooled over markets). Which arrays does price react at
  more than at a random level?
- Stage 2, array + one condition: only for arrays that passed stage 1, about 20 a cycle.
- Stage 3, stacking and sequence: only on stage 2 survivors.
- Stage 4, engine confirmation and holdout: section 6.

This is a greedy, beam-limited search (keep the best 3 at each depth), not a grid or an optimizer. A grid over
this space would be millions of tests and would hand back luck.

## 6. Evaluation and gates

Reported for everything: events or trades, R a trade, $ at $1k risk with no sizing cap, median risk per trade, max
drawdown, by year, by market, t-stat with ES, NQ and YM pooled by day (they are one bet a day, not three), and the
result at 2x costs.

| gate | data | pass rule |
|---|---|---|
| 0. Controls | 2019-22 | The planted signal is found and the random-level control is flat |
| 1. Discovery | 2019-22, event table | At least 300 event-days; better than its random-level control; positive on at least 2 of 3 markets and 3 of 4 years; t at or above the **counted bar**; still positive at 2x costs |
| 2. Plateau | 2019-22 | The nearest neighbours (one timeframe up or down, one condition loosened) point the same way. A lone spike fails |
| 3. Engine | 2019-22, `runs/bt/run.py` | Built as a variant, off by default. At least 200 trades over the three markets, positive $ at $1k risk, drawdown reported, positive at 2x costs |
| 4. Holdout | 2023-26, one run | Positive R a trade, same sign on at least 2 of 3 markets, and at least half the 2019-22 R a trade. One look per candidate, no re-tuning after it |
| 5. Extra check | 2016-18 | Same rule as gate 4. As far as I found, no standard run has been chosen on these years; DXY-based layers cannot be checked here (no DXY data before 2018-12) |
| 6. Forward | paper, new data | 3 months or 100 trades on paper before anything is said to "work". Data after 2026-10-16 is the only truly unseen data |

**The counted bar.** The ledger keeps one running number N: every hypothesis ever tested by the loop. A result
passes only if its t-stat clears the 5% bar corrected for N tries:

| N tried | t needed |
|---|---|
| 20 | 3.0 |
| 100 | 3.5 |
| 500 | 3.9 |
| 1,000 | 4.1 |

N starts at 100, not 0, to allow for the related ideas already tried (60 bias tests, 73 switches). What this means
in practice: with 1,200 independent event-days, an edge of about 0.10 R a trade clears the bar at N = 100. Smaller
edges cannot be told from luck with the data we have, and the loop says so instead of chasing them.

**Holdout budget.** 2023-26 gets at most 5 looks in total across the life of the loop. Each look is logged. When the
budget is spent the loop pauses and asks Mase.

## 7. How each cycle learns from the last

The ledger is one CSV in the repo (`runs/loop/ledger.csv`), one row per hypothesis: id, date, parent id, layers, ICT
source, events, R a trade, t, bar at the time, by-market and by-year signs, verdict, and the engine commit.

Rules that turn the ledger into the next batch:
1. **Extend survivors.** A gate 1 pass gets one more layer next cycle, tried with the conditions that have helped
   other survivors first.
2. **Retire dead ends.** A layer that fails alone and in two pairings is retired and not proposed again. Its children
   are never generated.
3. **No near-copies.** A new hypothesis that selects more than 90% of the same events as a tested one is rejected
   before it runs, so it does not use up the count.
4. **Use ICT's calls as a second signal.** Layers that agree with his dated calls more than chance move up the queue.
   They still have to pass the same gates on the market itself.
5. **Stage summary.** At the end of each stage the loop writes a short note of what the ledger shows (for example
   "only daily and weekly gaps beat random levels"), and the next stage starts from that note, not from the raw
   search space.

The proposing step is done by the thread running the cycle, reading the ledger and the video notes. It is the only
part that needs judgment; testing, counting and gating are scripts.

## 8. Where and when it runs

- **Where:** the cloud, as background jobs (2 hours a job at most, split by market and year). The fixed-roll data is
  already at `/mnt/project-files/mentorship/data/fixed_roll_2026-11-10/`. The laptop is not used, so the one-writer
  rule is not touched.
- **Cadence:** one cycle each weekday from a scheduled task. A cycle is about 10 minutes of table tests, plus up to
  1.5 hours when a candidate goes to an engine run (about 50 seconds per variant-year on 4 cores).
- **Output of a cycle:** a commit to a loop branch with the ledger and that cycle's tables, an open PR that Mase
  merges when he chooses, and a one-paragraph update. A longer summary once a week.
- **Thread hygiene:** each cycle starts from the ledger and the last stage note, not from the thread's history, so
  context stays small. A fresh thread takes over every two weeks with a handoff file.

## 9. Stop rules

The loop stops and reports, instead of running forever, when any of these is true:
1. Stage 1 finds no array that beats its random levels: stop after stage 1 (about 3 cycles).
2. 6 cycles in a row with no gate 1 pass.
3. N reaches 600 with nothing through gate 3.
4. The holdout budget (5 looks) is spent.
5. A control fails (the planted signal is missed or the random level is not flat): stop and fix before going on.

It also pauses for Mase at each gate 4 look, since that cannot be undone.

## 10. Cost

- **Build (one-off):** the event table builder, the gate and ledger scripts and their tests. About 2 to 3 working
  threads. Cloud compute 3 to 6 hours.
- **Running:** one short thread turn each weekday at normal effort, no helper agents and no workflows. Compute is
  minutes on most days. I cannot give a token figure before the first week has run; the first weekly summary will
  report it.
- **Money:** nothing to buy. All data is on disk.

## 11. Engine items found on the way

- `tf_lookback` (a dict) fails in `study._bias_cache` with "unhashable type: 'dict'" because `kw` goes into a cache
  key. Fix: freeze dict values to sorted tuples when the key is built (a few lines in `study.py`, plus a test). The
  loop does not depend on it, but two defined variants cannot run until it is fixed. Needs Mase's OK as an engine
  change.
- Up to 2 trades per variant in 2023-26 have the stop on the profit side of the entry despite the guard (PR #110).
  Gate 3 excludes and counts them, as `report.py` already does.

## 12. Build order if approved

1. Event table builder for one market-year, with the two controls; measure the build time. Check it against the
   engine: the arrays in the table must be the arrays the engine trades.
2. Full table, 2016-26, ES + NQ + YM.
3. Gate and ledger scripts with tests; N starts at 100.
4. Stage 1 run and its stage note. This is the first real decision point: if no array beats random levels, stop.
5. Scheduled weekday cycle.

## 13. Open decisions for Mase

1. Build it? (Steps 1 to 4 first, then decide on the scheduled cycle after the stage 1 result.)
2. Cadence: every weekday (recommended) or twice a week.
3. Use 2016-18 as the extra check (gate 5)?
4. Start the count at N = 100 (recommended), or lower or higher.
5. Stop rule numbers in section 9: keep, or change.
6. Use ICT's dated calls to order the queue (section 7, rule 4)? Recommended, since they are the only thing so far
   that beats chance.
7. Fix the `tf_lookback` bug now (small engine change)?
