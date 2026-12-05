# strict v0.4b: 2019-03-29 to 2022-12-30

Config 771dd637f0, commit 69d2b70. Setups: S1, S4, S5, S11, S20, S19, S12, S22, S6, S21, S18, S15, S9.
Gates logged only: none.

## Score

- sessions: 971
- trades: 88
- days_traded: 76
- win_rate: 0.205
- median_stop_frac: 0.001
- mean_R_gross: -0.232
- sum_R_gross: -20.403
- t_R_gross: -1.241
- maxdd_R_gross: 26.527
- mean_R_mini: -0.282
- sum_R_mini: -24.843
- t_R_mini: -1.496
- maxdd_R_mini: 30.267
- mean_R_micro: -0.594
- sum_R_micro: -52.276
- t_R_micro: -2.888
- maxdd_R_micro: 53.768
- mean_R_micro_now: -0.389
- sum_R_micro_now: -34.215
- t_R_micro_now: -2.014
- maxdd_R_micro_now: 38.370
- usd_micro: -1363.700
- usd_at_1k_risk_micro_costs: -52275.627
- usd_at_1k_risk_mini_costs: -24843.272

## By setup (R after Schwab micro costs)

| setup | n | win | mean_R | sum_R |
|---|---|---|---|---|
| S1 | 9 | 11% | -0.971 | -8.7 |
| S11 | 10 | 10% | -1.357 | -13.6 |
| S12 | 9 | 22% | -0.304 | -2.7 |
| S18 | 2 | 100% | 1.580 | 3.2 |
| S19 | 2 | 0% | -1.876 | -3.8 |
| S20 | 8 | 12% | -0.732 | -5.9 |
| S21 | 2 | 50% | -0.452 | -0.9 |
| S4 | 10 | 40% | -0.202 | -2.0 |
| S5 | 28 | 18% | -0.421 | -11.8 |
| S6 | 1 | 0% | -1.310 | -1.3 |
| S9 | 7 | 14% | -0.676 | -4.7 |

## By exit

| reason | n | win | mean_R | sum_R |
|---|---|---|---|---|
| be_stop | 5 | 100% | 0.623 | 3.1 |
| flat | 1 | 100% | -0.124 | -0.1 |
| stop | 62 | 0% | -1.431 | -88.7 |
| target | 4 | 100% | 3.486 | 13.9 |
| target2 | 6 | 100% | 4.140 | 24.8 |
| time_test | 10 | 20% | -0.534 | -5.3 |

## By year

| year | n | win | mean_R | sum_R |
|---|---|---|---|---|
| 2019.000 | 21.000 | 19% | -1.261 | -26.5 |
| 2020.000 | 22.000 | 18% | -0.199 | -4.4 |
| 2021.000 | 28.000 | 25% | -0.650 | -18.2 |
| 2022.000 | 17.000 | 18% | -0.189 | -3.2 |

## Loss study on R before costs: cuts whose trades did worst against the rest (day-clustered t, worst first)

20 cuts were tried, so a few |t| above 2 are expected by chance alone.

