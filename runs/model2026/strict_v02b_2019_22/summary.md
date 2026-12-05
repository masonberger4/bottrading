# strict v0.2b: 2019-03-29 to 2022-12-30

Config d3ced6b3b3, commit cc9ffc5. Setups: S1, S4, S5, S11, S20.
Gates logged only: L04_side.

## Score

- sessions: 971
- trades: 81
- days_traded: 78
- win_rate: 0.222
- median_stop_frac: 0.001
- mean_R_gross: 0.127
- sum_R_gross: 10.278
- t_R_gross: 0.454
- maxdd_R_gross: 20.004
- mean_R_mini: 0.077
- sum_R_mini: 6.275
- t_R_mini: 0.276
- maxdd_R_mini: 23.132
- mean_R_micro: -0.228
- sum_R_micro: -18.455
- t_R_micro: -0.789
- maxdd_R_micro: 42.460
- mean_R_micro_now: -0.028
- sum_R_micro_now: -2.282
- t_R_micro_now: -0.100
- maxdd_R_micro_now: 30.083
- usd_micro: 30.960
- usd_at_1k_risk_micro_costs: -18454.927
- usd_at_1k_risk_mini_costs: 6275.198

## By setup (R after Schwab micro costs)

| setup | n | win | mean_R | sum_R |
|---|---|---|---|---|
| S1 | 9 | 11% | -0.971 | -8.7 |
| S11 | 26 | 27% | 0.382 | 9.9 |
| S20 | 8 | 12% | -0.732 | -5.9 |
| S4 | 11 | 36% | -0.291 | -3.2 |
| S5 | 27 | 19% | -0.392 | -10.6 |

## By exit

| reason | n | win | mean_R | sum_R |
|---|---|---|---|---|
| be_stop | 4 | 100% | 0.711 | 2.8 |
| stop | 58 | 0% | -1.429 | -82.9 |
| target | 2 | 100% | 4.534 | 9.1 |
| target2 | 11 | 100% | 5.039 | 55.4 |
| time_test | 6 | 17% | -0.490 | -2.9 |

## By year

| year | n | win | mean_R | sum_R |
|---|---|---|---|---|
| 2019.000 | 17.000 | 24% | -0.515 | -8.7 |
| 2020.000 | 21.000 | 19% | -0.151 | -3.2 |
| 2021.000 | 21.000 | 24% | -0.585 | -12.3 |
| 2022.000 | 22.000 | 23% | 0.261 | 5.7 |

## Loss study on R before costs: cuts whose trades did worst against the rest (day-clustered t, worst first)

22 cuts were tried, so a few |t| above 2 are expected by chance alone.

