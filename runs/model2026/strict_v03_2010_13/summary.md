# strict v0.3: 2010-11-26 to 2013-12-31

Config 2b60877400, commit 4ad5664. Setups: S1, S4, S5, S11, S20, S19, S12, S22, S6, S21, S23, S18, S15, S9.
Gates logged only: L01_january, L03_calendar, L04_side.

## Score

- sessions: 790
- trades: 183
- days_traded: 137
- win_rate: 0.208
- median_stop_frac: 0.001
- mean_R_gross: -0.072
- sum_R_gross: -13.185
- t_R_gross: -0.379
- maxdd_R_gross: 27.263
- mean_R_mini: -0.349
- sum_R_mini: -63.946
- t_R_mini: -1.803
- maxdd_R_mini: 68.907
- mean_R_micro: -2.063
- sum_R_micro: -377.550
- t_R_micro: -7.129
- maxdd_R_micro: 381.760
- mean_R_micro_now: -0.284
- sum_R_micro_now: -51.899
- t_R_micro_now: -1.471
- maxdd_R_micro_now: 56.861
- usd_micro: -2572.720
- usd_at_1k_risk_micro_costs: -377549.508
- usd_at_1k_risk_mini_costs: -63945.553

## By setup (R after Schwab micro costs)

| setup | n | win | mean_R | sum_R |
|---|---|---|---|---|
| S1 | 23 | 17% | -3.916 | -90.1 |
| S11 | 40 | 20% | -2.170 | -86.8 |
| S12 | 9 | 22% | -1.921 | -17.3 |
| S15 | 1 | 100% | 0.565 | 0.6 |
| S18 | 2 | 0% | -2.630 | -5.3 |
| S19 | 1 | 0% | -2.640 | -2.6 |
| S20 | 13 | 23% | -1.847 | -24.0 |
| S21 | 7 | 29% | -3.620 | -25.3 |
| S23 | 4 | 0% | -5.305 | -21.2 |
| S4 | 19 | 32% | -1.061 | -20.2 |
| S5 | 36 | 28% | -0.802 | -28.9 |
| S6 | 5 | 0% | -1.893 | -9.5 |
| S9 | 23 | 9% | -2.042 | -47.0 |

## By exit

| reason | n | win | mean_R | sum_R |
|---|---|---|---|---|
| be_stop | 10 | 100% | 0.190 | 1.9 |
| flat | 3 | 100% | 2.945 | 8.8 |
| parent | 3 | 0% | -1.167 | -3.5 |
| stop | 119 | 0% | -3.296 | -392.2 |
| target | 8 | 100% | 2.261 | 18.1 |
| target2 | 15 | 100% | 2.850 | 42.7 |
| time_test | 25 | 8% | -2.136 | -53.4 |

## By year

| year | n | win | mean_R | sum_R |
|---|---|---|---|---|
| 2010.000 | 5.000 | 20% | -2.549 | -12.7 |
| 2011.000 | 56.000 | 16% | -2.394 | -134.1 |
| 2012.000 | 64.000 | 23% | -1.637 | -104.8 |
| 2013.000 | 58.000 | 22% | -2.172 | -126.0 |

## Loss study on R before costs: cuts whose trades did worst against the rest (day-clustered t, worst first)

33 cuts were tried, so a few |t| above 2 are expected by chance alone.

