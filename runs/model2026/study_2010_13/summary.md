# study: 2010-11-26 to 2013-12-31

Config 3be4f5ccfe, commit cc9ffc5. Setups: S1, S4, S5, S11, S20.
Gates logged only: L01_january, L01_regime, L03_calendar, L04_bias, L04_side, L06_level, L13_calendar, L13_done, L16a_calendar, L16b_level, L16e_after_stop.

## Score

- sessions: 790
- trades: 817
- days_traded: 550
- win_rate: 0.153
- median_stop_frac: 0.001
- mean_R_gross: -0.406
- sum_R_gross: -331.951
- t_R_gross: -5.285
- maxdd_R_gross: 339.401
- mean_R_mini: -0.665
- sum_R_mini: -543.331
- t_R_mini: -8.277
- maxdd_R_mini: 545.299
- mean_R_micro: -2.263
- sum_R_micro: -1849.253
- t_R_micro: -18.350
- maxdd_R_micro: 1845.383
- mean_R_micro_now: -0.605
- sum_R_micro_now: -494.527
- t_R_micro_now: -7.625
- maxdd_R_micro_now: 497.940
- usd_micro: -16048.240
- usd_at_1k_risk_micro_costs: -1849253.420
- usd_at_1k_risk_mini_costs: -543330.575

## By setup (R after Schwab micro costs)

| setup | n | win | mean_R | sum_R |
|---|---|---|---|---|
| S1 | 138 | 14% | -3.736 | -515.5 |
| S11 | 202 | 12% | -2.811 | -567.9 |
| S20 | 129 | 16% | -2.055 | -265.1 |
| S4 | 91 | 27% | -1.101 | -100.2 |
| S5 | 257 | 14% | -1.558 | -400.5 |

## By exit

| reason | n | win | mean_R | sum_R |
|---|---|---|---|---|
| be_stop | 26 | 100% | 0.320 | 8.3 |
| flat | 6 | 100% | 0.629 | 3.8 |
| stop | 636 | 0% | -3.070 | -1952.5 |
| target | 26 | 100% | 1.628 | 42.3 |
| target2 | 62 | 100% | 3.111 | 192.9 |
| time_test | 61 | 8% | -2.361 | -144.0 |

## By year

| year | n | win | mean_R | sum_R |
|---|---|---|---|---|
| 2010.000 | 18.000 | 33% | -1.775 | -32.0 |
| 2011.000 | 265.000 | 14% | -2.207 | -584.7 |
| 2012.000 | 269.000 | 15% | -2.332 | -627.3 |
| 2013.000 | 265.000 | 16% | -2.284 | -605.2 |

## Loss study on R before costs: cuts whose trades did worst against the rest (day-clustered t, worst first)

66 cuts were tried, so a few |t| above 2 are expected by chance alone.

