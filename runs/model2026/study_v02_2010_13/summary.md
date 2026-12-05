# study v0.2: 2010-11-26 to 2013-12-31

Config 4cfe0ab51a, commit cc9ffc5. Setups: S1, S4, S5, S11, S20.
Gates logged only: L01_january, L01_regime, L03_calendar, L04_bias, L04_side, L06_level, L13_calendar, L13_done, L16a_calendar, L16b_level, L16e_after_stop.

## Score

- sessions: 790
- trades: 795
- days_traded: 540
- win_rate: 0.162
- median_stop_frac: 0.001
- mean_R_gross: -0.364
- sum_R_gross: -289.224
- t_R_gross: -4.587
- maxdd_R_gross: 300.462
- mean_R_mini: -0.623
- sum_R_mini: -495.629
- t_R_mini: -7.533
- maxdd_R_mini: 497.669
- mean_R_micro: -2.227
- sum_R_micro: -1770.817
- t_R_micro: -17.672
- maxdd_R_micro: 1766.947
- mean_R_micro_now: -0.563
- sum_R_micro_now: -447.944
- t_R_micro_now: -6.889
- maxdd_R_micro_now: 451.431
- usd_micro: -15274.900
- usd_at_1k_risk_micro_costs: -1770817.488
- usd_at_1k_risk_mini_costs: -495629.257

## By setup (R after Schwab micro costs)

| setup | n | win | mean_R | sum_R |
|---|---|---|---|---|
| S1 | 138 | 14% | -3.736 | -515.5 |
| S11 | 199 | 12% | -2.810 | -559.3 |
| S20 | 138 | 17% | -1.965 | -271.1 |
| S4 | 92 | 27% | -1.122 | -103.3 |
| S5 | 228 | 16% | -1.410 | -321.6 |

## By exit

| reason | n | win | mean_R | sum_R |
|---|---|---|---|---|
| be_stop | 30 | 100% | 0.476 | 14.3 |
| flat | 7 | 100% | 0.630 | 4.4 |
| stop | 610 | 0% | -3.085 | -1881.8 |
| target | 26 | 100% | 1.785 | 46.4 |
| target2 | 61 | 100% | 3.113 | 189.9 |
| time_test | 61 | 8% | -2.361 | -144.0 |

## By year

| year | n | win | mean_R | sum_R |
|---|---|---|---|---|
| 2010.000 | 17.000 | 29% | -1.878 | -31.9 |
| 2011.000 | 259.000 | 14% | -2.183 | -565.5 |
| 2012.000 | 262.000 | 17% | -2.260 | -592.1 |
| 2013.000 | 257.000 | 16% | -2.262 | -581.2 |

## Loss study on R before costs: cuts whose trades did worst against the rest (day-clustered t, worst first)

66 cuts were tried, so a few |t| above 2 are expected by chance alone.

