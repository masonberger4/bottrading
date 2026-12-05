# strict v0.5b: 2019-03-29 to 2022-12-30

Config 9a3f9e35a4, commit f638c3d. Setups: S1, S4, S5, S11, S20, S19, S12, S22, S6, S21, S18, S15, S9.
Gates logged only: none.

## Score

- sessions: 971
- trades: 90
- days_traded: 76
- win_rate: 0.333
- median_stop_frac: 0.001
- mean_R_gross: -0.115
- sum_R_gross: -10.358
- t_R_gross: -0.653
- maxdd_R_gross: 15.311
- mean_R_mini: -0.165
- sum_R_mini: -14.878
- t_R_mini: -0.933
- maxdd_R_mini: 16.701
- mean_R_micro: -0.476
- sum_R_micro: -42.802
- t_R_micro: -2.519
- maxdd_R_micro: 42.802
- mean_R_micro_now: -0.271
- sum_R_micro_now: -24.401
- t_R_micro_now: -1.516
- maxdd_R_micro_now: 25.397
- usd_micro: -1213.120
- usd_at_1k_risk_micro_costs: -42802.431
- usd_at_1k_risk_mini_costs: -14878.023

## By setup (R after Schwab micro costs)

| setup | n | win | mean_R | sum_R |
|---|---|---|---|---|
| S1 | 9 | 22% | -0.850 | -7.7 |
| S11 | 11 | 18% | -1.333 | -14.7 |
| S12 | 9 | 56% | 0.667 | 6.0 |
| S18 | 2 | 100% | 1.289 | 2.6 |
| S19 | 2 | 0% | -1.876 | -3.8 |
| S20 | 8 | 25% | -0.590 | -4.7 |
| S21 | 2 | 100% | 0.805 | 1.6 |
| S4 | 11 | 45% | -0.380 | -4.2 |
| S5 | 28 | 29% | -0.364 | -10.2 |
| S6 | 2 | 0% | -1.306 | -2.6 |
| S9 | 6 | 33% | -0.870 | -5.2 |

## By exit

| reason | n | win | mean_R | sum_R |
|---|---|---|---|---|
| be_stop | 6 | 100% | 0.991 | 5.9 |
| stop | 55 | 0% | -1.432 | -78.8 |
| target | 3 | 100% | 3.551 | 10.7 |
| target2 | 2 | 100% | 4.471 | 8.9 |
| time_test | 6 | 17% | -0.664 | -4.0 |
| trail_stop | 18 | 100% | 0.801 | 14.4 |

## By year

| year | n | win | mean_R | sum_R |
|---|---|---|---|---|
| 2019.000 | 22.000 | 27% | -1.163 | -25.6 |
| 2020.000 | 23.000 | 35% | -0.182 | -4.2 |
| 2021.000 | 27.000 | 41% | -0.319 | -8.6 |
| 2022.000 | 18.000 | 28% | -0.245 | -4.4 |

## Loss study on R before costs: cuts whose trades did worst against the rest (day-clustered t, worst first)

20 cuts were tried, so a few |t| above 2 are expected by chance alone.