| cut | n | share_of_trades | mean_R | mean_R_rest | diff | t | win | share_of_losses | sum_R |
|---|---|---|---|---|---|---|---|---|---|
| month 07 | 65 | 8% | -0.927 | -0.361 | -0.566 | -4.42 | 6% | 9% | -60.3 |
| day tag fomc_eve | 35 | 4% | -1.007 | -0.379 | -0.627 | -4.04 | 9% | 5% | -35.2 |
| month 04 | 77 | 9% | -0.789 | -0.366 | -0.422 | -2.80 | 10% | 10% | -60.7 |
| stop distance: lowest third | 273 | 33% | -0.661 | -0.278 | -0.383 | -2.41 | 10% | 38% | -180.6 |
| day tag heavy_eve | 113 | 14% | -0.661 | -0.365 | -0.296 | -2.00 | 13% | 14% | -74.7 |
| FAILS L13_calendar | 82 | 10% | -0.689 | -0.375 | -0.315 | -1.96 | 13% | 10% | -56.5 |
| FAILS L01_regime | 34 | 4% | -0.793 | -0.390 | -0.403 | -1.87 | 9% | 5% | -27.0 |
| FAILS L16e_after_stop | 172 | 21% | -0.630 | -0.347 | -0.283 | -1.83 | 12% | 22% | -108.3 |
| after a stop-out that day | 213 | 26% | -0.605 | -0.336 | -0.269 | -1.83 | 12% | 28% | -128.9 |
| FAILS L04_bias | 86 | 11% | -0.706 | -0.371 | -0.335 | -1.81 | 12% | 12% | -60.7 |
| day tag news10 | 43 | 5% | -0.700 | -0.390 | -0.310 | -1.53 | 12% | 6% | -30.1 |
| FAILS L16a_calendar | 290 | 35% | -0.543 | -0.331 | -0.212 | -1.46 | 13% | 37% | -157.5 |
| daily overlap: lowest third | 273 | 33% | -0.549 | -0.335 | -0.215 | -1.36 | 12% | 35% | -149.9 |
| reward to risk at entry: highest third | 273 | 33% | -0.563 | -0.328 | -0.236 | -1.34 | 7% | 39% | -153.8 |
| day tag roll_week | 68 | 8% | -0.590 | -0.390 | -0.200 | -1.09 | 16% | 8% | -40.1 |
| bias age: highest third | 305 | 37% | -0.499 | -0.351 | -0.148 | -1.02 | 15% | 38% | -152.2 |
| month 05 | 66 | 8% | -0.589 | -0.390 | -0.199 | -0.93 | 12% | 8% | -38.9 |
| month 02 | 61 | 7% | -0.591 | -0.391 | -0.200 | -0.92 | 13% | 8% | -36.1 |
| entry inside a macro | 310 | 38% | -0.462 | -0.372 | -0.089 | -0.62 | 15% | 39% | -143.2 |
| year 2011 | 265 | 32% | -0.468 | -0.377 | -0.091 | -0.58 | 14% | 33% | -123.9 |
| month 10 | 70 | 9% | -0.513 | -0.396 | -0.117 | -0.55 | 14% | 8% | -35.9 |
| setup S1 | 138 | 17% | -0.484 | -0.390 | -0.094 | -0.53 | 14% | 16% | -66.9 |
| FAILS L13_done | 358 | 44% | -0.446 | -0.375 | -0.071 | -0.49 | 14% | 44% | -159.7 |
| setup S5 | 257 | 31% | -0.456 | -0.383 | -0.073 | -0.48 | 14% | 32% | -117.2 |
| year 2012 | 269 | 33% | -0.454 | -0.383 | -0.071 | -0.47 | 15% | 33% | -122.0 |

## Cuts that did best

| cut | n | share_of_trades | mean_R | mean_R_rest | diff | t | win | share_of_losses | sum_R |
|---|---|---|---|---|---|---|---|---|---|
| reward to risk at entry: lowest third | 278 | 34% | -0.213 | -0.506 | 0.292 | 2.19 | 26% | 28% | -59.3 |
| month 08 | 77 | 9% | 0.466 | -0.497 | 0.963 | 2.13 | 23% | 9% | 35.9 |
| setup S4 | 91 | 11% | -0.055 | -0.450 | 0.395 | 2.04 | 27% | 8% | -5.0 |
| stop distance: highest third | 273 | 33% | -0.254 | -0.483 | 0.228 | 1.64 | 21% | 29% | -69.4 |
| against the bias | 252 | 31% | -0.218 | -0.491 | 0.273 | 1.56 | 18% | 31% | -54.8 |
| FAILS L04_side | 252 | 31% | -0.218 | -0.491 | 0.273 | 1.56 | 18% | 31% | -54.8 |
| FAILS L06_level | 198 | 24% | -0.211 | -0.469 | 0.258 | 1.37 | 17% | 24% | -41.7 |
| daily overlap: highest third | 273 | 33% | -0.302 | -0.459 | 0.156 | 0.99 | 18% | 32% | -82.5 |
| day tag fomc | 28 | 3% | 0.126 | -0.425 | 0.552 | 0.80 | 21% | 3% | 3.5 |
| levels at the entry: lowest third | 364 | 45% | -0.345 | -0.455 | 0.110 | 0.73 | 14% | 45% | -125.6 |

## Signals

4056 signals, 2009 orders placed, 310 arrived while a position was open.

- blocked by L08_array: 1313
- blocked by L11_target: 569
- blocked by L10_stop: 163
