# strict v0.3s: 2019-03-29 to 2022-12-30

Config ba54625401, commit e3bf637. Setups: S1, S4, S5, S11, S20, S19, S12, S22, S6, S21, S23, S18, S15, S9.
Gates logged only: none.

## Score

- sessions: 971
- trades: 89
- days_traded: 76
- win_rate: 0.202
- median_stop_frac: 0.001
- mean_R_gross: -0.242
- sum_R_gross: -21.560
- t_R_gross: -1.303
- maxdd_R_gross: 27.684
- mean_R_mini: -0.295
- sum_R_mini: -26.229
- t_R_mini: -1.567
- maxdd_R_mini: 31.652
- mean_R_micro: -0.619
- sum_R_micro: -55.076
- t_R_micro: -2.981
- maxdd_R_micro: 56.568
- mean_R_micro_now: -0.404
- sum_R_micro_now: -35.953
- t_R_micro_now: -2.092
- maxdd_R_micro_now: 40.107
- usd_micro: -1362.920
- usd_at_1k_risk_micro_costs: -55075.651
- usd_at_1k_risk_mini_costs: -26228.991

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
| S23 | 2 | 0% | -2.055 | -4.1 |
| S4 | 10 | 40% | -0.202 | -2.0 |
| S5 | 28 | 18% | -0.421 | -11.8 |
| S9 | 7 | 14% | -0.676 | -4.7 |

## By exit

| reason | n | win | mean_R | sum_R |
|---|---|---|---|---|
| be_stop | 5 | 100% | 0.623 | 3.1 |
| flat | 1 | 100% | -0.124 | -0.1 |
| stop | 63 | 0% | -1.452 | -91.5 |
| target | 4 | 100% | 3.486 | 13.9 |
| target2 | 6 | 100% | 4.140 | 24.8 |
| time_test | 10 | 20% | -0.534 | -5.3 |

## By year

| year | n | win | mean_R | sum_R |
|---|---|---|---|---|
| 2019.000 | 21.000 | 19% | -1.315 | -27.6 |
| 2020.000 | 23.000 | 17% | -0.264 | -6.1 |
| 2021.000 | 28.000 | 25% | -0.650 | -18.2 |
| 2022.000 | 17.000 | 18% | -0.189 | -3.2 |

## Loss study on R before costs: cuts whose trades did worst against the rest (day-clustered t, worst first)

20 cuts were tried, so a few |t| above 2 are expected by chance alone.

| cut | n | share_of_trades | mean_R | mean_R_rest | diff | t | win | share_of_losses | sum_R |
|---|---|---|---|---|---|---|---|---|---|
| stop distance: lowest third | 30 | 34% | -0.730 | 0.006 | -0.736 | -2.48 | 10% | 37% | -21.9 |
| bias age: highest third | 44 | 49% | -0.568 | 0.076 | -0.645 | -1.77 | 14% | 54% | -25.0 |
| year 2019 | 21 | 24% | -0.642 | -0.119 | -0.523 | -1.66 | 19% | 26% | -13.5 |
| daily overlap: highest third | 30 | 34% | -0.570 | -0.076 | -0.495 | -1.40 | 10% | 37% | -17.1 |
| weekday Thu | 23 | 26% | -0.587 | -0.122 | -0.466 | -1.40 | 17% | 29% | -13.5 |
| reward to risk at entry: highest third | 30 | 34% | -0.550 | -0.086 | -0.464 | -1.18 | 10% | 38% | -16.5 |
| levels at the entry: lowest third | 40 | 45% | -0.462 | -0.063 | -0.399 | -1.10 | 15% | 50% | -18.5 |
| year 2021 | 28 | 31% | -0.401 | -0.170 | -0.231 | -0.66 | 25% | 30% | -11.2 |
| levels at the entry: highest third | 36 | 40% | -0.386 | -0.144 | -0.242 | -0.66 | 17% | 41% | -13.9 |
| entry 09:30-09:59 | 59 | 66% | -0.294 | -0.141 | -0.153 | -0.40 | 19% | 74% | -17.3 |
| setup S5 | 28 | 31% | -0.189 | -0.267 | 0.077 | 0.17 | 18% | 35% | -5.3 |
| entry inside a macro | 26 | 29% | -0.169 | -0.272 | 0.103 | 0.22 | 15% | 31% | -4.4 |
| reward to risk at entry: lowest third | 30 | 34% | -0.183 | -0.272 | 0.090 | 0.24 | 30% | 30% | -5.5 |
| short | 36 | 40% | -0.153 | -0.303 | 0.150 | 0.38 | 17% | 42% | -5.5 |
| weekday Fri | 20 | 22% | -0.120 | -0.278 | 0.157 | 0.39 | 30% | 19% | -2.4 |
| stop distance: highest third | 30 | 34% | -0.085 | -0.322 | 0.238 | 0.68 | 27% | 30% | -2.5 |
| daily overlap: lowest third | 31 | 35% | 0.025 | -0.385 | 0.411 | 0.96 | 26% | 32% | 0.8 |
| year 2020 | 23 | 26% | 0.148 | -0.378 | 0.527 | 1.00 | 17% | 24% | 3.4 |
| weekday Wed | 24 | 27% | 0.427 | -0.489 | 0.916 | 1.69 | 29% | 24% | 10.2 |
| bias age: lowest third | 45 | 51% | 0.076 | -0.568 | 0.645 | 1.77 | 27% | 46% | 3.4 |

## Cuts that did best

| cut | n | share_of_trades | mean_R | mean_R_rest | diff | t | win | share_of_losses | sum_R |
|---|---|---|---|---|---|---|---|---|---|
| bias age: lowest third | 45 | 51% | 0.076 | -0.568 | 0.645 | 1.77 | 27% | 46% | 3.4 |
| weekday Wed | 24 | 27% | 0.427 | -0.489 | 0.916 | 1.69 | 29% | 24% | 10.2 |
| year 2020 | 23 | 26% | 0.148 | -0.378 | 0.527 | 1.00 | 17% | 24% | 3.4 |
| daily overlap: lowest third | 31 | 35% | 0.025 | -0.385 | 0.411 | 0.96 | 26% | 32% | 0.8 |
| stop distance: highest third | 30 | 34% | -0.085 | -0.322 | 0.238 | 0.68 | 27% | 30% | -2.5 |
| weekday Fri | 20 | 22% | -0.120 | -0.278 | 0.157 | 0.39 | 30% | 19% | -2.4 |
| short | 36 | 40% | -0.153 | -0.303 | 0.150 | 0.38 | 17% | 42% | -5.5 |
| reward to risk at entry: lowest third | 30 | 34% | -0.183 | -0.272 | 0.090 | 0.24 | 30% | 30% | -5.5 |
| entry inside a macro | 26 | 29% | -0.169 | -0.272 | 0.103 | 0.22 | 15% | 31% | -4.4 |
| setup S5 | 28 | 31% | -0.189 | -0.267 | 0.077 | 0.17 | 18% | 35% | -5.3 |

## Signals

7412 signals, 146 orders placed, 129 arrived while a position was open.

- blocked by L13_done: 4235
- blocked by L08_array: 3661
- blocked by L16b_level: 3533
- blocked by L16a_calendar: 2521
- blocked by L06_level: 2272
- blocked by L03_calendar: 889
- blocked by L10_stop: 848
- blocked by L11_target: 805
- blocked by L04_side: 793
- blocked by L04_bias: 771
- blocked by L13_calendar: 704
- blocked by L01_january: 505
- blocked by L01_regime: 256
- blocked by L16e_after_stop: 156
- blocked by L14_size: 64
- blocked by L16d_add_half: 23