| cut | n | share_of_trades | mean_R | mean_R_rest | diff | t | win | share_of_losses | sum_R |
|---|---|---|---|---|---|---|---|---|---|
| year 2019 | 22 | 24% | -0.555 | 0.027 | -0.582 | -2.12 | 27% | 28% | -12.2 |
| entry 09:30-09:59 | 59 | 66% | -0.357 | 0.345 | -0.702 | -1.83 | 25% | 78% | -21.0 |
| stop distance: lowest third | 30 | 33% | -0.451 | 0.053 | -0.504 | -1.42 | 17% | 41% | -13.5 |
| daily overlap: highest third | 30 | 33% | -0.439 | 0.047 | -0.486 | -1.36 | 17% | 41% | -13.2 |
| reward to risk at entry: lowest third | 30 | 33% | -0.396 | 0.025 | -0.421 | -1.35 | 30% | 34% | -11.9 |
| levels at the entry: lowest third | 39 | 43% | -0.318 | 0.040 | -0.357 | -1.02 | 28% | 48% | -12.4 |
| bias age: highest third | 42 | 47% | -0.281 | 0.030 | -0.311 | -0.89 | 29% | 49% | -11.8 |
| weekday Fri | 20 | 22% | -0.252 | -0.076 | -0.176 | -0.55 | 40% | 21% | -5.0 |
| levels at the entry: highest third | 38 | 42% | -0.192 | -0.059 | -0.134 | -0.37 | 29% | 43% | -7.3 |
| stop distance: highest third | 30 | 33% | -0.138 | -0.104 | -0.034 | -0.10 | 33% | 33% | -4.1 |
| setup S5 | 28 | 31% | -0.132 | -0.108 | -0.024 | -0.06 | 29% | 35% | -3.7 |
| year 2021 | 27 | 30% | -0.066 | -0.136 | 0.070 | 0.19 | 41% | 27% | -1.8 |
| weekday Thu | 22 | 24% | -0.048 | -0.137 | 0.089 | 0.20 | 32% | 26% | -1.1 |
| reward to risk at entry: highest third | 30 | 33% | 0.043 | -0.194 | 0.237 | 0.56 | 40% | 30% | 1.3 |
| bias age: lowest third | 48 | 53% | 0.030 | -0.281 | 0.311 | 0.89 | 38% | 51% | 1.4 |
| daily overlap: lowest third | 30 | 33% | 0.126 | -0.236 | 0.362 | 0.90 | 43% | 29% | 3.8 |
| year 2020 | 23 | 26% | 0.216 | -0.229 | 0.445 | 0.92 | 35% | 24% | 5.0 |
| short | 35 | 39% | 0.150 | -0.284 | 0.434 | 1.07 | 31% | 39% | 5.3 |
| entry inside a macro | 24 | 27% | 0.579 | -0.367 | 0.946 | 1.82 | 46% | 22% | 13.9 |
| weekday Wed | 26 | 29% | 0.521 | -0.374 | 0.894 | 1.89 | 50% | 22% | 13.5 |

## Cuts that did best

| cut | n | share_of_trades | mean_R | mean_R_rest | diff | t | win | share_of_losses | sum_R |
|---|---|---|---|---|---|---|---|---|---|
| weekday Wed | 26 | 29% | 0.521 | -0.374 | 0.894 | 1.89 | 50% | 22% | 13.5 |
| entry inside a macro | 24 | 27% | 0.579 | -0.367 | 0.946 | 1.82 | 46% | 22% | 13.9 |
| short | 35 | 39% | 0.150 | -0.284 | 0.434 | 1.07 | 31% | 39% | 5.3 |
| year 2020 | 23 | 26% | 0.216 | -0.229 | 0.445 | 0.92 | 35% | 24% | 5.0 |
| daily overlap: lowest third | 30 | 33% | 0.126 | -0.236 | 0.362 | 0.90 | 43% | 29% | 3.8 |
| bias age: lowest third | 48 | 53% | 0.030 | -0.281 | 0.311 | 0.89 | 38% | 51% | 1.4 |
| reward to risk at entry: highest third | 30 | 33% | 0.043 | -0.194 | 0.237 | 0.56 | 40% | 30% | 1.3 |
| weekday Thu | 22 | 24% | -0.048 | -0.137 | 0.089 | 0.20 | 32% | 26% | -1.1 |
| year 2021 | 27 | 30% | -0.066 | -0.136 | 0.070 | 0.19 | 41% | 27% | -1.8 |
| setup S5 | 28 | 31% | -0.132 | -0.108 | -0.024 | -0.06 | 29% | 35% | -3.7 |

## Signals

7277 signals, 147 orders placed, 97 arrived while a position was open.

- blocked by L13_done: 4145
- blocked by L08_array: 3579
- blocked by L16b_level: 3510
- blocked by L16a_calendar: 2484
- blocked by L06_level: 2267
- blocked by L03_calendar: 880
- blocked by L10_stop: 847
- blocked by L04_side: 793
- blocked by L11_target: 777
- blocked by L04_bias: 759
- blocked by L13_calendar: 685
- blocked by L01_january: 500
- blocked by L01_regime: 249
- blocked by L16e_after_stop: 132
- blocked by L14_size: 63
- blocked by L16d_add_half: 19
