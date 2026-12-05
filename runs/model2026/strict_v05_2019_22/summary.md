# strict v0.5: 2019-03-29 to 2022-12-30

Config 17fb60ae0f, commit f638c3d. Setups: S1, S4, S5, S11, S20, S19, S12, S22, S6, S21, S18, S15, S9.
Gates logged only: L03_calendar, L04_bias, L04_side.

## Score

- sessions: 971
- trades: 139
- days_traded: 122
- win_rate: 0.360
- median_stop_frac: 0.001
- mean_R_gross: 0.044
- sum_R_gross: 6.063
- t_R_gross: 0.275
- maxdd_R_gross: 13.439
- mean_R_mini: -0.010
- sum_R_mini: -1.403
- t_R_mini: -0.063
- maxdd_R_mini: 17.311
- mean_R_micro: -0.342
- sum_R_micro: -47.528
- t_R_micro: -2.043
- maxdd_R_micro: 54.473
- mean_R_micro_now: -0.124
- sum_R_micro_now: -17.297
- t_R_micro_now: -0.774
- maxdd_R_micro_now: 28.937
- usd_micro: -795.220
- usd_at_1k_risk_micro_costs: -47528.123
- usd_at_1k_risk_mini_costs: -1402.872

## By setup (R after Schwab micro costs)

| setup | n | win | mean_R | sum_R |
|---|---|---|---|---|
| S1 | 14 | 43% | -0.631 | -8.8 |
| S11 | 31 | 32% | -0.005 | -0.2 |
| S12 | 10 | 40% | -0.314 | -3.1 |
| S18 | 2 | 100% | 1.289 | 2.6 |
| S19 | 2 | 0% | -1.876 | -3.8 |
| S20 | 14 | 36% | -0.563 | -7.9 |
| S21 | 2 | 100% | 0.805 | 1.6 |
| S4 | 15 | 47% | -0.337 | -5.1 |
| S5 | 40 | 30% | -0.336 | -13.4 |
| S6 | 2 | 0% | -1.306 | -2.6 |
| S9 | 7 | 29% | -0.980 | -6.9 |

## By exit

| reason | n | win | mean_R | sum_R |
|---|---|---|---|---|
| be_stop | 8 | 100% | 1.812 | 14.5 |
| stop | 83 | 0% | -1.443 | -119.8 |
| target | 5 | 100% | 2.521 | 12.6 |
| target2 | 10 | 100% | 3.729 | 37.3 |
| time_test | 8 | 25% | -0.637 | -5.1 |
| trail_stop | 25 | 100% | 0.517 | 12.9 |

## By year

| year | n | win | mean_R | sum_R |
|---|---|---|---|---|
| 2019.000 | 35.000 | 40% | -0.831 | -29.1 |
| 2020.000 | 36.000 | 31% | -0.308 | -11.1 |
| 2021.000 | 40.000 | 45% | -0.136 | -5.4 |
| 2022.000 | 28.000 | 25% | -0.069 | -1.9 |

## Loss study on R before costs: cuts whose trades did worst against the rest (day-clustered t, worst first)

29 cuts were tried, so a few |t| above 2 are expected by chance alone.

