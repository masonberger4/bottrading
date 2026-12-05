# strict v0.4b: 2010-11-26 to 2013-12-31

Config 771dd637f0, commit 69d2b70. Setups: S1, S4, S5, S11, S20, S19, S12, S22, S6, S21, S18, S15, S9.
Gates logged only: none.

## Score

- sessions: 790
- trades: 128
- days_traded: 96
- win_rate: 0.203
- median_stop_frac: 0.001
- mean_R_gross: -0.163
- sum_R_gross: -20.866
- t_R_gross: -1.018
- maxdd_R_gross: 32.477
- mean_R_mini: -0.421
- sum_R_mini: -53.877
- t_R_mini: -2.496
- maxdd_R_mini: 58.839
- mean_R_micro: -2.014
- sum_R_micro: -257.820
- t_R_micro: -6.510
- maxdd_R_micro: 262.030
- mean_R_micro_now: -0.362
- sum_R_micro_now: -46.389
- t_R_micro_now: -2.183
- maxdd_R_micro_now: 51.352
- usd_micro: -1747.540
- usd_at_1k_risk_micro_costs: -257819.904
- usd_at_1k_risk_mini_costs: -53876.986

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
| stop | 80 | 0% | -3.048 | -243.8 |
| target | 5 | 100% | 0.771 | 3.9 |
| target2 | 9 | 100% | 2.444 | 22.0 |
| time_test | 21 | 5% | -2.223 | -46.7 |

## By year

| year | n | win | mean_R | sum_R |
|---|---|---|---|---|
| 2010.000 | 4.000 | 0% | -3.156 | -12.6 |
| 2011.000 | 39.000 | 15% | -2.622 | -102.2 |
| 2012.000 | 43.000 | 23% | -1.603 | -68.9 |
| 2013.000 | 42.000 | 24% | -1.762 | -74.0 |

## Loss study on R before costs: cuts whose trades did worst against the rest (day-clustered t, worst first)

28 cuts were tried, so a few |t| above 2 are expected by chance alone.

| cut | n | share_of_trades | mean_R | mean_R_rest | diff | t | win | share_of_losses | sum_R |
|---|---|---|---|---|---|---|---|---|---|
| weekday Tue | 25 | 20% | -0.942 | 0.026 | -0.968 | -3.86 | 8% | 27% | -23.6 |
| displacement: lowest third | 28 | 22% | -0.723 | -0.006 | -0.716 | -2.55 | 11% | 26% | -20.2 |
| year 2011 | 39 | 30% | -0.544 | 0.004 | -0.549 | -1.83 | 15% | 32% | -21.2 |
| entry inside a macro | 44 | 34% | -0.459 | -0.008 | -0.451 | -1.37 | 11% | 41% | -20.2 |
| daily overlap: lowest third | 44 | 34% | -0.419 | -0.029 | -0.391 | -1.20 | 14% | 40% | -18.5 |
| stop distance: lowest third | 43 | 34% | -0.363 | -0.062 | -0.301 | -0.94 | 16% | 36% | -15.6 |
| entry 07:00-09:29 | 31 | 24% | -0.373 | -0.096 | -0.277 | -0.89 | 19% | 23% | -11.6 |
| reward to risk at entry: highest third | 43 | 34% | -0.358 | -0.064 | -0.294 | -0.86 | 9% | 39% | -15.4 |
| against the bias | 23 | 18% | -0.394 | -0.112 | -0.281 | -0.83 | 17% | 18% | -9.1 |
| FAILS L04_side | 23 | 18% | -0.394 | -0.112 | -0.281 | -0.83 | 17% | 18% | -9.1 |
| stop distance: highest third | 43 | 34% | -0.275 | -0.106 | -0.169 | -0.56 | 23% | 30% | -11.8 |
| day tag nfp_week | 22 | 17% | -0.308 | -0.133 | -0.175 | -0.48 | 27% | 18% | -6.8 |
| bias age: highest third | 63 | 49% | -0.232 | -0.096 | -0.137 | -0.43 | 21% | 51% | -14.6 |
| displacement: highest third | 28 | 22% | -0.212 | -0.149 | -0.062 | -0.19 | 25% | 18% | -5.9 |
| weekday Thu | 28 | 22% | -0.206 | -0.151 | -0.055 | -0.17 | 21% | 20% | -5.8 |
| weekday Wed | 35 | 27% | -0.156 | -0.166 | 0.009 | 0.03 | 20% | 26% | -5.5 |
| levels at the entry: lowest third | 64 | 50% | -0.146 | -0.180 | 0.033 | 0.10 | 22% | 50% | -9.4 |
| levels at the entry: highest third | 46 | 36% | -0.112 | -0.192 | 0.080 | 0.23 | 22% | 36% | -5.1 |
| bias age: lowest third | 65 | 51% | -0.096 | -0.232 | 0.137 | 0.43 | 20% | 49% | -6.2 |
| year 2012 | 43 | 34% | -0.065 | -0.213 | 0.148 | 0.45 | 23% | 33% | -2.8 |
| daily overlap: highest third | 44 | 34% | 0.025 | -0.261 | 0.286 | 0.78 | 23% | 34% | 1.1 |
| short | 61 | 48% | -0.032 | -0.282 | 0.251 | 0.79 | 18% | 45% | -1.9 |
| reward to risk at entry: lowest third | 43 | 34% | 0.101 | -0.297 | 0.398 | 1.22 | 33% | 27% | 4.4 |
| year 2013 | 42 | 33% | 0.161 | -0.321 | 0.483 | 1.24 | 24% | 31% | 6.8 |
| second or later trade of the day | 32 | 25% | 0.243 | -0.298 | 0.541 | 1.40 | 25% | 19% | 7.8 |