| cut | n | share_of_trades | mean_R | mean_R_rest | diff | t | win | share_of_losses | sum_R |
|---|---|---|---|---|---|---|---|---|---|
| daily overlap: highest third | 27 | 33% | -0.476 | 0.428 | -0.904 | -1.91 | 11% | 37% | -12.9 |
| reward to risk at entry: lowest third | 27 | 33% | -0.387 | 0.384 | -0.771 | -1.67 | 22% | 33% | -10.5 |
| levels at the entry: lowest third | 38 | 47% | -0.283 | 0.489 | -0.772 | -1.43 | 16% | 54% | -10.7 |
| bias age: highest third | 37 | 46% | -0.289 | 0.477 | -0.766 | -1.43 | 14% | 48% | -10.7 |
| year 2021 | 21 | 26% | -0.343 | 0.291 | -0.634 | -1.38 | 24% | 26% | -7.2 |
| stop distance: lowest third | 27 | 33% | -0.321 | 0.351 | -0.671 | -1.14 | 11% | 38% | -8.7 |
| entry 09:30-09:59 | 61 | 75% | -0.063 | 0.706 | -0.769 | -0.98 | 21% | 81% | -3.8 |
| setup S5 | 27 | 33% | -0.158 | 0.270 | -0.428 | -0.78 | 19% | 37% | -4.3 |
| weekday Fri | 21 | 26% | -0.017 | 0.177 | -0.195 | -0.35 | 29% | 24% | -0.4 |
| year 2020 | 21 | 26% | 0.262 | 0.080 | 0.182 | 0.28 | 19% | 25% | 5.5 |
| stop distance: highest third | 27 | 33% | 0.259 | 0.061 | 0.198 | 0.37 | 33% | 27% | 7.0 |
| short | 28 | 35% | 0.303 | 0.034 | 0.269 | 0.47 | 25% | 33% | 8.5 |
| year 2022 | 22 | 27% | 0.459 | 0.003 | 0.456 | 0.68 | 23% | 27% | 10.1 |
| reward to risk at entry: highest third | 27 | 33% | 0.476 | -0.047 | 0.523 | 0.72 | 19% | 36% | 12.8 |
| levels at the entry: highest third | 32 | 40% | 0.407 | -0.056 | 0.463 | 0.75 | 22% | 36% | 13.0 |
| daily overlap: lowest third | 27 | 33% | 0.450 | -0.035 | 0.484 | 0.76 | 30% | 32% | 12.1 |
| entry inside a macro | 23 | 28% | 0.588 | -0.056 | 0.644 | 0.85 | 22% | 29% | 13.5 |
| weekday Wed | 22 | 27% | 0.845 | -0.141 | 0.986 | 1.37 | 32% | 25% | 18.6 |
| setup S11 | 26 | 32% | 0.825 | -0.203 | 1.029 | 1.42 | 27% | 29% | 21.5 |
| bias age: lowest third | 44 | 54% | 0.477 | -0.289 | 0.766 | 1.43 | 30% | 52% | 21.0 |
| FAILS L04_side | 23 | 28% | 1.235 | -0.313 | 1.548 | 1.95 | 30% | 26% | 28.4 |
| against the bias | 23 | 28% | 1.235 | -0.313 | 1.548 | 1.95 | 30% | 26% | 28.4 |

## Cuts that did best

| cut | n | share_of_trades | mean_R | mean_R_rest | diff | t | win | share_of_losses | sum_R |
|---|---|---|---|---|---|---|---|---|---|
| against the bias | 23 | 28% | 1.235 | -0.313 | 1.548 | 1.95 | 30% | 26% | 28.4 |
| FAILS L04_side | 23 | 28% | 1.235 | -0.313 | 1.548 | 1.95 | 30% | 26% | 28.4 |
| bias age: lowest third | 44 | 54% | 0.477 | -0.289 | 0.766 | 1.43 | 30% | 52% | 21.0 |
| setup S11 | 26 | 32% | 0.825 | -0.203 | 1.029 | 1.42 | 27% | 29% | 21.5 |
| weekday Wed | 22 | 27% | 0.845 | -0.141 | 0.986 | 1.37 | 32% | 25% | 18.6 |
| entry inside a macro | 23 | 28% | 0.588 | -0.056 | 0.644 | 0.85 | 22% | 29% | 13.5 |
| daily overlap: lowest third | 27 | 33% | 0.450 | -0.035 | 0.484 | 0.76 | 30% | 32% | 12.1 |
| levels at the entry: highest third | 32 | 40% | 0.407 | -0.056 | 0.463 | 0.75 | 22% | 36% | 13.0 |
| reward to risk at entry: highest third | 27 | 33% | 0.476 | -0.047 | 0.523 | 0.72 | 19% | 36% | 12.8 |
| year 2022 | 22 | 27% | 0.459 | 0.003 | 0.456 | 0.68 | 23% | 27% | 10.1 |

## Signals

4963 signals, 140 orders placed, 34 arrived while a position was open.

- blocked by L13_done: 2768
- blocked by L16b_level: 2391
- blocked by L08_array: 1776
- blocked by L16a_calendar: 1652
- blocked by L06_level: 1504
- blocked by L10_stop: 634
- blocked by L03_calendar: 595
- blocked by L11_target: 590
- blocked by L04_bias: 519
- blocked by L13_calendar: 476
- blocked by L01_january: 349
- blocked by L01_regime: 178
- blocked by L16e_after_stop: 75
- blocked by L14_size: 29
