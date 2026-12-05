# strict: 2019-03-29 to 2022-12-30

Config b260591f51, commit 23a56ac. Setups: S1, S4, S5, S11, S20.
Gates logged only: none.

## Score

- sessions: 971
- trades: 80
- days_traded: 78
- win_rate: 0.200
- median_stop_frac: 0.001
- mean_R_gross: -0.159
- sum_R_gross: -12.726
- t_R_gross: -0.683
- maxdd_R_gross: 20.343
- mean_R_mini: -0.201
- sum_R_mini: -16.102
- t_R_mini: -0.859
- maxdd_R_mini: 22.462
- mean_R_micro: -0.462
- sum_R_micro: -36.959
- t_R_micro: -1.890
- maxdd_R_micro: 40.250
- mean_R_micro_now: -0.291
- sum_R_micro_now: -23.251
- t_R_micro_now: -1.226
- maxdd_R_micro_now: 28.638
- usd_micro: -959.320
- usd_at_1k_risk_micro_costs: -36958.517
- usd_at_1k_risk_mini_costs: -16101.928

## By setup (R after Schwab micro costs)

| setup | n | win | mean_R | sum_R |
|---|---|---|---|---|
| S1 | 9 | 11% | -0.971 | -8.7 |
| S11 | 3 | 33% | -0.966 | -2.9 |
| S20 | 8 | 12% | -0.732 | -5.9 |
| S4 | 10 | 40% | -0.167 | -1.7 |
| S5 | 50 | 18% | -0.356 | -17.8 |

## By exit

| reason | n | win | mean_R | sum_R |
|---|---|---|---|---|
| be_stop | 5 | 100% | 0.860 | 4.3 |
| flat | 1 | 100% | 6.040 | 6.0 |
| stop | 61 | 0% | -1.358 | -82.8 |
| target | 2 | 100% | 1.765 | 3.5 |
| target2 | 7 | 100% | 4.885 | 34.2 |
| time_test | 4 | 25% | -0.549 | -2.2 |

## By year

| year | n | win | mean_R | sum_R |
|---|---|---|---|---|
| 2019.000 | 18.000 | 17% | -1.102 | -19.8 |
| 2020.000 | 22.000 | 18% | -0.366 | -8.0 |
| 2021.000 | 23.000 | 30% | -0.182 | -4.2 |
| 2022.000 | 17.000 | 12% | -0.288 | -4.9 |

## Loss study: cuts whose trades did worst against the rest (day-clustered t, worst first)

17 cuts were tried, so a few |t| above 2 are expected by chance alone.

| cut | n | share_of_trades | mean_R | mean_R_rest | diff | t | win | share_of_losses | sum_R |
|---|---|---|---|---|---|---|---|---|---|
| stop distance: lowest third | 27 | 34% | -1.157 | -0.108 | -1.049 | -2.51 | 11% | 44% | -31.2 |
| daily overlap: highest third | 27 | 34% | -0.844 | -0.268 | -0.576 | -1.37 | 15% | 37% | -22.8 |
| bias age: highest third | 28 | 35% | -0.695 | -0.336 | -0.359 | -0.71 | 11% | 40% | -19.5 |
| reward to risk at entry: lowest third | 27 | 34% | -0.535 | -0.425 | -0.111 | -0.25 | 26% | 31% | -14.5 |
| entry inside a macro | 22 | 28% | -0.552 | -0.428 | -0.125 | -0.21 | 14% | 32% | -12.2 |
| weekday Fri | 20 | 25% | -0.524 | -0.441 | -0.083 | -0.18 | 30% | 24% | -10.5 |
| levels at the entry: highest third | 30 | 38% | -0.477 | -0.453 | -0.024 | -0.05 | 27% | 37% | -14.3 |
| short | 30 | 38% | -0.458 | -0.464 | 0.006 | 0.01 | 17% | 39% | -13.7 |
| levels at the entry: lowest third | 36 | 45% | -0.413 | -0.502 | 0.088 | 0.18 | 14% | 46% | -14.9 |
| weekday Wed | 22 | 28% | -0.366 | -0.498 | 0.133 | 0.23 | 18% | 28% | -8.1 |
| year 2020 | 22 | 28% | -0.366 | -0.498 | 0.133 | 0.23 | 18% | 28% | -8.0 |
| setup S5 | 50 | 62% | -0.356 | -0.639 | 0.283 | 0.63 | 18% | 63% | -17.8 |
| year 2021 | 23 | 29% | -0.182 | -0.575 | 0.394 | 0.79 | 30% | 23% | -4.2 |
| reward to risk at entry: highest third | 27 | 34% | -0.113 | -0.640 | 0.526 | 0.88 | 22% | 33% | -3.1 |
| stop distance: highest third | 27 | 34% | -0.095 | -0.649 | 0.554 | 1.18 | 30% | 25% | -2.6 |
| bias age: lowest third | 38 | 48% | -0.052 | -0.833 | 0.781 | 1.63 | 32% | 41% | -2.0 |
| daily overlap: lowest third | 27 | 34% | 0.315 | -0.858 | 1.173 | 1.92 | 33% | 28% | 8.5 |

## Cuts that did best

| cut | n | share_of_trades | mean_R | mean_R_rest | diff | t | win | share_of_losses | sum_R |
|---|---|---|---|---|---|---|---|---|---|
| daily overlap: lowest third | 27 | 34% | 0.315 | -0.858 | 1.173 | 1.92 | 33% | 28% | 8.5 |
| bias age: lowest third | 38 | 48% | -0.052 | -0.833 | 0.781 | 1.63 | 32% | 41% | -2.0 |
| stop distance: highest third | 27 | 34% | -0.095 | -0.649 | 0.554 | 1.18 | 30% | 25% | -2.6 |
| reward to risk at entry: highest third | 27 | 34% | -0.113 | -0.640 | 0.526 | 0.88 | 22% | 33% | -3.1 |
| year 2021 | 23 | 29% | -0.182 | -0.575 | 0.394 | 0.79 | 30% | 23% | -4.2 |
| setup S5 | 50 | 62% | -0.356 | -0.639 | 0.283 | 0.63 | 18% | 63% | -17.8 |
| year 2020 | 22 | 28% | -0.366 | -0.498 | 0.133 | 0.23 | 18% | 28% | -8.0 |
| weekday Wed | 22 | 28% | -0.366 | -0.498 | 0.133 | 0.23 | 18% | 28% | -8.1 |
| levels at the entry: lowest third | 36 | 45% | -0.413 | -0.502 | 0.088 | 0.18 | 14% | 46% | -14.9 |
| short | 30 | 38% | -0.458 | -0.464 | 0.006 | 0.01 | 17% | 39% | -13.7 |

## Signals

6321 signals, 149 orders placed, 45 arrived while a position was open.

- blocked by L13_done: 3507
- blocked by L16b_level: 3149
- blocked by L06_level: 2148
- blocked by L16a_calendar: 2092
- blocked by L08_array: 1776
- blocked by L04_side: 793
- blocked by L10_stop: 754
- blocked by L11_target: 751
- blocked by L03_calendar: 722
- blocked by L04_bias: 715
- blocked by L13_calendar: 612
- blocked by L01_january: 462
- blocked by L01_regime: 237
- blocked by L16e_after_stop: 103
- blocked by L14_size: 29
