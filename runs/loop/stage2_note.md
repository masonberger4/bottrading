# Stage 2 note: array + one condition, first batch (cycle 2, 2026-12-02)

Question: does one ICT condition turn any of the three promoted arrays (15m breaker, 15m inversion gap, 15m fair value
gap) into a trade that clears the gates?

Data and trade as in stage 1 (ES + NQ + YM, 2019-22 only, limit at the array's edge, 0.20% stop, 2R, flat at 16:00, $5 a
side, per-trade R at $1k risk with day clustering). Conditions come from `enrich.py` and use only what is known before the
touch. The batch (`batches/c02_stage2.json`) was committed before it was run.

## New this cycle
- **Context columns** for all 9.7M event rows (41 columns: opens, premium / discount, liquidity taken, SMT, DXY, news,
  18 engine bias columns, nesting). About 45 seconds a market.
- **Time-matched control**: the random levels re-weighted to the same time of day and the same minutes since the array
  formed as the real touches. It is now part of gate 1.
  The three promoted arrays still beat it alone (t 2.9, 2.9, 2.5), so stage 1's "price reacts at these" was not just
  "entering soon after a fast move". The matched advantage is about 0.03 to 0.11 R a trade.

## Controls (gate 0): passed
Planted signal found (t 10.6). Random 15m levels scored as arrays: -0.044 R, t -5.8.

## Result: 20 hypotheses, 0 pass gate 1 (N is now 164, bar 3.61)

| condition | 15m breaker | 15m inversion gap | 15m fair value gap |
|---|---|---|---|
| stop-side liquidity taken first | +0.025 R, t 0.6 | +0.040 R, t 1.7 | **+0.059 R, t 2.7** |
| discount of previous day's range | 0.000, t 0.0 | +0.020, t 1.1 | +0.021, t 1.1 |
| cheap side of midnight open | -0.027, t -0.8 | +0.017, t 1.0 | +0.009, t 0.5 |
| SMT (ES / NQ / YM) in its direction | +0.072, t 1.1 | +0.025, t 0.9 | +0.021, t 0.6 |
| dollar moving the other way | +0.047, t 1.5 | +0.028, t 1.8 | +0.026, t 1.9 |
| inside a live 60m / 240m / daily array | +0.034, t 1.2 | +0.004, t 0.3 | +0.006, t 0.5 |
| daily draw bias agrees (from 09:30) | +0.028, t 0.7 | +0.043, t 2.0 | not tested |

(R is per trade after costs; the base arrays alone are +0.019, +0.009 and +0.005.)

- **Nothing is close to the bar.** The best is the 15m fair value gap after the previous day's low (high) was already
  taken: +0.059 R a trade on 10,382 trades, t 2.65 against a bar of 3.61, positive in 4 of 4 years, on 3 of 3 markets and
  at 2x costs ($618k at $1k risk, drawdown $105k). It fails the bar and the time-matched control (t 1.4): random levels
  touched at the same times after a sweep do nearly as well, so most of the gain is "after a sweep", not the gap.
- Every condition nudges the result up by 0.00 to 0.05 R; none adds the 0.10 R that stage 1 said was needed.
- Premium / discount and the midnight open add nothing. Nesting inside a higher-timeframe array adds nothing to the
  result, though nested arrays beat their matched control (t 3.3 and 4.2): a reaction, not a profit.
- SMT is too rare on breakers (534 trades) and adds nothing on the gaps.

## What cycle 3 starts from
- Cycles in a row with no gate 1 pass: 2 of 6 (stop rule 2).
- Still untested single conditions on the same three arrays (columns exist): session (am / pm / london), 08:30 open,
  weekly open, 20-day premium / discount, overnight and Asia range taken, news day, DXY divergence, `smt_self`, the other
  17 bias columns, nesting by single timeframe.
- Closest to promotion to depth 3 (they did not pass, so this is a queue order, not a result): 15m fair value gap +
  sweep (H0057), 15m inversion gap + draw bias (H0064), gaps + dollar (H0055, H0061).
- Retire after this batch for these arrays: midnight open, previous-day premium / discount, plain nesting (each failed
  on all three).
- The trade that might deserve its own look: "after a sweep of the previous day's extreme" as the event itself, with the
  array as the condition, since the sweep carried most of H0057.

## Limits
- SMT here is "one index made a new session low in the last 60 minutes and another did not" [our interpretation]; swing-based
  SMT is not coded. DXY is 60-minute direction of the rebuilt spot index, 2019-25. Bonds (daily only) are not in yet.
- Bias columns are only used from 09:30 (they are built at the 09:30 cut), which leaves out the touches before 09:30 (about half).
- The matched control leaves out real touches in time / age cells with no control row (7% of breaker touches, 0% of gaps).

---

# Cycle 3 (2026-12-02): 20 conditions on the three promoted 15m arrays pooled

Design change D3 (pooled-first): each condition is tested once on breaker + inversion gap + fair value gap together.
Controls passed; health check passed (20 run, 20 written, none empty). N = 184, bar 3.64. Batch: `batches/c03_stage2.json`.

**0 pass the full bar. 1 is kept as a consistent small edge** (new track, design change D5, Mase 2026-12-02 21:51 UTC):

- **H0080, promoted 15m arrays when the daily draw bias agrees (touches from 09:30): +0.039 R a trade on 17,640 trades,
  t 2.19, $691k at $1k risk, drawdown $159k, 3 of 3 markets, 4 of 4 years, +0.016 R at 2x costs, beats random levels
  (t 2.7) and time-matched random levels (t 2.1).** Small, and at t 2.2 after 184 tries it can still be luck: kept means
  carried forward, not proven.

Near misses (fail the time-matched control, so not kept):
- stop-side liquidity taken first (H0066): +0.048 R, t 2.25, 4 of 4 years, but only t 1.8 over matched random levels.
  The same holds for the 15m fair value gap alone after a sweep (H0057, +0.059 R, t 2.65, matched t 1.4): random levels
  touched at the same times after a sweep make most of it. It is "after a sweep", not the gap.
- PM session (H0068): +0.031 R, t 1.95, 2 of 3 markets. Ordered draw (H0082): +0.029 R, t 1.55, 4 of 4 years.

Clearly nothing or negative: AM session, London, 08:30 open, weekly open, 20-day premium / discount, overnight and Asia
liquidity taken, target-side liquidity taken, dollar divergence, weekly bias, combined bias. News days (NFP / CPI / FOMC)
are negative: -0.047 R, t -2.1.

## What cycle 4 starts from
- Kept: H0080. Next for it: (a) gate 2 neighbours (5m and 60m arrays with the same bias; ordered draw is the loosened
  neighbour and points the same way), (b) one more layer: sweep, PM session, SMT held, dollar, no news day.
- Retired for the promoted arrays (failed pooled, and earlier by array where tested): premium / discount of every
  range, the midnight / 08:30 / weekly opens, nesting, London and AM session alone, weekly and combined bias.
- Still open: news day as a filter (trade only when it is not a big release day), the 12 untested bias columns, the
  sweep as the event with the array as the condition.

---

# Cycle 4 (2026-12-02): neighbours and one more layer for the kept result H0080

19 run, 1 refused as a near-copy (reaction bias, same events as combined bias H0081). Controls and health check passed.
N = 203, bar 3.67. Batch: `batches/c04_stage3.json`. **0 pass the full bar, 2 kept, and the neighbour check on H0080 is weak.**

Checks on H0080 (promoted 15m arrays when the daily draw bias agrees, +0.039 R):
- Same arrays when the bias disagrees: -0.018 R (t -1.0). From 09:30 with no bias: +0.011 R. So the bias is worth about
  +0.03 to +0.06 R a trade, in the right direction, but the agree-against-disagree difference is only t 1.9.
- Neighbours: 5m arrays with the same bias +0.008 R (t 0.5), 60m +0.010 R (t 0.4). Same sign, almost nothing. Read
  honestly this is a lone timeframe, so **gate 2 (plateau) is not passed**; H0080 does not go to an engine run yet.
- 15m fair value gap alone with the bias: +0.036 R, t 1.8, 4 of 4 years (same size as the pool).

Kept this cycle (both are H0080 plus one layer, so they are not independent of it):
- **H0094, + dollar moving the other way: +0.052 R a trade on 9,340 trades, t 2.13, $490k at $1k risk, drawdown $98k,
  3 of 3 markets, 4 of 4 years, +0.030 R at 2x costs.**
- **H0096, + ordered draw agrees too: +0.043 R on 14,102 trades, t 2.12, $609k, drawdown $117k, all markets and years.**

Not kept: + order flow (+0.064 R, t 2.1, but 3 of 4 years and fails the matched control), + sweep (+0.049, t 1.8),
+ AM session (+0.045, t 1.9), + PM, + overnight sweep, + no news day, + SMT (nothing: +0.002). Standing aside on big
release days helps the pool a little (+0.016 R, t 1.9) but stays negative at 2x costs. Daily candle draw, flip and
order-block mean threshold as bias: +0.01 to +0.03 R, none beat the matched control.

How much to trust a keep (measured by the small-edge thread): meaningless conditions on this pool are kept about 2% of
the time, so about one keep in 50 ideas is luck. 3 keeps in 39 ideas is more than that, but they are one family.

## What cycle 5 starts from
- Family to follow: daily draw bias + dollar on the 15m arrays. Next: its neighbours (dollar over 30 / 120 minutes
  needs a new column; 5m arrays with both layers), and draw + dollar + ordered draw together.
- The sweep as the event: random levels after a sweep earn about +0.03 R themselves (H0057 note), so test "after the
  previous day's low / high is taken, trade back" on its own, which needs a small addition to the event table.
- Retired after this cycle: SMT as coded (failed alone, pooled and layered), AM / PM / London session, the weekly,
  combined, flip and order-block bias columns, plain no-news filter.

---

# Cycle 5 (2026-12-02): 20 more single layers

20 run, controls and health check passed, audit ok. N = 223, bar 3.69. Batch: `batches/c05_stage2.json`.
**0 pass, 0 kept.**

- **The sweep is the one thing that keeps showing up.** After the previous day's low (high) is taken, every array type
  is positive: 5m arrays +0.040 R on 67,522 trades (t 2.1), 15m volume imbalance +0.050 R (t 2.0, 4 of 4 years),
  15m order block +0.036 R (4 of 4 years), and the pooled 15m arrays with sweep and dollar together +0.073 R on 12,947
  trades (t 2.9, $947k at $1k risk, drawdown $138k, 3 of 4 years). None is kept: each fails a year or the time-matched
  control, which again says the sweep, not the array, carries it.
- Dollar moving the other way, pooled: +0.028 R, t 2.3, adds t 2.3 over the rest of the pool, but 3 of 4 years and
  only +0.005 R at 2x costs.
- No release that day: +0.019 R, t 2.0, negative at 2x costs.
- The 9 remaining bias columns add nothing (-0.03 to +0.03 R); month-week-day and quarterly shift are negative.
- Array size and age: fresh (touched within 5 minutes) +0.019 R against old -0.003 R, large +0.018 R against small
  -0.003 R. Right direction, too small to matter. Tuesday to Thursday: nothing.

## What cycle 6 starts from
- Build the sweep as its own event: after the previous day's low / high is traded through and price closes back
  inside, trade back, with a control at a random level swept the same way. Then layer the dollar and the draw bias on it.
- Retired: all engine bias columns except draw and ordered draw, day of week, array size and age as filters.
- Kept so far: H0080 (draw bias), with H0094 and H0096 inherited from it. Neighbour check weak; no engine run yet.

---

# Cycle 6 (2026-12-02): the sweep as its own event

New table (`sweeps.py`, ledger `table` = sweeps): the first sweep-and-reclaim each session of the previous day's,
previous week's, overnight and Asia low / high, entered at the open of the bar after price closes back inside, with a
random-level control swept the same way. `age_min` here is minutes from the sweep bar to the reclaim. 8,476 real events
in 2019-22, so the planted control only finds its edge on 75% of the table (design log D15): this table can prove a broad
effect only.

19 run, 1 refused as a near-copy, controls and health passed. N = 242, bar 3.71. Batch: `batches/c06_sweeps.json`.
**0 pass, 0 kept, and the answer is a clear no.**

- **Trading back after a sweep-and-reclaim loses: -0.044 R a trade on 8,476 trades (t -2.3), negative on all 3 markets
  and in 3 of 4 years, and no better than a random level swept the same way (t 0.1).** Each level type is negative on
  its own (previous day -0.029, overnight -0.054, Asia -0.040, previous week -0.058 R).
- No layer rescues it: dollar -0.020, draw bias -0.066, SMT -0.072 (t -2.4), first hour -0.043, fast reclaim -0.059,
  no news -0.054. London sweeps are the only positive (+0.024 R, t 0.6). Deep sweeps are better than shallow ones
  (-0.001 R, adds t 2.5 over the rest) but still not positive.
- So the gain seen on arrays "after a sweep" (cycles 2 to 5) is not a reclaim trade. It comes from resting a limit at an
  array while price is still falling after the sweep, a different entry from waiting for the close back inside.

## What cycle 7 starts from
- The entry-minute thread's hypotheses E1 to E4 (`runs/ict_entry_minute_2026-12-02/README.md`): they need three new
  context columns in `enrich.py` (lsw60, ext60_age, brk60_10) on the array table, which has the power the sweep table lacks.
  E5 (sweep as the event) is answered here with flat at 16:00, not his 12:00.
- Retired: sweep-and-reclaim as a stand-alone entry on these four levels, and every layer on it.
- Open from before: H0080 (draw bias) kept, neighbour check weak; array + sweep family positive but fails the
  time-matched control.

---

# Cycle 7 (2026-12-02): ICT's entry minute as a rule on arrays

From the entry-minute study (`runs/ict_entry_minute_2026-12-02/README.md`, E1 to E4 and E6). New context columns in
`enrich.py`: lsw60, ext60_15, brk60_10, on_swept_opp (counted in 1m bars before the touch). Batch
`batches/c07_entry_minute.json`: 13 written, 10 run, 3 skipped uncounted by the `needs` rule (D16) because their base
lost. Controls and health passed. N = 252, bar 3.72. **0 pass, 0 kept.**

- First-hour (09:30-10:30) touches of the promoted arrays are flat on every timeframe: 15m -0.008 R, 5m -0.001 R,
  1m -0.004 R (10k / 24k / 67k trades).
- **E1, an array touched right after a fresh 60-minute low (long) / high (short), does not help: 15m -0.051 R (t -1.3),
  5m -0.018 R, 1m -0.004 R, and it is no better than the other first-hour touches (t -1.1 / -0.4 / 0.0).**
- E2 (the extreme is at most 15 minutes old): 15m -0.031 R, 5m +0.006 R (t 0.2). E3, the breakout check, was meant to
  be worse and is not (15m +0.010 R, 5m -0.002 R), so there is no contrast between "after a sweep" and "after a breakout".
- E4, E6 and E1 + draw bias were skipped: E1 on 15m loses and does not beat random levels.
- Reading: what ICT's 78 dated calls have in common at the entry minute does not carry over as a mechanical filter on
  array touches. His edge in those calls is not captured by these three columns.

Process slip, noted for the audit: the batch file's first `git add` was refused (runs/ is ignored) and the run started
before the commit; the file was committed and pushed unchanged (8895b63) while the run was going and before any result
was read. Use `git add -f <file>` and check the commit landed before starting a run.

## What cycle 8 starts from
- Retired: lsw60 / ext60_15 / brk60_10 as first-hour layers; first-hour arrays as a base on 1m / 5m / 15m.
- Open: H0080 (draw bias) kept, one look at 2016-18 approved by Mase 22:57 UTC. Array + sweep family positive but fails
  the time-matched control. Untried: afternoon window (13:30-16:00) with the draw bias on other array types, nesting
  with the draw bias, layers on 60m arrays.

## H0080 on 2016-18 (look 1 of 5, Mase approved 2026-12-02 22:57 UTC), ledger row H0153

**H0080 does not hold on years the loop never saw.** 15m breaker + inversion gap + fair value gap when the daily draw
bias agrees, 2016-18: 12,196 trades on 766 days, **-0.046 R a trade (t -2.3), -$564k at $1k risk, drawdown $668k**,
negative on all 3 markets (ES -0.016, NQ -0.053, YM -0.071 R) and in 2 of 3 years (2016 -0.074, 2017 -0.083,
2018 +0.003 R). It beats neither control (random levels t 1.3, time-matched t -0.4), and the draw-bias layer is worse
than the same arrays without it (t -2.2). On 2019-22 it was +0.039 R (t 2.2, +$691k).
Reading: the keep was most likely one of the about 2% false keeps the small-edge track expects (D10). H0080 and its
inherited children H0094 / H0096 are retired as candidates: no engine run, no 2023-26 look. 2023-26 is still untouched.
Looks used: 1 of 5 (D18: 2016-18 looks count against the same limit).

---

# Cycle 8 (2026-12-02): the stop beyond the array (trade A) instead of the fixed 0.20% stop

No cycle had scored trade A (`outcome` r_a: limit at the near edge, stop one tick beyond the far edge, 2R, flat 16:00),
the stop ICT actually teaches. D22 lets the same events be tested with the other trade. Batch `batches/c08_zone_stop.json`:
11 run, 0 skipped, controls and health passed. N = 263, bar 3.73. **0 pass, 0 kept.**

- **The zone stop loses heavily after costs on every timeframe: 15m -0.243 R, 5m -0.335 R, 1m gaps -0.544 R, 60m gaps
  -0.153 R, 15m order block + volume imbalance -0.635 R** (all 0 of 3 markets, 0 of 4 years). Most arrays are a few
  ticks tall, so $5 a side is a large part of the risk (2x costs roughly doubles the loss). The dollar totals at $1k
  risk (-$17M on 15m) are not tradable sizes: a $1k risk on a 2-tick stop is dozens of contracts.
- Only tall arrays escape it: 15m promoted arrays 0.074% or taller, zone stop, +0.005 R (t 0.4, 18,824 trades, 3 of 3
  markets but 1 of 4 years, negative at 2x costs). Flat, like the fixed stop.
