# study v0.4: 2010-11-26 to 2013-12-31

Config 58746b67d8, commit 379bc65. Setups: S1, S4, S5, S11, S20, S19, S12, S22, S6, S21, S18, S15, S9.
Gates logged only: L01_january, L01_regime, L03_calendar, L04_bias, L04_side, L06_level, L13_calendar, L13_done, L16a_calendar, L16b_level, L16d_add_half, L16e_after_stop.

## Score

- sessions: 790
- trades: 1206
- days_traded: 606
- win_rate: 0.182
- median_stop_frac: 0.001
- mean_R_gross: -0.302
- sum_R_gross: -364.684
- t_R_gross: -4.317
- maxdd_R_gross: 368.965
- mean_R_mini: -0.563
- sum_R_mini: -678.612
- t_R_mini: -7.876
- maxdd_R_mini: 676.997
- mean_R_micro: -2.171
- sum_R_micro: -2618.084
- t_R_micro: -21.034
- maxdd_R_micro: 2614.214
- mean_R_micro_now: -0.502
- sum_R_micro_now: -605.374
- t_R_micro_now: -7.072
- maxdd_R_micro_now: 603.898
- usd_micro: -20140.060
- usd_at_1k_risk_micro_costs: -2618084.488
- usd_at_1k_risk_mini_costs: -678611.605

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
| S4 | 91 | 27% | -1.120 | -101.9 |
| S5 | 228 | 17% | -1.396 | -318.3 |
| S6 | 43 | 40% | -0.780 | -33.5 |
| S9 | 162 | 20% | -1.712 | -277.3 |

## By exit

| reason | n | win | mean_R | sum_R |
|---|---|---|---|---|
| be_stop | 44 | 100% | -0.001 | -0.0 |
| flat | 14 | 93% | 0.897 | 12.6 |
| parent | 11 | 45% | 0.485 | 5.3 |
| stop | 853 | 0% | -3.150 | -2687.3 |
| target | 64 | 100% | 2.169 | 138.8 |
| target2 | 69 | 100% | 3.077 | 212.3 |
| time_test | 151 | 16% | -1.985 | -299.8 |

## By year

| year | n | win | mean_R | sum_R |
|---|---|---|---|---|
| 2010.000 | 31.000 | 26% | -2.209 | -68.5 |
| 2011.000 | 377.000 | 16% | -2.189 | -825.2 |
| 2012.000 | 398.000 | 19% | -2.114 | -841.3 |
| 2013.000 | 400.000 | 18% | -2.208 | -883.1 |

## Loss study on R before costs: cuts whose trades did worst against the rest (day-clustered t, worst first)

77 cuts were tried, so a few |t| above 2 are expected by chance alone.

