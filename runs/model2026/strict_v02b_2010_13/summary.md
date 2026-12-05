# strict v0.2b: 2010-11-26 to 2013-12-31

Config d3ced6b3b3, commit cc9ffc5. Setups: S1, S4, S5, S11, S20.
Gates logged only: L04_side.

## Score

- sessions: 790
- trades: 111
- days_traded: 101
- win_rate: 0.243
- median_stop_frac: 0.001
- mean_R_gross: 0.042
- sum_R_gross: 4.616
- t_R_gross: 0.199
- maxdd_R_gross: 20.486
- mean_R_mini: -0.223
- sum_R_mini: -24.698
- t_R_mini: -1.035
- maxdd_R_mini: 32.453
- mean_R_micro: -1.854
- sum_R_micro: -205.807
- t_R_micro: -5.656
- maxdd_R_micro: 210.017
- mean_R_micro_now: -0.163
- sum_R_micro_now: -18.139
- t_R_micro_now: -0.767
- maxdd_R_micro_now: 27.569
- usd_micro: -1514.420
- usd_at_1k_risk_micro_costs: -205806.960
- usd_at_1k_risk_mini_costs: -24698.376

## By setup (R after Schwab micro costs)

| setup | n | win | mean_R | sum_R |
|---|---|---|---|---|
| S1 | 19 | 16% | -3.842 | -73.0 |
| S11 | 33 | 18% | -2.344 | -77.4 |
| S20 | 14 | 21% | -1.904 | -26.7 |
| S4 | 16 | 31% | -1.000 | -16.0 |
| S5 | 29 | 34% | -0.441 | -12.8 |

## By exit

| reason | n | win | mean_R | sum_R |
|---|---|---|---|---|
| be_stop | 7 | 100% | 1.090 | 7.6 |
| flat | 2 | 100% | 3.566 | 7.1 |
| stop | 72 | 0% | -3.167 | -228.0 |
| target | 6 | 100% | 1.144 | 6.9 |
| target2 | 12 | 100% | 2.282 | 27.4 |
| time_test | 12 | 0% | -2.235 | -26.8 |

## By year

| year | n | win | mean_R | sum_R |
|---|---|---|---|---|
| 2010.000 | 3.000 | 33% | -2.277 | -6.8 |
| 2011.000 | 32.000 | 12% | -2.605 | -83.4 |
| 2012.000 | 40.000 | 32% | -1.244 | -49.8 |
| 2013.000 | 36.000 | 25% | -1.829 | -65.8 |

## Loss study on R before costs: cuts whose trades did worst against the rest (day-clustered t, worst first)

27 cuts were tried, so a few |t| above 2 are expected by chance alone.