| cut | n | share_of_trades | mean_R | mean_R_rest | diff | t | win | share_of_losses | sum_R |
|---|---|---|---|---|---|---|---|---|---|
| month 07 | 62 | 8% | -0.865 | -0.321 | -0.543 | -3.94 | 8% | 8% | -53.6 |
| stop distance: lowest third | 265 | 33% | -0.629 | -0.231 | -0.398 | -2.39 | 10% | 39% | -166.8 |
| after a stop-out that day | 199 | 25% | -0.597 | -0.286 | -0.311 | -2.04 | 13% | 27% | -118.8 |
| month 04 | 75 | 9% | -0.674 | -0.331 | -0.343 | -2.02 | 13% | 10% | -50.6 |
| FAILS L13_calendar | 77 | 10% | -0.642 | -0.334 | -0.308 | -1.88 | 16% | 10% | -49.4 |
| day tag fomc_eve | 33 | 4% | -0.742 | -0.347 | -0.395 | -1.56 | 15% | 5% | -24.5 |
| FAILS L16e_after_stop | 161 | 20% | -0.564 | -0.313 | -0.251 | -1.51 | 13% | 21% | -90.8 |
| day tag news10 | 41 | 5% | -0.707 | -0.345 | -0.362 | -1.51 | 10% | 6% | -29.0 |
| reward to risk at entry: highest third | 265 | 33% | -0.543 | -0.274 | -0.269 | -1.47 | 7% | 39% | -143.9 |
| FAILS L16a_calendar | 282 | 35% | -0.506 | -0.285 | -0.221 | -1.47 | 13% | 37% | -142.8 |
| day tag heavy_eve | 106 | 13% | -0.566 | -0.333 | -0.234 | -1.36 | 14% | 14% | -60.0 |
| FAILS L01_regime | 34 | 4% | -0.677 | -0.350 | -0.327 | -1.24 | 9% | 5% | -23.0 |
| daily overlap: lowest third | 265 | 33% | -0.494 | -0.299 | -0.195 | -1.19 | 14% | 35% | -130.8 |
| month 02 | 58 | 7% | -0.601 | -0.345 | -0.255 | -1.17 | 14% | 8% | -34.8 |
| bias age: highest third | 300 | 38% | -0.467 | -0.301 | -0.165 | -1.10 | 16% | 38% | -140.0 |
| month 05 | 65 | 8% | -0.577 | -0.345 | -0.232 | -1.08 | 12% | 9% | -37.5 |
| day tag roll_week | 63 | 8% | -0.526 | -0.350 | -0.176 | -0.94 | 19% | 8% | -33.1 |
| FAILS L04_bias | 82 | 10% | -0.539 | -0.344 | -0.196 | -0.89 | 15% | 11% | -44.2 |
| FAILS L13_done | 348 | 44% | -0.434 | -0.309 | -0.124 | -0.82 | 14% | 44% | -150.9 |
| setup S1 | 138 | 17% | -0.484 | -0.338 | -0.146 | -0.82 | 14% | 17% | -66.9 |
| setup S11 | 199 | 25% | -0.470 | -0.328 | -0.142 | -0.72 | 12% | 28% | -93.5 |
| day tag nfp_week | 159 | 20% | -0.457 | -0.340 | -0.117 | -0.71 | 16% | 20% | -72.7 |
| year 2011 | 259 | 33% | -0.439 | -0.327 | -0.112 | -0.69 | 14% | 33% | -113.8 |
| weekday Fri | 132 | 17% | -0.451 | -0.346 | -0.104 | -0.61 | 16% | 16% | -59.5 |
| weekday Mon | 163 | 21% | -0.442 | -0.344 | -0.098 | -0.51 | 13% | 22% | -72.1 |

## Cuts that did best

| cut | n | share_of_trades | mean_R | mean_R_rest | diff | t | win | share_of_losses | sum_R |
|---|---|---|---|---|---|---|---|---|---|
| month 08 | 75 | 9% | 0.439 | -0.447 | 0.886 | 1.96 | 24% | 9% | 32.9 |
| stop distance: highest third | 265 | 33% | -0.194 | -0.449 | 0.255 | 1.77 | 23% | 29% | -51.4 |
| setup S4 | 92 | 12% | -0.067 | -0.403 | 0.335 | 1.72 | 27% | 9% | -6.2 |
| against the bias | 254 | 32% | -0.201 | -0.440 | 0.240 | 1.36 | 18% | 32% | -51.0 |
| FAILS L04_side | 254 | 32% | -0.201 | -0.440 | 0.240 | 1.36 | 18% | 32% | -51.0 |
| reward to risk at entry: lowest third | 265 | 33% | -0.243 | -0.424 | 0.182 | 1.32 | 26% | 27% | -64.3 |
| FAILS L06_level | 191 | 24% | -0.197 | -0.417 | 0.220 | 1.13 | 18% | 24% | -37.6 |
| month 09 | 66 | 8% | -0.177 | -0.381 | 0.203 | 0.83 | 18% | 7% | -11.7 |
| weekday Wed | 175 | 22% | -0.243 | -0.398 | 0.155 | 0.81 | 19% | 21% | -42.6 |
| day tag fomc | 27 | 3% | 0.169 | -0.383 | 0.551 | 0.77 | 22% | 3% | 4.6 |

## Signals

3598 signals, 1694 orders placed, 284 arrived while a position was open.

- blocked by L08_array: 1313
- blocked by L11_target: 466
- blocked by L10_stop: 122
