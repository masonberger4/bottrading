# study v0.3: 2010-11-26 to 2013-12-31

Config 84245ae99c, commit 4ad5664. Setups: S1, S4, S5, S11, S20, S19, S12, S22, S6, S21, S23, S18, S15, S9.
Gates logged only: L01_january, L01_regime, L03_calendar, L04_bias, L04_side, L06_level, L13_calendar, L13_done, L16a_calendar, L16b_level, L16d_add_half, L16e_after_stop.

## Score

- sessions: 790
- trades: 1243
- days_traded: 614
- win_rate: 0.177
- median_stop_frac: 0.001
- mean_R_gross: -0.319
- sum_R_gross: -396.490
- t_R_gross: -4.588
- maxdd_R_gross: 409.509
- mean_R_mini: -0.588
- sum_R_mini: -731.062
- t_R_mini: -8.261
- maxdd_R_mini: 736.813
- mean_R_micro: -2.251
- sum_R_micro: -2798.077
- t_R_micro: -21.438
- maxdd_R_micro: 2787.467
- mean_R_micro_now: -0.525
- sum_R_micro_now: -653.135
- t_R_micro_now: -7.441
- maxdd_R_micro_now: 659.269
- usd_micro: -20815.720
- usd_at_1k_risk_micro_costs: -2798076.988
- usd_at_1k_risk_mini_costs: -731062.379

## By setup (R after Schwab micro costs)

| setup | n | win | mean_R | sum_R |
|---|---|---|---|---|
| S1 | 136 | 14% | -3.770 | -512.7 |
| S11 | 198 | 12% | -2.812 | -556.9 |
| S12 | 78 | 15% | -2.599 | -202.7 |
| S15 | 9 | 44% | -1.183 | -10.6 |
| S18 | 39 | 23% | -2.016 | -78.6 |
| S19 | 15 | 27% | -1.468 | -22.0 |
| S20 | 134 | 17% | -1.990 | -266.6 |
| S21 | 66 | 18% | -3.105 | -205.0 |
| S22 | 7 | 0% | -4.553 | -31.9 |
| S23 | 37 | 3% | -4.840 | -179.1 |
| S4 | 91 | 27% | -1.120 | -101.9 |
| S5 | 227 | 17% | -1.395 | -316.6 |
| S6 | 43 | 40% | -0.780 | -33.5 |
| S9 | 163 | 20% | -1.718 | -280.0 |

## By exit

| reason | n | win | mean_R | sum_R |
|---|---|---|---|---|
| be_stop | 44 | 100% | -0.001 | -0.0 |
| flat | 14 | 93% | 0.897 | 12.6 |
| parent | 11 | 45% | 0.485 | 5.3 |
| stop | 889 | 0% | -3.242 | -2881.8 |
| target | 65 | 100% | 2.359 | 153.3 |
| target2 | 69 | 100% | 3.077 | 212.3 |
| time_test | 151 | 16% | -1.985 | -299.8 |

## By year

| year | n | win | mean_R | sum_R |
|---|---|---|---|---|
| 2010.000 | 33.000 | 24% | -2.484 | -82.0 |
| 2011.000 | 388.000 | 15% | -2.293 | -889.7 |
| 2012.000 | 408.000 | 19% | -2.197 | -896.3 |
| 2013.000 | 414.000 | 18% | -2.247 | -930.1 |

## Loss study on R before costs: cuts whose trades did worst against the rest (day-clustered t, worst first)

78 cuts were tried, so a few |t| above 2 are expected by chance alone.

