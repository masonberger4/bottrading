# Pre-registration: SMT at the session extreme as the side rule (2026-12-03, fidelity part 4)

Process D50: this file and `runs/fidelity/smt_side.py` are pushed BEFORE any count on ICT's calls. The loop runner scores it once
(`python3 runs/fidelity/smt_side.py score`) and the reviewer checks the commit hash. Nothing here is scored for profit.

## Question

Does a divergence between ES, NQ and YM at the session's extreme pick the side ICT calls? Part 3 found that the locked draw picks his side on
41 of 82 and that none of 58 simple candle rules beats a coin flip on the 105 logged calls. SMT is the first of three candidates left.

## Rule (fixed; one rule, one cut)

- Data: 1-minute contract-price candles of ES, NQ and YM (fixed-roll Databento), bars strictly before the minute of his call. Candle data only.
- Session = 18:00 to the call minute. A = the session before the last 120 minutes. B = the last 120 minutes before the call.
- Up (bullish SMT): in B at least one index trades under its A low and at least one index holds above its A low.
- Down (bearish SMT): in B at least one index trades over its A high and at least one index holds under its A high.
- Both or neither: the rule says nothing.

## What was looked at before fixing it

- No call. The 120-minute window was picked on 40 fixed non-call days of 2019-21 (`selftest`) only for how often the rule speaks:
  60 minutes spoke on 11 of 40, 90 on 13, 120 on 16, 180 on 12. No side or outcome was read there.
- The 105 calls have been used for 58 other direction rules. This rule has not been counted on them in any form.

## Count and pass bar (all must hold)

1. The rule speaks on at least 30 of the 105 calls.
2. Right side on at least the binomial bar for 59 rules tried (one-sided 5% / 59), printed by the script for the number it speaks on
   (about 26 of 40, 65%).
3. Above the 95th percentile of 200 same-frequency random rules (the rule's own ups and downs shuffled over the same calls).
4. Over half right in each half of the calls by date.
Also printed: "always up" on the same calls.

## What follows

- PASS: the rule is a candidate side rule. It then needs calls it was not counted on (new dated calls from the series not yet logged) before any
  profit pre-registration, and it becomes the 59th counted rule either way.
- FAIL: SMT at the session extreme is not his side rule on 1m candles. Other windows or index sets are NOT re-proposed on these 105 calls.
  The tried-rule count becomes 59. Next candidates (each its own pre-registration): his weekly bias statements carried into the day, the
  higher-timeframe gap he names on the day before.

## Holdout

Calls dated 2023-26 are used for the side match only. No bar at or after the call minute is read.
