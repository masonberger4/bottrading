# H0188: can losers be cut early while winners are kept? (cycles 44 and 45, 2026-12-03)

Mase 2026-12-03 04:30 UTC: "Is there a way we can exit losing trades earlier while keeping the winning trades?" and
04:32 UTC: "Did we do multiple layers at once on H0188?". Design log D64, D65. Chosen on 2019-22 only; 2016-18 is a
diagnosis (already seen for H0188); nothing from 2023-26 was built or read. $ are at $1k risk a trade, after costs.

## Answer
No. On 2019-22 none of ten early-exit switches beats the plain trade on the same 12,436 trades, and the 16 stacked
states of the four cycle 41 conditions hold no cell that meets its rule. H0188 stays retired.

## Why (path study, `results/exitpath_study_2019_22.txt`)
- 17% of trades hit the target (+2.59 R), 50% stop out, 33% are flat at 15:59 (+0.75 R on average).
- Winners look like losers early: 62% of target winners were 0.25 R or more under water first, 34% were 0.5 R or more
  under, 56% had a 1m close through the array's far edge (the far edge is a median 0.14 R behind the entry).
- Losers are slow: only 24% of stops come inside 30 minutes, and 49% of stopped trades were up 0.5 R or more first.
- At minutes 5 to 240, in every band of open profit, holding made more than getting out (47 of 48 cells). The drift is
  the same on the random-level control rows, so it is the period's drift toward the target, not a tell of the array.

## The ten switches against the plain trade (`results/c44_exits_paired.txt`)
Plain H0188 2019-22: +0.157 R, $1,948,834, drawdown $195,312; at 2x costs +0.133 R, $1,657,437, drawdown $213,209.

| switch | net R | $ | drawdown | 2x costs R | vs plain (paired t) | plain losers ended early | target winners lost | 2016-18 vs plain |
|---|---|---|---|---|---|---|---|---|
| e01 out at min 30 if close < -0.75 R | +0.157 | 1,956,927 | 193,651 | +0.134 | +0.001 (+1.0) | 2% | 0% | +0.001 |
| e02 out at min 30 if close < -0.50 R | +0.156 | 1,941,105 | 193,103 | +0.133 | -0.001 (-0.2) | 10% | 1% | -0.003 |
| e03 out at min 30 if best < +0.10 R | +0.140 | 1,735,210 | 183,703 | +0.116 | -0.017 (-2.1) | 15% | 9% | -0.007 |
| e04 out at min 60 if best < +0.25 R | +0.126 | 1,570,977 | 180,503 | +0.103 | -0.030 (-2.8) | 20% | 12% | -0.004 |
| e05 1m close through the array | +0.032 | 399,843 | 183,660 | +0.009 | -0.125 (-3.9) | 91% | 55% | -0.039 |
| e06 5m close through the array | +0.042 | 522,172 | 183,967 | +0.019 | -0.115 (-4.0) | 82% | 46% | -0.034 |
| e07 stop to entry after +1.0 R | +0.130 | 1,622,233 | 149,301 | +0.107 | -0.026 (-1.9) | 22% | 13% | -0.001 |
| e08 stop to entry after +1.5 R | +0.148 | 1,845,373 | 181,005 | +0.125 | -0.008 (-1.0) | 11% | 5% | +0.002 |
| e09 stop half as far, same size | +0.071 | 886,467 | 134,924 | +0.048 | -0.085 (-3.9) | 97% | 34% | -0.027 |
| e10 stop to -0.5 R from min 120 | +0.124 | 1,545,489 | 171,342 | +0.101 | -0.032 (-2.7) | 38% | 10% | +0.003 |

Rule (pre-registered): at least +0.02 R better with paired t of 2 or more and drawdown not worse. None is close; the
best, e01, is the best of 48 study cells on the same data and adds 0.0007 R. A cut that reaches many losers also kills
winners worth about 2.5 to 3.7 R each, and one lost winner pays for several saved losers. e07 (break-even after +1 R)
is the nearest to "smoother, not better": drawdown 24% lower for 0.026 R less a trade (just under the quarter the rule
asks). On 2016-18 every switched trade is still about flat (+0.00 to +0.03 R, negative at 2x costs).

## The 16 stacked states (`results/c45_states16.txt`)
No cell passes gate 1 (bar 4.13) and none is better than the rest of H0188 with t of 2 or more. Seven of 16 cells have
under 300 trades. The strongest cell with enough trades: yield rising, bull, no news, SMT with the trade: 329 trades,
+0.348 R, t 2.48, against the rest t 1.36; the same cell on 2016-18 is +0.162 R on 602 trades, t 1.78, against the rest
t 1.54. That is the one place the two periods agree, it does not meet the rule, and it is one of 16 cells; it is noted,
not a candidate. A 2023-26 look for this cell was pre-registered (e4ab5be) and CANCELLED by the coordinator on the
reviewer's advice before anything was read (the cell failed its own rule; holdout looks stay 2 of 5). It is a lead
that was not tested; only its 2023-26 trade count was seen (660 trades on 176 days). Second: yield rising, bear, no news, no SMT: 916 trades, +0.387 R, t 2.40, but 153 trades and -0.021 R
on 2016-18.

## Reproduce
    python3 runs/loop/exitpath.py --study | --build | --score | --diagnose
    python3 runs/loop/states16.py discovery | extra