## Cuts that did best

| cut | n | share_of_trades | mean_R | mean_R_rest | diff | t | win | share_of_losses | sum_R |
|---|---|---|---|---|---|---|---|---|---|
| setup S5 | 29 | 23% | 0.533 | -0.367 | 0.899 | 1.80 | 34% | 21% | 15.4 |
| entry 09:30-09:59 | 66 | 52% | 0.095 | -0.438 | 0.533 | 1.67 | 27% | 51% | 6.3 |
| weekday Fri | 34 | 27% | 0.366 | -0.354 | 0.721 | 1.63 | 24% | 24% | 12.5 |
| second or later trade of the day | 32 | 25% | 0.243 | -0.298 | 0.541 | 1.40 | 25% | 19% | 7.8 |
| year 2013 | 42 | 33% | 0.161 | -0.321 | 0.483 | 1.24 | 24% | 31% | 6.8 |
| reward to risk at entry: lowest third | 43 | 34% | 0.101 | -0.297 | 0.398 | 1.22 | 33% | 27% | 4.4 |
| short | 61 | 48% | -0.032 | -0.282 | 0.251 | 0.79 | 18% | 45% | -1.9 |
| daily overlap: highest third | 44 | 34% | 0.025 | -0.261 | 0.286 | 0.78 | 23% | 34% | 1.1 |
| year 2012 | 43 | 34% | -0.065 | -0.213 | 0.148 | 0.45 | 23% | 33% | -2.8 |
| bias age: lowest third | 65 | 51% | -0.096 | -0.232 | 0.137 | 0.43 | 20% | 49% | -6.2 |

## Signals

5940 signals, 238 orders placed, 299 arrived while a position was open.

- blocked by L08_array: 2898
- blocked by L13_done: 2684
- blocked by L16b_level: 2447
- blocked by L16a_calendar: 2027
- blocked by L06_level: 1485
- blocked by L03_calendar: 685
- blocked by L04_side: 680
- blocked by L04_bias: 626
- blocked by L11_target: 602
- blocked by L13_calendar: 579
- blocked by L01_january: 431
- blocked by L10_stop: 230
- blocked by L01_regime: 211
- blocked by L16e_after_stop: 175
- blocked by L16d_add_half: 109