| cut | n | share_of_trades | mean_R | mean_R_rest | diff | t | win | share_of_losses | sum_R |
|---|---|---|---|---|---|---|---|---|---|
| day tag nfp_week | 34 | 19% | -0.521 | 0.030 | -0.551 | -1.68 | 21% | 21% | -17.7 |
| daily overlap: lowest third | 61 | 33% | -0.436 | 0.110 | -0.546 | -1.62 | 13% | 37% | -26.6 |
| setup S9 | 23 | 13% | -0.503 | -0.010 | -0.493 | -1.61 | 9% | 13% | -11.6 |
| weekday Tue | 39 | 21% | -0.550 | 0.057 | -0.607 | -1.58 | 13% | 28% | -21.4 |
| levels at the entry: highest third | 63 | 34% | -0.413 | 0.107 | -0.519 | -1.54 | 17% | 38% | -26.0 |
| displacement: lowest third | 44 | 24% | -0.399 | 0.031 | -0.430 | -1.47 | 14% | 26% | -17.5 |
| entry 07:00-09:29 | 36 | 20% | -0.369 | 0.001 | -0.370 | -1.15 | 22% | 18% | -13.3 |
| entry inside a macro | 68 | 37% | -0.325 | 0.078 | -0.403 | -1.14 | 16% | 42% | -22.1 |
| setup S1 | 23 | 13% | -0.376 | -0.028 | -0.348 | -0.92 | 17% | 12% | -8.7 |
| displacement: highest third | 54 | 30% | -0.253 | 0.004 | -0.257 | -0.73 | 22% | 28% | -13.7 |
| entry 10:00-11:29 | 27 | 15% | -0.308 | -0.031 | -0.277 | -0.67 | 15% | 16% | -8.3 |
| daily overlap: highest third | 61 | 33% | -0.199 | -0.008 | -0.191 | -0.53 | 23% | 34% | -12.2 |
| year 2011 | 56 | 31% | -0.227 | -0.004 | -0.223 | -0.45 | 16% | 33% | -12.7 |
| stop distance: lowest third | 61 | 33% | -0.158 | -0.029 | -0.129 | -0.35 | 18% | 39% | -9.6 |
| entry 09:30-09:59 | 103 | 56% | -0.131 | 0.004 | -0.135 | -0.34 | 21% | 58% | -13.5 |
| bias age: highest third | 92 | 50% | -0.098 | -0.046 | -0.052 | -0.14 | 23% | 51% | -9.0 |
| reward to risk at entry: highest third | 61 | 33% | -0.116 | -0.050 | -0.065 | -0.13 | 11% | 42% | -7.0 |
| stop distance: highest third | 61 | 33% | -0.092 | -0.062 | -0.030 | -0.09 | 23% | 28% | -5.6 |
| weekday Thu | 37 | 20% | -0.083 | -0.069 | -0.014 | -0.04 | 22% | 18% | -3.1 |
| month 02 | 21 | 11% | -0.059 | -0.074 | 0.015 | 0.04 | 33% | 10% | -1.2 |
| year 2013 | 58 | 32% | -0.052 | -0.082 | 0.030 | 0.08 | 22% | 31% | -3.0 |
| bias age: lowest third | 91 | 50% | -0.046 | -0.098 | 0.052 | 0.14 | 19% | 49% | -4.2 |
| levels at the entry: lowest third | 77 | 42% | -0.034 | -0.100 | 0.066 | 0.21 | 21% | 41% | -2.6 |
| weekday Wed | 51 | 28% | 0.131 | -0.151 | 0.282 | 0.52 | 20% | 27% | 6.7 |
| year 2012 | 64 | 35% | 0.056 | -0.141 | 0.198 | 0.53 | 23% | 33% | 3.6 |

## Cuts that did best

| cut | n | share_of_trades | mean_R | mean_R_rest | diff | t | win | share_of_losses | sum_R |
|---|---|---|---|---|---|---|---|---|---|
| second or later trade of the day | 46 | 25% | 0.465 | -0.252 | 0.717 | 1.63 | 24% | 20% | 21.4 |
| short | 89 | 49% | 0.235 | -0.363 | 0.598 | 1.60 | 21% | 45% | 20.9 |
| FAILS L04_side | 57 | 31% | 0.348 | -0.262 | 0.611 | 1.21 | 25% | 30% | 19.9 |
| against the bias | 57 | 31% | 0.348 | -0.262 | 0.611 | 1.21 | 25% | 30% | 19.9 |
| setup S11 | 40 | 22% | 0.255 | -0.163 | 0.418 | 0.80 | 20% | 25% | 10.2 |
| setup S5 | 36 | 20% | 0.213 | -0.142 | 0.354 | 0.79 | 28% | 19% | 7.7 |
| weekday Fri | 47 | 26% | 0.143 | -0.146 | 0.289 | 0.75 | 26% | 23% | 6.7 |
| reward to risk at entry: lowest third | 61 | 33% | 0.093 | -0.154 | 0.247 | 0.73 | 33% | 26% | 5.7 |
| year 2012 | 64 | 35% | 0.056 | -0.141 | 0.198 | 0.53 | 23% | 33% | 3.6 |
| weekday Wed | 51 | 28% | 0.131 | -0.151 | 0.282 | 0.52 | 20% | 27% | 6.7 |

## Signals

6129 signals, 333 orders placed, 371 arrived while a position was open.

- blocked by L08_array: 2998
- blocked by L13_done: 2809
- blocked by L16b_level: 2470
- blocked by L16a_calendar: 2066
- blocked by L06_level: 1487
- blocked by L11_target: 641
- blocked by L04_bias: 636
- blocked by L13_calendar: 589
- blocked by L16e_after_stop: 248
- blocked by L10_stop: 231
- blocked by L01_regime: 215
- blocked by L16d_add_half: 131
