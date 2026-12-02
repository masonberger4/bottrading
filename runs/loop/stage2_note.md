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