| cut | n | share_of_trades | mean_R | mean_R_rest | diff | t | win | share_of_losses | sum_R |
|---|---|---|---|---|---|---|---|---|---|
| stop distance: lowest third | 30 | 34% | -0.726 | 0.024 | -0.750 | -2.50 | 10% | 38% | -21.8 |
| bias age: highest third | 43 | 49% | -0.557 | 0.079 | -0.635 | -1.74 | 14% | 53% | -23.9 |
| year 2019 | 21 | 24% | -0.637 | -0.105 | -0.532 | -1.68 | 19% | 27% | -13.4 |
| daily overlap: highest third | 30 | 34% | -0.567 | -0.059 | -0.508 | -1.44 | 10% | 38% | -17.0 |
| weekday Thu | 22 | 25% | -0.566 | -0.120 | -0.446 | -1.31 | 18% | 28% | -12.5 |
| reward to risk at entry: highest third | 30 | 34% | -0.545 | -0.070 | -0.476 | -1.21 | 10% | 38% | -16.4 |
| levels at the entry: lowest third | 39 | 44% | -0.447 | -0.061 | -0.386 | -1.05 | 15% | 49% | -17.4 |
| year 2021 | 28 | 32% | -0.401 | -0.153 | -0.247 | -0.71 | 25% | 30% | -11.2 |
| levels at the entry: highest third | 36 | 41% | -0.383 | -0.127 | -0.257 | -0.69 | 17% | 41% | -13.8 |
| entry 09:30-09:59 | 58 | 66% | -0.280 | -0.139 | -0.140 | -0.37 | 19% | 74% | -16.2 |
| setup S5 | 28 | 32% | -0.189 | -0.252 | 0.063 | 0.14 | 18% | 36% | -5.3 |
| reward to risk at entry: lowest third | 30 | 34% | -0.183 | -0.257 | 0.074 | 0.19 | 30% | 31% | -5.5 |
| short | 36 | 41% | -0.150 | -0.288 | 0.138 | 0.34 | 17% | 42% | -5.4 |
| weekday Fri | 20 | 23% | -0.120 | -0.265 | 0.144 | 0.35 | 30% | 19% | -2.4 |
| entry inside a macro | 24 | 27% | -0.092 | -0.284 | 0.192 | 0.38 | 17% | 29% | -2.2 |
| stop distance: highest third | 30 | 34% | -0.085 | -0.308 | 0.223 | 0.63 | 27% | 31% | -2.6 |
| daily overlap: lowest third | 31 | 35% | 0.025 | -0.372 | 0.397 | 0.93 | 26% | 32% | 0.8 |
| year 2020 | 22 | 25% | 0.203 | -0.377 | 0.580 | 1.08 | 18% | 23% | 4.5 |
| weekday Wed | 24 | 27% | 0.427 | -0.479 | 0.906 | 1.67 | 29% | 24% | 10.2 |
| bias age: lowest third | 45 | 51% | 0.079 | -0.557 | 0.635 | 1.74 | 27% | 47% | 3.5 |

## Cuts that did best

| cut | n | share_of_trades | mean_R | mean_R_rest | diff | t | win | share_of_losses | sum_R |
|---|---|---|---|---|---|---|---|---|---|
| bias age: lowest third | 45 | 51% | 0.079 | -0.557 | 0.635 | 1.74 | 27% | 47% | 3.5 |
| weekday Wed | 24 | 27% | 0.427 | -0.479 | 0.906 | 1.67 | 29% | 24% | 10.2 |
| year 2020 | 22 | 25% | 0.203 | -0.377 | 0.580 | 1.08 | 18% | 23% | 4.5 |
| daily overlap: lowest third | 31 | 35% | 0.025 | -0.372 | 0.397 | 0.93 | 26% | 32% | 0.8 |
| stop distance: highest third | 30 | 34% | -0.085 | -0.308 | 0.223 | 0.63 | 27% | 31% | -2.6 |
| entry inside a macro | 24 | 27% | -0.092 | -0.284 | 0.192 | 0.38 | 17% | 29% | -2.2 |
| weekday Fri | 20 | 23% | -0.120 | -0.265 | 0.144 | 0.35 | 30% | 19% | -2.4 |
| short | 36 | 41% | -0.150 | -0.288 | 0.138 | 0.34 | 17% | 42% | -5.4 |
| reward to risk at entry: lowest third | 30 | 34% | -0.183 | -0.257 | 0.074 | 0.19 | 30% | 31% | -5.5 |
| setup S5 | 28 | 32% | -0.189 | -0.252 | 0.063 | 0.14 | 18% | 36% | -5.3 |

## Signals

7305 signals, 144 orders placed, 129 arrived while a position was open.

- blocked by L13_done: 4160
- blocked by L08_array: 3606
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
- blocked by L16e_after_stop: 145
- blocked by L14_size: 63
- blocked by L16d_add_half: 23
