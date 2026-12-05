# strict v0.2: 2019-03-29 to 2022-12-30

Config a8fd0a35de, commit cc9ffc5. Setups: S1, S4, S5, S11, S20.
Gates logged only: L01_january, L03_calendar, L04_side.

## Score

- sessions: 971
- trades: 96
- days_traded: 93
- win_rate: 0.260
- median_stop_frac: 0.001
- mean_R_gross: 0.217
- sum_R_gross: 20.828
- t_R_gross: 0.852
- maxdd_R_gross: 13.122
- mean_R_mini: 0.168
- sum_R_mini: 16.153
- t_R_mini: 0.659
- maxdd_R_mini: 14.348
- mean_R_micro: -0.133
- sum_R_micro: -12.727
- t_R_micro: -0.506
- maxdd_R_micro: 36.975
- mean_R_micro_now: 0.064
- sum_R_micro_now: 6.178
- t_R_micro_now: 0.250
- maxdd_R_micro_now: 22.456
- usd_micro: 690.640
- usd_at_1k_risk_micro_costs: -12726.792
- usd_at_1k_risk_mini_costs: 16153.361

## By setup (R after Schwab micro costs)

| setup | n | win | mean_R | sum_R |
|---|---|---|---|---|
| S1 | 12 | 25% | -0.824 | -9.9 |
| S11 | 27 | 26% | 0.308 | 8.3 |
| S20 | 9 | 11% | -0.795 | -7.2 |
| S4 | 13 | 38% | -0.283 | -3.7 |
| S5 | 35 | 26% | -0.009 | -0.3 |

## By exit

| reason | n | win | mean_R | sum_R |
|---|---|---|---|---|
| be_stop | 5 | 100% | 0.694 | 3.5 |
| flat | 1 | 100% | 3.039 | 3.0 |
| stop | 66 | 0% | -1.421 | -93.8 |
| target | 3 | 100% | 3.329 | 10.0 |
| target2 | 14 | 100% | 4.863 | 68.1 |
| time_test | 7 | 29% | -0.505 | -3.5 |

## By year

| year | n | win | mean_R | sum_R |
|---|---|---|---|---|
| 2019.000 | 20.000 | 30% | -0.498 | -10.0 |
| 2020.000 | 25.000 | 24% | -0.024 | -0.6 |
| 2021.000 | 25.000 | 24% | -0.428 | -10.7 |
| 2022.000 | 26.000 | 27% | 0.329 | 8.5 |

## Loss study on R before costs: cuts whose trades did worst against the rest (day-clustered t, worst first)

25 cuts were tried, so a few |t| above 2 are expected by chance alone.