- Layers (previous day's level taken, dollar, nesting, afternoon, no news) all stay near -0.21 to -0.24 R.
- The arrays still beat their random levels strongly here (t 8 to 28), as with the fixed stop: price reacts at them,
  but not by enough to pay for the trade.

Design note for the reviewer: the `needs` rule (D16) ran all 6 layers because the base "beats random levels" although
it loses 0.24 R. For a base that is this far below zero, beating the control cannot rescue a layer. Suggest: skip when
the base's r_net is below about -0.10 R, whatever the control says. Six tries were spent here.

## What cycle 9 starts from
- Retired: trade A (zone stop) on arrays below about 0.07% tall, on every timeframe.
- No live candidate: H0080 failed 2016-18. Looks used 1 of 5.
- Untried: tall arrays only (0.074% or more) as a base with the zone stop on 5m / 60m and with layers; a zone stop with
  a minimum stop distance; the array + sweep family (positive, fails the matched control) on 2016-18 is NOT approved.

## Cycle 9 (2026-12-02): a new event type, the structure shift, with four exits
Table `shifts` (D24): every 5m / 15m candle that is the first to close beyond an old swing high / low, entered with the
break. 138,034 events in 2019-22 on 1,034 days. Batch `c09_shifts.json`: 20 written, 4 run, 16 skipped by the `needs`
rule (their base lost and did not beat random levels), so N moved by 4 to 267. Controls passed (planted t 7.6).

| id | exit | R after costs | t | vs random levels | vs matched | markets | years | $ at $1k risk | drawdown |
|---|---|---|---|---|---|---|---|---|---|
| H0165 | 0.20% stop, 2R | -0.015 | -1.4 | -2.3 | -1.5 | 0/3 | 1/4 | -$2.02M | $2.45M |
| H0166 | stop beyond the leg, 2R | -0.016 | -1.8 | -2.5 | -1.4 | 0/3 | 2/4 | -$2.27M | $3.37M |
| H0167 | 0.20% stop, 1R | -0.026 | -4.5 | -3.0 | -2.4 | 0/3 | 0/4 | -$3.57M | $3.64M |
| H0168 | 0.20% stop, out after 60 minutes | -0.026 | -3.5 | -3.2 | -2.7 | 0/3 | 0/4 | -$3.66M | $3.88M |

- Following a close through a swing loses on every exit, and does a little WORSE than a close through a random price.
  Costs are about 0.022 R a trade, so before costs the trade is flat to slightly negative: there is nothing to follow,
  and the opposite trade (fading the break) would earn about +0.004 R before costs, far below its costs.
- This table is large enough to prove a small edge: the audit puts the edge needed at about 0.03 R (0.07 R on arrays).
  So the result is a real "no", not a lack of power.
- Layers (sweep first, displacement, session, bias, SMT, dollar, discount, 60m nesting) were not run: untested, not failed.

## What cycle 10 starts from
- Retired: the plain continuation entry on a 5m / 15m swing break, on all four exits.
- Untried event types: clock events (the 09:30 open drive and its reversal, ICT's macro windows), the opening range,
  targets at liquidity (previous day's high / low, session extreme) instead of a fixed multiple.

## Cycle 10 (2026-12-02): time-of-day events
Table `clock` (D25): seven events set by the clock, one a day and market, about 3,000 events each in 2019-22. Batch
`c10_clock.json`: 20 written, 12 run, 8 skipped by `needs`. N = 279. Controls passed (planted t 7.0 at a 75% share).

| id | event (fixed 0.20% stop, 2R unless said) | R after costs | t | vs coin-flip direction | markets | years | $ at $1k risk | drawdown |
|---|---|---|---|---|---|---|---|---|
| H0169 | 10:00 against the opening half hour | -0.064 | -2.0 | -0.2 | 0/3 | 1/4 | -$196k | $278k |
| H0170 | 03:00 against the 02:00-03:00 move | -0.000 | 0.0 | -0.2 | 2/3 | 1/4 | -$0.3k | $104k |
| H0171 | 09:30 long below / short above the midnight open | -0.023 | -0.7 | +0.4 | 1/3 | 1/4 | -$72k | $90k |
| H0172 | 09:30 against the London move | -0.036 | -1.1 | -0.9 | 1/3 | 0/4 | -$110k | $124k |
| H0173 | opening range break, with the break | +0.019 | +0.6 | +2.1 | 3/3 | 2/4 | +$55k | $70k |
| H0174 | 13:30 with the morning move | +0.018 | +0.6 | +1.1 | 1/3 | 2/4 | +$53k | $112k |
| H0175 | 15:00 with the day's move | -0.008 | -0.3 | -0.2 | 1/3 | 2/4 | -$24k | $138k |
| H0176 | opening range break, out at noon | +0.007 | +0.3 | +2.0 | 2/3 | 2/4 | +$21k | $55k |
| H0177 | 13:30 with the morning, stop beyond lunch range | -0.034 | -1.1 | +2.6 | 1/3 | 1/4 | -$102k | $219k |
| H0178 | opening range break, stop at the other side | +0.021 | +0.8 | (+14.9) | 3/3 | 3/4 | +$61k | $91k |
| H0179 | 13:30 with the morning, out after 60 minutes | +0.011 | +0.4 | +0.8 | 1/3 | 2/4 | +$32k | $79k |
| H0180 | opening range break, out after 60 minutes | +0.003 | +0.1 | +1.0 | 2/3 | 2/4 | +$8k | $62k |

- Nothing is distinguishable from zero. The best is the opening range break (+0.02 R, t 0.6 to 0.8, positive on all three
  markets); the fades at the New York open lose.
- The coin-flip control is NOT valid for the window stop (r_a): a coin-flip trade against the break sits next to its own
  stop, so its risk is tiny and its costs in R are huge (hence +14.9). Read r_a rows on R after costs and t only.
- This table needs about 0.12 R to clear the counted bar and about 0.07 R for a keep; nothing here is above 0.02 R.

## What cycle 11 starts from
- Four event tables now: arrays (N 207 tries), sweeps (20), shifts (4), clock (12). No pass in 279 tries; the one keep failed 2016-18.
- Retired: the seven clock events as plain trades. Opening range break layers (bias agrees, displacement, news days) are
  untested but the base is +0.02 R, so a layer has to supply nearly all of the edge.
- Untried: targets at liquidity (previous day's high / low) instead of a fixed multiple; ICT's macro windows; the
  entry-minute study's findings once that thread reports.

## Cycle 11 (2026-12-02): a target at liquidity instead of a fixed multiple
Table `liq` (D26): the 15m / 60m promoted array rows and all sweep rows with exit `r_l` (stop 0.20%, target the previous
day's high / low when it is 0.5 to 6 R away, flat 16:00; charged cost_b, which is right because the stop is r_b's).
Batch `c11_liq_target.json`: 14 written, 13 run, 1 skipped. N = 292, bar 3.76. Controls passed; the planted edge was
also found on r_l itself (t 7.2 at a 10% share), checked before the batch ran.

| id | events, liquidity target | trades | R after costs | t | vs random | vs matched | vs rest of parent | mk | yr | $ at $1k | drawdown |
|---|---|---|---|---|---|---|---|---|---|---|---|
| H0181 | 15m promoted arrays | 39,667 | +0.041 | 2.4 | 3.1 | 1.6 | | 3/3 | 4/4 | +$1.62M | $294k |
| H0182 | 60m gaps and inversions | 10,339 | +0.048 | 2.3 | 3.3 | 2.0 | | 2/3 | 3/4 | +$496k | $112k |
| H0183 | previous day's low / high swept, other side | 855 | +0.054 | 0.8 | 0.6 | 0.3 | | 2/3 | 3/4 | +$46k | $66k |
| H0184 | overnight sweep | 1,868 | -0.003 | -0.1 | 0.6 | 0.5 | | 2/3 | 2/4 | -$6k | $78k |
| H0185 | Asia range sweep | 2,322 | -0.008 | -0.2 | 0.7 | -0.4 | | 2/3 | 2/4 | -$19k | $116k |
| H0186 | previous week's sweep | 187 | +0.170 | 1.2 | 2.3 | 2.2 | | 3/3 | 3/4 | +$32k | $32k |
| H0187 | 15m + daily draw bias agrees | 9,513 | +0.083 | 2.9 | 2.0 | 0.1 | 0.8 | 3/3 | 4/4 | +$790k | $169k |
| **H0188** | **15m + previous day's low / high taken first** | 12,436 | **+0.157** | **3.6** | 0.9 | 0.9 | 3.4 | 3/3 | 4/4 | +$1.95M | $195k |
| H0189 | 15m, morning session | 10,345 | +0.039 | 1.6 | 1.7 | 1.0 | | 3/3 | 3/4 | +$405k | $144k |
| H0190 | 15m, target at least 2R away | 25,248 | +0.075 | 2.9 | 3.1 | 1.1 | 2.9 | 3/3 | 4/4 | +$1.89M | $330k |
| H0191 | 15m + dollar the other way | 20,982 | +0.055 | 2.4 | 3.2 | 1.6 | 1.1 | 3/3 | 3/4 | +$1.15M | $181k |
| H0192 | 60m + daily draw bias agrees | 2,750 | +0.066 | 1.7 | 1.9 | 2.3 | 0.6 | 3/3 | 4/4 | +$181k | $72k |
| H0193 | previous day's sweep, morning | 325 | -0.024 | -0.2 | -0.6 | -1.3 | | 1/3 | 2/4 | -$8k | $50k |

- The first cycle where the plain numbers lean positive nearly everywhere. The exit is doing it: the same 15m arrays
  with a fixed 2R were about +0.02 R; with the liquidity target +0.041 R, and all four years positive.
- H0188 is the strongest row in the ledger (t 3.6 against a bar of 3.76; positive at twice the costs, on every market
  and year). It FAILS because random levels under the same condition do as well (t vs random 0.9): the array is not
  what earns it. What earns it is the situation: the previous day's low (high) has been taken this session and the
  trade aims back at the previous day's high (low). The same condition with a fixed 2R (H0066) was +0.048 R, t 2.3.
- Caution: 2019-22 mostly rose, and "buy after yesterday's low is taken" may just be buying dips in a rising market.
  Longs and shorts have to be read separately before this is believed.

## What cycle 12 starts from
- Neighbour check of H0188 (each a counted try): longs and shorts apart, 60m arrays, the overnight low / high instead of
  the previous day's, a target at least 2R away, sessions.
- If it holds on both sides it should become its own event (previous day's level taken, entry on any pullback, target
  the other side) with a control that fits it, since the array control says nothing about it.

## Cycle 12 (2026-12-02): neighbour check of H0188 (liquidity target after the previous day's level was taken)
Batch `c12_liq_neighbours.json`: 9 written, 9 run. N = 301, bar 3.77. All on table `liq`, exit r_l.

| id | neighbour | trades | R after costs | t | vs random | mk | yr | 2x costs | $ at $1k | drawdown |
|---|---|---|---|---|---|---|---|---|---|---|
| H0194 | longs only | 5,316 | +0.176 | 2.9 | 1.1 | 3/3 | 4/4 | +0.152 | +$936k | $264k |
| H0195 | shorts only | 7,120 | +0.142 | 2.2 | 0.3 | 3/3 | 4/4 | +0.119 | +$1.01M | $161k |
| H0196 | 60m arrays instead of 15m | 3,244 | +0.154 | 3.0 | 2.2 | 3/3 | 4/4 | +0.131 | +$501k | $86k |
| H0197 | target at least 2R away | 10,104 | +0.174 | 3.4 | 1.3 | 3/3 | 4/4 | +0.150 | +$1.75M | $174k |
| H0198 | overnight low / high taken instead | 6,930 | +0.044 | 1.3 | 1.7 | 3/3 | 2/4 | +0.022 | +$307k | $165k |
| H0199 | morning session | 3,666 | +0.166 | 2.9 | 0.8 | 3/3 | 4/4 | +0.143 | +$608k | $106k |
| H0200 | after lunch | 3,510 | +0.090 | 2.2 | 0.6 | 3/3 | 4/4 | +0.067 | +$316k | $101k |
| H0201 | before 09:30 | 5,260 | +0.195 | 2.8 | 0.4 | 3/3 | 4/4 | +0.171 | +$1.02M | $149k |
| H0202 | previous day's level NOT taken | 27,231 | -0.012 | -0.7 | 2.5 | 0/3 | 1/4 | -0.035 | -$333k | $666k |

- H0188 passes its neighbour check on the plain numbers: longs and shorts both positive (so it is not only dip-buying
  in a rising market), 60m agrees, every session agrees, every row is positive on all three markets and all four years
  and at twice the costs. Without the condition the same trades are flat to negative (H0202).
- It is specific to the PREVIOUS DAY's level: the overnight level (H0198) does not do it.
- Every row still fails the array controls, as expected: random levels do as well. The effect belongs to the
  situation and the exit. The verdict column says fail because the gates were built to test levels.
- Still in-sample only. 21 tries have now been spent on this exit, and the best plain t (3.6) is under the bar (3.77).

## What cycle 13 starts from
- Open with Mase: one look outside 2019-22 for H0188's exact query (would be look 2 of 5).
- Build the situation as its own event with a control that fits (reviewer asked): previous day's low / high taken,
  entry by a plain rule that needs no array, target the other side.

## Cycle 13 (2026-12-02): H0188's situation as its own event, no array (table `pdrange`, D28)
Batch `c13_pdrange.json`: 10 written, 10 run. N = 311, bar 3.77. Exit r_l unless said. Control = the mirrored trade.

| id | event | trades | R after costs | t | vs mirrored | mk | yr | 2x costs | $ at $1k | drawdown |
|---|---|---|---|---|---|---|---|---|---|---|
| H0203 | every half hour while the situation holds | 27,505 | +0.116 | 2.9 | 3.4 | 3/3 | 3/4 | +0.092 | +$3.19M | $643k |
| H0204 | first half hour of the day (once a day) | 1,902 | +0.132 | 2.5 | 2.0 | 3/3 | 4/4 | +0.109 | +$251k | $37k |
| H0205 | halfway pullback after the sweep (once a day) | 1,258 | +0.075 | 1.4 | 2.1 | 2/3 | 2/4 | +0.052 | +$94k | $50k |
| H0206 | first half hour, longs | 855 | +0.118 | 1.4 | 1.5 | 3/3 | 4/4 | +0.094 | +$101k | $41k |
| H0207 | first half hour, shorts | 1,047 | +0.144 | 2.0 | 1.8 | 3/3 | 3/4 | +0.120 | +$150k | $35k |
| H0208 | pullback, longs | 563 | +0.089 | 1.1 | 2.0 | 2/3 | 3/4 | +0.066 | +$50k | $39k |
| H0209 | pullback, shorts | 695 | +0.064 | 0.8 | 1.4 | 3/3 | 2/4 | +0.040 | +$44k | $30k |
| H0210 | PLACEBO first half hour, day-before-yesterday's levels | 972 | +0.150 | 2.4 | 1.7 | 3/3 | 4/4 | +0.127 | +$146k | $29k |
| H0211 | PLACEBO pullback, day-before-yesterday's levels | 643 | +0.084 | 1.2 | 2.5 | 3/3 | 3/4 | +0.060 | +$54k | $33k |
| H0212 | first half hour, fixed 2R instead | 1,902 | +0.041 | 1.1 | 1.0 | 3/3 | 3/4 | +0.018 | +$78k | $34k |

Against the pass rule written in the batch:
- once-a-day version positive: yes (+0.132 R, all markets and years). Longs and shorts each positive: yes.
- beats the mirrored trade at t 2: borderline (1.98 on the once-a-day version, 3.4 on all entries).
- beats its placebo: NO. The day-before-yesterday's levels do the same (+0.150 R). So the pass rule is not met.
What that means: the effect did not go away without the array, and it can be traded once a day. But it is not about the
previous day in particular: an old daily low / high gets taken and the trade back to the other side of that day's range
pays. The liquidity target is essential (the same entries with 2R: +0.041 R). The pullback entry is no better than the clock.
Still in-sample, t 2.5 on the once-a-day version against a bar of 3.77, and 31 tries have gone into this family.

## What cycle 14 starts from
- The H0188 look at 2016-18 is still Mase's to approve (query frozen).
- Generalise honestly rather than slice: one event "an old daily extreme (1 to 5 days back) taken, target that day's other
  side", once a day, and test whether the count of days back matters. Controls: mirrored trade.

## Cycle 14 (2026-12-02): the general event, a daily extreme 1 to 5 days back (table `drange`, D29)
Batch `c14_drange.json`: 9 written, 9 run. N = 320, bar 3.78. Exit r_l, control = the mirrored trade.

| id | event (once a day) | trades | R after costs | t | vs mirrored | mk | yr | $ at $1k | drawdown |
|---|---|---|---|---|---|---|---|---|---|
| H0213 | daily extreme 1 to 5 days back taken | 2,755 | +0.066 | 1.7 | 0.9 | 3/3 | 4/4 | +$182k | $95k |
| H0214 | longs | 1,285 | +0.025 | 0.4 | 0.0 | 2/3 | 2/4 | +$32k | $82k |
| H0215 | shorts | 1,470 | +0.102 | 1.7 | 1.4 | 3/3 | 3/4 | +$150k | $53k |
| H0216 | PLACEBO made-up level | 2,605 | +0.054 | 1.3 | 1.0 | 2/3 | 4/4 | +$141k | $60k |
| H0217 | extremes 2 to 5 days back only | 2,812 | +0.038 | 0.9 | 0.1 | 1/3 | 4/4 | +$106k | $91k |
| H0218 | target 0.5 to 1 R away | 32 | -0.028 | -0.2 | 0.2 | 1/3 | 3/4 | -$1k | $6k |
| H0219 | target 1 to 2 R away | 222 | +0.094 | 1.1 | 0.9 | 1/3 | 3/4 | +$21k | $19k |
| H0220 | target 2 to 4 R away | 973 | -0.017 | -0.3 | 0.0 | 0/3 | 2/4 | -$17k | $58k |
| H0221 | target 4 to 6 R away | 1,528 | +0.117 | 1.9 | 0.9 | 3/3 | 4/4 | +$179k | $56k |

Against the pass rule written in the batch: NOT met, on three counts. It does not beat the mirrored trade (t 0.9), the
longs are flat (+0.025 R), and the made-up level earns nearly the same (+0.054 R against +0.066 R, difference t 0.2).
- So the daily level is decoration. What is left is a weak tendency (about +0.05 R, t 1.3 to 1.7) for a trade with a
  0.20% stop and a far target back across the range to pay in 2019-22, mostly on the short side and mostly when the
  target is 4 R or more away. That is too small to prove on about 2,700 trades and has no ICT content.
- The ride of H0213 at $1k risk: 31% of trades win, 41% of days with a trade are up, median day -$1,019, worst
  5% of days -$4,077 or lower, best 5% +$7,845 or more.
- This lowers confidence in H0188 as well. Its own numbers stand (+0.157 R, t 3.6), but the two explanations for it
  (the array; the previous day's level) have both failed their controls, and the general effect under it is weak.
  47 tries have gone into this family. A look outside 2019-22 for H0188 is no longer recommended as the next step.

## What cycle 15 starts from
- The liquidity-target family is parked: H0188 not disproved, not explained, no look spent.
- The one thing that separates H0188 / H0203 from the weak once-a-day rows is MANY entries late on a swept day
  (17 a day). Untested and cheap: is it the time since the sweep, or the entries after 09:30 (H0199 to H0201 say no
  clear session effect)? Do not slice further without a reason written first.
- Other untried directions: ICT macro windows; the entry-minute study's findings once that thread reports.

## Cycle 15 (2026-12-02): ICT macro windows against the windows between them (table `macro`, D30)
Batch `c15_macro.json`: 9 written, 4 run, 5 layers skipped (their bases lose). N = 324, bar 3.78. Exit r_b, control = coin flip.

| id | event | trades | R after costs | t | vs coin flip | mk | yr | $ at $1k | drawdown |
|---|---|---|---|---|---|---|---|---|---|
| H0222 | macro: 20-minute range swept and reclaimed, trade back in | 12,769 | -0.040 | -2.9 | -1.6 | 0/3 | 0/4 | -$513k | $541k |
| H0223 | PLACEBO: the same between macros | 10,603 | -0.008 | -0.5 | -0.3 | 0/3 | 2/4 | -$89k | $306k |
| H0224 | macro: first close outside the range, with the break | 13,860 | -0.006 | -0.4 | 1.0 | 1/3 | 2/4 | -$83k | $270k |
| H0225 | PLACEBO: the same between macros | 11,580 | -0.028 | -1.6 | 0.5 | 0/3 | 1/4 | -$320k | $356k |

Against the pass rule written in the batch: NOT met. Neither rule makes money inside the macro windows, and the macro
rows are not better than the windows between them (the fade is worse inside a macro, the break slightly better; both
differences are small). On these two plain rules the macro clock times add nothing. Not tested: a discretionary
"which liquidity is the draw" read inside the macro.

## H0188 on 2016-18: look 2 of 5 (Mase approved on the review thread's card, 2026-12-02 23:43 UTC)
Exact query, nothing else run on 2016-18: table `liq`, `tf == '15m' and swept == 1`, exit r_l, all entries (about 19 a
day on days with a trade; Mase 23:44 UTC: several trades a day are fine). Ledger row H0226.

| period | trades | days | R after costs | t (days clustered) | mk | yr | 2x costs | $ at $1k | drawdown |
|---|---|---|---|---|---|---|---|---|---|
| 2019-22 (H0188) | 12,436 | 708 | +0.157 | 3.56 | 3/3 | 4/4 | +0.133 | +$1.95M | $195k |
| 2016-18 (H0226) | 11,970 | 641 | +0.027 | 0.71 | 2/3 | 1/3 | -0.005 | +$325k | $370k |

- Gate 4 (positive, same sign on 2 of 3 markets, at least half the 2019-22 R = 0.078 R): FAILED on the third count.
  +0.027 R is a sixth of the 2019-22 figure, not different from zero, negative at twice the costs, and the drawdown
  ($370k) is larger than the profit ($325k). The ledger's verdict column says "pass" for this row only because it
  records the sign; the gate 4 rule is the one above.
- Breakdown (approximate, scored rows): ES +0.024, NQ +0.106, YM -0.062; 2016 +0.100, 2017 -0.011, 2018 -0.024; shorts
  +0.029, longs +0.019. Day view at $1k risk: 43% of days up, median day -$1.7k, worst 5% of days -$24k or lower.
- Time-matched random levels did BETTER than the arrays in 2016-18 (+0.096 R, t of the difference -2.6), as cycles 13
  and 14 suggested: the array adds nothing.
- H0188 and its family (H0194 to H0221) are retired. No live candidate. Looks used: 2 of 5.

## What cycle 16 starts from
- Nothing is carried forward. Fifteen cycles, 224 counted tries on seven event tables, two looks spent, both failed.
- Untried: the entry-minute study's findings beyond cycle 7; events defined on more than one market at once (SMT as the
  event rather than a layer); weekly-profile days (ICT's day-of-week templates) as the event.

## Cycle 16 (2026-12-02): SMT divergence as the event (table `smt`, D33)
Batch `c16_smt.json`: 5 written, 3 run, 2 layers skipped. N = 327, bar 3.79. Exit r_b, control = coin flip. The first
run stopped at the controls (the planted edge was not found at plant_share 0.5 on about 5,000 events; nothing was
tested); rerun at 0.75 as on the other small tables (D15, D25, D29).

| id | event (first of the session, per side) | trades | R after costs | t | vs coin flip | mk | yr | $ at $1k | drawdown |
|---|---|---|---|---|---|---|---|---|---|
| H0227 | SMT: one index makes a new session extreme, another has not for 60 minutes | 5,061 | -0.018 | -0.7 | 0.4 | 0/3 | 0/4 | -$90k | $141k |
| H0228 | PLACEBO: a new session extreme all three confirm | 3,738 | -0.017 | -0.5 | 0.3 | 0/3 | 1/4 | -$63k | $221k |
| H0229 | SMT, only the index that held | 3,041 | -0.003 | -0.1 | 0.5 | 1/3 | 2/4 | -$9k | $70k |

Pass rule NOT met: fading a new session extreme is flat to slightly negative with or without a divergence (-0.018
against -0.017 R). SMT adds nothing as a layer (cycles 2 to 6) or as the event.

## What cycle 17 starts from (Mase 2026-12-02 23:50 UTC)
- Mase asked for (1) entries in the ideal retracement area (OTE, 62 to 79% of the dealing range; premium for shorts,
  discount for longs) and (2) a swing-trade version held across days. Covered so far: premium / discount as a 50% layer
  (previous day's range, 20-day range, weekly and midnight open: H0046, H0052, H0058, H0072, H0073, H0139, nothing added)
  and OTE as an engine entry array (switch screen 2026-11-30: worse than the base). NOT covered: the OTE band of a
  higher-timeframe dealing range as its own event, and any trade held past 16:00.

## Cycle 17 (2026-12-02): the OTE retracement entry, day and swing versions (table `ote`, D36)
Mase 23:50 to 23:53 UTC: entry at the OTE (61.8 to 78.6% retracement), exit at the opposite end of the range, and a
swing version. Batch `c17_ote.json`: 20 written, 17 run, 3 layers skipped (their bases lose). N = 344, bar 3.80.
Trade: limit at the level, stop one tick beyond the leg's origin, target the leg's end. Control = the mirrored trade.

| leg | level | trades | R after costs | t | win % | reward in R | mk | yr | $ at $1k | drawdown |
|---|---|---|---|---|---|---|---|---|---|---|
| 15m, day trade | 61.8% | 12,595 | -0.084 | -6.8 | 35 | 1.6 | 0/3 | 0/4 | -$1.06M | $1.12M |
| | 70.5% | 12,925 | -0.095 | -6.9 | 27 | 2.3 | 0/3 | 0/4 | -$1.23M | $1.30M |
| | 78.6% | 13,041 | -0.107 | -6.5 | 21 | 3.5 | 0/3 | 0/4 | -$1.40M | $1.46M |
| | placebo 38.2% | 9,313 | -0.049 | -5.1 | 58 | 0.6 | 0/3 | 0/4 | -$451k | $461k |
| | placebo 50% | 11,437 | -0.060 | -5.6 | 46 | 1.0 | 0/3 | 0/4 | -$686k | $721k |
| 60m, day trade | 61.8% | 3,841 | -0.069 | -3.3 | 29 | 1.6 | 0/3 | 0/4 | -$263k | $270k |
| | 70.5% | 4,146 | -0.040 | -1.6 | 24 | 2.3 | 0/3 | 0/4 | -$164k | $265k |
| | 78.6% | 4,240 | -0.042 | -1.4 | 18 | 3.5 | 0/3 | 1/4 | -$176k | $308k |
| | placebo 50% | 3,370 | -0.048 | -2.6 | 39 | 1.0 | 0/3 | 0/4 | -$163k | $168k |
| 240m, swing up to 10 days | 61.8% | 1,035 | -0.065 | -1.4 | 36 | 1.6 | 0/3 | 0/4 | -$67k | $90k |
| | 70.5% | 1,092 | -0.065 | -1.3 | 28 | 2.4 | 0/3 | 1/4 | -$70k | $100k |
| | 78.6% | 1,110 | -0.051 | -0.8 | 21 | 3.6 | 0/3 | 1/4 | -$57k | $87k |
| | placebo 50% | 898 | -0.095 | -2.4 | 46 | 1.0 | 0/3 | 0/4 | -$85k | $101k |
| daily, swing up to 30 days | 61.8% | 153 | -0.134 | -1.2 | 33 | 1.6 | 0/3 | 2/4 | -$20k | $27k |
| | 70.5% | 164 | -0.203 | -1.6 | 24 | 2.4 | 1/3 | 0/4 | -$33k | $45k |
| | 78.6% | 183 | -0.241 | -1.6 | 16 | 3.6 | 0/3 | 0/4 | -$44k | $65k |
| | placebo 50% | 116 | -0.087 | -0.8 | 46 | 1.0 | 1/3 | 0/4 | -$10k | $14k |

Pass rule NOT met on any timeframe: no level is positive after costs, on any market.
- Before costs every level is within about 0.04 R of zero on the day-trade legs (15m: -0.02 to -0.04 R; 60m: -0.04 to
  +0.01 R). The win rate falls exactly as the reward grows (58% at 0.6 R down to 21% at 3.5 R), which is what a level
  with no information gives. The deeper levels lose more after costs because the stop is closer and $5 a side is a
  larger share of the risk (0.04 R at 61.8%, 0.08 R at 78.6% on 15m legs).
- The OTE levels are not better than 38.2% / 50%: the fib levels add nothing here. The swing versions (240m, daily) are
  negative too, on few trades (daily: about 150 a level in four years).
- What this does NOT test: OTE with ICT's discretionary context (a chosen dealing range, a higher-timeframe draw, a
  raid first). The engine's own OTE entry array, which has that context, was also worse than the base (switch screen
  2026-11-30). Here every mechanical 3-bar leg that broke the prior swing is traded.
- Leg definition is ours (3-bar swings; the leg must exceed the previous swing). A different leg (for example the
  session's or week's dealing range) is a different hypothesis and would be a new counted try.

## Cycle 18 (2026-12-02): volatility regime filter on three near-miss bases (table `vol`, D34)
Batch `c18_vol.json` (written by the thread "Test a volatility regime filter" as c17_vol, renumbered; details in
`vol_note.md`): 9 run, 0 pass, 0 kept. N = 353, bar 3.81. Numbers match that thread's read-only run.

| id | base + regime | trades | R after costs | t | vs the base's other trades (t) | mk | yr | $ at $1k | drawdown |
|---|---|---|---|---|---|---|---|---|---|
| H0247 | H0188, 20-day range above its median | 4,337 | +0.125 | 1.7 | -0.5 | 3/3 | 3/4 | +$540k | $218k |
| H0248 | H0188, 20-day range in its top third | 2,756 | +0.095 | 1.0 | -0.8 | 3/3 | 2/4 | +$262k | $132k |
| H0249 | H0188, VIX 20 or more | 4,705 | +0.199 | 2.7 | 0.7 | 3/3 | 4/4 | +$935k | $163k |
| H0250 | H0080, 20-day range above its median | 9,243 | +0.057 | 2.3 | 1.0 | 3/3 | 3/4 | +$524k | $159k |
| H0251 | H0080, 20-day range in its top third | 6,701 | +0.049 | 1.7 | 0.4 | 3/3 | 4/4 | +$328k | $157k |
| H0252 | H0080, VIX 20 or more | 9,904 | +0.054 | 2.4 | 1.0 | 2/3 | 4/4 | +$538k | $159k |
| H0253 | H0057, 20-day range above its median | 5,400 | +0.038 | 1.3 | -1.0 | 2/3 | 2/4 | +$207k | $164k |
| H0254 | H0057, 20-day range in its top third | 3,989 | +0.037 | 1.1 | -0.8 | 2/3 | 2/4 | +$149k | $144k |
| H0255 | H0057, VIX 20 or more | 5,915 | +0.083 | 3.0 | 1.2 | 3/3 | 4/4 | +$492k | $72k |

Pass rule NOT met: no regime row is better than its base's other trades (t -1.0 to +1.2 against the 2 required). The
bases made money in 2019-22 in calm and volatile stretches alike, so a volatility filter does not explain why they
failed in 2016-18.

## Cycle 19 (2026-12-02): relative volume as a layer on arrays and sweeps (table `volume`, D35)
Batch `c19_volume.json` (written by the thread "Add volume events to the loop" as c18_volume, renumbered, unscored
until this run): 16 run, 0 pass, 0 kept. N = 369, bar 3.82.

| id | layer | trades | R after costs | t | vs the base's other trades (t) | mk | yr | $ at $1k |
|---|---|---|---|---|---|---|---|---|
| H0256 | 15m arrays, volume spike into the touch | 25,755 | -0.034 | -2.6 | -1.8 | 0/3 | 0/4 | -$880k |
| H0257 | 15m arrays, quiet pullback | 30,208 | +0.005 | 0.4 | 1.7 | 2/3 | 2/4 | +$138k |
| H0258 | 15m arrays, fresh adverse extreme with a climax bar | 16,885 | -0.040 | -2.0 | -1.4 | 0/3 | 1/4 | -$671k |
| H0259 | 5m arrays, volume spike | 63,338 | -0.018 | -1.9 | -0.5 | 0/3 | 0/4 | -$1.12M |
| H0260 | 5m arrays, quiet pullback | 90,337 | -0.022 | -2.9 | -1.5 | 0/3 | 0/4 | -$1.97M |
| H0261 | 5m arrays, climax bar | 29,029 | -0.034 | -2.0 | -1.2 | 0/3 | 0/4 | -$996k |
| H0262 | 60m arrays, volume spike | 9,332 | -0.047 | -2.3 | -1.2 | 1/3 | 1/4 | -$435k |
| H0263 | 60m arrays, quiet pullback | 6,239 | -0.027 | -1.3 | -0.1 | 0/3 | 1/4 | -$166k |
| H0264 | 15m arrays, fresh adverse extreme on falling volume | 10,745 | -0.029 | -1.4 | -0.8 | 0/3 | 1/4 | -$307k |
| H0265 | 15m arrays, this market busier than the other two | 20,115 | -0.043 | -3.7 | -3.0 | 0/3 | 0/4 | -$871k |
| H0266 | 15m arrays, this market quieter than the other two | 19,445 | -0.006 | -0.5 | 0.6 | 2/3 | 2/4 | -$118k |
| H0267 | 15m arrays on a heavy-volume day | 68,106 | -0.026 | -3.3 | -2.2 | 0/3 | 0/4 | -$1.74M |
| H0268 | PLACEBO yesterday's spike at the same minute | 22,020 | -0.011 | -0.9 | 0.1 | 2/3 | 0/4 | -$241k |
| H0269 | sweeps with a climax bar | 2,158 | -0.049 | -1.5 | -0.2 | 1/3 | 1/4 | -$106k |
| H0270 | sweeps with no volume | 2,195 | -0.025 | -0.7 | 0.6 | 0/3 | 1/4 | -$56k |
| H0271 | sweeps on falling volume | 1,876 | -0.006 | -0.2 | 1.2 | 2/3 | 2/4 | -$11k |

Pass rule NOT met by any row: nothing is positive after costs except the quiet 15m pullback at +0.005 R, and no volume
condition beats its base's other trades at t 2. The one consistent pattern is negative: fading into an array is WORSE
when volume is high (spike, busier market, heavy day: t against the rest -1.8 to -3.0). Avoiding high volume does not
make the base profitable; it only loses less.

## Cycle 20 (2026-12-03): internal to external liquidity and back (table `irl`, D37)
Mase 2026-12-02 23:53 UTC. Batch `c20_irl.json`: 12 written, 11 run, 1 layer skipped. N = 380, bar 3.82. Every row
needs a stop of at least 0.08% of price. Trade A, flat 16:00. Control = the mirrored trade.

| id | event | trades | R after costs | t | vs mirrored | mk | yr | 2x costs | $ at $1k | drawdown |
|---|---|---|---|---|---|---|---|---|---|---|
| H0272 | 15m gap tapped, target the swing high / low beyond | 6,767 | +0.027 | 1.3 | 5.6 | 2/3 | 4/4 | -0.007 | +$180k | $78k |
| H0273 | PLACEBO the same at a made-up gap | 3,272 | -0.067 | -1.8 | -0.1 | 0/3 | 0/4 | -0.102 | -$221k | $248k |
| H0274 | 15m swing swept and reclaimed, target the nearest untapped gap | 6,317 | +0.018 | 0.6 | 2.0 | 3/3 | 2/4 | -0.016 | +$117k | $148k |
| H0275 | PLACEBO the same after a made-up level | 6,927 | -0.028 | -0.8 | 0.4 | 0/3 | 1/4 | -0.061 | -$191k | $369k |
| H0276 | 60m gap tapped, target the swing beyond | 3,165 | +0.020 | 0.7 | 2.9 | 3/3 | 3/4 | -0.007 | +$65k | $90k |
| H0277 | PLACEBO the same at a made-up gap | 1,642 | -0.024 | -0.5 | 0.0 | 1/3 | 1/4 | -0.051 | -$39k | $117k |
| H0278 | 60m swing swept and reclaimed, target the nearest gap | 1,294 | -0.038 | -0.6 | -0.4 | 1/3 | 1/4 | -0.070 | -$49k | $104k |
| H0279 | PLACEBO the same after a made-up level | 1,182 | -0.048 | -0.6 | 0.2 | 1/3 | 2/4 | -0.079 | -$56k | $114k |
| H0280 | H0272 + discount / premium of the 20-day range | 3,194 | +0.002 | 0.1 | 4.9 | 2/3 | 3/4 | -0.032 | +$6k | $116k |
| H0281 | H0274 + discount / premium of the 20-day range | 3,407 | -0.039 | -1.0 | 1.3 | 0/3 | 1/4 | -0.073 | -$133k | $207k |
| H0282 | H0276 + discount / premium of the 20-day range | 1,401 | -0.000 | 0.0 | 2.1 | 1/3 | 3/4 | -0.028 | -$0k | $90k |

Pass rule NOT met: no row reaches t 2 after costs, and every row is negative at twice the costs.
- The direction of the idea is right more often than not: three of the four real events are slightly positive, each
  beats its placebo (15m gap tap: +0.027 against -0.067 R) and the gap tap beats the mirrored trade clearly (t 5.6 on
  15m, 2.9 on 60m). But the size is +0.02 to +0.03 R a trade, which is the costs again: not provable on 2019-22 (about
  0.08 R would be needed on these counts) and gone if costs double.
- Discount / premium of the 20-day range makes every base worse (t against the rest -0.5 to -2.1), as in cycle 2.
- The i2e placebo fills less often and later than the real gap, so that comparison is rough.

## What cycle 21 starts from
- Cycles 15 to 20 (60 tries): macro windows, SMT as the event, OTE retracements (day and swing), volatility regime,
  volume, internal / external liquidity. 0 pass, 0 kept. H0188 failed its 2016-18 look (looks 2 of 5).
- The only thing left standing is small: the 15m gap tap aimed at the swing beyond (H0272, +0.027 R, 4/4 years). One
  reasoned follow-up, not a slice hunt: the same event where the stop is wide enough that costs are a small share
  (risk_a_pct >= 0.15), and the 5m / 240m neighbours, each with its placebo. Write the pass rule first.
- Mase's models not yet run as events: OTE on a chosen dealing range (session or week) rather than every leg.

## Cycles 21 and 22 (2026-12-03): H0272's neighbours (tables `irl`, `irl2`; D42)
Batches `c21_irl_wide.json` (4 run) and `c22_irl_tf.json` (10 run), pass rule written first, no `needs`. N = 394, bar 3.83.
Trade A (gap tap, stop beyond the gap, target the swing beyond; or sweep and reclaim to the nearest gap), flat 16:00.

| id | event | trades | R after costs | t | vs mirrored | mk | yr | 2x costs | $ at $1k | drawdown |
|---|---|---|---|---|---|---|---|---|---|---|
| H0283 | 15m gap tap, stop >= 0.15% | 2,772 | +0.005 | 0.2 | 2.2 | 2/3 | 2/4 | -0.016 | +$14k | $60k |
| H0284 | PLACEBO 15m made-up gap, stop >= 0.15% | 1,318 | -0.123 | -2.3 | -0.9 | 0/3 | 0/4 | -0.144 | -$163k | $170k |
| H0285 | 60m gap tap, stop >= 0.15% | 1,859 | -0.001 | 0.0 | 1.3 | 1/3 | 3/4 | -0.019 | -$2k | $76k |
| H0286 | PLACEBO 60m made-up gap, stop >= 0.15% | 1,023 | -0.035 | -0.6 | 0.0 | 0/3 | 2/4 | -0.053 | -$36k | $81k |
| H0287 | 5m gap tap, stop >= 0.08% | 9,771 | +0.014 | 0.8 | 7.4 | 2/3 | 2/4 | -0.024 | +$137k | $130k |
| H0288 | PLACEBO 5m made-up gap | 4,890 | -0.088 | -3.1 | 0.7 | 0/3 | 0/4 | -0.126 | -$432k | $455k |
| H0289 | 240m gap tap, stop >= 0.08% | 1,348 | +0.032 | 0.7 | 2.1 | 2/3 | 3/4 | +0.010 | +$43k | $54k |
| H0290 | PLACEBO 240m made-up gap | 621 | -0.137 | -2.1 | -1.4 | 0/3 | 0/4 | -0.158 | -$85k | $92k |
| H0291 | 5m swing swept and reclaimed, to the nearest gap | 22,550 | +0.010 | 0.6 | 2.9 | 2/3 | 1/4 | -0.025 | +$236k | $252k |
| H0292 | PLACEBO 5m made-up level swept | 24,159 | -0.013 | -0.6 | 1.5 | 1/3 | 1/4 | -0.048 | -$320k | $676k |
| H0293 | 5m gap tap, stop >= 0.15% | 2,848 | -0.028 | -1.0 | 1.5 | 1/3 | 2/4 | -0.050 | -$81k | $125k |
| H0294 | PLACEBO 5m made-up gap, stop >= 0.15% | 1,426 | -0.051 | -1.0 | 0.6 | 1/3 | 1/4 | -0.072 | -$72k | $128k |
| H0295 | 240m gap tap, stop >= 0.15% | 1,047 | +0.053 | 1.1 | 2.4 | 2/3 | 4/4 | +0.037 | +$55k | $37k |
| H0296 | PLACEBO 240m made-up gap, stop >= 0.15% | 485 | -0.111 | -1.6 | -1.2 | 0/3 | 1/4 | -0.127 | -$54k | $60k |

Pass rule NOT met by any row (none reaches t 2 after costs).
- The premise failed: a wider stop does NOT turn the gap tap into a clear winner. 15m falls from +0.027 R (all stops
  >= 0.08%) to +0.005 R at >= 0.15%, 60m from +0.020 to -0.001, 5m from +0.014 to -0.028. So H0272 was not "an edge
  hidden by costs"; it is about zero before and after.
- The real gap beats the mirrored trade on every timeframe (t 1.3 to 7.4) and every placebo loses, as in cycle 20:
  tapping a real gap picks the side better than chance, but the trade to the swing beyond pays about nothing.
- 240m is the one neighbour that is positive at twice the costs (+0.053 R, 4/4 years at >= 0.15%), on 1,047 trades
  with t 1.1: recorded as "small, not provable" under the rule written first. Not extended by slicing.
- H0272's family is closed: 14 tries, 0 pass, 0 kept.

## What cycle 23 starts from
- Mase's remaining model: OTE (61.8 to 78.6%) on a chosen dealing range (the session's or the week's range) with the
  exit at the range's other end, instead of every leg (cycle 17).

## Cycle 23 (2026-12-03): higher-timeframe gaps as the target (table `htft`, D44)
Batch `c23_htf_target.json`: 8 run, 0 pass, 0 kept. N = 402, bar 3.84. Entry = first touch of a 5m / 15m gap, inversion
or breaker, stop 0.20%, target = the nearest untapped 60m / 240m gap ahead (0.5 to 6 R away), flat 16:00.

| id | event | trades | R after costs | t | vs mirrored | mk | yr | 2x costs | $ at $1k | drawdown |
|---|---|---|---|---|---|---|---|---|---|---|
| H0297 | 15m touch, target the 60m gap ahead | 27,937 | +0.002 | 0.1 | 1.4 | 2/3 | 1/4 | -0.021 | +$50k | $800k |
| H0298 | PLACEBO distances shuffled | 27,937 | +0.001 | 0.0 | 1.6 | 1/3 | 1/4 | -0.022 | +$16k | $601k |
| H0299 | 15m touch, target the 240m gap ahead | 21,073 | -0.003 | -0.1 | 0.3 | 1/3 | 2/4 | -0.026 | -$66k | $819k |
| H0300 | PLACEBO distances shuffled | 21,073 | -0.002 | -0.1 | 0.3 | 1/3 | 1/4 | -0.024 | -$32k | $629k |
| H0301 | 5m touch, target the 60m gap ahead | 79,745 | -0.010 | -0.6 | 0.9 | 0/3 | 1/4 | -0.033 | -$784k | $2.00M |
| H0302 | PLACEBO distances shuffled | 79,745 | -0.013 | -0.9 | 0.6 | 0/3 | 1/4 | -0.035 | -$999k | $1.92M |
| H0303 | 5m touch, target the 240m gap ahead | 59,517 | -0.004 | -0.2 | 0.5 | 1/3 | 2/4 | -0.027 | -$235k | $1.74M |
| H0304 | PLACEBO distances shuffled | 59,517 | -0.002 | -0.1 | 0.4 | 1/3 | 1/4 | -0.025 | -$130k | $1.45M |

Pass rule NOT met. Every real row is within 0.003 R of its placebo: aiming at the higher-timeframe gap is no better
than aiming the same distance away at nothing. All rows are flat to slightly negative after costs. Family closed.

OTE on a named dealing range (table `oter`, 6 ranges) was built but NOT run: the planted control fails on it (too few
independent trades). Batch parked as `cXX_ote_range_not_run.json`; Mase was asked whether to run it labelled low power.

## What cycle 24 starts from
- Mase 2026-12-03 00:25 UTC: layer everything at once (PD array, entry, exit, day of week, bias) instead of asking each
  layer for a gain before the next. Design a whole-stack cycle that keeps the multiple-testing count honest.

## Cycle 24 (2026-12-03): OTE on a named dealing range, LOW POWER (table `oter`, D43 / D45)
Batch `c24_ote_range_low_power.json`: 12 run, 0 pass, 0 kept (none possible). N = 414, bar 3.84. Mase 00:35 UTC: "Run
it, labelled low power". The planted control fails on this table (t 3.2), so rows are counted and can only read
"small" or "nothing". Entry = limits at 61.8 / 70.5 / 78.6% of the range, stop beyond its origin, exit at its other end.

| id | range | trades | R after costs | t | vs mirrored | mk | yr | 2x costs | $ at $1k | drawdown |
|---|---|---|---|---|---|---|---|---|---|---|
| H0305 | overnight, New York entries | 2,394 | -0.088 | -1.6 | -0.2 | 0/3 | 0/4 | -0.118 | -$210k | $210k |
| H0306 | PLACEBO overnight 50% | 665 | -0.078 | -1.7 | -1.2 | 0/3 | 1/4 | -0.094 | -$52k | $54k |
| H0307 | morning, afternoon entries | 543 | +0.034 | 0.4 | 0.1 | 2/3 | 2/4 | +0.008 | +$18k | $68k |
| H0308 | PLACEBO morning 50% | 79 | -0.078 | -0.9 | -0.7 | 0/3 | 1/4 | -0.091 | -$6k | $9k |
| H0309 | previous day | 1,006 | +0.042 | 0.5 | -0.4 | 2/3 | 3/4 | +0.027 | +$42k | $50k |
| H0310 | PLACEBO previous day 50% | 249 | -0.010 | -0.2 | 0.0 | 2/3 | 2/4 | -0.016 | -$2k | $12k |
| H0311 | previous week, swing | 273 | +0.124 | 0.9 | 0.3 | 2/3 | 2/4 | +0.117 | +$34k | $30k |
| H0312 | PLACEBO previous week 50% | 71 | +0.126 | 1.0 | 1.0 | 3/3 | 2/4 | +0.122 | +$9k | $9k |
| H0313 | Asian, London entries | 1,048 | -0.041 | -0.4 | 0.9 | 1/3 | 1/4 | -0.094 | -$43k | $171k |
| H0314 | PLACEBO Asian 50% | 198 | +0.132 | 1.4 | 1.7 | 3/3 | 3/4 | +0.108 | +$26k | $12k |
| H0315 | London, New York open entries | 677 | -0.239 | -2.2 | -1.6 | 0/3 | 1/4 | -0.283 | -$162k | $197k |
| H0316 | PLACEBO London 50% | 75 | -0.116 | -0.8 | -0.6 | 0/3 | 1/4 | -0.134 | -$9k | $16k |

Every range reads "nothing" under the rule written first: no OTE row reaches t 2, none beats the mirrored trade, and
the three that are positive (morning, previous day, previous week) have t under 1. The overnight and London ranges
lose. The weekly row's placebo does as well as its OTE levels. With cycle 17 (every leg) this closes the OTE entry as
a stand-alone model on these markets; it remains one entry choice inside the stack grid.

## What cycle 25 starts from
- The stack grid (Mase approved 00:35 UTC; docs/plan_stack_grid_2026-12-03.md). Table `stack` (`stack.py`, D46). Slot
  list, picking statistic, folds, null and pass rule in one commit, audited by the reviewer before any score.

## Cycle 25 (2026-12-03): the stack grid (table `stack`, D46 / D47)
Batch `c25_stack_grid.json`, result `results/c25_stack_grid_result.json`. 864 full stacks scored in one pass (H0317-H1180),
N = 1,278, bar 4.11. Single stacks are counted rows that cannot be pass or keep. Controls: +0.15 R planted on one
narrow stack found (p 0.035); a sign-flipped world did not pass (p 0.18); +0.05 and +0.08 R planted on a broad stack
would both have been found.

**The grid met the rule written first.** Leave-one-year-out, top 5 by training t, equal weight:

| held-out year | R (5 stacks, equal weight) | trades |
|---|---|---|
| 2019 | +177 | 21,684 |
| 2020 | +308 | 8,149 |
| 2021 | +41 | 5,531 |
| 2022 | +351 | 10,626 |
| stitched | +877 (+$877k at $1k risk, drawdown $202k; +652 at twice the costs), day t 1.9 | |

p_net 0.018 (sign flip by calendar date; the null's 95th percentile is +384 R), p_side 0.008. Stable: `brk 15m | tap |
pd | any | swept` is picked in 3 of 4 folds.

**What it picked is the retired H0188.** Every fold's picks are "previous day's low (high) swept first, target the
previous day's high (low)" on 15m or 5m arrays. The candidate (top 5 on all of 2019-22): brk 15m tap, any 15m tap,
brk 5m tap, brk 15m ce, any 15m ce, all with exit `pd` and bias `swept`, +0.13 to +0.14 R a trade, t 2.9 to 3.1.
Four of the five hold 98.6% of H0188's arrays (H0188 = 15m + swept + previous-day target, +0.157 R on 2019-22) and
H0188 made +0.027 R, t 0.7 on 2016-18 (H0226, look 2): fail. Union overlap by trade count is 36% only because the 5m
neighbour adds 18,924 trades, so the 90% rule is not triggered by the letter, but the idea is the same one.

Read across the 864 rows (description only): the exit `pd` (+0.047 R mean across its stacks) and the bias `swept`
(+0.052) carry everything; the entry choice (tap +0.013, ce +0.009, ote +0.004), the array type and the time window
add nothing measurable. 402 of 864 stacks are positive after costs, 51 have t >= 2, the largest t is 3.1.
Stacking did not uncover a hidden edge: the best full stacks are two layers the loop had already found one at a time.

Decision (runner's recommendation, Mase 00:37 UTC "any decision uses your recommendation"): NO look is asked for.
The 2016-18 answer for 4 of the 5 legs is already known (H0226) and Mase's rule is 2023-26 only if 2016-18 holds.
Looks stay at 2 of 5. No second grid (plan). The stacking idea is recorded as tested: it re-finds H0188 and nothing else.

## What cycle 26 starts from
- The one thing that keeps showing up on 2019-22 is "previous day's extreme swept, then trade to the other extreme".
  It failed 2016-18 as H0188. An honest next step is not another slice of it but asking why 2016-18 differs (calm
  years: cycle 18 found no volatility effect on the liq table) or a different data source (order flow, other markets).

## Cycle 26 (2026-12-03): H0188's situation on other markets (table `xmkt`, D48)
Asked by the coordinator under Mase's 00:37 UTC rule: test the one effect the search keeps re-finding (previous day's
low / high taken first, trade back to the other side of the previous day's range) on markets it was never chosen on,
instead of spending a holdout look. Free HistData 1-minute bars, 2016-22, 17 markets. Pass rule committed before any
score (`c26_xmkt.json`, commits 5af996c and 0a7c1a1). No ledger rows: N stays 1,278, bar 4.11, looks 2 of 5.

Code check first: `xmkt.py` on the futures files gives H0203's 27,505 trades and +0.116 R exactly.
Power: the primary row has 188,204 trades on 1,783 dates; an edge of +0.023 R (a fifth of H0203's) would reach t 2.

| row | trades | R after costs | t (by date) | before costs | vs mirrored | 2016-18 | 2019-22 | markets up | years up | $ at $1k | drawdown |
|---|---|---|---|---|---|---|---|---|---|---|---|
| **PRIMARY: 7 FX, gold, silver, WTI, Brent; stop scaled to the market's daily range** | 188,204 | **-0.056** | **-4.8** | +0.024 | 2.0 | -0.047 | -0.062 | 1/11 | 0/7 | -$10.4M | $11.1M |
| the same, literal 0.20% stop | 234,286 | -0.038 | -3.7 | +0.018 | 1.3 | -0.025 | -0.047 | 0/11 | 0/7 | -$8.8M | $9.6M |
| once a day | 13,608 | -0.068 | -3.8 | | 0.1 | -0.055 | -0.077 | 3/11 | 0/7 | -$919k | $979k |
| PLACEBO: the day before the previous day's levels | 89,926 | -0.049 | -3.2 | | 1.8 | -0.042 | -0.053 | 2/11 | 0/7 | -$4.4M | $4.6M |
| 6 foreign stock indices | 83,374 | -0.038 | -2.3 | +0.034 | 1.6 | -0.064 | -0.021 | 1/6 | 1/7 | -$3.1M | $3.7M |
| longs | 88,414 | -0.047 | -3.0 | | 2.1 | -0.030 | -0.060 | 3/11 | 1/7 | -$4.2M | $4.7M |
| shorts | 99,790 | -0.063 | -4.1 | | 1.0 | -0.061 | -0.064 | 0/11 | 0/7 | -$6.2M | $6.6M |
| FX only | 122,731 | -0.057 | -4.1 | | 1.9 | -0.048 | -0.064 | 1/7 | 1/7 | -$7.0M | $8.2M |
| metals only | 34,650 | -0.088 | -3.9 | | 0.0 | -0.071 | -0.102 | 0/2 | 0/7 | -$3.1M | $3.1M |
| energy only | 30,823 | -0.013 | -0.5 | | 1.4 | -0.012 | -0.015 | 0/2 | 3/7 | -$411k | $849k |

**Verdict against the written rule: DOES NOT HOLD.** One of five conditions met (it beats its mirrored trade, t 2.0);
net R is negative with t -4.8, negative in both halves, on 10 of 11 markets, in every year, and at twice the costs.
- Before costs the trade is worth about +0.02 R on these markets (+0.03 R on the foreign indices), against +0.145 R
  before costs on ES / NQ / YM in 2019-22. That is the size the futures showed in 2016-18 (+0.027 R after costs).
  So three independent readings agree (2016-18 futures, 11 non-equity markets, 6 foreign indices): the true size is a
  few hundredths of an R, and 2019-22 on the US index futures was the lucky sample. It does not cover costs anywhere.
- The placebo levels do the same as the previous day's, as on the futures (H0210): the daily level is not the cause.
- Ride of the primary row at $1k risk: 36% of trades win; the account falls in every one of the seven years.
- Limits: HistData is one broker's bid quotes with no volume; costs are a fixed % of price per market (FX 0.008 to
  0.015%, about 0.08 R of the scaled stop). Euro Stoxx was dropped before scoring (files end 2019). No bond market
  (no free 1-minute data). One code fix after the first five rows had printed: the long / short rows paired each trade
  with the wrong mirrors and crashed; the pairing now goes by trade id. The first five rows printed the same numbers
  before and after.

## What cycle 27 starts from
- H0188's family is closed for good: failed 2016-18, failed on 17 other markets. The stack grid's top-5 candidate is
  the same trade, so no look is recommended on it.
- Price and time on ES / NQ / YM is exhausted (1,178 tries). The next cycle needs a new kind of input; proposals are
  with the coordinator (nothing starts before its answer).

## Cycle 27 (2026-12-03): the reaction to a scheduled release as the event (table `news`, D49)
A new kind of input (the release calendar), chosen by the coordinator after cycle 26. Batch `c27_news.json`: 11 written,
10 run, 1 layer skipped (its base loses). N = 1,288, bar 4.11. Exit r_b unless said. Control = coin-flip direction.
Pre-registration commit 71cbfff. Power as written in the batch: about 300 release days, so only an effect of +0.15 R or
more could show at t 2.

| id | event | trades | days | R after costs | t | vs coin flip | mk | yr | 2x costs | $ at $1k | drawdown |
|---|---|---|---|---|---|---|---|---|---|---|---|
| H1181 | release: pre-release hour's range swept and reclaimed, against the sweep | 574 | 237 | -0.024 | -0.3 | -0.6 | 1/3 | 1/4 | -0.047 | -$14k | $37k |
| H1182 | PLACEBO: the same on days with no release | 4,963 | 1,014 | -0.051 | -2.3 | -1.5 | 0/3 | 0/4 | -0.074 | -$255k | $268k |
| H1183 | release: with the first five minutes | 934 | 300 | +0.007 | 0.1 | -0.5 | 1/3 | 2/4 | -0.016 | +$7k | $46k |
| H1184 | PLACEBO: the same on days with no release | 7,988 | 1,032 | -0.046 | -2.3 | -0.8 | 0/3 | 1/4 | -0.069 | -$369k | $420k |
| H1185 | release: first 1m gap of the reaction, entry on its return | 793 | 282 | +0.070 | 1.1 | 1.2 | 3/3 | 3/4 | +0.047 | +$55k | $44k |
| H1186 | PLACEBO: the same on days with no release | 6,960 | 1,031 | +0.006 | 0.3 | 0.7 | 2/3 | 2/4 | -0.017 | +$46k | $168k |
| H1187 | release: with the first five minutes, held 60 minutes | 934 | 300 | +0.040 | 0.5 | 0.0 | 2/3 | 2/4 | +0.017 | +$37k | $49k |
| H1188 | with the first five minutes, CPI / employment / FOMC only | 376 | 124 | -0.024 | -0.3 | -0.2 | 2/3 | 2/4 | -0.047 | -$9k | $33k |
| H1189 | first gap, CPI / employment / FOMC only | 321 | 116 | +0.085 | 0.9 | 1.4 | 3/3 | 2/4 | +0.062 | +$27k | $20k |
| H1190 | first gap, stop beyond the gap's three bars | 793 | 282 | -0.067 | -1.1 | 0.1 | 1/3 | 1/4 | -0.142 | -$53k | $74k |

Against the pass rule written in the batch: NOT met by any type. Release minus placebo: sweep +0.028 R (t 0.4), first
five minutes +0.053 R (t 0.8), first gap +0.063 R (t 0.9). No release row reaches t 2 or beats the coin flip at t 2.
- The gap entry after a release is the only row that leans positive (+0.070 R, all three markets, positive at twice the
  costs), but at t 1.1 on 282 days it is not distinguishable from nothing, and its ICT stop (beyond the gap) loses.
- This batch could only have found a large effect (+0.15 R or more). It shows there is none of that size in the first
  30 minutes after these releases. It cannot rule out a few hundredths of an R.

## What cycle 28 starts from
- The release calendar is closed as a source of a large edge. More release types (ISM, claims) would add days but the
  three events are flat to weakly positive; not recommended.
- Reviewer's proposal after cycle 26 (2026-12-03 01:22 UTC): across cycles 20 to 26 the real events show about +0.02 to
  +0.05 R before costs against costs of 0.04 to 0.08 R at the 0.20% stop. More layers cannot fix that; a smaller cost
  per R can. Test Mase's models (OTE on a range, internal to external liquidity) as 240m / daily swing trades with stops
  of 0.5% or more, held across days, gaps and rolls stated, as new parent-less bases, power line first.
- Order-flow pilot: the Databento cost quote needs the API key, which is only on the laptop (not in the cloud).

## Cycle 28 (2026-12-03): Mase's two models as swing trades, LOW POWER (table `swing`, D51)
Batch `c28_swing.json`: 8 run, 0 pass, 0 kept. N = 1,296, bar 4.12. Pre-registration ec55b1c (first version b8c17d9,
amended before any score from the reviewer's check: limits fill only on a trade a tick through the level, and the
deciding t has one cluster per entry month). New multi-day simulator: stop never under 0.5% of the traded price, held up
to 10 / 30 trading days, a stop gapped through fills at the open, each roll crossed costs one more round trip.
Costs are about 0.01 R a trade here (0.04 to 0.08 R on the 0.20% stop).

| id | event | trades | R after costs | before costs | t (month) | vs mirrored | mk | yr | win % | stop is ours | $ at $1k | drawdown |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| H1191 | OTE 61.8 / 70.5 / 78.6% on 240m and daily legs | 3,628 | -0.109 | -0.100 | -2.5 | -3.0 | 0/3 | 0/4 | 34 | 57% | -$397k | $434k |
| H1192 | PLACEBO 38.2 / 50% | 1,685 | -0.110 | -0.103 | -3.2 | -2.9 | 0/3 | 0/4 | 50 | 15% | -$185k | $200k |
| H1193 | OTE on the previous week's / month's range | 338 | +0.034 | +0.040 | 0.2 | -0.1 | 2/3 | 1/4 | 31 | 9% | +$11k | $59k |
| H1194 | PLACEBO 38.2 / 50% | 155 | +0.096 | +0.099 | 0.8 | 0.9 | 3/3 | 2/4 | 60 | 0% | +$15k | $17k |
| H1195 | internal to external: 240m / daily gap tap, target the swing extreme | 2,582 | -0.032 | -0.021 | -1.0 | -0.6 | 1/3 | 1/4 | 39 | 79% | -$83k | $130k |
| H1196 | PLACEBO made-up gap | 2,229 | -0.000 | +0.011 | 0.0 | -0.3 | 1/3 | 1/4 | 31 | 88% | -$0k | $88k |
| H1197 | external to internal: swing swept and reclaimed, target the nearest gap | 2,468 | -0.125 | -0.113 | -2.7 | -2.6 | 1/3 | 1/4 | 28 | 95% | -$308k | $339k |
| H1198 | PLACEBO made-up level | 2,553 | -0.113 | -0.101 | -1.8 | -2.6 | 0/3 | 1/4 | 28 | 96% | -$288k | $406k |

Against the rule written in the batch: every real row is 'nothing'. No row is positive with a month-clustered t of 2,
none beats its mirrored trade, none beats its placebo by 0.05 R.
- Costs were not what held these models back. With costs down to 0.01 R the OTE leg entry loses 0.10 R BEFORE costs
  and the sweep-and-reclaim loses 0.11 R before costs; the wide stop removed the cost excuse and showed a loss.
- The OTE zone is no better than 38.2 / 50% (-0.109 against -0.110 R), as in cycles 17 and 24.
- The previous week's / month's range row has 338 trades (se 0.155 R): it decides nothing either way.
- "Stop is ours": on the 240m rows most ICT stops are nearer than 0.5%, so the trade tested is mostly our widened stop.
  ICT's own stop on these rows is the day-trade version already tested in cycles 17, 20 to 22.
- OBSERVATION, not a result (seen after the score, so it is selected): the OTE leg entry and the sweep-and-reclaim are
  both FADES of the latest multi-hour move, and both lose to their mirrored trade at t 2.6 to 3.0; the mirrored trades
  of the whole table, scored on r_b, average +0.078 R (day-clustered t 2.5, an upper bound). That is the pattern of
  multi-day continuation (trend) beating reversal in 2019-22. A continuation base would be a NEW counted try with its
  own rule written first and a confirmation on the HistData markets; nothing is claimed here.

## What cycle 29 starts from
- Mase 2026-12-03 01:33 / 01:35 UTC: candle data only (no order flow, dropped for good); test news days the way ICT
  uses them. Batch `proposed_ict_news_days.json` (thread "Test news days the way ICT uses them", PR #180) is next.
- Then, if the reviewer agrees: the continuation observation above as one pre-written base with a cross-market check.

## Cycle 29 (2026-12-03): ICT's news-day rules on the 5m gap entry (table `stack`, D52 / D53)
Mase 01:33 UTC: reread how ICT uses economic calendar days and which ones matter. Batch `c29_ict_news_days.json`, written
by the thread "Test news days the way ICT uses them" (PR #180, rules and quotes in
`docs/ict_news_calendar_rules_2026-12-03.md`); pre-registration f065805. 10 written, 7 run, 3 skipped (A2 and A3 by
`needs`: their base A1 loses and does not beat random levels). N = 1,304, bar 4.12, 0 pass, 0 kept.
The first run was stopped by hand after A1 (the near-copy check took 10 minutes a row); D53 made it fast and resumable
without changing any answer, and the rest ran from 2814cc1.
Base trade: first tap of a 5m fair value gap, zone stop, 2R, flat 16:00. Bases: any time -0.020 R (H0533), morning
+0.003 R (H0537).

| id | ICT rule | trades | days | R after costs | t | its comparison | difference t | mk | yr | $ at $1k | drawdown |
|---|---|---|---|---|---|---|---|---|---|---|---|
| H1199 | A1: morning, a release that session, 30 min after it | 8,509 | 524 | -0.013 | -0.7 | other mornings +0.014 | -1.1 | 1/3 | 2/4 | -$107k | $223k |
| H1200 | A4: no morning release, trade 13:30 to 15:30 | 6,316 | 479 | -0.038 | -2.0 | H1201 | -2.2 | 0/3 | 1/4 | -$238k | $240k |
| H1201 | comparison: morning release, 13:30 to 15:30 | 6,893 | 522 | +0.020 | 1.1 | H1200 | +2.2 | 2/3 | 2/4 | +$137k | $212k |
| H1202 | A5: NFP week, Monday to Wednesday 11:00 | 11,410 | 141 | -0.035 | -1.8 | rest -0.018 | -0.8 | 0/3 | 1/4 | -$394k | $560k |
| H1203 | A5-OFF: NFP week, Wednesday 11:00 to Friday | 10,154 | 145 | -0.022 | -1.1 | rest -0.020 | -0.1 | 0/3 | 1/4 | -$220k | $245k |
| H1204 | A6: the good part of the week by the big report's day | 12,951 | 139 | -0.011 | -0.6 | rest -0.022 | +0.5 | 0/3 | 1/4 | -$141k | $449k |
| H1205 | A6-OFF: Monday / Tuesday ahead of a Wednesday report | 7,679 | 86 | -0.013 | -0.6 | rest -0.021 | +0.3 | 1/3 | 2/4 | -$102k | $253k |
| H1206 | A7: every rule at once | 5,132 | 324 | -0.011 | -0.5 | other mornings +0.007 | -0.7 | 1/3 | 2/4 | -$54k | $149k |

Against the pass rule written in the batch: NO calendar rule is worth following on this entry. No ON row is positive,
none beats its comparison by 0.05 R at t 2, and no OFF row is worse than its comparison.
- Release mornings after the 30-minute wait are not better than other mornings (-0.013 against +0.014 R).
- The one difference that reaches t 2 goes AGAINST the rule: afternoons after a morning with no release lose
  (-0.038 R), afternoons after a release morning do not (+0.020 R), a difference of 0.057 R at t 2.2. One of seven rows
  at t 2.2 is what chance gives; the comparison row is still not positive at twice the costs. Not extended.
- NFP-week and week-position rules: every row within 0.02 R of the rest of the base. They sit on 86 to 145 days, so
  only a difference of about 0.05 R or more could have shown.
- Not run: Part B of the proposal (the 30-minute news range swept and reclaimed, 3 rows, needs a small new table).
  Cycle 27 already traded a pre-release range sweep after the release (nothing); the runner's view is that it is a low
  priority, the next thread may run it.

## What cycle 30 starts from
- Mase 01:35 UTC: candle data only. No order-flow purchase.
- The continuation base (cycle 28's observation), under the reviewer's four conditions (2026-12-03 01:44 UTC): chosen
  after seeing the mirrored rows, so the 2019-22 futures score is description only; the only test is a HistData
  cross-market run with its rule written first; control = same-side random entry in the same month (same stop, target,
  hold), longs and shorts reported separately; month clusters; the entry defined from ICT's own material (displacement
  through a level / continuation after a market structure shift), not as the opposite of an old row.

## Cycle 30 (2026-12-03, part 10): the 2022 Mentorship's own engine preset. Nothing: it makes 8 morning trades
Batch `c30_m2022_engine.json` (D54, table `engine` from `engine_tbl.py`, low power by D45), pre-registered at ea09dfd,
reviewer accepted before the run. Engine at ea09dfd (`ENGINE.txt` later rewritten by the cycle 32 run; `mentorship/` is
identical), 5m bars, ES / NQ / YM, 2019-22, $1k risk, no size cap. Trade files:
`/mnt/project-files/mentorship/runs/bt_m2022_2026-12-03`.
- H1207 M2022 (`am_from_0830`, `pool_tf=15`, `fvg_pick="2022"`, `ob_entry="post_mss"`), AM trades: 8 trades on 8 days,
  -0.60 R a trade, t -1.4, -$4.8k. H1208 M2022X (plus gap-candle stop, no NFP Friday, NFP-week block): 8 trades,
  -0.47 R, t -0.9, -$3.8k. Neither is "worth more work"; the 1m run is not made. N = 1,306.
- The finding is the count. The four switches together leave 8 morning trades in 12 market-years (the defaults make 34,
  which lose 0.73 R a trade, t -4.0), none filled before 09:30 although the window opens at 08:30, and no PM trade at
  all (defaults 42). So the engine cannot currently trade the 2022 model: something else in the chain (the review names
  the open filter, section L.4) blocks the entries the preset is meant to allow. That is an engine question for the
  laptop, not a result about the model. The loop's own chain table (cycle 31) does not depend on it.
- Whole book, description only: defaults 277 trades -0.05 R (t -0.5); m2022 210 trades +0.02 R (t 0.1); m2022x 209
  trades +0.03 R (t 0.2). Almost all of it is the lunch setup (about 200 trades, +0.04 R, t 0.3 in all three), which
  the preset does not touch. Trades with adds: 52 or 53 a book, none among the presets' AM trades (rows are the same
  with and without them); 0 rows dropped for a non-positive risk.
- "vs random" in the ledger for this table means "against the defaults' trades of the same session" (34 AM trades), not
  random levels; the verdict text "not better than random levels" on H1207 / H1208 reads that way.
- Reviewer's note: `stop_mode="fvg_candle"` with `ob_entry="post_mss"` already exists as study rows
  (M2_stop_fvg_candle, E6b, M2.5); only the four-switch combination is new. Their 2019-22 results were not looked up.

## Cycle 32 (2026-12-03, part 10; scored before cycle 31, which waits for the reviewer): the M2022-son engine preset. Nothing, 9 trades
Batch `c32_m2022son_engine.json` (pre-registered 975be2e, low power). H1209: the M2022 preset with `t1_fixed_pts=5`,
`t1_fixed_all`, `no_trade_after_win`, AM trades: 9 trades on 9 days, -0.77 R a trade, t -2.8, -$6.9k, 0 of 3 markets.
Same limit as cycle 30: the engine makes almost no morning trade under these switches, so this says nothing about the
5-point exit. The loop form is chain row A6 (cycle 31). N = 1,307.

## Cycle 31 (2026-12-03, part 10): ICT's 2022 model as one chained event. Nothing; the chain earns about its costs
Batch `c31_chain.json` (D55 / D56, table `chain` from `chain.py`), 12 counted rows, labelled low power before scoring
(the planted control fails on the table: t 2.8 against 4.12), so every row is fail-only and only A2, P2 and G1 had the
300 days to pass anyway. Pre-registration 9c5547c, fixed at 189594f after the reviewer found a fill-before-the-break
look-ahead (about a fifth of fills; nothing had been scored), low-power label e32f22d, reviewer cleared it at 189594f.
ES / NQ / YM 2019-22, ICT's stop (a tick above the swing high), costs $5 a side. N = 1,319.

| row | what | trades | days | net R | t | vs mirrored | gross R | cost R | $ at $1k | DD | p_net |
|---|---|---|---|---|---|---|---|---|---|---|---|
| H1210 A1 | full chain: 15m pool run against the weekly bias, 1m shift, its gap, target past the day's 50%, stop steps, calendar | 348 | 268 | +0.006 | 0.1 | 1.0 | +0.064 | 0.058 | +2.0k | 20.0k | 0.46 |
| H1211 A2 | no bias, no calendar, first side run | 680 | 486 | -0.062 | -0.9 | 0.4 | 0.000 | 0.062 | -42.0k | 62.6k | 0.81 |
| H1212 A3 | bias = previous day's candle | 346 | 262 | +0.075 | 0.7 | 1.9 | +0.132 | 0.056 | +26.0k | 21.6k | 0.23 |
| H1213 A4 | A1, exit at the first pool past 50% of entry-to-draw | 215 | 168 | -0.131 | -0.9 | -0.8 | | | -28.2k | 54.8k | 0.82 |
| H1214 A5 | A1 without the stop steps | 348 | 268 | -0.029 | -0.3 | 0.7 | +0.029 | 0.058 | -10.0k | 32.0k | 0.61 |
| H1215 A6 | A1 with the flat 5-point exit (son's model) | 100 | 82 | -0.196 | -1.6 | -1.0 | | | -19.6k | 28.6k | 0.94 |
| H1216 A7 | A1, target-side pool untouched since midnight | 211 | 166 | -0.084 | -0.7 | 0.3 | | | -17.7k | 34.4k | 0.73 |
| H1217 B1 | 2023 pool order, target the range's other side | 103 | 87 | -0.175 | -1.0 | -0.4 | | | -18.0k | 26.8k | 0.85 |
| H1218 C1 | PM: lunch range run against the bias, target its other side | 199 | 152 | +0.092 | 0.5 | 0.8 | +0.177 | 0.085 | +18.4k | 22.4k | 0.30 |
| H1219 P1 | PLACEBO: made-up level instead of a pool | 161 | 135 | -0.234 | -1.7 | -0.3 | | | -37.6k | 44.1k | 0.96 |
| H1220 P2 | PLACEBO: pool run and gap, no shift required | 532 | 373 | -0.004 | 0.0 | 1.9 | +0.079 | 0.082 | -1.9k | 46.1k | 0.51 |
| H1221 G1 | A2's fills with the plain trade (0.20% stop, 2R) | 693 | 494 | -0.042 | -0.8 | 0.0 | | | -29.4k | 56.7k | 0.77 |

- No row is near t 2, none would be pass or keep. The full chain (A1) makes +0.06 R before costs and pays 0.06 R: flat.
  It wins 27% of the time at a median target of 3.3 R (202 full stops, 45 stepped stops, 65 targets, 36 time exits).
- The chain against its placebos: A1 +0.006 R, no-shift placebo P2 -0.004 R (same gross edge, +0.08 R), made-up level
  P1 -0.23 R (t -1.7, 161 trades; on 83% of P1's rows the real pool was also run that morning on that side, so P1 is
  mostly "the same morning, entered off the wrong level"). So the pool matters a little, the structure shift adds
  nothing measurable, and neither is distinguishable from zero at this sample.
- Bias: with no bias (A2) the gross edge is exactly zero; the weekly stand-in gives +0.06 R gross, the previous day's
  candle +0.13 R gross (t 0.7 net, 1.9 against the mirrored trade). Direction is where whatever edge exists sits, as in
  every earlier table, and it is still inside noise.
- Exits: the stop steps help a little (A1 +0.006 against A5 -0.029, not significant). The 5-point exit (A6) and the
  entry-to-draw exit (A4) are worse. No A1 trade has a stop under 4 ticks, so tiny stops are not driving the costs.
- Power: A1 could have shown +0.21 R a trade at t 2. An edge of the size seen (+0.01 to +0.08 R net) would need
  roughly 10 to 30 times the trades: more markets (the HistData set) rather than more rules.
- Not tested here and still open from the reviews: the old-gap trigger, heavy_day, the PM fast-lunch entry, the
  consolidation-day last hour, the fixed 30-minute opening ranges (2025 Lectures), the two-gap and opposing-array rules.

## Cycles 33-34 (2026-12-03, part 11): ICT's scale-out exit on the OTE 61.8% rows (D57) — nothing
Batches `c33_ote_scaleout.json` (H1222-25) and `c34_oter_scaleout_low_power.json` (H1226-27). Same fills and first stop as
cycles 17 / 24; only the exit changes: quarters off at the -0.5 / -1 / -1.5 / -2 projections, `r_i` stop to mid-leg after
the first partial, `r_j` stop to half risk then entry. Pre-registered 4f3af73, reviewer cleared it before any score.

| row | events | net R | t | vs mirrored | markets | years | $ at $1k | DD | old exit (leg's end) |
|---|---|---|---|---|---|---|---|---|---|
| 15m leg, r_i | 12,595 | -0.059 | -2.9 | -2.3 | 0/3 | 0/4 | -$748k | $887k | -0.084 (H0230) |
| 15m leg, r_j | 12,595 | -0.057 | -2.7 | -2.0 | 0/3 | 0/4 | -$718k | $861k | |
| 60m leg, r_i | 3,841 | -0.012 | -0.4 | -0.8 | 2/3 | 2/4 | -$46k | $106k | -0.069 (H0235) |
| 60m leg, r_j | 3,841 | -0.019 | -0.6 | -0.6 | 1/3 | 2/4 | -$71k | $112k | |
| overnight range, r_i (low power) | 773 | -0.037 | -0.5 | -0.7 | 1/3 | 2/4 | -$29k | $50k | |
| overnight range, r_j (low power) | 773 | -0.040 | -0.6 | -0.6 | 0/3 | 2/4 | -$31k | $51k | |

- No row is positive after costs, so none is "worth building on" or "small". The exit alone does not rescue "buy any
  61.8% pullback of a 3-bar leg".
- The exit is less bad than all out at the leg's end (15m -0.084 to -0.059, 60m -0.069 to -0.012), and before costs
  the 60m row is +0.015 R: the same flat-before-costs picture as every other table.
- Why: 79 to 86% of fills never reach the -0.5 projection (59 to 69% are full stops); only 1 to 6% reach -2. ICT's
  "all 22 trades shown reach at least one partial" is not what a rule-picked leg does.
- The two stop readings do not differ (0.002 to 0.007 R).
- Limits (reviewer): these tables fill a limit on a touch, not a tick through (D46 came later), the moved stop is not
  checked inside the bar that takes a partial, and stops fill at the stop price. All three flatter the rows, and they
  are negative anyway.
- What it means for P1 (`ote_ny`): the exit is not the missing piece. P1 now rests on its level rule (previous day's
  high / low), the 08:30-11:00 fill and the displacement leg. It is still built next, with tick-through fills.

## Cheap counts, no trades (`counts.py`, 2019-22, ES / NQ / YM; full output in `counts_note.md`)
- 2024 "mid-gap trades by 10:00 on 70% of days" (40+ NQ handle gaps): NQ 55% for 40-75 handles, 41% for 75-120, 20%
  over 120. The level the same distance on the other side of the open is reached 49 / 37 / 22%. So the claim is not
  true as a number, and the pull toward mid-gap is 4 to 6 points over a coin flip on NQ and nothing on the three
  markets pooled. Discount gaps fill more than premium gaps (63% against 50% at 40-75), which is the 2019-22 up-drift.
- 2026 pre-market regime flip: no flip. The morning trends on 48% of days after a trending 07:00-09:00 and 45% after
  a ranging one (correlation +0.02; London -0.02; the 05:00-07:00 placebo -0.02). "Rarely three trending sessions":
  47% against 46% on all days.
- 2026 -0.5 projection of the 07:00-09:00 range as the day's high or low: 20% of days within 5 handles, the same as
  -0.3, -0.4, -0.6 and -0.7 (20 to 21%). The level does not stand out.
- 2026 Monday new week opening gap left alone overnight: near edge traded 39% of Mondays against 43% for the level the
  same distance on the other side. Tuesday untouched 27% against 19% (221 days). Nothing on Monday, a hint on Tuesday.
- Decision: the regime label and the -0.5 level are dropped as context columns; the mid-gap table loses most of its
  case (the review's own rule) and moves to the end of the queue.

## Cycles 35-36 (2026-12-03, part 11): ICT's New York OTE as one ordered event, table `ote_ny` (D58) — nothing
Previous day's high / low, a 5m displacement leg, a 61.8% limit filled 08:30-11:00 a tick through, stop beyond the
origin, scale-out at the projections. Pre-registered 5a4e70a (+ 735b10c, the reviewer's bid-bar condition), reviewer
part 4 cleared the builder (1,966 mirrored days, 0 changed) before any score.

Cycle 35, ES / NQ / YM 2019-22, low power (H1228-33):

| row | fills | net R | t | vs mirrored | markets | years | $ at $1k | DD |
|---|---|---|---|---|---|---|---|---|
| the model, scale-out (r_i) | 2,436 | -0.065 | -1.3 | -0.8 | 0/3 | 0/4 | -$159k | $207k |
| same fills, all out at the leg's end (r_a) | 2,436 | -0.087 | -3.0 | -1.4 | 0/3 | 0/4 | -$211k | $216k |
| same fills, stop to half risk (r_j) | 2,436 | -0.049 | -1.0 | -0.7 | 0/3 | 1/4 | -$119k | $188k |
| PLACEBO filled 11:00-13:30 | 1,786 | -0.104 | -1.9 | -0.6 | 0/3 | 1/4 | -$185k | $228k |
| PLACEBO limit at 50% | 2,682 | -0.022 | -0.5 | -1.0 | 1/3 | 1/4 | -$60k | $121k |
| PLACEBO limit at 38.2% | 2,867 | +0.019 | +0.5 | +0.1 | 3/3 | 2/4 | +$56k | $57k |

Cycle 36, AUDUSD EURUSD GBPUSD USDCAD USDJPY WTIUSD 2019-22, one primary row at t 2.0, off the ledger
(`results/c36_ote_ny_xmkt_result.json`). VERDICT: does not hold, none of the five conditions met.

| row | fills | net R | t | vs mirrored | markets | $ at $1k | DD |
|---|---|---|---|---|---|---|---|
| PRIMARY the model (r_i) | 3,976 | -0.152 | -4.4 | -1.2 | 0/6 | -$606k | $624k |
| all out at the leg's end (r_a) | 3,976 | -0.166 | -7.9 | -1.9 | 0/6 | -$661k | $680k |
| stop to half risk (r_j) | 3,976 | -0.149 | -4.3 | -1.3 | 0/6 | -$593k | $620k |
| PLACEBO filled 11:00-13:30 | 2,102 | -0.158 | -4.0 | -0.8 | 0/6 | -$332k | $338k |
| PLACEBO limit at 50% | 4,341 | -0.114 | -3.7 | -1.8 | 0/6 | -$496k | $496k |
| PLACEBO limit at 38.2% | 4,653 | -0.081 | -3.0 | -0.5 | 0/6 | -$378k | $386k |
| FX only | 3,145 | -0.117 | -2.9 | 0.0 | 0/5 | -$368k | $403k |
| form A (level run first) | 2,536 | -0.173 | -3.9 | -1.8 | 0/6 | -$438k | $454k |
| form B (level still the draw) | 1,440 | -0.116 | -2.3 | +0.5 | 1/6 | -$167k | $194k |

- The ordered model loses on all nine markets and every year. On FX and WTI it is -0.036 R before costs and pays
  0.11 R (stops of about 0.09% of price against a spread near 0.01%); it wins 27% of the time. By market: EURUSD
  -0.02, GBPUSD -0.03, USDJPY -0.10, USDCAD -0.19, AUDUSD -0.23, WTI -0.29.
- The placebos are not worse than the model. The shallower the limit the better the row (38.2% > 50% > 61.8% on both
  market sets): the opposite of "62% is the entry". The 08:30-11:00 window is a little better than 11:00-13:30 on the
  futures (-0.065 against -0.104, not significant) and the same on FX.
- Exit: the scale-out is again less bad than all out at the leg's end, and is not the difference between losing and
  winning.
- The bid-bar condition did not come into play (the primary does not hold).
- Count: N 1,331 on the ledger plus 2 off-ledger cross-market primaries (c26, c36).
- Standing after cycles 17, 23, 24, 28, 33-36: every rule-picked form of the OTE entry tested loses after costs
  (any leg, named ranges, swing, ICT's exit, ICT's level + window + order, his own markets). What is NOT tested is the
  leg chosen by eye on his charts (the review's caveat), his wider round-pip stops (P3) and the displacement filter
  (P4; columns `leg_bars`, `body_share` are in the table, unscored). P3 / P4 are layers on a base that loses 0.07 to
  0.15 R: by D23 they are not run.

## What cycle 37 starts from
Queue in the coordinator's order: `/mnt/project-files/memory/scratch/loop_part10/queue.md` (the OTE items are done; next the Charter "level, run, body close" table). The `chain.py` machinery (pools fixed before the window, `run_chain`,
`sim_steps`, `--power`, `--pnet`, the reviewer's mirror tests in `/mnt/project-files/mentorship/loop/review/`) is the
base for the Core Content morning model, the 2025 opening-range preset and the Charter table.

## Cycle 37: ICT's Charter "level, run, body close" entry as one ordered event (table `lrb`, D59, H1234-H1240)
Pre-registered 806c1bc (batch fix 342294f), reviewer part 4 cleared it before scoring (code read, rebuild equal, 886
day mirror tests clean). Not a low-power table (planted t 6.53 at share 0.25). 2019-22, ES + NQ + YM, $ at $1k risk.

| Row | Entries | Net R | t | Gross R | Mean cost | $ | Drawdown |
|---|---|---|---|---|---|---|---|
| H1234 model: level, run, 1m close above the wick CE, next open, ICT exit (r_a) | 5,146 | -0.198 | -6.9 | -0.055 | 0.143 | -$1.02M | $1.02M |
| H1235 same, no abort on a close under the CE (r_i) | 5,146 | -0.183 | -5.9 | -0.041 | 0.143 | -$0.94M | $0.96M |
| H1236 same entries, 0.20% stop, 2R (r_b) | 5,330 | -0.077 | -3.4 | | | -$0.41M | $0.45M |
| H1237 two closes above the CE (r_a) | 5,105 | -0.169 | -6.3 | -0.051 | 0.118 | -$0.86M | $0.87M |
| H1238 limit back at the CE (r_a) | 4,953 | -0.619 | -17.7 | -0.296 | 0.323 | -$3.07M | $3.08M |
| H1239 PLACEBO no level behind the run (r_a) | 6,464 | -0.097 | -3.3 | +0.056 | 0.154 | -$0.63M | $0.64M |
| H1240 PLACEBO level shifted by the mean daily range (r_a) | 586 | -0.085 | -0.9 | | | -$0.05M | $0.08M |

- Every row fails, 0/3 markets and 0/4 years on all but the weak shifted placebo. N = 1,338, bar 4.12, audit ok.
- The level makes it WORSE: the model is 0.10 R below the same run and close with no level behind it (before costs
  -0.055 against +0.056). A run that ends inside a daily / 4h zone or an opening gap keeps going more often than one
  that ends nowhere. Opening-range-gap entries are the worst part (-0.236 net against -0.165 for the other levels).
- The body-close abort costs about 0.015 R on the market entry (r_a against r_i); it does not protect.
- 44% of entries stop out, 75% never reach the first swing high. Costs are 0.14 R a trade because the wick stop is
  tight (median risk 0.04% of price); on the 680 entries with a risk of 0.10% or more the model is still -0.042 R.
- The limit at the CE is the worst form: the fill bar is by definition trading back under the CE, 58% stop out, and
  the risk is half the market entry's, so costs are 0.32 R (reviewer's note: the abort tests the fill bar's own close).
- Reviewer's note: targets fill on a touch while entries need a tick through (slightly kind to the model; it loses anyway).
- Not modelled and NOT run after this result (D23, a base losing more than 0.10 R is not layered): the inversion-gap
  trigger, the three-array defence, cover-costs stop step, adds and re-entries, 15m level sources.
- Count: N 1,338 on the ledger plus 2 off-ledger cross-market primaries (c26, c36).

## Cycle 38: ICT's Core Content index morning model (table `ccam`, D60, H1241-H1246)
FIDELITY UNCHECKED: no dated ICT example exists for this model in our corpus; this is our reading of M6 (limit at the
array edge, not his buy stop or turtle soup) and the result is not a verdict on ICT's model.
Pre-registered ee7ff78; the reviewer held it (touch fills), re-registered e219b75 with fills a tick through, label
d281db4, then scored. 2019-22, ES + NQ + YM, $ at $1k risk, stop 0.20% unless said.

| Row | Entries | Dates | Net R | t | $ | Drawdown |
|---|---|---|---|---|---|---|
| H1241 full model (bias + divergence + first pre-open array), flat 11:00 | 81 | 39 | -0.070 | -0.4 | -$5.7k | $11.5k |
| H1242 full model, flat 10:30 | 79 | 39 | +0.169 | +0.7 | +$13.4k | $9.2k |
| H1243 full model, stop under the session low, flat 11:00 | 51 | 30 | -0.155 | -0.8 | -$7.9k | $11.5k |
| H1244 divergence, any bias, flat 11:00 | 715 | 282 | -0.054 | -1.0 | -$38.6k | $56.2k |
| H1245 PLACEBO no divergence, flat 11:00 | 3,069 | 914 | -0.028 | -0.9 | -$85.1k | $107.9k |
| H1246 bias, any divergence, flat 11:00 | 458 | 228 | -0.021 | -0.3 | -$9.8k | $26.4k |

- Nothing. The full chain happens on 39 dates in four years, too few to say anything (count and sign only; the one
  positive row, flat 10:30, is t 0.7). The divergence row is no better than its placebo (-0.054 against -0.028).
- No row beats its mirrored trade. The -0.087 R mirrored r_b seen before the fix shrank to -0.067 with tick-through
  fills, as the reviewer expected from touch fills.
- N = 1,344 on the ledger plus 2 off-ledger cross-market primaries (c26, c36). Bar 4.12, audit ok.
- From cycle 39 on (coordinator rule D-FIDELITY, 04:01 UTC): every pre-registration of an ICT model rule carries its
  count of ICT's dated examples taken (at least half), from /mnt/project-files/mentorship/fidelity/, or says none exist.

## Cycles 39-40: the `ote_ny` fidelity switches, BLOCKED before scoring (table `ote_ny2`, D61, no ledger rows)
`ote_ny2.py` (2-hour leg end with live limits, no form test, no cap, stop at origin plus half) was built and
pre-registered (aa1c2d4, 6aeea4b). Reviewer part 4 blocked both batches on D-FIDELITY: with the swing test (a matched
fill must come from ICT's pinned leg) noform and nocap each take 7 of his 16 examples (examples 11 and 13 match on
price from another leg), old `ote_ny` 5. Nothing was scored; cycle numbers 39 and 40 are unused. The batches are kept
at /mnt/project-files/mentorship/loop/blocked_c39_c40/ and are NOT in the repo. The leg matching went to "Match our
model to ICT's trades, part 2" (cmsg_01FAHERC1Lsrg2bYtrKuRHmPUZJdBWqCcEomwKQ3sASJhR), which sends a scan that passes.
To re-register: gate 0 on the one tested variant (plant_share at most 0.75, else low_power), the model row also
reported without 2020-05-07 to 2020-06-04, fidelity count with legs printed (swing test in `fidelity_ote_ny2.py`).
By the same rule cycles 35-36 (ordered OTE, 5-6 of 16) and 30-32 (2022 chain, 0 of 3) are "failed fidelity, not
tested" and are not evidence against ICT's models.

## Cycle 41: H0188 by market condition (table `regime`, D62, H1247-H1257), Mase's question of 2026-12-03 03:56 UTC
One-time exception to D40 decided by the coordinator. H0188 = 15m arrays after the previous day's low / high was
taken, target the other side (2019-22 +0.157 R, t 3.56; did not hold on 2016-18: +0.027 R, t 0.7). Each condition
scored in every state on 2019-22; the evidence is the difference to the other state (t_vs_rest), not the state's own
result. Pre-registered 9bd9692, reviewer's additions 7dd09ba, then scored.

| Condition | State | Entries | Net R 2019-22 | t | vs other state (t) | Net R 2016-18 |
|---|---|---|---|---|---|---|
| 2-year yield | rising | 5,773 | +0.175 | 2.9 | +0.4 | +0.027 |
| | falling or flat | 6,663 | +0.141 | 2.2 | -0.4 | +0.028 |
| 200-session average | market above | 10,324 | +0.155 | 3.3 | -0.1 | -0.031 |
| | market below | 2,112 | +0.167 | 1.6 | +0.1 | +0.049 (298 trades) |
| | trade with that side | 5,214 | +0.135 | 2.3 | -0.4 | -0.008 |
| | trade against it | 7,222 | +0.173 | 2.7 | +0.4 | -0.044 |
| Scheduled release | release day | 3,647 | +0.133 | 1.6 | -0.3 | -0.045 |
| | no release | 8,789 | +0.167 | 3.3 | +0.3 | +0.059 |
| ES / NQ / YM divergence | with the trade | 1,356 | +0.119 | 1.6 | -0.5 | +0.036 |
| | none | 8,643 | +0.181 | 3.6 | +1.5 | +0.023 |
| | against the trade | 2,437 | +0.092 | 1.6 | -1.4 | +0.038 |

- No condition separates good H0188 trades from bad ones: every difference is under t 1.5 on 2019-22, and none of the
  conditions explains the weak 2016-18 (rates rising and falling are the same there; SMT states are the same).
- The only split with the same sign in both periods is "no scheduled release" (+0.03 R better in 2019-22, +0.10 R in
  2016-18), far from significant in either. Reported as "2019-22 only, unconfirmed": no rescue candidate, no look asked.
- Rate and bull / bear states are nearly one per year, so those two rows are four data points.
- N = 1,355 on the ledger plus 2 off-ledger cross-market primaries (c26, c36). Bar 4.13. Looks stay 2 of 5.

## What cycle 42 starts from
Wait for the fidelity thread's scan for `ote_ny2` (re-register as above). Otherwise the queue: Charter items 2-5,
continuation base, 2025 2x2, chain follow-ups, 2026 SMC items, 2023 items, news Part B, 2024 mid-gap table
(`/mnt/project-files/memory/scratch/loop_part10/queue.md`). D-FIDELITY applies to every ICT model rule: send the count
of his dated examples taken (/mnt/project-files/mentorship/fidelity/) with the pre-registration, or say none exist.

## Cycles 42 and 43 (D63, 2026-12-03): New York OTE with the leg rule that passes fidelity

Fidelity 8 of 16, fitted (passes by one). Table `ote_ny3`, one variant, pre-registered fe3f494, reviewer go 04:32 UTC.

| Row | Fills | Net R | t | $ at $1k risk | Drawdown |
|---|---|---|---|---|---|
| c42 model, ES NQ YM, 61.8% limit 08:30-11:00, scale-out | 10,216 | -0.078 | -3.30 | -$800k | -$904k |
| the same without 2020-05-07 to 2020-06-04 (not counted) | 9,971 | -0.081 | -3.35 | | |
| all out at the leg's end | 10,216 | -0.085 | -5.97 | -$866k | -$877k |
| placebo filled 11:00-13:30 | 11,211 | -0.070 | -2.97 | -$780k | -$917k |
| placebo 50% | 10,598 | -0.049 | -2.32 | -$515k | -$593k |
| placebo 38.2% | 10,946 | -0.034 | -1.69 | -$367k | -$480k |
| c43 primary, FX + WTI (off ledger) | 19,214 | -0.125 | -7.39 | -$2.40M | -$2.44M |
| c43 placebo 38.2% | 20,767 | -0.076 | -5.64 | -$1.58M | -$1.60M |

Read: 0 passes; N 1,360. The model loses in every market and every year on both sets, is no better than its mirror
(t -2.09), and is WORSE than each placebo: the deeper the limit, the larger the loss (38.2% < 50% < 61.8%), on futures
and on FX + WTI alike. c43 "does not hold" (0 of 5 conditions). The loss is more than costs (futures median cost
0.043 R against -0.078). This is the first OTE rule that passed the fidelity gate, so the mechanical 62% New York OTE,
as far as his 16 examples pin it, is tested and has no edge; what the rule cannot carry is his discretion over which
legs to take (about 870 fills in the 7 example weeks against his 20).

## Cycle 46 (D66): the pre-market range on 08:30 release days. NOT SCORED, failed fidelity

Table `pmr` (`pmr.py`), three entry types, counted against ICT's dated trades before any batch was written
(`runs/fidelity/pmr_gate.py`, entries only, 2022-24, outcome columns dropped; 86 dated trades with a fill time).

| Type | Rule | His trades in scope | Taken, strict price | Taken, loose | 2019-22 entries (release / no release) |
|---|---|---|---|---|---|
| pm | 07:00-08:29 range, release takes a side, 1m close back inside, target the other side | 9 | 0 | 1 | 500 on 207 days / 985 |
| nr | 30-minute range after the release, first side taken is false | 15 | 0 | 2 | 1,625 / 4,009 |
| fade | limit at two projections of the range, 08:50-09:10 | 1 (te58) | 1 (side and minute; no price given) | 1 | 35 on 24 days / 6 |

Read: nothing scored, N stays 1,360. His release-day trades do not fade the release back into the pre-market range:
on 4 of 9 he buys with the move after the range high is taken or the low holds, on 2 he buys well under the range.
The Charter review's proposal 5 is our reading of "the first move is the fake one", not a rule his trades follow.
The two-projection fade matches his one example but happens about 6 release days a year: too rare to prove.
What his 08:30 trades share is the lrb family ("raid, then a later retracement into the gap the displacement
leaves"), which fidelity part 3 holds; a release-day version belongs there, not in a new range table.

## Cycle 47 (D67): the 2023 last-hour model. NOT SCORED, failed fidelity

Table `lasthr` (`lasthr.py`), count `runs/fidelity/lasthr_gate.py` (print in `results/c47_lasthr_fidelity.txt`): entries
only, 2023-01 to 2026-06, no trade simulated. D-FIDELITY (k): same side, within 10 minutes, within 4 ES / 16 NQ points
(of his price, or of the range his fill minute traded when he gives none). (l): above the 95th percentile of 200
same-frequency random rules and above the mirrored rule.

| Type | Rule | Takes of his 5 (first sweep only) | One setup per side | Opposite side in his minutes | Random p95 | Entries a market-day |
|---|---|---|---|---|---|---|
| b | swing low taken 15:15-15:45, shift one tick through, limit at the leg's gap / order block | 0 | 1 | 1 / 2 | 2 / 3 | 0.78 / 1.28 |
| bm | the same setup at the market two bars after the shift | 2 | 3 | 1 / 2 | 3 / 3 | 0.93 / 1.56 |
| moc | no shift by 15:40: toward the day's untouched high / low within 0.25% | 0 | 0 | 0 | 1 / 0 | 0.08 / 0.04 |

Read: nothing scored, N stays 1,386. The best variant takes 3 of 5, which is what a coin-flip rule of the same
frequency reaches, so it is not evidence that the rule is his. What the misses say: (1) side. On E06, CTE-04 and
C26-19 the first pool taken in the window is buy-side and the rule goes short; he is long on all five because the
higher-timeframe draw is above (NWOG CE, the day's high, relative equal highs). A last-hour rule needs the draw as its
side rule first, and no side rule has passed (fidelity thread: 60 tried). (2) His entries are not one pattern: a
15-second gap one minute after the low (E06), an order block two bars into the leg (E08), a wick midpoint 10 minutes
into the run (CTE-04), the window's first minute (C26-19). (3) The limit at the 1m gap almost never fills on his days:
his last-hour legs do not come back.
Reviewer part 6 caught a look-ahead in the first scanner before any score (the gap at the shift bar read the next
bar); fixed by resting every order from the second bar after the shift.

## Cycle 48 (D68): the lunch-range raid into the PM. NOT SCORED, failed fidelity

No table built. `runs/fidelity/lunchraid_gate.py` (bound) and `lunchraid_scan.py` (fitted variant); print in
`results/c48_lunchraid_fidelity.txt`. His 6 dated trades filled 13:30-15:00 away from Fed releases.

| Rule | Raid and close back on his side before his fill | Takes (k) | Mirrored | Random p95 |
|---|---|---|---|---|
| review: range 12:00-13:29, raid from 13:30 | 2 of 6 (N05, CTS-32) | at most 2 | | |
| fitted: range 12:00-12:59, raid from 13:00, enter after the close back | 4 of 6 | 0 | 1 | 2 |
| fitted: the same, enter on the first return to the level from 13:30 | 4 of 6 | 1 (E21) | 1 | 1 |

Read: nothing scored, N stays 1,386. One real observation for the fidelity thread: on E17, E21 and N05 the high / low
of 12:00-12:59 on his side is run in the first minute or two after 13:00, and he trades that side 30 to 70 minutes
later, at prices a simple "return to the level" rule does not find (E17 1.5 points beyond it at 13:55, N05 12 NQ
points inside at 14:10). So the 13:00 run of the first lunch hour may be a SIDE tell for the PM (3 of 6 here, far
too few to judge), not an entry rule. It is untested as a side rule and would count as direction rule 61.

## Cycle 49 (D69): entries at the opening-gap levels. NOT SCORED, failed fidelity

No table built. `runs/fidelity/gaplevel_gate.py`, print in `results/c49_gaplevel_fidelity.txt`. His 6 checkable trades
entered at a new-week or new-day opening gap.

| Rule | Entries a session | Takes (k) | Opposite | Mirrored | Random p95 |
|---|---|---|---|---|---|
| first touch of a live gap in the session, side by where price comes from | 2.9 | 0 of 6 | 0 | 0 | 1 |
| fitted: first touch in each of six session windows | 7.8 | 1 of 6 (E17) | 1 | 1 | 1 |

Read: nothing scored, N stays 1,386. The gap levels are right more often than the trades match (E10 4146.00,
E15 / E17 4087.00, N12 18558.00 are his levels), so the miss is the side and the timing, not the level: he sells a
gap high from above on E10 and buys an NDOG 55 minutes after its first touch on N12.

## What cycles 46 to 49 say together
Four entry models in a row (pre-market range, last hour, lunch raid, gap levels) stopped at the fidelity gate, and
the reason repeats: our rule fires on his days, often at his level, on the wrong side or at the wrong touch. He takes
the side from the higher-timeframe draw. The fidelity thread has now tried 60 side rules and none beats a coin flip
on his 105 calls. Until one does, a new entry table will keep failing the same way, so the loop moves to items that
are already cleared to score.


## Cycle 50 (D70, part 16): the multi-day continuation base on other markets. DOES NOT HOLD

Not offered as an ICT model (no fidelity count); selected after seeing cycle 28's mirrored rows. Table `cont`
(`cont.py`), batch `c50_cont_xmkt.json`, pre-registration d3b21d3 (stamps corrected in cae0554, scored once at
cae0554). Reviewer part 6 cleared the builder first (truncation test on EURUSD, XAUUSD, ES: 0 rows changed).
Event: a 240m / daily candle closes through a live 3-candle swing level with displacement; market entry at the next
candle's first 1m open 02:00-15:30; stop 0.382 of the 20-session mean daily range (0.5% on the futures), 2R, held up
to 10 / 30 sessions. Control = the same side at 5 random minutes of the same market and month. Month clusters.
HistData 2019-22, $ at $1k risk a trade.

| row | trades | net R | t (month) | random same-side control | vs control t | longs / shorts vs control | 2019-20 / 2021-22 | markets | 2x costs | $ at $1k | drawdown |
|---|---|---|---|---|---|---|---|---|---|---|---|
| PRIMARY: 11 FX, metal, energy markets | 6,552 | -0.011 | -0.4 | +0.025 | -1.4 | -0.027 / -0.046 | +0.024 / -0.044 | 4/11 | -0.044 | -$72k | $180k |
| 240m candles only | 5,525 | -0.022 | -0.7 | +0.013 | -1.3 | -0.016 / -0.053 | +0.011 / -0.053 | 5/11 | -0.054 | -$121k | $179k |
| daily candles only | 1,027 | +0.047 | 0.9 | +0.093 | -0.9 | -0.090 / -0.004 | +0.092 / +0.005 | 6/11 | +0.014 | +$48k | $42k |
| plain close, no displacement candle | 2,979 | -0.083 | -2.7 | +0.052 | -4.0 | -0.125 / -0.148 | -0.056 / -0.111 | 2/11 | -0.115 | -$248k | $248k |
| seven foreign stock indices | 2,595 | -0.020 | -0.6 | +0.036 | -1.7 | -0.077 / -0.037 | -0.039 / +0.002 | 4/7 | -0.047 | -$51k | $106k |
| DESCRIPTION ONLY: ES NQ YM | 1,495 | +0.010 | 0.2 | +0.028 | -0.4 | -0.035 / -0.000 | -0.060 / +0.073 | 1/3 | -0.002 | +$16k | $105k |

Against the six-part rule written first: 0 of 6 met, verdict "does not hold". N = 1,386 on the ledger plus 4
off-ledger cross-market primaries. No look follows; nothing is sliced.
- Entering with a displacement close through a swing level is slightly WORSE than entering the same side at a random
  minute of the same month, on every row and for longs and shorts alike. The break itself adds nothing; whatever
  drift there is belongs to the month, not to the entry.
- The random same-side control is positive (+0.013 to +0.093 R) because the side of a month's breaks leans with the
  month's drift, which the control shares. That is what cycle 28's mirrored rows had picked up: fades lost, so their
  mirrors gained, but a rule that waits for the break to enter does not capture it.
- The futures row (+0.010 R, t 0.2, under its control) agrees. The continuation observation is closed.

## Cycle 51 (D71, part 16): ICT's 2025 "price AND time" gate on the 1m / 5m gap entry. Nothing

Batch `c51_price_time.json`, pre-registration e65007d, reviewer part 6 cleared `grade.py` (brute force on 800 rows, 0
disagreements). 5 run, 0 pass, 0 kept. N = 1,391, bar 4.13. Fidelity THIN: no dated 2025 example with a time and a
price; no support from his earlier trades (both keys on 10 of his 35 dated 2023-24 trades, the same as the placebos).
Base trade: first touch of a 1m / 5m fair value gap, 0.20% stop, 2R, flat 16:00 (parents H0007 / H0009). 2019-22.

| id | row | trades | days | R after costs | t | vs rest of parents | mk | yr | 2x costs | $ at $1k | drawdown |
|---|---|---|---|---|---|---|---|---|---|---|---|
| H1289 | PRIMARY: gap on a quadrant line AND touched in a :50-:10 macro | 20,480 | 1,026 | -0.005 | -0.3 | +0.3 | 1/3 | 2/4 | -0.028 | -$99k | $417k |
| H1290 | PLACEBO price: shifted lines, in a macro | 12,173 | 1,015 | -0.028 | -1.7 | -1.3 | 0/3 | 1/4 | -0.051 | -$342k | $531k |
| H1291 | PLACEBO time: quadrant line, :20 to :40 | 20,563 | 1,025 | -0.013 | -0.9 | -0.4 | 1/3 | 1/4 | -0.037 | -$276k | $643k |
| H1292 | price only: quadrant line, outside the macros | 36,904 | 1,030 | -0.011 | -0.9 | -0.3 | 1/3 | 1/4 | -0.035 | -$420k | $1,141k |
| H1293 | time only: common gap, in a macro | 168,686 | 1,034 | -0.010 | -1.6 | -0.6 | 0/3 | 1/4 | -0.033 | -$1,734k | $2,037k |

Against the rule written first: 'nothing'. The both-keys cell is not positive, is no better than the rest of its
parents (t 0.3), and is within 0.02 R of every placebo and single-key cell (0.05 R was required). ICT's claim that
only price-and-time gaps beat 50 / 50 is not seen on this entry: all five cells lose about the same. Not sliced.
Not modelled: carrying an on-grade gap to the next macro, NDOG / NWOG quadrants, the 40-handle break-even.
Counts: `grade.py --power` printed 22,044 rows for the primary and the score shows 20,480. The difference is the 1,564
rows with `pre` = 1 (price already at or inside the gap when it became known), which `gates.py` leaves out of every
score; `--power` did not apply that filter. No row lacked an outcome.

## Cycle 52 (D73 under D72, part 16): direction rules alone at the 09:30 open. Nothing

ICT-concept rules, not ICT models, no fidelity count. Table `side` (`side.py`), batch `c52_side.json`, pre-registration
6a0c8f2; reviewer part 6 cleared the builder (6,891 ES rows rebuilt, 0 differences; 25 days with every price from 09:30
replaced, side unchanged). 8 run, 0 pass, 0 kept. N = 1,399, bar 4.13. D72 rules tried: 8.
One trade a market-day and rule at the 09:30 open, stop 0.5%, no target, flat 15:59. 2019-22, $ at $1k risk.

| id | side rule | trades | days | R after costs | t | vs coin flip | mk | yr | 2x costs | $ at $1k | drawdown |
|---|---|---|---|---|---|---|---|---|---|---|---|
| H1294 | PRIMARY: overnight ran one side of yesterday's range, toward the untaken side | 1,957 | 805 | +0.069 | 1.6 | 1.2 | 3/3 | 2/4 | +0.060 | +$135k | $83k |
| H1295 | PLACEBO: the same on the range of the session before yesterday | 2,366 | 918 | +0.048 | 1.2 | 0.8 | 3/3 | 2/4 | +0.039 | +$114k | $83k |
| H1296 | toward the nearer of yesterday's high / low | 977 | 476 | -0.015 | -0.3 | 0.8 | 1/3 | 2/4 | -0.025 | -$15k | $42k |
| H1297 | London ran one side of Asia, toward the other | 2,351 | 900 | -0.001 | -0.0 | -0.8 | 1/3 | 3/4 | -0.010 | -$2k | $85k |
| H1298 | toward yesterday's 16:14 close (gap fill) | 2,988 | 1,001 | +0.003 | 0.1 | 0.4 | 1/3 | 2/4 | -0.007 | +$8k | $67k |
| H1299 | yesterday's close above the close three sessions before: long | 2,994 | 1,001 | -0.035 | -1.1 | -1.3 | 0/3 | 0/4 | -0.045 | -$106k | $128k |
| H1300 | lower half of the 20-session range: long | 3,000 | 1,001 | +0.006 | 0.2 | 0.7 | 2/3 | 1/4 | -0.004 | +$17k | $75k |
| H1301 | with yesterday's close in the top / bottom quarter of its range | 1,860 | 799 | -0.082 | -2.1 | -1.8 | 0/3 | 1/4 | -0.091 | -$152k | $201k |

Against the rule written first: the primary is 'nothing' (t 1.6, 2 of 4 years, coin-flip t 1.2, only 0.02 R over its
placebo: yesterday's range is no better than the day before's). No lead among rows 3 to 8.
- H1301 at t -2.1 is reported as "the opposite side leads" (fade yesterday's close location). With eight side rules at
  once, one near t 2 is expected by chance about one time in five. Its mirror is selected after the fact; it could only
  be one new counted row tested on 2016-18 with the coordinator's approval. Not sliced.
- None of the cheapest side rules gives a direction for the day at the open.

## Cycle 53 (D74 under D72, part 16): ICT's session windows as long-only drift. Nothing

ICT-concept rules, not ICT models, no fidelity count. Table `sess` (`sess.py`), batch `c53_sess.json`, pre-registration
a4ee989, builder cleared by reviewer part 6. 6 run, 0 pass, 0 kept. N = 1,405, bar 4.13. D72 rules tried: 14.
Long at the window's first bar, stop 0.5%, no target, flat at its last bar; judged against the same long trade over the
same minutes from a random start of the same session. 2019-22, $ at $1k risk.

| id | window (long) | trades | days | R after costs | t | vs random-start control | mk | yr | 2x costs | $ at $1k | drawdown |
|---|---|---|---|---|---|---|---|---|---|---|---|
| H1302 | PRIMARY: London 02:00-05:00 | 3,092 | 1,033 | +0.010 | 0.5 | -0.2 | 3/3 | 2/4 | +0.000 | +$30k | $32k |
| H1303 | Asia 20:00-00:00 | 3,076 | 1,032 | +0.003 | 0.2 | -0.5 | 2/3 | 1/4 | -0.006 | +$9k | $58k |
| H1304 | pre-market 05:00-08:30 | 3,092 | 1,032 | +0.003 | 0.2 | +0.3 | 2/3 | 2/4 | -0.006 | +$9k | $57k |
| H1305 | New York morning 09:30-12:00 | 3,097 | 1,033 | +0.014 | 0.5 | +0.2 | 3/3 | 3/4 | +0.005 | +$44k | $52k |
| H1306 | lunch 12:00-13:30 | 3,000 | 1,001 | -0.017 | -1.0 | -0.9 | 0/3 | 2/4 | -0.026 | -$51k | $72k |
| H1307 | afternoon 13:30-16:00 | 3,000 | 1,001 | +0.005 | 0.2 | -0.3 | 1/3 | 2/4 | -0.004 | +$15k | $63k |

Against the rule written first: 'nothing' for the primary and no lead. No window differs from a random window of the
same length (all within t 1), so the index drift of 2019-22 is not concentrated in any of his sessions.
Two notes from the reviewer: the control window can overlap the real one, which makes the comparison slightly
conservative; with a 0.5% stop and about 0.01 R of costs, R here is close to the window's raw return over 0.5%.

## Cycle 54 (D75, under D72): the Asian-range raid on 11 HistData FX / metal / energy markets: nothing

ICT-concept rules, not ICT models, no fidelity count. Pre-registration 06d5859 (stamp corrected in 644b44b), scored once
at 644b44b. Print `results/c54_fxside_print.txt`, json `results/c54_fxside_result.json`. Off the ledger: off-ledger rows
4 to 8, D72 rules tried 18, ledger N stays 1,405, bar 4.13, 0 passes, looks 2 of 5.

| row | trades | net R | t (by date) | coin flip | t vs coin | markets + | years + | $ at $1k risk | drawdown |
|---|---|---|---|---|---|---|---|---|---|
| PRIMARY fade the first London run of the Asian high / low, flat 11:59 | 3,774 | -0.046 | -1.99 | -0.036 | -0.37 | 1/11 | 1/4 | -$172k | $234k |
| placebo, same-width range centred on the midnight open | 5,532 | +0.013 | +0.62 | -0.009 | +0.90 | 4/11 | 2/4 | +$72k | $134k |
| London ran one side only: other side at 05:00, flat 11:59 | 8,360 | -0.021 | -1.15 | -0.008 | -0.66 | 3/11 | 1/4 | -$175k | $310k |
| the same at 08:30, flat 15:59 | 8,361 | -0.036 | -1.89 | -0.012 | -1.21 | 0/11 | 0/4 | -$299k | $354k |

Read: none of the six conditions is met. The fade is no better than a coin flip at the same entries (difference
-0.010 R, t -0.37); most of its loss is the 0.031 R cost, and its placebo did better than it. No row reaches t -2,
so there is no "opposite side leads" report either, and the difference to the coin flip says the break of Asia does
not continue reliably. No lead, no slicing. In the markets the concept comes from, which side of the Asian range
London runs first carries no usable direction for the rest of the morning or the New York session in 2019-22.
Reviewer's line: the builder skips sessions with under half the market's usual bar count (20 of 1,121 on EURUSD);
that is known only after the session, but it does not depend on price.
Left out on purpose: yesterday's-range side rules (cycle 26, D48, already failed them on these markets).

## Cycle 55 (D76, under D72): the weekly draw on 11 HistData FX / metal / energy markets: nothing

ICT-concept rules, not ICT models, no fidelity count. Pre-registration and score at cdde580, scored once. Print
`results/c55_wkdraw_print.txt`, json `results/c55_wkdraw_result.json`. Off the ledger: off-ledger rows 8 to 11, D72
rules tried 20, ledger N stays 1,405, bar 4.13, 0 passes, looks 2 of 5.

| row | trades | net R | t (by week) | coin flip | t vs coin | markets + | years + | $ at $1k risk | drawdown |
|---|---|---|---|---|---|---|---|---|---|
| PRIMARY one side of last week's range run by Tuesday's close: other side from Wed 02:00 to Friday | 1,444 | +0.007 | +0.17 | -0.004 | +0.27 | 6/11 | 2/4 | +$10k | $64k |
| placebo, the week before last's levels | 1,692 | +0.014 | +0.35 | +0.001 | +0.30 | 7/11 | 2/4 | +$24k | $83k |
| the same read at Monday's close, from Tue 02:00 | 1,025 | -0.015 | -0.31 | -0.028 | +0.21 | 6/11 | 1/4 | -$16k | $51k |

Read: flat. None of the six conditions is met, the placebo is as good as the rule, and no row is near t 2 either
way, so neither "the untaken side is the draw" nor its opposite shows over 206 weeks. The test could see +0.08 R.
Financing was not modelled and would only lower these. Reviewer's line: whether the entry session is "usable"
(at least half the usual bars) is known only after that session; it does not depend on price.

What cycles 52 to 55 say together: 20 ICT-concept direction rules (yesterday's range, the Asian range, the opening
range gap, daily order flow, premium / discount, session windows, the weekly range), on the futures and on 11 other
markets, intraday and multi-day, are all inside noise against a coin flip at the same entries. Which side of an ICT
range was run first does not by itself say where price goes next in 2019-22.

## Cycle 56 (D77, under D72): fade yesterday's close location, tested on 2016-18: does not hold (look 3 of 5)

ICT-concept rule, not an ICT model, no fidelity count. Selected after seeing H1301 (t -2.11, one of eight rows).
Pre-registration 4acc685, scored once there. Print `results/c56_closefade_print.txt`. Ledger rows H1308-H1310,
N 1,407, bar 4.13, 0 passes, looks 3 of 5 (2023-26 untouched), D72 rules tried 22. `audit.py --recompute 3`: ok.

| row | period | trades | net R | t (by day) | vs coin flip t | markets + | years + | $ at $1k risk | drawdown |
|---|---|---|---|---|---|---|---|---|---|
| H1308 fade the close location (selected, description) | 2019-22 | 1,860 | +0.062 | +1.32 | +0.95 | 3/3 | 2/4 | +$116k | $65k |
| H1309 placebo, the session before yesterday | 2019-22 | 1,849 | -0.028 | -0.64 | -1.18 | 0/3 | 1/4 | -$52k | $91k |
| H1310 THE TEST: fade the close location | 2016-18 | 1,232 | -0.037 | -0.94 | -0.78 | 1/3 | 1/3 | -$45k | $71k |
| placebo (no ledger row) | 2016-18 | 1,241 | -0.009 | -0.21 | -0.55 | 1/3 | 2/3 | | |

Read: none of the seven conditions is met on 2016-18; the sign flips. H1301's t -2.1 was the one-in-three chance row
its batch warned of. pd_close is retired in BOTH directions. No slicing was done.

## Cycle 57 (D78, under D72): higher-timeframe order flow as a 12-month trend sign, 11 HistData markets: nothing

ICT-concept rule, not an ICT model, no fidelity count. Pre-registered at 5c64520, reviewer part 7 said go, scored once.
One trade a market-week 2019-22: side = sign of the trailing 252-session return, Monday 02:00 to Friday 15:59, stop
2.0 x the 20-session mean daily range (median 1.93% of price), no target. Month clusters (48). $ at $1k risk a trade.

| row | trades | net R | t | coin flip | t vs coin | markets + | groups + | years + | 2x costs | $ at $1k | weekly DD |
|---|---|---|---|---|---|---|---|---|---|---|---|
| PRIMARY tr12 | 2,260 | +0.003 | +0.11 | -0.015 | +0.56 | 7/11 | 1/3 | 3/4 | -0.003 | +$6k | $30k |
| placebo: 12-month sign a year old | 2,260 | -0.035 | -1.30 | +0.007 | -1.46 | 2/11 | 0/3 | 1/4 | -0.042 | -$80k | $108k |
| tr6 | 2,260 | -0.004 | -0.17 | +0.004 | -0.31 | 5/11 | 1/3 | 2/4 | -0.010 | -$8k | $49k |
| tr3 | 2,259 | -0.021 | -0.90 | -0.006 | -0.53 | 4/11 | 0/3 | 1/4 | -0.027 | -$46k | $67k |

Verdict (primary): NOTHING. Two of six conditions met (3 of 4 years; 0.038 R better than the placebo). Of the batch's
two other classes neither applies: t 0.11 is under 1.0, so it is not "in line with the published effect"; no row is at
t -2, so no "opposite side leads". By year: 2019 +0.012, 2020 +0.030, 2021 -0.044, 2022 +0.013. By group: fx +0.010,
metal -0.001, energy -0.021. 15% of trades stopped. Carry was not modelled and would not change a flat result's class.
Read: as said before the score, four years on 11 markets cannot prove an effect of the published size (t 2 needed a
Sharpe near 1.0); what the score adds is that the point estimate itself is flat (about +0.03 R a year a market), and
the faster signs are no better. Not retired as false, but not provable or tradeable on this data.
Disclosure: the "usable session" test on the entry session (half the median bar count, median over the whole sample)
is only known after that session ends. No slicing was done. No 2017-18 read.
Counts: off-ledger rows 11 -> 15, D72 rules tried 22 -> 25, ledger N unchanged at 1,407, looks 3 of 5.

## Cycle 58 (D79, under D72): intraday momentum into the last half hour, ES / NQ / YM: nothing; the family is closed

ICT-concept rule, not an ICT model, no fidelity count. Pre-registered at 7c58ebf, wording fix e4981b9 (the table spans
2018-12-04 to 2022-12-30; only 2019-22 is scored), reviewer part 7 said go, scored once. Side = sign of yesterday's
15:59 close to today's 09:59 close; trade 15:30 to 15:59, stop 0.20%, no target (r_a). Day clusters (973).

| row | trades | net R | t | t vs coin | markets + | years + | 2x costs | $ at $1k | DD |
|---|---|---|---|---|---|---|---|---|---|
| H1311 PRIMARY im_last | 2,905 | -0.054 | -1.86 | -2.03 | 0/3 | 0/4 | -0.077 | -$156k | $204k |
| H1312 placebo: same side 13:30-13:59 | 2,905 | +0.019 | +0.91 | +0.05 | 2/3 | 2/4 | -0.004 | +$55k | $61k |

The six conditions for "small" (primary): NOT MET net R above zero at t 2; NOT MET beats the coin flip at t 2; NOT MET
positive at twice the costs; NOT MET 3 of 3 markets; NOT MET 3 of 4 years; NOT MET 0.05 R over the placebo. NOTHING.
"The opposite side leads" does not apply (it needs t at or below -2 and the primary is at -1.86); the mirror would be
about +0.008 R after costs anyway (the loss is 0.031 R before costs and 0.023 R of costs), so there is nothing to
fade. The placebo meets none of the lead conditions. As the batch said, the last-hour / last-half-hour continuation
family (H0175, H1311) is CLOSED: no third form. The published effect (about +0.10 R here) is not in ES / NQ / YM
2019-22; the sign is the other way in all four years.
No slicing. No 2016-18 look. Counts: N 1,409 (ends H1312), bar 4.14, off-ledger rows 15, D72 rules tried 26, looks 3 of 5.

## Cycle 59 (D81, track D72): SMT at five-session liquidity as a three-day swing, ES / NQ / YM: nothing; SMT closed

ICT-concept rule, not an ICT model, no fidelity count. Pre-registered at 9076bc0, reviewer part 7 said go, scored once
(`cycle.py`, then `hsmt.py decide`). At the 15:59 close one or two of the three indices have taken their five-session
low (high) and none the other side: long (short) all three from 16:00 for three trading days, stop one 20-session
mean range, no target. Cost 0.004 R. Week clusters decide; the month-clustered t is beside it.

| row | trades | dates | net R | week t | month t | vs coin (t) | long n / R | short n / R | markets + | years + | $ at $1k | DD |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| H1313 PRIMARY smt_d | 959 | 320 | -0.128 | -2.32 | -2.82 | -0.061 (-0.81) | 326 / -0.011 | 633 / -0.189 | 0/3 | 0/4 | -$123k | $128k |
| H1314 placebo conf_d (no divergence) | 983 | 328 | -0.006 | -0.10 | -0.10 | -0.039 (-0.55) | 386 / -0.012 | 597 / -0.001 | 1/3 | 1/4 | -$6k | $52k |

The six conditions (primary): all NOT MET. NOTHING. "The opposite side leads" does not apply: the t is under -2
(-2.32 on the lower of the two clusterings) but it does not lose to its own coin flip at t -2 (-0.81), and both are
needed. Description only: the loss is on the short side (a divergence at a five-session high, shorted for three days,
in four years in which the indices mostly rose); the long side is flat. SMT as an entry or side rule is CLOSED on
these markets (layer, intraday event, multi-day swing).
Disclosure: 19 of 667 signal dates are not traded because the exit date three sessions later has no 15:59 bar or lies
past the data, which is known only later: 18 are early closes / holidays on the calendar (the sessions three days
before Martin Luther King Day, Presidents' Day, 3 July, Labor Day, Thanksgiving week, Christmas Eve) and 1 is the end
of the data (2022-12-28). Thursday and Friday entries run into the next week, so week clusters overlap a little.
No slicing. No 2016-18 look. Counts: N 1,411 (ends H1314), bar 4.14, off-ledger rows 15 + 4 FX-lane registry rows,
D72 rules tried 27 (+ 4 on the FX lane), looks 3 of 5.

## Cycle 60 (D82, track execution, 2026-12-03): the 15m array touch held to the close: nothing

Batch `c60_wide.json` pre-registered at 5d980b6, reviewer part 7's go 06:59 UTC, scored once. Table `wide` (`wide.py`):
the array table's 15m fvg / ifvg / breaker touches of 2019-22 with a 0.50% stop, no target, flat 15:59. Print:
`results/c60_wide_print.txt`. $ at $1k risk after costs.

| row | trades | net R | t | vs time-matched random | vs random | 2x costs | markets | years | $ | drawdown |
|---|---|---|---|---|---|---|---|---|---|---|
| H1315 PRIMARY H0100's filter | 62,165 | +0.006 | 0.51 | 1.69 | 2.53 | -0.003 | 3/3 | 3/4 | 390,963 | 341,307 |
| H1316 H0113's filter (dollar) | 37,949 | +0.001 | 0.07 | 1.11 | 1.75 | -0.008 | 2/3 | 2/4 | 36,111 | 400,991 |
| H1317 tall arrays | 16,252 | +0.020 | 0.99 | 1.08 | 1.87 | +0.011 | 3/3 | 4/4 | 331,244 | 162,372 |

Verdict: NOTHING on all three (net t against zero 0.5, 0.1, 1.0; the bar is 4.14, "small" needed 2.0; none beats the
time-matched random levels at t 2). Holding the 15m array touch to the close is closed.

What it shows (description): the edge does not grow with the hold. On the primary's rows the held trade makes +0.77 bp
of price before costs and +0.31 bp after; the parent's short trade (0.20% stop, 2R) made +0.78 bp before and +0.32 bp
after on the same rows. The wider stop only made the R unit bigger (cost 0.009 R instead of 0.023 R); the basis points
are the same, with more variance. With the dollar filter the held trade is worse than the short one (+0.50 against
+1.02 bp before costs); tall arrays are a little better (+1.47 against +1.14 bp) but t 1.0.

Selection warning (reviewer): the three filters were chosen on these same 2019-22 rows by r_b, and r_a is correlated with
r_b on the same touches (0.47 / 0.46 / 0.41), so even these small positive figures are biased upward. With no filter,
all 71,571 15m promoted touches held to the close make +0.24 bp before costs and -0.22 bp after (t -0.38). The random
levels lose at this hold (t -3.3 as arrays), which is why "vs random" reads 2.5 on a row that is flat against zero.

Count: N 1,414 (ends H1317), shared 1,433, bar 4.14, looks 3 of 5. audit --recompute 3: ok.

What cycle 61 starts from: the H0100 family carries about 0.8 bp a trade before costs at any intraday hold, under 2x
costs. Left on the execution track, each needing its own pre-registration: an overnight / multi-day hold of the same
touch, and limit-entry cost savings (the cost model has none). Neither has a reason to expect more than 0.8 bp.

## Cycle 61 (D84, 2026-12-03): power screen for the confirmatory track on ES / NQ / YM; nothing built or scored

`fut_power.py` (print in `results/c61_fut_power.csv`): counts, the spread of each holding window and our cost only; no
mean or sign of any rule. The three indices count as one bet a date. Power is for t 2 on 2019-22 at the published size.

| candidate | dates | se (bp) | 80% power needs (net bp) | published (bp) | power | at half the size |
|---|---|---|---|---|---|---|
| 1 close in the low fifth of the day's range: long to the next close | 168 | 8.9 | 25 | 35 | 97% | 47% |
| 2 close in the high fifth: short to the next close | 289 | 6.0 | 17 | 13 | 53% | 16% |
| 3 pre-FOMC drift, 14:00 to 13:59 | 31 | 13.2 | 38 | 40 | 84% | 30% |
| 4 FOMC cycle even weeks | 95 | 19.2 | 55 | 30 | 32% | 11% |
| 5 every day long (scale only) | 993 | 3.3 | 9 | 3 | 11% | 5% |

Candidate 1 is the only one with a live prior that reaches 80% (candidate 3 does on paper, but Kurov, Wolfe and Gilbert
2021 report the drift gone after 2015). Its size comes from a secondary summary of Pagonidis 2013 and is from 1990s-2013
ETFs, so half the size (47% power) is as likely. It is the same family as the retired pd_close (H1301, H1310: yesterday's
close location traded 09:30 to 15:59 only); this form is entered at the close and holds the night. The reviewer rules
whether it may be pre-registered as confirmatory rule 1 of 5. Overnight drift, turn of month and intraday momentum are
not listed: already read (known-edges check, cycle 58).

### Cycle 61 result (confirmatory rule 1 of 5): the low close, NOT confirmed

Batch `c61_ibs.json` pre-registered at e0efdc1, reviewer part 7's go 07:08 UTC, scored once (cycle.py, then
`ibs.py decide`). Print `results/c61_ibs_print.txt`. $ at $1k risk after costs; 1 R is about 126 bp of price.

| row | trades | dates | net R | bp | t | long on the other dates | difference t | 2x costs | markets | years | $ | drawdown | overnight half | rest |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| H1318 low close (IBS < 0.20), long to the next close | 474 | 158 | +0.010 | +1.2 | 0.16 | +0.024 | -0.21 | +0.005 | 1/3 | 1/4 | 4,552 | 30,291 | -0.023 | +0.037 |
| H1319 PLACEBO mid-range close | 513 | 171 | +0.005 | +0.6 | 0.10 | +0.025 | -0.33 | +0.000 | 2/3 | 2/4 | 2,764 | 20,279 | +0.019 | -0.008 |

Rule: t at least 2 against zero NO (0.16); t at least 2 against long on the other dates NO (-0.21, the low-close dates
did worse than the other dates); positive at twice the costs yes; overnight half positive NO (-0.023 R before costs).
NOT CONFIRMED. The rule is closed: no other threshold, side or hold is tried. The published +35 bp (unverified, ETFs
to 2013) is not here: +1.2 bp against the 15.6 bp that t 2 needed, with 99% power at the published size.

Disclosure: a "full date" needs the 15:50 and 15:59 bars and 380 session bars, known ten minutes after the signal is
read; that is the regular-session calendar. Of 1,033 ES trading days with a 09:30 bar in 2019-22, 993 are in the table
(40 removed: early closes, short or broken sessions on any of the three markets, and the last date, which has no exit).

Count: N 1,416 (ends H1319), shared 1,435, bar 4.14, looks 3 of 5, confirmatory budget 1 of 5 used. audit ok.

## Cycle 62 (D86, 2026-12-03): free index history for 2010-15, the CFD equivalence gate (FAILED), the longer power screen

Coordinator's ruling D85 (07:10 UTC): D83 extends to this lane. It may choose on 2010-15 (free HistData index CFDs) plus
2019-22; 2016-18 and 2023-26 stay sealed; looks unchanged. Reviewer part 8's conditions: clock and bar counts first, an
equivalence gate with its tolerance pushed before the comparison, 2010-15 scored alone, costs 2x the futures model in bp
with 3x printed, loaders refuse the sealed years.

**Data** (`fut_data_long.py`; `/mnt/project-files/mentorship/data/histdata_index_2010_15/`, `overlap/` = 2019-22 for
comparison only). SPXUSD (S&P 500), NSXUSD (Nasdaq 100), UDXUSD (the dollar index: HistData has NO Dow series, so two
index markets), 2010-11-14 to 2015-12-31. Bid quotes, no volume.
- Clock = New York local time: the daily break ends at 18:00 in winter and in summer of every year; the largest 1m
  ranges sit at 09:30 and 10:00 in both halves; 1m returns correlate 0.79 / 0.85 with ES / NQ at lag 0 and 0.00-0.02 a
  minute either side.
- Bars a year 2011-15: SPXUSD 278k, 252k, 230k, 233k, 281k; NSXUSD 315k-335k. SPXUSD is sparse: median regular-session
  bars 381, 358, 356, 370, 388 of 390 and 15, 25, 28, 24, 8 weekdays under 300 bars. NSXUSD: 390, and 7-10 such days.
- Against the futures on 2019-22: 98.5% / 99.0% of regular-session minutes shared; close-to-close return correlation
  0.9993 / 0.9981; the close sits on the same side of the low fifth of the day's range on 98.7% / 99.2% of days; 15m
  candle colour equal on 94.4% / 95.9% of bars.
- Found on the way: our fixed-roll futures file is BACK-ADJUSTED. ES on 2019-01-02 reads 3,286 against about 2,510
  traded (CFD / future 0.76 to 0.84 over 2019-22). Ranges in points match (ratio 1.22 x 0.81 = 0.99), but every
  "0.20% stop" in the ledger was 0.20% of the adjusted price, about 0.25% of the traded price in 2019-22.
- No NFP / CPI calendar before 2016: bls.gov refuses this container (403) and ALFRED's connection fails; not worked
  around. Scheduled FOMC decision dates 2010-15 (48) are in `data/mentorship/fomc_dates_2010_2015.csv`, parsed from the
  Fed's fomchistorical pages.

**Cost arithmetic, written before the gate** (stored 2019-22 rows only). H0100 before costs: ES +0.0435 R (0.87 bp of
the adjusted price), NQ +0.0337 R; cost 0.0228 / 0.0173 R. At 2x costs the net is -0.002 / -0.001 R if the gross
repeats exactly, at 3x -0.025 / -0.018; t 2 would need 1.4 to 1.5 times the 2019-22 gross (power about 2%). So no net
edge test of the H0100 family was possible on 2010-15 whatever the gate said. The coordinator allowed a "signal check"
(before costs, base query H0065, not an edge) and one frozen H0188 check, both behind the gate.

**Equivalence gate** (`cfd_gate.py`; tolerance at 2d1072d, A3b / A5 at 5cd9759, pre rows left out at c921ee3, all pushed
before the first run; run once on each table at 1cf5f5f; prints `results/c62_cfd_gate_print.txt`,
`c62_cfd_gate_thin_print.txt`). `events.build` unchanged with only the bars swapped, 2019-01-10 to 2022-12-30, ES
against SPXUSD and NQ against NSXUSD, before costs.

| line | tolerance | futures | CFD | result |
|---|---|---|---|---|
| A1 base rows, CFD / futures | 0.80 to 1.25 | 22,510 / 24,663 | 1.120 / 1.068 | pass |
| A2 same touch within 5 min, both ways | at least 50% | | ES 79.9% / 72.7%, NQ 83.7% / 79.3% | pass |
| A3 H0100 query r_b, ES + NQ | within 0.015 R | +0.0406 | +0.0244 (ES +0.0187, NQ +0.0298) | FAIL (-0.0162) |
| A3b base query r_b, ES + NQ | within 0.015 R | +0.0316 | +0.0163 (ES +0.0136, NQ +0.0189) | FAIL (-0.0153) |
| A4 random-level control (printed) | | -0.0185 | -0.0321 | |
| B1 H0188 rows with a target | 0.80 to 1.25 | 7,846 | 0.900 | pass |
| B2 H0188 r_l | within 0.04 R | +0.1507 | +0.1025 | FAIL (-0.048) |
| A5 the same with SPXUSD thinned to its 2012-13 pattern | all of the above | | A1 ES 1.286, A3 -0.0162, A3b -0.0152, B2 -0.049 | FAIL |

The gate FAILED, narrowly, and the tolerance was fixed first: no array rule is scored on 2010-15 CFD bars. The H0065
signal check and the frozen H0188 check were NOT run and no 2010-15 array table was built. No second gate is asked for.
What the gate shows on its own: on the same four years the bid-quote CFD gives the 15m arrays about half the futures
gross (ES a third), while real minus random level is unchanged (+0.050 R futures, +0.048 R CFD): real and control both
sit about 0.014 R (0.3 bp) lower. Part of the futures "gross" of a touch is how a limit fills on trade prints against
bid quotes, not the array. That is a second reason the H0100 family's 0.8 bp is not an edge after costs.

**Power screen on the longer period** (`fut_power2.py`, e86c9fe; `results/c62_fut_power2.csv`): counts, window rms, cost
and the published size only. One bet a date (SPXUSD + NSXUSD mean in 2010-15, ES / NQ / YM in 2019-22); cost 0.46 bp
for 2019-22, 0.92 bp for 2010-15.

| candidate | dates 2010-15 + 2019-22 | se (bp) | published (bp, unverified) | power | at half the size | 2019-22 alone |
|---|---|---|---|---|---|---|
| 1 pre-FOMC drift, 13:59 to 13:59 | 41 + 31 | 8.1 | 40 | 100% | 65% | 84% |
| 2 FOMC-cycle even weeks | 124 + 95 | 14.1 | 30 | 53% | 16% | 28% |
| 3 turn of the month (last session + first three) | 61 + 47 | 18.7 | 50 | 74% | 24% | 43% |
| 4 pre-holiday session | 45 + 36 | 7.9 | 30 | 96% | 42% | 82% |
| 5 every day long (scale only) | 1,291 + 1,005 | 2.2 | 3 | 16% | 5% | 10% |

Reviewer part 8 (07:27 UTC): the pre-FOMC drift is not retired (cycles 27 and 29 and news_big are other families) and
may be confirmatory rule 2 of 5, but NOT pooled: 2010-15 lies inside the published samples (a replication), and the
published size for all scheduled dates there is nearer 20 bp than 40. Primary = 2019-22 alone on the futures. The
pre-holiday 30 bp comes from pre-1990 samples and is not preferred.

### Cycle 62 result (confirmatory rule 2 of 5): the pre-FOMC drift, NOT confirmed

Batch `c62_prefomc.json` pre-registered at de663e3 (text corrected at c84a952 on the reviewer's ruling: true time, power
in bp of the traded price), reviewer part 8's go 07:36 UTC, scored once (cycle.py, then `prefomc.py decide`, one command
line). Print `results/c62_prefomc_print.txt`. $ at $1k risk after costs; 1 R is about 107 bp of the adjusted futures
price = about 134 bp of the traded price.

The 2010-15 leg was dropped before anything was built: the window gate (`prefomc.py wgate`, tolerance at f8db370:
correlation at least 0.98, mean CFD minus futures within 0.0075 R and 1.0 bp, all pairs pooled) gave correlation 0.9815
and -1.14 bp on the 2019-22 CFD bars, and 0.9574 and -1.38 bp with SPXUSD thinned: FAIL
(`results/c62_prefomc_wgate_print.txt`). So the rule had three conditions, on 2019-22 futures alone.

| row | trades | dates | net R | bp (adjusted price) | t | same hold on the other dates | difference t | 2x costs | markets | years | $ | drawdown | with no stop, before costs |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| H1320 long 14:00 the session before a scheduled decision to 12:25 on the day | 93 | 31 | +0.141 | +15.1 | 1.46 | +0.029 | 1.13 | +0.136 | 3/3 | 3/4 | 13,105 | 5,530 | +0.174 |
| H1321 PLACEBO the same hold ending five sessions earlier | 93 | 31 | +0.171 | +18.9 | 1.73 | +0.028 | 1.41 | +0.166 | 3/3 | 4/4 | 15,899 | 4,988 | +0.275 |

Rule: t at least 2 against zero NO (1.46); t at least 2 against the same hold on the other dates NO (1.13); positive at
twice the costs yes. NOT CONFIRMED. The placebo five sessions earlier did at least as well (+0.171 R, t 1.73), so the
+0.141 R is not specific to decision days: both are the size of a good draw from 31 dates in a rising market (the hold
on all other dates made +0.029 R). The rule is closed: no other window, exit time, side or date subset is tried, and no
2016-18 look is asked for. About 19 bp of the traded price against the 26 bp that t 2 needed, with about 86% power at
the published upper bound of 40 bp. Reviewer's reading, added after the score: about 19 bp of the traded price is half the
published size, where this test had about a third power, so the result does not show the drift is absent; it is closed
here by the rule written first.

Disclosure: 8 of 1,006 pairs of consecutive sessions were dropped for a missing 14:00-15:59 entry bar or 09:30-12:25
exit bar on any of the three markets (early closes the day before); none of them is a decision date.

Count: N 1,418 (ends H1321), shared 1,437, bar 4.14, looks 3 of 5, confirmatory budget 2 of 5 used. audit ok.

What cycle 63 starts from: the free HistData index CFDs are NOT a stand-in for the futures at the tolerances set (array
rules: about half the futures gross on the same years; 22-hour windows: 1.1 bp lower a hold), so the 2010-15 extension
adds power only to screens and counts on this lane, not to any scored row. On four years of futures nothing left on
the screen reaches 80% (pre-holiday 82% on paper but its 30 bp is pre-1990; turn of the month 43%; FOMC weeks 28%).
The coordinator (07:20 UTC) gave this lane the seven HistData index CFDs of 2016-22 (DAX, FTSE, Nikkei, CAC, Hang Seng,
ASX, Euro Stoxx to 2019): they could add markets for an ICT-concept index rule on 2019-22, each with its own control,
but they are bid-quote CFDs with the same caveat. Paid data (Databento futures before 2016) would need Mase.

## Cycle 63 (D87, track D72, 2026-12-03): the 15m array base against random levels on foreign index CFDs: DOES NOT HOLD

The coordinator's cheap fallback while true 2010-15 futures were being bought. Cycle 62's gate showed that on bid-quote CFD
bars the level of an array touch's result is not the futures level but real minus random level is (+0.050 R futures,
+0.048 R on SPXUSD / NSXUSD). So one question: do the 15-minute arrays (H0065's query, breaker / inversion gap / gap, trade
B) beat their own random-level control on other stock indices? Label, fixed with the reviewer: SIGNAL CHECK, NOT AN EDGE;
other instruments, the SAME years as the discovery sample. One off-ledger primary.

Order kept (`arr_xidx.py` docstring has everything fixed):
1. Reviewer part 8's rulings before anything was built (family allowed, D72, market in the control's cell, size line).
2. Data check and INCLUSION RULE pushed before any table (e8028b3): median day at least 756 of 840 bars 02:00-15:59 New
   York. GRXEUR, UKXGBP, JPXJPY, FRXEUR, AUXAUD stay; HKXHKD dropped (615 bars, stops at noon); ETXEUR ends 2019-02.
   `results/c63_arr_xidx_datacheck.txt`. Disclosed: the runner had seen mean bars per clock hour before the rule.
3. Statistic fix (c821a1e): gates.py pools control rows and time cells over markets with no weighting. Here costs differ
   (0.04 to 0.125 R) and so does the control-to-real ratio (0.87 to 0.98), so `matched_mkt` re-weights the control to the
   real rows' market (gap_mk) and to market, 30-minute bucket and age (gap_mm).
4. Build (events.build unchanged, E.load swapped, bars 2019-22 only), then `power` (counts and standard errors only):
   se gap_mk 0.0090 R, gap_mm 0.0068 R; 100% power for each t line at the futures gap +0.047 R.
5. Batch fc74b33 (07:53 UTC), reviewer's builder check (stored == fresh, truncation changes 0 real rows), go 08:31 UTC,
   scored ONCE. Print `results/c63_arr_xidx_print.txt`, json `results/c63_arr_xidx_result.json`.

| five markets pooled, 2019-01-10 to 2022-12-30 | value |
|---|---|
| real touches / dates | 109,269 / 1,029 |
| net R a trade, t | -0.062, -10.6 |
| $ at $1k risk, drawdown | -$6.76M, -$6.86M (never positive; 0 of 5 markets, 0 of 4 years) |
| gap to the market-matched control (gap_mk), t | +0.0056 R = 0.11 bp, t 0.61 |
| gap to the market-and-time-matched control (gap_mm), t | +0.0156 R = 0.31 bp, t 2.29 |
| markets with a positive gap_mm | 4 of 5 (JPXJPY +0.051 t 3.4; AUXAUD +0.026; FRXEUR +0.011; GRXEUR +0.005; UKXGBP -0.004) |
| halves (gap_mm) | 2019-20 +0.017, 2021-22 +0.016 |
| longs / shorts (gap_mm) | +0.020 (t 2.1) / +0.009 (t 1.0) |

Batch rule: t_vs_ctrl_mk >= 2 NO (0.61); t_vs_ctrl_mm >= 2 yes (2.29); size (both gaps >= 0.0235 R, half the futures gap)
NO; 4 of 5 markets yes; both halves yes. t_vs_ctrl_mk is under 1.0, so by the rule written first: DOES NOT HOLD.
TRADEABLE: NO, as expected (net negative on every market and year).

Reading, nothing sliced: the futures gap of +0.047 R does not repeat on these markets. What is there is a third of it
against the time-matched control and a ninth against the plain one, and most of it is one market (the Nikkei CFD in its
night session). The two controls disagree because real arrays are touched at different times of day and ages than random
levels, and the time-matched control is 0.010 R worse than the plain one; that difference is about when touches happen,
not about arrays. As the batch said beforehand: the array base is not taken to other markets, hours, stops, timeframes,
array types or market subsets again, and these tables are read no further. No candidate, no look.

Counts: ledger N 1,418 (ends H1321) unchanged; off-ledger rows 15 -> 16; shared count 1,438; D72 rules tried +1; bar 4.14;
looks 3 of 5; confirmatory 2 of 5.

### New data bought in this cycle's shadow (not used by cycle 63)
Mase approved ("Buy it" 08:08 UTC in the project chat, "I approve" 08:13 UTC in the part 21 thread) and the laptop bought,
for $21.59 of Databento credit (about $0.89 left): GLBX.MDP3 ohlcv-1m ES.v.0 / NQ.v.0 / YM.v.0 2010-09-01 to 2015-12-31
(1,843,806 / 1,694,165 / 1,685,758 bars) and 66 next-contract windows (14 days before each quarterly expiry from
September 2010). The dataset starts 2010-06-06; September was the latest start that fitted the credit. Script
`runs/buy_fut_2010_15.py`. Files: laptop `data\databento_extra\fut_2010-15\` and `roll_next_2010-15\`; cloud
`/mnt/project-files/mentorship/data/databento/fut_2010-15/` and `roll_next_2010-15/` (SHA256SUMS_2010-15.txt).
Databento warned of degraded days 2014-06-11 / 12 / 13 (its list was cut short). NOTHING has been read from these files.

Coordinator's ruling D88 (08:26 UTC, confirmed to the reviewer 08:28): this lane chooses on 2010-09 to 2013-12 plus
2019-22, pooled. 2014-15 is held back and is checked together with 2016-18 as ONE look each time (coordinator's approval,
rule written first). 2016-18 and 2023-26 stay sealed. Reviewer part 8's conditions before any table on the new bars:
(1) a loader that refuses 2014-01-01 to 2018-12-31 and 2023 on comes first and every module loads through it; the
back-adjust chain may use 2014-15 prices only as roll offsets inside one function that returns no bar of those years, and
nothing about those years is printed except bar counts and roll dates; (2) costs from the real price level of the period
($ a round trip over point value times traded price, by date); (3) R and bp on the traded price, with ONE stated convention
for how the 0.20% stop is taken across both periods; (4) a pooled primary must also be positive in each period alone;
(5) session bar counts and the clock per year; power in bp of the traded price.

## Cycle 64 (D89, 2026-12-03): the 2010-13 futures are built and checked; the conventions; the power screen. Nothing scored

Order kept (reviewer part 8's conditions, reviewer part 9 took over at 08:40 UTC):
1. THE LOADER FIRST: `fut_hist.py`, pushed as a05342e (08:42 UTC) before any 2010-15 file was opened; accepted by reviewer
   part 9. `load` / `load_full` / `traded` return bars of 2010-09-01..2013-12-31 and 2019-01-01..2022-12-31 only and raise
   `Sealed` for any other period, market or bar. The raw 2010-15 files are named in `_chain` only (a test checks that no
   other loop module names them or the built folder). `_chain` returns the CHOOSE-year bars and a quality dict that for
   2014-15 holds counts, roll dates, volume ratios and yes / no flags. Nothing of 2014-15 is written to disk.
2. THE BUILD (`fut_hist.py build`, `results/c64_fut_hist_build.txt`, files in
   `/mnt/project-files/mentorship/data/fixed_roll_2010_13/`, hashes in `results/c64_fut_hist_sha256.txt`):
   ES 1,157,879 / NQ 1,053,921 / YM 1,040,001 bars of 2010-09-01..2013-12-31. 22 rolls and 23 contracts a market over
   2010-09..2015, every roll in the session dated expiry-7 except June 2014 for ES and NQ: the vendor has NO bars for the
   sessions dated 2014-06-12 and 2014-06-13 (two of its three warned days), so that roll lands in the session of 06-16
   (named in code as `ROLL_EXCEPTIONS`; any other roll off the calendar, a contract with two expiries or a join to another
   contract stops the build). The series ends on the March 2016 contract, the engine's first, so the engine's adjustment
   at its first 2016 bar (ES 792, NQ 3,858, YM 4,305) joins the two.
   Roll offset: runs/roll_fix_2026-11-10 used `adjust_same_bar`, which falls back to the new contract's first open minus
   the old contract's last close when the new contract has no bar in the old one's last minute. On these files that
   fallback would have put the 45-minute break's move (and for NQ in June 2014 two missing sessions' move) into the
   offset. `adjust_last_common` takes the last minute in which both contracts traded instead (at most 60 bars back; it
   never needed more than 10, and 4 in 2010-13). The same where both trade in the last minute. All 2010-13 offsets are
   within 2 ticks of the last hour's median spread except NQ June and December 2013 (4 ticks = 1 point).
   The expiring contract still had 53-78% (ES), 52-88% (NQ), 63-92% (YM) of the two contracts' regular-session volume in
   the last session before each 2010-13 roll, so the calendar rule never holds the thinner contract.
3. THE CHECKS (`fut_hist.py check`, `results/c64_fut_hist_check.txt`), prices read as data quality only:
   - Clock: in every year of both periods the busiest minute is 09:30, then 15:59 / 16:00 (or 09:31), and the daily break
     ends at 18:00 New York in winter and summer. The stamps are right.
   - Hours: 18:00 to 16:14 New York is there on every session of every year. After that the periods differ: 2010-12 trade
     16:30-17:29 Monday to Thursday only, 2013 16:30-17:14 every day, 2019-22 16:30-16:59 (and 16:15-16:29 from mid 2021).
     RULE: a pooled rule reads bars from 18:00 to 16:14 only.
   - Sessions: 405 regular-session bars (09:30-16:14) on the median day of every year. Weekdays with no bar in 2010-13
     (15, the same for all three): 2010-12-24, 2011-04-22, 2011-12-26, 2012-01-02, 2012-11-22, 2012-12-25 and EVERY US
     holiday of 2013 (01-01, 01-21, 02-18, 03-29, 05-27, 07-04, 09-02, 11-28, 12-25): the vendor has the short holiday
     session in 2010-12 (about 120 regular bars) and not in 2013, which is why 2013 has 252 sessions against 258. Sessions
     under 300 regular bars in 2010-13: 24, all holidays, half days (225 bars) and the storm days 2012-10-29 / 30 (0 bars).
     RULE: NYSE holidays are dropped from every pooled rule (`fut_power3.nyse_holidays`, which reproduces the calendar
     file's 36 holiday eves of 2019-22).
   - Sealed years, counts only: 2014 has 250 ES / NQ sessions against 255 for YM. ES and NQ lack the sessions of 2014-06-12,
     06-13, 09-23, 09-24, 09-25 and 12-31; YM lacks 2014-10-03. Weekdays with no bar in 2014-15: 13 (ES, NQ), 8 (YM). The
     warned days that exist (06-11 all three; 06-12 and 06-13 YM) have a full 405 regular bars. This matters for a later
     2014-15 check, not for choosing.
   - No bar with an impossible OHLC or a price at or under zero in any year. One 1-minute move over 2% in 2010-13
     (2011-08-05 08:30, the jobs report after the downgrade week; ES and YM). No roll bar moves the adjusted series 1%.
4. THE CONVENTIONS (design log D89), fixed before any table:
   - Percent quantities are of the TRADED price in both periods: the 0.20% stop, any height in %, bp, the R denominator.
     Differences in points come from the back-adjusted series (a roll inside a hold is removed). `load()` is adjusted:
     in 2010-13 the adjusted price is 44-55% (ES), 126-177% (NQ) and 23-25% (YM) above the traded price, so a percent of
     it is badly wrong there. In 2019-22 it is 20-27% (ES), 25-48% (NQ) and 15-18% (YM) above, by yearly medians, so the
     stored tables' "0.20% stop" was 0.24-0.25% of the traded price on ES, 0.25-0.30% on NQ and 0.23-0.24% on YM.
   - Cost by date: 2 x $5 / (point value x traded price). Yearly medians, bp: ES 1.69 / 1.57 / 1.45 / 1.22 (2010-13) and
     0.69 / 0.61 / 0.47 / 0.49 (2019-22); NQ 2.36 / 2.17 / 1.89 / 1.66 and 0.65 / 0.48 / 0.34 / 0.40; YM 1.81 / 1.67 /
     1.55 / 1.33 and 0.76 / 0.73 / 0.58 / 0.61. One bet a date (mean of the three): 1.66 bp against 0.57 bp, which at a
     0.20% stop is 0.083 R against 0.029 R. The same dollars cost three times as much of the move in 2010-13.
   - A pooled row is built fresh for both periods under these conventions; a stored 2019-22 table (0.20% of the adjusted
     price, about 0.24-0.25% of traded) is never joined to it. A pooled primary must be positive in each period alone.
5. THE POWER SCREEN (`fut_power3.py`, `results/c64_fut_power3.csv`, `c64_fut_bar.csv`, `c64_fut_power3.txt`): counts,
   unsigned window sizes, costs and published sizes only; no mean and no sign of any return.
   839 + 1,006 sessions (3.33 + 3.99 years). Net bp a rule needs for 50% / 80% power at t 2, and at the counted bar 4.14:

   | window | dates | rms bp 2010-13 / 2019-22 | 50% | 80% | counted bar | 50% on 2019-22 alone | published, power (and positive in each period) |
   |---|---|---|---|---|---|---|---|
   | FOMC even weeks | 81 + 95 | 216 / 257 | 36.0 | 51.2 | 74.6 | 52.8 | 30 bp: 35% (34%) |
   | turn of the month | 39 + 47 | 197 / 236 | 47.3 | 67.1 | 97.8 | 68.9 | 50 bp: 53% (52%) |
   | pre-holiday session | 29 + 35 | 91 / 77 | 20.9 | 29.7 | 43.3 | 25.9 | 30 bp: 78% (77%) |
   | every session, close to close | 838 + 1,005 | 99 / 148 | 6.0 | 8.5 | 12.3 | 9.3 | scale |
   | every session, 09:30 to 15:59 | 839 + 1,006 | 73 / 103 | 4.2 | 6.0 | 8.7 | 6.5 | scale |
   | every night, 15:59 to 09:30 | 838 + 1,005 | 60 / 93 | 3.7 | 5.3 | 7.7 | 5.9 | scale |

   THE BAR as a net yearly Sharpe ratio: 1.00 -> 0.74 (t 2 at 50%, a D72 row), 1.42 -> 1.05 (t 2 at 80%, a confirmatory
   row), 2.07 -> 1.53 (the counted bar 4.14 at 50%), 2.49 -> 1.84 (the counted bar at 80%). A rule's standard error
   falls to 0.74 of what it was. 2010-13 is calmer than 2019-22 (close-to-close rms 99 against 148 bp), so the gain in bp
   is a little more than the years alone give (9.3 -> 6.0 bp for an every-session rule), but its costs are three times higher.
   Against cycle 62's screen (2010-15 CFDs, 6 early years): fewer early dates, so LESS power than that screen showed
   (pre-holiday 96% -> 78%, turn of the month 74% -> 53%, FOMC weeks 53% -> 35%). NO candidate reaches 80%, so the screen
   offers no confirmatory rule. For a D72 row (50%) the pre-holiday session and the turn of the month clear the line on
   paper; both have weak or fading published priors and the published sizes are from my recollection, unverified.

Counts: ledger N 1,418 (ends H1321), off-ledger 16, FX 4, shared 1,438, bar 4.14, looks 3 of 5, confirmatory 2 of 5: all
unchanged. Nothing pre-registered: the bar goes to the coordinator first.

Reviewer part 9 on the screen (08:57 UTC, with cycle 64's acceptance): the two best lines are weaker than printed. A web
search finds Ko and Yang 2024 (Critical Finance Review, 1983-2019): the pre-holiday effect is left only in small firms
and is not significant for large firms after 1990; and Maberly and Waggoner report the turn of the month gone after 1990
for the S&P 500 spot and futures (abstract level, not read in full). So 30 bp and 50 bp are not supported for ES / NQ /
YM; at half size the screen's own line gives 25% and 16%. NEITHER may be proposed as a confirmatory or D72 row on those
sizes. Its caution for later rules: NQ and YM have 1,150-1,260 bars a session in 2010-13 against 1,365 in 2019-22 (empty
overnight minutes); a rule built on 1-minute structure outside 09:30-16:14 must say how it treats them.
PR #310 merged into mentorship as ac1b2e8 on the reviewer's confirmation.

## Cycle 65 (D90, track D72, 2026-12-03): the 15m array base against random levels on ES / NQ / YM 2010-13: DOES NOT HOLD

The one question cycle 63 could not ask: H0065's gap (real 15-minute arrays did +0.047 R better than the same array moved
to a price with no array, t 4.2, ES / NQ / YM 2019-22) on the SAME markets in OTHER years. Label, fixed with the reviewer:
SIGNAL CHECK IN FRESH YEARS, SAME MARKETS; NOT AN EDGE. 2010-09-10 to 2013-12-31 alone, not pooled. One off-ledger primary.

Order kept (`arr_hist.py` docstring and constants have everything fixed):
1. Reviewer part 9's family ruling (08:57 UTC): allowed, D72, market-matched statistics, size line 0.0235 R, one score.
2. Builder pushed before any build (94127c8): `events.build` takes percents of the traded price when the frame carries
   `adj`; bars through `fut_hist` under rule 5 (18:00-16:14, no NYSE holiday session). With no `adj` column a fresh ES
   build equals the stored 2019-22 rows in every column (`results/c65_arr_hist_stored_check.txt`).
3. Build (row counts only), counts, power: real 53,797, control 55,229 rows, 835 dates; se of gap_mk 0.0136 R, of gap_mm
   0.0109 R; at +0.047 R the two t lines had 93% and 99% power (HOLDS about 90%).
4. Batch pushed (769e044, sha256 6a038cf0...), the reviewer's own truncation and stored == fresh checks, its go 09:08 UTC.
5. ONE score (`results/c65_arr_hist_print.txt`, `c65_arr_hist_result.json`).

Result, ES / NQ / YM pooled, 1 R = 20 bp of the traded price:

| | n | before costs | net | market-matched gap (t) | market-and-time-matched gap (t) |
|---|---|---|---|---|---|
| PRIMARY | 53,797 | +0.017 R | -0.067 R (t -7.1) | +0.0125 R (0.92) | +0.0149 R (1.37) |
| ES | 14,409 | +0.073 | -0.000 | +0.058 (3.03) | +0.058 (3.19) |
| NQ | 19,882 | -0.016 | -0.114 | -0.016 (-0.97) | -0.006 (-0.41) |
| YM | 19,506 | +0.008 | -0.070 | +0.008 (0.48) | +0.005 (0.30) |
| 2010-09..2011 | 21,968 | +0.033 | -0.061 | +0.038 (1.74) | +0.027 (1.49) |
| 2012-13 | 31,829 | +0.005 | -0.072 | -0.005 (-0.30) | +0.009 (0.66) |
| longs | 27,023 | +0.042 | -0.042 | +0.001 (0.08) | -0.002 (-0.14) |
| shorts | 26,774 | -0.009 | -0.093 | +0.023 (1.41) | +0.025 (1.60) |

Verdict by the batch's rule: DOES NOT HOLD (t_vs_ctrl_mk 0.92 is under 1.0; neither t line reaches 2.0; both gaps are
under the size line 0.0235 R). The gap is a quarter to a third of the 2019-22 reference (+0.25 to +0.30 bp of the traded
price against about 1.1-1.4 bp), in a test that had about 90% power to see the reference size. TRADEABLE: NO, as
expected: costs (0.07-0.10 R) are five to seven times the gap; at $1k risk the plain touch trade lost $3.62M over
53,797 trades with a drawdown of $3.65M, positive on 0 of 3 markets and 0 of 4 years.

What it means: with cycle 63 (five foreign index CFDs, same years: does not hold) this is the second independent sample
in which the 15-minute arrays do not beat random levels by the 2019-22 margin. H0065's +0.047 R is best read as
particular to 2019-22. ES alone shows the reference size here (+0.058 R, t 3.0) while NQ and YM show nothing; that is one
of seven printed sub-rows (three markets, two halves, two sides), it decides nothing, and the batch said beforehand that no market subset follows.
As the batch said: the array base is CLOSED on ES / NQ / YM too. No second stop, hour, timeframe, array type or market
subset on 2010-13, and `/mnt/project-files/mentorship/loop/arr_hist/` is read no further. No candidate, no look.

Counts: ledger N 1,418 (ends H1321) unchanged; off-ledger rows 16 -> 17; shared count 1,439; D72 rules tried +1; bar
4.14; looks 3 of 5; confirmatory 2 of 5.

## Cycle 66 (D91, track D72, 2026-12-03): TGIF as a session hold, pooled 2010-09..2013 plus 2019-22: NOTHING; closed

Label (reviewer part 9): "ICT-concept rule: TGIF without the higher-timeframe array and the shift entry; not the ICT
model". No fidelity count. The first pooled ledger rows of the D88 choosing period.

Order kept:
1. Coordinator's ruling (09:09 UTC): up to three ICT session-hold rules not in the ledger, each with a power line; the
   highest-power one with a clear ICT source goes ahead after the reviewer confirms it.
2. Power lines first (`fut_power4.py`, b8f0da3, `results/c66_fut_power4.txt`): counts, unsigned hold sizes, costs and
   entry-time distances only.

   | rule | ICT source | dates | rms of the hold, bp | net bp for 50% / 80% |
   |---|---|---|---|---|
   | T: TGIF, Friday 13:30-15:59 against a week in its top / bottom fifth | 2023 Mentorship M12 (066) | 77 + 100 | 24 / 53 | 6.5 / 9.2 |
   | N: Monday 09:30-15:59 toward a new week opening gap untouched since 20:00 Sunday | 2026 SMC S12 (032) | 34 + 50 | 62 / 117 | 21.5 / 30.5 |
   | W: Thursday 09:30-15:59 against Wednesday's failed run of the Monday-Tuesday extreme | Charter Model 8 (ch24) | 40 + 37 | 85 / 88 | 19.7 / 28.0 |

   Only T has a size from ICT (the week "settles somewhere around the 20 to 30% of the weekly range" off its extreme):
   the 13:30 entry is 58 bp from the 25% line on average, more than the hold's whole rms.
3. Reviewer's family ruling (09:20 UTC): T confirmed, D72, a new family, TWO counted ledger rows (primary and a Thursday
   placebo); N and W are not buildable as they stand (N has 49% power at a quarter of its distance, W has no size) and
   are not to come back unchanged. Power accepted on a quarter of ICT's stated move.
4. Builder before the build (75ebccb, `tgif.py`, `tests/test_loop_tgif.py`); build, counts only
   (`results/c66_tgif_build.txt`); batch `c66_tgif.json` (0bffe24, sha256 2642ac6b...); the reviewer's own rebuild from
   the rule text matched all 338 real rows a market; go 09:31 UTC; ONE score (`results/c66_tgif_print.txt`,
   `c66_tgif_result.json`).

The rule: a Friday that is not a holiday or an early close by the calendar; the week's range = every bar (18:00-16:14,
no holiday session) from Sunday 18:00 to the bar before the entry; if the last close before 13:30 is in the top (bottom)
fifth of it, mean position of ES / NQ / YM: short (long) all three at the 13:30 open, stop 0.50% of the traded entry
(1 R = 50 bp), no target, flat at the 15:59 close. Placebo: the same on Thursday. Control: the same dates, coin-flip side.
Data fact: 2020-02-27 / 28 are out because YM has no bar 13:30-13:35 there (a vendor hole: 21 of 90 bars 13:00-14:29 on
the 27th, none on the 28th; ES and NQ are complete); the test is known at the entry.

Result, $ at $1k risk a trade (three trades a date):

| id | row | trades | dates | net R (bp) | t | vs coin-flip side (t) | 2x costs | mk | yr | $ at $1k | drawdown |
|---|---|---|---|---|---|---|---|---|---|---|---|
| H1322 | PRIMARY: TGIF Friday fade, pooled | 531 | 177 | -0.102 (-5.1) | -1.75 | -1.38 | -0.123 | 0/3 | 2/8 | -$54k | $66k |
| | 2010-09..2013 alone | 231 | 77 | -0.158 (-7.9) | -3.09 | -2.57 | -0.191 | 0/3 | 0/4 | -$36k | $38k |
| | 2019-22 alone | 300 | 100 | -0.059 (-3.0) | -0.62 | -0.31 | -0.071 | 0/3 | 2/4 | -$18k | $36k |
| H1323 | PLACEBO: the same on Thursday, pooled | 483 | 161 | -0.086 (-4.3) | -1.43 | +0.14 | -0.109 | 0/3 | 3/8 | -$42k | $52k |

Friday minus Thursday: -0.016 R (-0.8 bp), t -0.19. Batch rule: none of the six conditions holds -> NOTHING.
Sub-rows, printed after the score, deciding nothing: Friday longs +0.075 R (t 0.47, 55 dates), Friday shorts -0.182 R
(t -4.36, 122 dates); ES -0.116, NQ -0.088, YM -0.103; Thursday longs -0.126, shorts -0.073.

What it means: on these 177 Fridays price did not come back toward ICT's 20 to 30% band after 13:30; if anything it kept
going (the hold with no stop lost 3.1 bp before costs). The test had over 99% power to see a quarter of his stated move
and 36% to see a tenth, so "a quarter of ICT's size or more" is ruled out and a small fade is not. The loss sits in the
shorts and in 2010-13: a week sitting near its high on Friday afternoon tended to finish higher. That is a sub-row seen
after the score in a rule with three times as many shorts as longs in two rising periods; it is the ordinary upward drift
of the index plus one selected sign, and it is NOT a lead: the mirror would need its own pre-registration, a family
ruling and the coordinator's decision, and by the batch's rule nothing follows here.
As the batch said: the rule is CLOSED, with no other fifth, hour, day, stop or hold, and
`/mnt/project-files/mentorship/loop/tgif/` is read no further. N and W are not buildable as they stand.

New in the process (D91): a batch marked `"choose": "D88"` is scored on 2010-09-01..2022-12-31 as one span
(`gates.CHOOSE_D88`); `cycle.py` asserts that every row of its table is in the choose years and `audit.py --recompute`
re-scores such a table on the same span. The ledger period stays "discovery" (a counted try).

Counts: ledger N 1,418 -> 1,420 (ends H1323); off-ledger 17; FX 4; shared 1,439 -> 1,441; D72 rules tried +1; bar 4.14;
0 passes; looks 3 of 5; confirmatory 2 of 5. Next cycle 67, next design id D92.

## Cycle 67 (D92, track D72, 2026-12-03): ICT's opening range gap half by 10:00, pooled 2010-09..2013 plus 2019-22: NOTHING; the 09:30-open gap fade is closed

Label: "ICT-concept rule: the opening range gap's mid-gap by 10:00, entered at the 09:30 open without ICT's first-gap
entry and his day filters; not the ICT model". No fidelity count. Source: 2024 Mentorship N1 (L29 ~35:10 "70% of the
time in the first 30 minutes", ~50:19 "a gap of 40 handles or more"), Charter te64 / te65 ~56:55.

Order kept:
1. Coordinator's ruling (09:36 UTC): one D72 row, the power line and the reviewer's family ruling first.
2. Power line first (`fut_power5.py`, 4e0ad7c, `results/c67_fut_power5.txt`). A rule with a target has no "unsigned
   hold", so the trade and its MIRROR (the other side from the same open, target the same distance away) were both
   simulated and only what is the same when the two are swapped was kept: 1,504 dates (649 + 855), 3,714 market-days;
   a level half a gap away is touched by 10:00 on 38.4% of both-sides trials (57% on 40-75 handles, 42% on 75-120, 22%
   on 120+); se 0.71 bp; ICT's 70% against that rate would be +16.4 bp net a trade (power 100%); a quarter of his
   excess +3.3 bp (98 to 100%); 50% power at about 5 points of hit rate over chance.
3. Reviewer part 10's family ruling (09:44 UTC): NOT H1298's family for the gate (the size filter, the mid-gap target
   and the 10:00 exit are fixed by ICT's words; H1298 could only exclude a first-half-hour edge above about 5 bp gross,
   and 2010-13 was never scored on this side), two ledger rows, the dependence on H1298 stated first in the batch.
4. Builder before any build (229598d), build with counts only, pre-registration 9794967 (batch sha256 a20a1f3f...).
   The reviewer rebuilt every real row of both types from the rule text with its own code: all equal. GO 09:49 UTC.
5. ONE score (`cycle.py` and `orgh.py decide` in one command line, `results/c67_orgh_score.txt`); `audit.py --recompute
   20`: audit: ok.

The rule: gap = the 09:30 open minus the last full session's close at or before 16:14, at least 0.20% of the traded
open (our conversion of 40 NQ handles at 20,000); at the 09:30 open toward mid-gap; out at mid-gap (limit) or the 09:59
close; stop 0.50% of the traded entry (1 R = 50 bp). Placebo: the same trade on gaps of 0.05% to under 0.20%.
$ at $1k risk a trade, no sizing cap.

| id | row | trades | dates | R after costs (bp) | t | vs coin-flip side, t | 2x costs | mk | yr | $ at $1k | drawdown | reached mid-gap | mirror reached its target |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| H1324 | PRIMARY: gap of 40+ handles, to mid-gap by 10:00, pooled | 3,714 | 1,504 | -0.028 (-1.4) | -1.75 | -0.16 | -0.049 | 1/3 | 2/8 | -$103k | $114k | 39.4% | 37.4% |
| | 2010-09..2013 alone | 1,581 | 649 | -0.045 (-2.3) | -2.17 | -0.46 | -0.079 | 0/3 | 0/4 | -$71k | $77k | 39.2% | 37.5% |
| | 2019-22 alone | 2,133 | 855 | -0.015 (-0.7) | -0.65 | +0.17 | -0.026 | 1/3 | 2/4 | -$31k | $43k | 39.6% | 37.3% |
| H1325 | PLACEBO: gaps of 10 to 40 handles, pooled | 1,331 | 794 | -0.002 (-0.1) | -0.18 | +1.25 | -0.023 | 1/3 | 3/8 | -$2k | $19k | 82.7% | 77.1% |

Batch rule: none of the six conditions holds -> NOTHING. Hit rate minus the both-sides rate: the rule +1.0 point, the
placebo +2.8 points (the placebo's target is 6 bp away, so it is reached four times in five on either side).
Sub-rows, printed after the score, deciding nothing: discount gaps (long) -0.007 R (t -0.3), premium gaps (short)
-0.043 R (t -2.4); 40-75 handles +0.005 R, 75-120 -0.013 R, 120+ -0.062 R (t -1.9); ES -0.030, NQ +0.001, YM -0.056.
Target fills whose bar's extreme was within one tick of mid-gap: 356 of 1,463 (24%), so a real limit would have
filled less often than the table says; the reviewer re-scores with the target rounded to the tick nearer the entry.
Stopped: 15.5% of trades (the 0.50% stop is reached inside the half hour on one large-gap day in four).

What it means: ICT's "70% of the time in the first 30 minutes" is not there on the 09:30 print. Mid-gap traded by
10:00 on 39% of the 3,714 market-days, against 37% for a level the same distance on the far side: the gap's side is
worth one to two points of hit rate, and the trade loses 0.3 bp before costs and 1.4 bp after. The test had 98 to
100% power to see a quarter of his stated excess, so a hit rate more than about 5 points above chance is ruled out;
one or two points is what is there, and it does not pay the costs. The rule is no better than its coin-flip control
(t -0.16) and worse on the larger gaps ICT prefers ("the larger above 40 handles the better": 120+ handles is the
worst bucket). The small-gap placebo he says to sit out has the higher excess. H1298 said the same about the whole
day; this says it about the first half hour and about 2010-13.
Honest limit: ICT counts mid-gap as reached on his own chart and enters at the first gap after 09:31 on 40-75
handles; this row is the first print, with no day filter. The first-gap entry stays under D-FIDELITY.
As the batch said: the 09:30-open gap fade is CLOSED, with no other size, time, target fraction, stop or side, and
`/mnt/project-files/mentorship/loop/orgh/` is read no further. The short sub-row and the 120+ bucket are sub-rows seen
after the score and are NOT leads.

New in the process (D92): the sign-free power line of a rule with a target (the trade and its mirror pooled); the
mirror's result and the ticks beyond the target carried in spare columns and printed only with the score.

Counts: ledger N 1,420 -> 1,422 (ends H1325); off-ledger 17; FX 4; shared 1,441 -> 1,443; D72 rules tried +1; bar 4.14;
0 passes; looks 3 of 5; confirmatory 2 of 5. Next cycle 68, next design id D93.

ADDED after the score (part 24, 2026-12-03 about 09:55 UTC): an earlier look this cycle's batch did NOT state. The
2019-22 hit rates of this claim were already counted by part 11 ("Cheap counts, no trades" above, `counts.py`,
`counts_note.md` A; thresholds in fixed NQ-equivalent handles, not percent): ES / NQ / YM pooled, mid-gap by 10:00
38% against 39% for the mirror level on 40-75 handles, 28 / 32% on 75-120, 14 / 17% over 120; NQ alone 55 / 49%,
41 / 37%, 20 / 22%. That note concluded "the claim is not true as a number ... nothing on the three markets pooled"
and moved the mid-gap table to the end of the queue. Neither the handoff (which listed the rule as "not in the ledger"
with a stated number), nor the ruling, nor the batch's "family" and "written" fields mention it; I found it only after
the score, when looking for what other ICT numbers had been counted. So for 2019-22 this row's hit rate was a known
quantity inside the project, and the pre-registration's "before any ... hit rate ... was seen" is true of what the
runner had read, not of what the project had seen. It does not change the verdict (the earlier count pointed the same
way: nothing). What cycle 67 adds to that count: 2010-09..2013 (649 dates, never counted: 39.2% against 37.5%), the
percent threshold, and the trade itself after costs. Lesson for the next runner: before proposing a rule from a number
ICT states, grep `counts_note.md` and the "Cheap counts" section, not only the ledger.

## Cycle 68 (D93, 2026-12-03): three more numbers ICT states, counted against mechanical baselines (no trades, off the ledger): none is above chance

Coordinator's go 09:53 UTC after cycle 67: no trade row; count what has not been counted; a claim at least 5 points
over its baseline earns one pre-registered trade row in cycle 69. `counts2.py`, definitions committed before any count
(7434779), standard errors next (de865fa), reviewer part 10's go 10:04 UTC with one change committed first (cf0e83b:
F judged pooled because 2013 has four dates), ONE run (`results/c68_counts2.txt`). Already counted and not repeated:
`counts_note.md` A to D.

The claims, in ICT's words (read from the captions): T "there's a 70% chance that Tuesday creates a low of the week
when the market is bullish" (Charter ch10 ~12:46; ch27 ~16:33); H "cover generally on Thursdays at New York open
because that typically will make the low of the week when we're bearish" (ch28 ~17:46, no number); F on a rate
decision "going into two o'clock and then 2 o'clock to 2:30 whatever you see there directionally ... about 70%
likelihood that it's going to do the opposite direction" (2024 L11 ~59:02), held to 15:15.

Baselines: T and H against the week's own five sessions in all 120 orders (it keeps each week's days, direction and
size and removes only their order); F against 50% and against the non-FOMC Wednesdays. Weeks = five full sessions.
One value a week or date (the mean of the markets). Rule, written first: excess at least 5 points and 2 standard
errors, and for T and H the same sign in each period.

| row | market, period | n | actual | baseline | excess | se | t | verdict |
|---|---|---|---|---|---|---|---|---|
| T Tuesday makes the low of a bullish week (high of a bearish) | ES / NQ / YM, 2010-09..2013 + 2019-22 | 315 weeks | 23.0% | 20.5% | +2.4 | 1.9 | 1.25 | not above |
| T | EURUSD / GBPUSD, 2005-15 + 2019-22 | 749 weeks | 20.8% | 20.0% | +0.8 | 1.2 | 0.70 | not above |
| H Thursday 07:00-10:59 makes the low of a bearish week (high of a bullish) | ES / NQ / YM | 315 weeks | 8.8% | 6.8% | +2.0 | 1.1 | 1.74 | not above |
| H | EURUSD / GBPUSD | 749 weeks | 8.5% | 7.3% | +1.3 | 0.8 | 1.66 | not above |
| F FOMC: 14:30-15:14 against 14:00-14:29 | ES / NQ / YM, 35 press-conference dates | 35 dates | 51.4% | 51.9% (208 Wednesdays); 50% | -0.5 | 9.1 | -0.05 | not above |

Printed with them, deciding nothing: the week's starting extreme by weekday as it really fell, Monday to Friday:
futures 50 / 23 / 13 / 11 / 4%, FX 52 / 21 / 15 / 9 / 4%. The ch27 wording (Tuesday makes the week's high OR low):
futures 32.5% against 28.6% shuffled (t 1.8), FX 28.0% against 27.7%. FOMC by period: 2013 1 of 4, 2019-22 54.8% of
31; the 14:30 move is the larger on 54% of FOMC dates and 61% of Wednesdays.

What it means:
- Tuesday. The low of an up week (the high of a down week) is made on MONDAY half the time and on Tuesday about one
  week in five, on index futures and on ICT's own FX pairs alike. That is what the same days give in any order: the
  first day of a walk holds its starting extreme most often. 70% is not near; the test had 100% power at his number,
  and an excess of 5 points is ruled out on FX (0.8 +/- 1.2) and unlikely on futures (2.4 +/- 1.9).
- Thursday's New York open as the end of the week's move: 9% against 7%. Friday holds the ending extreme more often
  than Thursday (14% futures, 20% FX). A two-point lean with t 1.7 on both markets is not a rule and is under the bar.
- FOMC: 18 of 35, a coin flip, and the same as an ordinary Wednesday. With 35 dates this count could only see about
  his full 70% (64% power), so the honest reading is "not shown", not "ruled out".
- None of the five rows earns a trade row. The three claims are closed as counts: no second window, weekday, session
  or baseline.

With `counts_note.md` A to D and cycle 67, every number ICT states that this project has been able to count (mid-gap
by 10:00 70%, the pre-market regime flip, the -0.5 projection, the Monday new week opening gap, Tuesday 70%, Thursday's
New York open, FOMC 70%) sits at its chance baseline or within two points of it.

Counts: ledger N 1,422 (ends H1325); off-ledger 17 -> 22; FX 4; shared 1,443 -> 1,448; bar 4.14; 0 passes; looks 3 of
5; confirmatory 2 of 5. Next cycle 69, next design id D94.
