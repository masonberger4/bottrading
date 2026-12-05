# study v0.5: 2010-11-26 to 2013-12-31

Config a8e58f9613, commit 379bc65. Setups: S1, S4, S5, S11, S20, S19, S12, S22, S6, S21, S18, S15, S9.
Gates logged only: L01_january, L01_regime, L03_calendar, L04_bias, L04_side, L06_level, L13_calendar, L13_done, L16a_calendar, L16b_level, L16d_add_half, L16e_after_stop.

## Score

- sessions: 790
- trades: 1139
- days_traded: 606
- win_rate: 0.311
- median_stop_frac: 0.001
- mean_R_gross: -0.280
- sum_R_gross: -319.222
- t_R_gross: -5.352
- maxdd_R_gross: 318.049
- mean_R_mini: -0.546
- sum_R_mini: -621.767
- t_R_mini: -10.009
- maxdd_R_mini: 620.152
- mean_R_micro: -2.187
- sum_R_micro: -2490.916
- t_R_micro: -23.424
- maxdd_R_micro: 2487.046
- mean_R_micro_now: -0.484
- sum_R_micro_now: -551.743
- t_R_micro_now: -9.009
- maxdd_R_micro_now: 550.266
- usd_micro: -19671.520
- usd_at_1k_risk_micro_costs: -2490915.834
- usd_at_1k_risk_mini_costs: -621766.792

## By setup (R after Schwab micro costs)

| setup | n | win | mean_R | sum_R |
|---|---|---|---|---|
| S1 | 136 | 24% | -3.763 | -511.7 |
| S11 | 212 | 26% | -2.733 | -579.4 |
| S12 | 80 | 30% | -2.928 | -234.2 |
| S15 | 9 | 56% | -1.176 | -10.6 |
| S18 | 40 | 28% | -2.028 | -81.1 |
| S19 | 15 | 40% | -1.522 | -22.8 |
| S20 | 135 | 24% | -2.073 | -279.9 |
| S21 | 66 | 27% | -2.941 | -194.1 |
| S22 | 7 | 14% | -3.446 | -24.1 |
| S4 | 93 | 39% | -1.180 | -109.8 |
| S5 | 228 | 33% | -1.271 | -289.8 |
| S6 | 46 | 61% | -0.929 | -42.7 |
| S9 | 72 | 39% | -1.535 | -110.5 |

## By exit

| reason | n | win | mean_R | sum_R |
|---|---|---|---|---|
| be_stop | 40 | 100% | 0.996 | 39.9 |
| flat | 3 | 67% | -1.559 | -4.7 |
| parent | 1 | 100% | -1.120 | -1.1 |
| stop | 672 | 0% | -3.272 | -2198.9 |
| target | 31 | 100% | 0.609 | 18.9 |
| target2 | 40 | 100% | 1.948 | 77.9 |
| time_test | 60 | 12% | -2.259 | -135.6 |
| trail_stop | 292 | 80% | -0.984 | -287.3 |

## By year

| year | n | win | mean_R | sum_R |
|---|---|---|---|---|
| 2010.000 | 24.000 | 25% | -2.660 | -63.8 |
| 2011.000 | 351.000 | 21% | -2.190 | -768.7 |
| 2012.000 | 374.000 | 36% | -2.189 | -818.7 |
| 2013.000 | 390.000 | 36% | -2.153 | -839.6 |

## Loss study on R before costs: cuts whose trades did worst against the rest (day-clustered t, worst first)

77 cuts were tried, so a few |t| above 2 are expected by chance alone.