| cut | n | share_of_trades | mean_R | mean_R_rest | diff | t | win | share_of_losses | sum_R |
|---|---|---|---|---|---|---|---|---|---|
| month 07 | 92 | 7% | -0.824 | -0.279 | -0.545 | -4.70 | 11% | 8% | -75.8 |
| day tag fomc_eve | 41 | 3% | -0.876 | -0.300 | -0.576 | -3.45 | 12% | 4% | -35.9 |
| stop distance: lowest third | 415 | 33% | -0.623 | -0.167 | -0.456 | -3.13 | 9% | 41% | -258.6 |
| day tag heavy_eve | 163 | 13% | -0.652 | -0.269 | -0.383 | -2.96 | 12% | 14% | -106.2 |
| FAILS L13_calendar | 114 | 9% | -0.602 | -0.290 | -0.312 | -2.27 | 15% | 9% | -68.6 |
| FAILS L16a_calendar | 417 | 34% | -0.512 | -0.222 | -0.290 | -2.17 | 13% | 35% | -213.4 |
| month 04 | 111 | 9% | -0.616 | -0.290 | -0.327 | -2.12 | 14% | 9% | -68.4 |
| setup S21 | 66 | 5% | -0.610 | -0.303 | -0.307 | -2.06 | 18% | 5% | -40.3 |
| entry 07:00-09:29 | 243 | 20% | -0.540 | -0.265 | -0.274 | -2.05 | 15% | 19% | -131.1 |
| daily overlap: lowest third | 415 | 33% | -0.491 | -0.233 | -0.259 | -1.70 | 15% | 35% | -203.9 |
| displacement: lowest third | 297 | 24% | -0.477 | -0.269 | -0.207 | -1.58 | 16% | 24% | -141.6 |
| entry inside a macro | 492 | 40% | -0.438 | -0.241 | -0.197 | -1.44 | 15% | 42% | -215.6 |
| day tag roll_week | 96 | 8% | -0.504 | -0.303 | -0.201 | -1.34 | 18% | 7% | -48.4 |
| setup S1 | 136 | 11% | -0.522 | -0.294 | -0.228 | -1.34 | 14% | 11% | -71.0 |
| month 02 | 96 | 8% | -0.490 | -0.305 | -0.186 | -1.13 | 19% | 8% | -47.1 |
| day tag nfp_week | 243 | 20% | -0.445 | -0.288 | -0.157 | -1.13 | 19% | 20% | -108.2 |
| setup S23 | 37 | 3% | -0.857 | -0.302 | -0.555 | -1.05 | 3% | 5% | -31.7 |
| day tag holiday_eve | 43 | 3% | -0.576 | -0.310 | -0.267 | -1.02 | 14% | 4% | -24.8 |
| reward to risk at entry: highest third | 422 | 34% | -0.429 | -0.263 | -0.166 | -1.00 | 8% | 41% | -181.0 |
| displacement: highest third | 310 | 25% | -0.407 | -0.290 | -0.117 | -0.96 | 19% | 24% | -126.1 |
| month 10 | 113 | 9% | -0.480 | -0.303 | -0.177 | -0.96 | 13% | 9% | -54.3 |
| setup S11 | 198 | 16% | -0.467 | -0.291 | -0.176 | -0.93 | 12% | 19% | -92.4 |
| year 2011 | 388 | 31% | -0.414 | -0.276 | -0.138 | -0.93 | 15% | 33% | -160.5 |
| no bias that day | 26 | 2% | -0.556 | -0.314 | -0.242 | -0.91 | 19% | 2% | -14.5 |
| weekday Tue | 257 | 21% | -0.428 | -0.290 | -0.138 | -0.91 | 17% | 22% | -110.1 |

## Cuts that did best

| cut | n | share_of_trades | mean_R | mean_R_rest | diff | t | win | share_of_losses | sum_R |
|---|---|---|---|---|---|---|---|---|---|
| second or later trade of the day | 629 | 51% | -0.039 | -0.606 | 0.567 | 4.42 | 23% | 47% | -24.5 |
| stop distance: highest third | 415 | 33% | -0.113 | -0.422 | 0.310 | 2.44 | 26% | 27% | -46.7 |
| reward to risk at entry: lowest third | 416 | 33% | -0.132 | -0.413 | 0.281 | 2.43 | 30% | 26% | -55.0 |
| setup S6 | 43 | 3% | 0.564 | -0.351 | 0.914 | 2.26 | 40% | 2% | 24.2 |
| FAILS L16d_add_half | 49 | 4% | 0.110 | -0.337 | 0.447 | 1.92 | 33% | 2% | 5.4 |
| setup S4 | 91 | 7% | -0.065 | -0.339 | 0.274 | 1.42 | 27% | 6% | -5.9 |
| month 08 | 104 | 8% | 0.153 | -0.362 | 0.515 | 1.38 | 24% | 8% | 15.9 |
| month 03 | 116 | 9% | 0.078 | -0.360 | 0.438 | 1.34 | 26% | 9% | 9.0 |
| entry 10:00-11:29 | 230 | 19% | -0.093 | -0.370 | 0.277 | 1.26 | 20% | 18% | -21.4 |
| levels at the entry: lowest third | 517 | 42% | -0.225 | -0.386 | 0.160 | 1.17 | 16% | 42% | -116.6 |

## Signals

6970 signals, 2405 orders placed, 1713 arrived while a position was open.

- blocked by L08_array: 3797
- blocked by L11_target: 659
- blocked by L10_stop: 257
