# strict v0.3: 2019-03-29 to 2022-12-30

Config 2b60877400, commit e3bf637. Setups: S1, S4, S5, S11, S20, S19, S12, S22, S6, S21, S23, S18, S15, S9.
Gates logged only: L01_january, L03_calendar, L04_side.

## Score

- sessions: 971
- trades: 119
- days_traded: 104
- win_rate: 0.252
- median_stop_frac: 0.001
- mean_R_gross: 0.116
- sum_R_gross: 13.762
- t_R_gross: 0.547
- maxdd_R_gross: 17.819
- mean_R_mini: 0.064
- sum_R_mini: 7.568
- t_R_mini: 0.300
- maxdd_R_mini: 21.893
- mean_R_micro: -0.258
- sum_R_micro: -30.705
- t_R_micro: -1.166
- maxdd_R_micro: 53.765
- mean_R_micro_now: -0.047
- sum_R_micro_now: -5.561
- t_R_micro_now: -0.218
- maxdd_R_micro_now: 33.099
- usd_micro: 469.920
- usd_at_1k_risk_micro_costs: -30704.618
- usd_at_1k_risk_mini_costs: 7567.548

## By setup (R after Schwab micro costs)

| setup | n | win | mean_R | sum_R |
|---|---|---|---|---|
| S1 | 12 | 25% | -0.824 | -9.9 |
| S11 | 27 | 26% | 0.308 | 8.3 |
| S12 | 8 | 12% | -1.048 | -8.4 |
| S18 | 2 | 100% | 1.580 | 3.2 |
| S19 | 2 | 0% | -1.876 | -3.8 |
| S20 | 9 | 11% | -0.795 | -7.2 |
| S21 | 2 | 50% | -0.452 | -0.9 |
| S23 | 2 | 0% | -2.055 | -4.1 |
| S4 | 12 | 42% | -0.209 | -2.5 |
| S5 | 35 | 26% | -0.009 | -0.3 |
| S9 | 8 | 12% | -0.645 | -5.2 |

## By exit

| reason | n | win | mean_R | sum_R |
|---|---|---|---|---|
| be_stop | 6 | 100% | 0.623 | 3.7 |
| flat | 2 | 100% | 1.457 | 2.9 |
| stop | 79 | 0% | -1.450 | -114.5 |
| target | 5 | 100% | 3.196 | 16.0 |
| target2 | 14 | 100% | 4.863 | 68.1 |
| time_test | 13 | 23% | -0.530 | -6.9 |

## By year

| year | n | win | mean_R | sum_R |
|---|---|---|---|---|
| 2019.000 | 26.000 | 27% | -0.736 | -19.1 |
| 2020.000 | 31.000 | 23% | -0.078 | -2.4 |
| 2021.000 | 35.000 | 26% | -0.471 | -16.5 |
| 2022.000 | 27.000 | 26% | 0.272 | 7.4 |

## Loss study on R before costs: cuts whose trades did worst against the rest (day-clustered t, worst first)

28 cuts were tried, so a few |t| above 2 are expected by chance alone.