| cut | n | share_of_trades | mean_R | mean_R_rest | diff | t | win | share_of_losses | sum_R |
|---|---|---|---|---|---|---|---|---|---|
| stop distance: lowest third | 380 | 33% | -0.555 | -0.142 | -0.413 | -3.94 | 22% | 43% | -211.1 |
| day tag fomc_eve | 42 | 4% | -0.807 | -0.260 | -0.547 | -3.78 | 21% | 5% | -33.9 |
| day tag day_after_holiday | 47 | 4% | -0.659 | -0.264 | -0.395 | -3.06 | 21% | 5% | -31.0 |
| FAILS L16a_calendar | 389 | 34% | -0.476 | -0.179 | -0.298 | -3.00 | 26% | 38% | -185.2 |
| day tag heavy_eve | 153 | 13% | -0.543 | -0.239 | -0.304 | -2.73 | 25% | 15% | -83.1 |
| month 07 | 86 | 8% | -0.573 | -0.256 | -0.317 | -2.35 | 23% | 9% | -49.3 |
| setup S1 | 136 | 12% | -0.515 | -0.248 | -0.266 | -2.31 | 24% | 13% | -70.0 |
| entry inside a macro | 434 | 38% | -0.399 | -0.207 | -0.191 | -1.90 | 26% | 41% | -173.0 |
| FAILS L13_calendar | 106 | 9% | -0.482 | -0.260 | -0.222 | -1.87 | 25% | 10% | -51.0 |
| entry 07:00-09:29 | 231 | 20% | -0.432 | -0.242 | -0.191 | -1.80 | 27% | 21% | -99.9 |
| reward to risk at entry: highest third | 380 | 33% | -0.403 | -0.219 | -0.184 | -1.69 | 24% | 39% | -153.2 |
| daily overlap: lowest third | 381 | 33% | -0.405 | -0.217 | -0.188 | -1.63 | 28% | 36% | -154.4 |
| month 02 | 94 | 8% | -0.471 | -0.263 | -0.208 | -1.56 | 30% | 9% | -44.3 |
| month 05 | 95 | 8% | -0.487 | -0.261 | -0.225 | -1.48 | 29% | 9% | -46.2 |
| month 06 | 67 | 6% | -0.518 | -0.265 | -0.252 | -1.40 | 12% | 7% | -34.7 |
| displacement: lowest third | 253 | 22% | -0.393 | -0.248 | -0.145 | -1.33 | 28% | 24% | -99.4 |
| day tag roll_week | 89 | 8% | -0.430 | -0.268 | -0.162 | -1.25 | 27% | 8% | -38.2 |
| setup S11 | 212 | 19% | -0.404 | -0.252 | -0.153 | -1.17 | 26% | 22% | -85.8 |
| setup S21 | 66 | 6% | -0.445 | -0.270 | -0.175 | -1.16 | 27% | 6% | -29.4 |
| day tag news10 | 55 | 5% | -0.482 | -0.270 | -0.212 | -1.05 | 20% | 6% | -26.5 |
| setup S20 | 135 | 12% | -0.404 | -0.264 | -0.140 | -1.00 | 24% | 14% | -54.5 |
| day tag ppi | 59 | 5% | -0.425 | -0.272 | -0.153 | -0.93 | 36% | 5% | -25.1 |
| no bias that day | 26 | 2% | -0.533 | -0.274 | -0.259 | -0.93 | 27% | 3% | -13.9 |
| FAILS L04_bias | 125 | 11% | -0.404 | -0.265 | -0.139 | -0.90 | 34% | 12% | -50.5 |
| year 2011 | 351 | 31% | -0.346 | -0.251 | -0.095 | -0.84 | 21% | 31% | -121.4 |

## Cuts that did best

| cut | n | share_of_trades | mean_R | mean_R_rest | diff | t | win | share_of_losses | sum_R |
|---|---|---|---|---|---|---|---|---|---|
| second or later trade of the day | 533 | 47% | -0.042 | -0.490 | 0.448 | 4.70 | 38% | 41% | -22.3 |
| stop distance: highest third | 380 | 33% | -0.057 | -0.392 | 0.334 | 3.29 | 39% | 25% | -21.8 |
| reward to risk at entry: lowest third | 383 | 34% | -0.110 | -0.366 | 0.256 | 3.09 | 43% | 26% | -42.2 |
| setup S6 | 46 | 4% | 0.399 | -0.309 | 0.707 | 2.95 | 61% | 2% | 18.3 |
| FAILS L16d_add_half | 24 | 2% | 0.333 | -0.293 | 0.626 | 2.24 | 50% | 1% | 8.0 |
| entry 10:00-11:29 | 182 | 16% | -0.071 | -0.320 | 0.249 | 1.58 | 37% | 15% | -13.0 |
| setup S9 | 72 | 6% | 0.086 | -0.305 | 0.391 | 1.52 | 39% | 5% | 6.2 |
| FAILS L06_level | 286 | 25% | -0.135 | -0.329 | 0.194 | 1.48 | 31% | 23% | -38.6 |
| month 03 | 105 | 9% | -0.022 | -0.307 | 0.285 | 1.42 | 35% | 9% | -2.3 |
| setup S4 | 93 | 8% | -0.128 | -0.294 | 0.166 | 1.12 | 39% | 7% | -11.9 |

## Signals

6192 signals, 2287 orders placed, 953 arrived while a position was open.

- blocked by L08_array: 3218
- blocked by L11_target: 611
- blocked by L10_stop: 237
