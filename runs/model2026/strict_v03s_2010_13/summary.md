# strict v0.3s: 2010-11-26 to 2013-12-31

Config ba54625401, commit 4ad5664. Setups: S1, S4, S5, S11, S20, S19, S12, S22, S6, S21, S23, S18, S15, S9.
Gates logged only: none.

## Score

- sessions: 790
- trades: 130
- days_traded: 97
- win_rate: 0.200
- median_stop_frac: 0.001
- mean_R_gross: -0.182
- sum_R_gross: -23.700
- t_R_gross: -1.165
- maxdd_R_gross: 33.070
- mean_R_mini: -0.446
- sum_R_mini: -57.927
- t_R_mini: -2.690
- maxdd_R_mini: 62.889
- mean_R_micro: -2.072
- sum_R_micro: -269.387
- t_R_micro: -6.569
- maxdd_R_micro: 273.597
- mean_R_micro_now: -0.386
- sum_R_micro_now: -50.229
- t_R_micro_now: -2.372
- maxdd_R_micro_now: 55.192
- usd_micro: -1789.480
- usd_at_1k_risk_micro_costs: -269386.571
- usd_at_1k_risk_mini_costs: -57926.986

## By setup (R after Schwab micro costs)

| setup | n | win | mean_R | sum_R |
|---|---|---|---|---|
| S1 | 19 | 16% | -3.842 | -73.0 |
| S11 | 8 | 0% | -3.371 | -27.0 |
| S12 | 9 | 22% | -1.655 | -14.9 |
| S18 | 3 | 0% | -2.469 | -7.4 |
| S19 | 1 | 0% | -2.640 | -2.6 |
| S20 | 13 | 23% | -1.847 | -24.0 |
| S21 | 6 | 33% | -3.883 | -23.3 |
| S23 | 2 | 0% | -5.783 | -11.6 |
| S4 | 16 | 31% | -1.000 | -16.0 |
| S5 | 29 | 34% | -0.441 | -12.8 |
| S6 | 5 | 0% | -1.893 | -9.5 |
| S9 | 19 | 5% | -2.491 | -47.3 |

## By exit

| reason | n | win | mean_R | sum_R |
|---|---|---|---|---|
| be_stop | 8 | 100% | 0.088 | 0.7 |
| flat | 3 | 100% | 2.945 | 8.8 |
| parent | 2 | 0% | -1.340 | -2.7 |
| stop | 82 | 0% | -3.115 | -255.4 |
| target | 5 | 100% | 0.771 | 3.9 |
| target2 | 9 | 100% | 2.444 | 22.0 |
| time_test | 21 | 5% | -2.223 | -46.7 |

## By year

| year | n | win | mean_R | sum_R |
|---|---|---|---|---|
| 2010.000 | 4.000 | 0% | -3.156 | -12.6 |
| 2011.000 | 39.000 | 15% | -2.622 | -102.2 |
| 2012.000 | 44.000 | 23% | -1.720 | -75.7 |
| 2013.000 | 43.000 | 23% | -1.834 | -78.8 |

## Loss study on R before costs: cuts whose trades did worst against the rest (day-clustered t, worst first)

28 cuts were tried, so a few |t| above 2 are expected by chance alone.