| cut | n | share_of_trades | mean_R | mean_R_rest | diff | t | win | share_of_losses | sum_R |
|---|---|---|---|---|---|---|---|---|---|
| stop distance: lowest third | 40 | 34% | -0.579 | 0.467 | -1.047 | -2.95 | 12% | 39% | -23.2 |
| daily overlap: highest third | 40 | 34% | -0.266 | 0.309 | -0.575 | -1.47 | 20% | 36% | -10.6 |
| weekday Thu | 29 | 24% | -0.225 | 0.225 | -0.450 | -1.17 | 28% | 24% | -6.5 |
| year 2021 | 35 | 29% | -0.196 | 0.245 | -0.441 | -1.10 | 26% | 30% | -6.9 |
| bias age: highest third | 57 | 48% | -0.088 | 0.303 | -0.391 | -0.93 | 23% | 48% | -5.0 |
| levels at the entry: lowest third | 54 | 45% | -0.042 | 0.246 | -0.288 | -0.69 | 22% | 50% | -2.3 |
| reward to risk at entry: highest third | 40 | 34% | -0.104 | 0.227 | -0.332 | -0.67 | 12% | 38% | -4.2 |
| weekday Tue | 24 | 20% | -0.174 | 0.189 | -0.363 | -0.62 | 8% | 23% | -4.2 |
| year 2019 | 26 | 22% | -0.106 | 0.178 | -0.284 | -0.51 | 27% | 23% | -2.8 |
| weekday Fri | 26 | 22% | -0.025 | 0.155 | -0.179 | -0.39 | 27% | 21% | -0.6 |
| entry 09:30-09:59 | 78 | 66% | 0.066 | 0.211 | -0.145 | -0.31 | 24% | 73% | 5.1 |
| reward to risk at entry: lowest third | 40 | 34% | 0.050 | 0.149 | -0.099 | -0.25 | 38% | 29% | 2.0 |
| displacement: highest third | 25 | 21% | 0.119 | 0.115 | 0.004 | 0.01 | 28% | 18% | 3.0 |
| levels at the entry: highest third | 50 | 42% | 0.145 | 0.094 | 0.051 | 0.12 | 24% | 40% | 7.3 |
| entry inside a macro | 34 | 29% | 0.167 | 0.095 | 0.072 | 0.13 | 21% | 31% | 5.7 |
| setup S5 | 35 | 29% | 0.231 | 0.068 | 0.163 | 0.34 | 26% | 32% | 8.1 |
| daily overlap: lowest third | 40 | 34% | 0.272 | 0.037 | 0.235 | 0.51 | 28% | 33% | 10.9 |
| short | 43 | 36% | 0.263 | 0.032 | 0.231 | 0.52 | 26% | 35% | 11.3 |
| year 2020 | 31 | 26% | 0.344 | 0.035 | 0.309 | 0.63 | 23% | 23% | 10.7 |
| day tag nfp_week | 25 | 21% | 0.432 | 0.032 | 0.401 | 0.67 | 24% | 22% | 10.8 |
| stop distance: highest third | 40 | 34% | 0.332 | 0.006 | 0.326 | 0.78 | 32% | 30% | 13.3 |
| year 2022 | 27 | 23% | 0.471 | 0.011 | 0.459 | 0.83 | 26% | 23% | 12.7 |
| bias age: lowest third | 62 | 52% | 0.303 | -0.088 | 0.391 | 0.93 | 27% | 52% | 18.8 |
| displacement: lowest third | 25 | 21% | 0.624 | -0.020 | 0.644 | 1.07 | 36% | 15% | 15.6 |
| setup S11 | 27 | 23% | 0.756 | -0.072 | 0.828 | 1.21 | 26% | 23% | 20.4 |

## Cuts that did best

| cut | n | share_of_trades | mean_R | mean_R_rest | diff | t | win | share_of_losses | sum_R |
|---|---|---|---|---|---|---|---|---|---|
| weekday Wed | 34 | 29% | 0.810 | -0.162 | 0.972 | 1.83 | 35% | 25% | 27.5 |
| against the bias | 34 | 29% | 0.766 | -0.145 | 0.911 | 1.57 | 26% | 27% | 26.1 |
| FAILS L04_side | 34 | 29% | 0.766 | -0.145 | 0.911 | 1.57 | 26% | 27% | 26.1 |
| setup S11 | 27 | 23% | 0.756 | -0.072 | 0.828 | 1.21 | 26% | 23% | 20.4 |
| displacement: lowest third | 25 | 21% | 0.624 | -0.020 | 0.644 | 1.07 | 36% | 15% | 15.6 |
| bias age: lowest third | 62 | 52% | 0.303 | -0.088 | 0.391 | 0.93 | 27% | 52% | 18.8 |
| year 2022 | 27 | 23% | 0.471 | 0.011 | 0.459 | 0.83 | 26% | 23% | 12.7 |
| stop distance: highest third | 40 | 34% | 0.332 | 0.006 | 0.326 | 0.78 | 32% | 30% | 13.3 |
| day tag nfp_week | 25 | 21% | 0.432 | 0.032 | 0.401 | 0.67 | 24% | 22% | 10.8 |
| year 2020 | 31 | 26% | 0.344 | 0.035 | 0.309 | 0.63 | 23% | 23% | 10.7 |

## Signals

7474 signals, 199 orders placed, 213 arrived while a position was open.

- blocked by L13_done: 4274
- blocked by L08_array: 3721
- blocked by L16b_level: 3529
- blocked by L16a_calendar: 2521
- blocked by L06_level: 2268
- blocked by L10_stop: 850
- blocked by L11_target: 808
- blocked by L04_bias: 771
- blocked by L13_calendar: 704
- blocked by L01_regime: 256
- blocked by L16e_after_stop: 186
- blocked by L16d_add_half: 65
- blocked by L14_size: 64