| cut | n | share_of_trades | mean_R | mean_R_rest | diff | t | win | share_of_losses | sum_R |
|---|---|---|---|---|---|---|---|---|---|
| month 07 | 89 | 7% | -0.802 | -0.263 | -0.540 | -4.59 | 11% | 8% | -71.4 |
| day tag fomc_eve | 40 | 3% | -0.865 | -0.283 | -0.581 | -3.45 | 12% | 4% | -34.6 |
| day tag heavy_eve | 160 | 13% | -0.640 | -0.251 | -0.389 | -2.97 | 12% | 14% | -102.3 |
| FAILS L16a_calendar | 410 | 34% | -0.545 | -0.178 | -0.367 | -2.82 | 13% | 36% | -223.4 |
| stop distance: lowest third | 402 | 33% | -0.550 | -0.179 | -0.371 | -2.58 | 10% | 40% | -221.1 |
| FAILS L13_calendar | 112 | 9% | -0.590 | -0.273 | -0.317 | -2.29 | 15% | 9% | -66.0 |
| entry 07:00-09:29 | 243 | 20% | -0.540 | -0.243 | -0.297 | -2.21 | 15% | 20% | -131.1 |
| setup S21 | 66 | 5% | -0.610 | -0.285 | -0.325 | -2.17 | 18% | 5% | -40.3 |
| month 04 | 108 | 9% | -0.595 | -0.274 | -0.321 | -2.05 | 14% | 9% | -64.2 |
| displacement: lowest third | 276 | 23% | -0.494 | -0.245 | -0.249 | -1.92 | 16% | 23% | -136.4 |
| daily overlap: lowest third | 404 | 33% | -0.467 | -0.219 | -0.248 | -1.60 | 15% | 35% | -188.7 |
| setup S1 | 136 | 11% | -0.522 | -0.274 | -0.248 | -1.45 | 14% | 12% | -71.0 |
| day tag roll_week | 95 | 8% | -0.497 | -0.286 | -0.211 | -1.40 | 18% | 7% | -47.2 |
| weekday Mon | 227 | 19% | -0.487 | -0.260 | -0.227 | -1.37 | 13% | 21% | -110.5 |
| month 02 | 96 | 8% | -0.490 | -0.286 | -0.204 | -1.24 | 19% | 8% | -47.1 |
| entry inside a macro | 456 | 38% | -0.406 | -0.240 | -0.166 | -1.23 | 16% | 39% | -184.9 |
| day tag nfp_week | 238 | 20% | -0.426 | -0.272 | -0.154 | -1.09 | 19% | 20% | -101.4 |
| setup S11 | 198 | 16% | -0.467 | -0.270 | -0.197 | -1.05 | 12% | 19% | -92.4 |
| no bias that day | 26 | 2% | -0.556 | -0.297 | -0.259 | -0.98 | 19% | 2% | -14.5 |
| reward to risk at entry: highest third | 402 | 33% | -0.409 | -0.249 | -0.161 | -0.96 | 8% | 40% | -164.6 |
| day tag nfp | 32 | 3% | -0.499 | -0.297 | -0.202 | -0.88 | 19% | 3% | -16.0 |
| weekday Tue | 251 | 21% | -0.405 | -0.275 | -0.130 | -0.84 | 17% | 22% | -101.6 |
| day tag holiday_eve | 40 | 3% | -0.516 | -0.295 | -0.220 | -0.81 | 15% | 3% | -20.6 |
| year 2011 | 377 | 31% | -0.384 | -0.265 | -0.119 | -0.79 | 16% | 33% | -144.9 |
| month 05 | 98 | 8% | -0.467 | -0.288 | -0.179 | -0.79 | 17% | 8% | -45.8 |

## Cuts that did best

| cut | n | share_of_trades | mean_R | mean_R_rest | diff | t | win | share_of_losses | sum_R |
|---|---|---|---|---|---|---|---|---|---|
| second or later trade of the day | 600 | 50% | -0.008 | -0.594 | 0.586 | 4.51 | 24% | 46% | -4.8 |
| reward to risk at entry: lowest third | 408 | 34% | -0.128 | -0.392 | 0.263 | 2.30 | 30% | 26% | -52.3 |
| setup S6 | 43 | 4% | 0.564 | -0.334 | 0.898 | 2.22 | 40% | 2% | 24.2 |
| stop distance: highest third | 402 | 33% | -0.124 | -0.392 | 0.268 | 2.09 | 26% | 27% | -49.8 |
| FAILS L16d_add_half | 49 | 4% | 0.110 | -0.320 | 0.430 | 1.85 | 33% | 2% | 5.4 |
| entry 10:00-11:29 | 200 | 17% | 0.001 | -0.363 | 0.363 | 1.57 | 23% | 15% | 0.2 |
| month 08 | 100 | 8% | 0.214 | -0.349 | 0.563 | 1.46 | 25% | 8% | 21.4 |
| month 03 | 114 | 9% | 0.104 | -0.345 | 0.449 | 1.36 | 26% | 9% | 11.9 |
| setup S4 | 91 | 8% | -0.065 | -0.322 | 0.257 | 1.33 | 27% | 6% | -5.9 |
| day tag fomc | 42 | 3% | 0.528 | -0.332 | 0.860 | 1.18 | 33% | 3% | 22.2 |

## Signals

6813 signals, 2349 orders placed, 1682 arrived while a position was open.

- blocked by L08_array: 3726
- blocked by L11_target: 622
- blocked by L10_stop: 257