| cut | n | share_of_trades | mean_R | mean_R_rest | diff | t | win | share_of_losses | sum_R |
|---|---|---|---|---|---|---|---|---|---|
| weekday Tue | 35 | 25% | -0.371 | 0.183 | -0.554 | -1.76 | 20% | 29% | -13.0 |
| entry 09:30-09:59 | 94 | 68% | -0.148 | 0.443 | -0.591 | -1.70 | 29% | 79% | -13.9 |
| daily overlap: highest third | 48 | 35% | -0.251 | 0.199 | -0.451 | -1.47 | 27% | 38% | -12.1 |
| reward to risk at entry: lowest third | 47 | 34% | -0.187 | 0.161 | -0.348 | -1.24 | 38% | 32% | -8.8 |
| year 2019 | 35 | 25% | -0.236 | 0.138 | -0.374 | -1.23 | 40% | 25% | -8.3 |
| stop distance: lowest third | 47 | 34% | -0.186 | 0.161 | -0.346 | -1.11 | 32% | 35% | -8.7 |
| levels at the entry: lowest third | 63 | 45% | -0.118 | 0.177 | -0.295 | -0.93 | 32% | 50% | -7.4 |
| FAILS L04_bias | 25 | 18% | -0.177 | 0.092 | -0.270 | -0.85 | 36% | 19% | -4.4 |
| bias age: highest third | 50 | 36% | -0.111 | 0.131 | -0.242 | -0.78 | 34% | 36% | -5.6 |
| weekday Fri | 28 | 20% | -0.110 | 0.082 | -0.193 | -0.54 | 36% | 21% | -3.1 |
| setup S5 | 40 | 29% | -0.073 | 0.091 | -0.164 | -0.45 | 30% | 33% | -2.9 |
| stop distance: highest third | 47 | 34% | -0.022 | 0.077 | -0.099 | -0.31 | 34% | 35% | -1.0 |
| displacement: highest third | 28 | 20% | -0.002 | 0.055 | -0.057 | -0.15 | 36% | 20% | -0.1 |
| weekday Thu | 29 | 21% | 0.012 | 0.052 | -0.039 | -0.10 | 38% | 21% | 0.4 |
| year 2022 | 28 | 20% | 0.128 | 0.022 | 0.106 | 0.23 | 25% | 23% | 3.6 |
| year 2020 | 36 | 26% | 0.111 | 0.020 | 0.090 | 0.23 | 31% | 27% | 4.0 |
| levels at the entry: highest third | 58 | 42% | 0.099 | 0.004 | 0.094 | 0.28 | 34% | 41% | 5.7 |
| year 2021 | 40 | 29% | 0.169 | -0.007 | 0.176 | 0.53 | 45% | 25% | 6.8 |
| daily overlap: lowest third | 47 | 34% | 0.169 | -0.020 | 0.189 | 0.53 | 38% | 34% | 7.9 |
| reward to risk at entry: highest third | 47 | 34% | 0.195 | -0.034 | 0.229 | 0.59 | 34% | 35% | 9.2 |
| bias age: lowest third | 72 | 52% | 0.137 | -0.056 | 0.193 | 0.61 | 36% | 53% | 9.8 |
| day tag nfp_week | 29 | 21% | 0.297 | -0.023 | 0.320 | 0.67 | 34% | 21% | 8.6 |
| setup S11 | 31 | 22% | 0.436 | -0.069 | 0.504 | 1.02 | 32% | 24% | 13.5 |
| short | 49 | 35% | 0.383 | -0.141 | 0.524 | 1.44 | 37% | 33% | 18.8 |
| FAILS L04_side | 41 | 29% | 0.493 | -0.144 | 0.637 | 1.55 | 37% | 28% | 20.2 |

## Cuts that did best

| cut | n | share_of_trades | mean_R | mean_R_rest | diff | t | win | share_of_losses | sum_R |
|---|---|---|---|---|---|---|---|---|---|
| weekday Wed | 42 | 30% | 0.641 | -0.215 | 0.856 | 2.17 | 52% | 23% | 26.9 |
| entry inside a macro | 38 | 27% | 0.635 | -0.179 | 0.814 | 1.97 | 50% | 22% | 24.1 |
| displacement: lowest third | 28 | 20% | 0.607 | -0.098 | 0.705 | 1.83 | 57% | 12% | 17.0 |
| against the bias | 41 | 29% | 0.493 | -0.144 | 0.637 | 1.55 | 37% | 28% | 20.2 |
| FAILS L04_side | 41 | 29% | 0.493 | -0.144 | 0.637 | 1.55 | 37% | 28% | 20.2 |
| short | 49 | 35% | 0.383 | -0.141 | 0.524 | 1.44 | 37% | 33% | 18.8 |
| setup S11 | 31 | 22% | 0.436 | -0.069 | 0.504 | 1.02 | 32% | 24% | 13.5 |
| day tag nfp_week | 29 | 21% | 0.297 | -0.023 | 0.320 | 0.67 | 34% | 21% | 8.6 |
| bias age: lowest third | 72 | 52% | 0.137 | -0.056 | 0.193 | 0.61 | 36% | 53% | 9.8 |
| reward to risk at entry: highest third | 47 | 34% | 0.195 | -0.034 | 0.229 | 0.59 | 34% | 35% | 9.2 |

## Signals

7292 signals, 235 orders placed, 131 arrived while a position was open.

- blocked by L13_done: 4211
- blocked by L08_array: 3603
- blocked by L16b_level: 3503
- blocked by L16a_calendar: 2484
- blocked by L06_level: 2261
- blocked by L10_stop: 846
- blocked by L11_target: 779
- blocked by L13_calendar: 685
- blocked by L01_january: 500
- blocked by L01_regime: 249
- blocked by L16e_after_stop: 181
- blocked by L14_size: 63
- blocked by L16d_add_half: 31