| cut | n | share_of_trades | mean_R | mean_R_rest | diff | t | win | share_of_losses | sum_R |
|---|---|---|---|---|---|---|---|---|---|
| weekday Tue | 25 | 19% | -0.942 | -0.001 | -0.941 | -3.81 | 8% | 27% | -23.6 |
| displacement: lowest third | 29 | 22% | -0.737 | -0.023 | -0.713 | -2.62 | 10% | 26% | -21.4 |
| year 2011 | 39 | 30% | -0.544 | -0.027 | -0.517 | -1.75 | 15% | 31% | -21.2 |
| entry inside a macro | 46 | 35% | -0.501 | -0.008 | -0.493 | -1.51 | 11% | 42% | -23.0 |
| stop distance: lowest third | 44 | 34% | -0.419 | -0.061 | -0.358 | -1.16 | 16% | 38% | -18.4 |
| daily overlap: lowest third | 44 | 34% | -0.419 | -0.061 | -0.358 | -1.12 | 14% | 39% | -18.5 |
| reward to risk at entry: highest third | 44 | 34% | -0.390 | -0.076 | -0.314 | -0.94 | 9% | 39% | -17.2 |
| entry 07:00-09:29 | 31 | 24% | -0.373 | -0.123 | -0.250 | -0.81 | 19% | 22% | -11.6 |
| against the bias | 23 | 18% | -0.394 | -0.137 | -0.257 | -0.74 | 17% | 18% | -9.1 |
| FAILS L04_side | 23 | 18% | -0.394 | -0.137 | -0.257 | -0.74 | 17% | 18% | -9.1 |
| stop distance: highest third | 44 | 34% | -0.294 | -0.125 | -0.169 | -0.56 | 23% | 31% | -12.9 |
| bias age: highest third | 64 | 49% | -0.252 | -0.114 | -0.138 | -0.44 | 20% | 51% | -16.1 |
| day tag nfp_week | 22 | 17% | -0.308 | -0.157 | -0.151 | -0.41 | 27% | 17% | -6.8 |
| displacement: highest third | 29 | 22% | -0.250 | -0.163 | -0.088 | -0.28 | 24% | 19% | -7.3 |
| weekday Thu | 28 | 22% | -0.206 | -0.176 | -0.030 | -0.09 | 21% | 19% | -5.8 |
| weekday Wed | 35 | 27% | -0.156 | -0.192 | 0.036 | 0.10 | 20% | 25% | -5.5 |
| levels at the entry: highest third | 47 | 36% | -0.138 | -0.208 | 0.070 | 0.20 | 21% | 37% | -6.5 |
| levels at the entry: lowest third | 64 | 49% | -0.146 | -0.217 | 0.071 | 0.21 | 22% | 48% | -9.4 |
| year 2012 | 44 | 34% | -0.098 | -0.226 | 0.128 | 0.40 | 23% | 33% | -4.3 |
| bias age: lowest third | 66 | 51% | -0.114 | -0.252 | 0.138 | 0.44 | 20% | 49% | -7.6 |
| short | 62 | 48% | -0.055 | -0.298 | 0.242 | 0.76 | 18% | 45% | -3.4 |
| daily overlap: highest third | 44 | 34% | 0.025 | -0.288 | 0.313 | 0.87 | 23% | 33% | 1.1 |
| year 2013 | 43 | 33% | 0.126 | -0.335 | 0.461 | 1.21 | 23% | 32% | 5.4 |
| reward to risk at entry: lowest third | 45 | 35% | 0.089 | -0.326 | 0.415 | 1.32 | 31% | 27% | 4.0 |
| second or later trade of the day | 33 | 25% | 0.190 | -0.309 | 0.499 | 1.32 | 24% | 20% | 6.3 |

## Cuts that did best

| cut | n | share_of_trades | mean_R | mean_R_rest | diff | t | win | share_of_losses | sum_R |
|---|---|---|---|---|---|---|---|---|---|
| setup S5 | 29 | 22% | 0.533 | -0.388 | 0.920 | 1.85 | 34% | 20% | 15.4 |
| entry 09:30-09:59 | 67 | 52% | 0.071 | -0.452 | 0.524 | 1.65 | 27% | 51% | 4.8 |
| weekday Fri | 36 | 28% | 0.267 | -0.354 | 0.622 | 1.49 | 22% | 26% | 9.6 |
| second or later trade of the day | 33 | 25% | 0.190 | -0.309 | 0.499 | 1.32 | 24% | 20% | 6.3 |
| reward to risk at entry: lowest third | 45 | 35% | 0.089 | -0.326 | 0.415 | 1.32 | 31% | 27% | 4.0 |
| year 2013 | 43 | 33% | 0.126 | -0.335 | 0.461 | 1.21 | 23% | 32% | 5.4 |
| daily overlap: highest third | 44 | 34% | 0.025 | -0.288 | 0.313 | 0.87 | 23% | 33% | 1.1 |
| short | 62 | 48% | -0.055 | -0.298 | 0.242 | 0.76 | 18% | 45% | -3.4 |
| bias age: lowest third | 66 | 51% | -0.114 | -0.252 | 0.138 | 0.44 | 20% | 49% | -7.6 |
| year 2012 | 44 | 34% | -0.098 | -0.226 | 0.128 | 0.40 | 23% | 33% | -4.3 |

## Signals

6081 signals, 238 orders placed, 299 arrived while a position was open.

- blocked by L08_array: 2955
- blocked by L13_done: 2785
- blocked by L16b_level: 2472
- blocked by L16a_calendar: 2066
- blocked by L06_level: 1489
- blocked by L03_calendar: 700
- blocked by L04_side: 680
- blocked by L11_target: 639
- blocked by L04_bias: 636
- blocked by L13_calendar: 589
- blocked by L01_january: 447
- blocked by L10_stop: 230
- blocked by L01_regime: 215
- blocked by L16e_after_stop: 182
- blocked by L16d_add_half: 109