| cut | n | share_of_trades | mean_R | mean_R_rest | diff | t | win | share_of_losses | sum_R |
|---|---|---|---|---|---|---|---|---|---|
| displacement: lowest third | 25 | 23% | -0.642 | 0.240 | -0.882 | -2.47 | 12% | 27% | -16.0 |
| year 2011 | 32 | 29% | -0.562 | 0.286 | -0.848 | -2.26 | 12% | 33% | -18.0 |
| reward to risk at entry: highest third | 37 | 33% | -0.469 | 0.297 | -0.766 | -1.71 | 8% | 44% | -17.4 |
| weekday Tue | 27 | 24% | -0.482 | 0.210 | -0.691 | -1.49 | 15% | 32% | -13.0 |
| levels at the entry: lowest third | 49 | 44% | -0.273 | 0.290 | -0.563 | -1.45 | 18% | 47% | -13.4 |
| entry 07:00-09:29 | 21 | 19% | -0.349 | 0.133 | -0.482 | -1.17 | 14% | 19% | -7.3 |
| stop distance: lowest third | 37 | 33% | -0.245 | 0.185 | -0.430 | -0.97 | 16% | 39% | -9.1 |
| daily overlap: lowest third | 37 | 33% | -0.200 | 0.163 | -0.363 | -0.88 | 19% | 36% | -7.4 |
| bias age: lowest third | 60 | 54% | -0.080 | 0.184 | -0.264 | -0.62 | 18% | 54% | -4.8 |
| setup S11 | 33 | 30% | -0.123 | 0.111 | -0.234 | -0.50 | 18% | 35% | -4.1 |
| entry inside a macro | 41 | 37% | -0.003 | 0.068 | -0.071 | -0.17 | 22% | 41% | -0.1 |
| year 2013 | 36 | 32% | 0.070 | 0.028 | 0.042 | 0.10 | 25% | 33% | 2.5 |
| displacement: highest third | 32 | 29% | 0.074 | 0.028 | 0.046 | 0.10 | 25% | 26% | 2.4 |
| weekday Wed | 30 | 27% | 0.080 | 0.028 | 0.052 | 0.12 | 27% | 24% | 2.4 |
| against the bias | 32 | 29% | 0.137 | 0.003 | 0.134 | 0.28 | 25% | 30% | 4.4 |
| FAILS L04_side | 32 | 29% | 0.137 | 0.003 | 0.134 | 0.28 | 25% | 30% | 4.4 |
| weekday Thu | 25 | 23% | 0.219 | -0.010 | 0.229 | 0.44 | 28% | 21% | 5.5 |
| entry 09:30-09:59 | 77 | 69% | 0.100 | -0.090 | 0.190 | 0.45 | 26% | 69% | 7.7 |
| stop distance: highest third | 38 | 34% | 0.172 | -0.026 | 0.198 | 0.48 | 29% | 28% | 6.5 |
| daily overlap: highest third | 37 | 33% | 0.201 | -0.038 | 0.239 | 0.53 | 30% | 31% | 7.4 |
| bias age: highest third | 51 | 46% | 0.184 | -0.080 | 0.264 | 0.62 | 31% | 46% | 9.4 |
| levels at the entry: highest third | 48 | 43% | 0.264 | -0.128 | 0.392 | 0.95 | 31% | 41% | 12.7 |
| weekday Fri | 24 | 22% | 0.470 | -0.076 | 0.546 | 0.96 | 29% | 19% | 11.3 |
| reward to risk at entry: lowest third | 37 | 33% | 0.378 | -0.126 | 0.504 | 1.21 | 41% | 25% | 14.0 |
| setup S5 | 29 | 26% | 0.533 | -0.132 | 0.665 | 1.29 | 34% | 24% | 15.4 |

## Cuts that did best

| cut | n | share_of_trades | mean_R | mean_R_rest | diff | t | win | share_of_losses | sum_R |
|---|---|---|---|---|---|---|---|---|---|
| short | 53 | 48% | 0.376 | -0.264 | 0.640 | 1.59 | 26% | 43% | 19.9 |
| year 2012 | 40 | 36% | 0.500 | -0.216 | 0.716 | 1.49 | 32% | 31% | 20.0 |
| setup S5 | 29 | 26% | 0.533 | -0.132 | 0.665 | 1.29 | 34% | 24% | 15.4 |
| reward to risk at entry: lowest third | 37 | 33% | 0.378 | -0.126 | 0.504 | 1.21 | 41% | 25% | 14.0 |
| weekday Fri | 24 | 22% | 0.470 | -0.076 | 0.546 | 0.96 | 29% | 19% | 11.3 |
| levels at the entry: highest third | 48 | 43% | 0.264 | -0.128 | 0.392 | 0.95 | 31% | 41% | 12.7 |
| bias age: highest third | 51 | 46% | 0.184 | -0.080 | 0.264 | 0.62 | 31% | 46% | 9.4 |
| daily overlap: highest third | 37 | 33% | 0.201 | -0.038 | 0.239 | 0.53 | 30% | 31% | 7.4 |
| stop distance: highest third | 38 | 34% | 0.172 | -0.026 | 0.198 | 0.48 | 29% | 28% | 6.5 |
| entry 09:30-09:59 | 77 | 69% | 0.100 | -0.090 | 0.190 | 0.45 | 26% | 69% | 7.7 |

## Signals

3774 signals, 218 orders placed, 40 arrived while a position was open.

- blocked by L13_done: 1677
- blocked by L16b_level: 1561
- blocked by L08_array: 1313
- blocked by L16a_calendar: 1313
- blocked by L06_level: 895
- blocked by L11_target: 467
- blocked by L03_calendar: 464
- blocked by L04_bias: 410
- blocked by L13_calendar: 387
- blocked by L01_january: 284
- blocked by L01_regime: 140
- blocked by L10_stop: 136
- blocked by L16e_after_stop: 102