| cut | n | share_of_trades | mean_R | mean_R_rest | diff | t | win | share_of_losses | sum_R |
|---|---|---|---|---|---|---|---|---|---|
| daily overlap: highest third | 32 | 33% | -0.295 | 0.473 | -0.768 | -1.72 | 19% | 35% | -9.4 |
| year 2021 | 25 | 26% | -0.170 | 0.353 | -0.523 | -1.10 | 24% | 27% | -4.3 |
| stop distance: lowest third | 32 | 33% | -0.177 | 0.414 | -0.591 | -1.08 | 16% | 38% | -5.7 |
| reward to risk at entry: lowest third | 32 | 33% | -0.067 | 0.359 | -0.426 | -0.97 | 34% | 29% | -2.2 |
| bias age: highest third | 45 | 47% | -0.024 | 0.430 | -0.454 | -0.91 | 22% | 47% | -1.1 |
| levels at the entry: lowest third | 47 | 49% | 0.013 | 0.412 | -0.399 | -0.79 | 21% | 55% | 0.6 |
| weekday Fri | 22 | 23% | -0.064 | 0.300 | -0.364 | -0.71 | 27% | 23% | -1.4 |
| entry 09:30-09:59 | 72 | 75% | 0.104 | 0.556 | -0.452 | -0.67 | 25% | 80% | 7.5 |
| weekday Tue | 21 | 22% | -0.127 | 0.313 | -0.441 | -0.65 | 10% | 25% | -2.7 |
| year 2019 | 20 | 21% | 0.097 | 0.249 | -0.152 | -0.22 | 30% | 21% | 1.9 |
| setup S5 | 35 | 36% | 0.231 | 0.209 | 0.022 | 0.04 | 26% | 38% | 8.1 |
| reward to risk at entry: highest third | 32 | 33% | 0.236 | 0.207 | 0.029 | 0.05 | 16% | 39% | 7.6 |
| daily overlap: lowest third | 32 | 33% | 0.339 | 0.156 | 0.183 | 0.32 | 28% | 34% | 10.8 |
| entry inside a macro | 27 | 28% | 0.388 | 0.150 | 0.238 | 0.36 | 22% | 30% | 10.5 |
| year 2020 | 25 | 26% | 0.377 | 0.161 | 0.216 | 0.37 | 24% | 25% | 9.4 |
| levels at the entry: highest third | 36 | 38% | 0.397 | 0.109 | 0.288 | 0.51 | 28% | 33% | 14.3 |
| day tag nfp_week | 23 | 24% | 0.539 | 0.116 | 0.423 | 0.64 | 26% | 24% | 12.4 |
| short | 33 | 34% | 0.447 | 0.096 | 0.351 | 0.66 | 30% | 32% | 14.8 |
| year 2022 | 26 | 27% | 0.528 | 0.101 | 0.426 | 0.71 | 27% | 26% | 13.7 |
| stop distance: highest third | 32 | 33% | 0.481 | 0.085 | 0.396 | 0.79 | 38% | 26% | 15.4 |
| bias age: lowest third | 51 | 53% | 0.430 | -0.024 | 0.454 | 0.91 | 29% | 53% | 21.9 |
| setup S11 | 27 | 28% | 0.756 | 0.006 | 0.750 | 1.07 | 26% | 27% | 20.4 |
| FAILS L04_side | 27 | 28% | 0.975 | -0.080 | 1.055 | 1.50 | 30% | 27% | 26.3 |
| against the bias | 27 | 28% | 0.975 | -0.080 | 1.055 | 1.50 | 30% | 27% | 26.3 |
| weekday Wed | 29 | 30% | 0.894 | -0.076 | 0.971 | 1.56 | 34% | 28% | 25.9 |

## Cuts that did best

| cut | n | share_of_trades | mean_R | mean_R_rest | diff | t | win | share_of_losses | sum_R |
|---|---|---|---|---|---|---|---|---|---|
| weekday Wed | 29 | 30% | 0.894 | -0.076 | 0.971 | 1.56 | 34% | 28% | 25.9 |
| against the bias | 27 | 28% | 0.975 | -0.080 | 1.055 | 1.50 | 30% | 27% | 26.3 |
| FAILS L04_side | 27 | 28% | 0.975 | -0.080 | 1.055 | 1.50 | 30% | 27% | 26.3 |
| setup S11 | 27 | 28% | 0.756 | 0.006 | 0.750 | 1.07 | 26% | 27% | 20.4 |
| bias age: lowest third | 51 | 53% | 0.430 | -0.024 | 0.454 | 0.91 | 29% | 53% | 21.9 |
| stop distance: highest third | 32 | 33% | 0.481 | 0.085 | 0.396 | 0.79 | 38% | 26% | 15.4 |
| year 2022 | 26 | 27% | 0.528 | 0.101 | 0.426 | 0.71 | 27% | 26% | 13.7 |
| short | 33 | 34% | 0.447 | 0.096 | 0.351 | 0.66 | 30% | 32% | 14.8 |
| day tag nfp_week | 23 | 24% | 0.539 | 0.116 | 0.423 | 0.64 | 26% | 24% | 12.4 |
| levels at the entry: highest third | 36 | 38% | 0.397 | 0.109 | 0.288 | 0.51 | 28% | 33% | 14.3 |

## Signals

4957 signals, 167 orders placed, 44 arrived while a position was open.

- blocked by L13_done: 2781
- blocked by L16b_level: 2387
- blocked by L08_array: 1776
- blocked by L16a_calendar: 1652
- blocked by L06_level: 1500
- blocked by L10_stop: 634
- blocked by L11_target: 590
- blocked by L04_bias: 519
- blocked by L13_calendar: 476
- blocked by L01_regime: 178
- blocked by L16e_after_stop: 84
- blocked by L14_size: 29
