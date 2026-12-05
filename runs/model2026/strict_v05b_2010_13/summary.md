# strict v0.5b: 2010-11-26 to 2013-12-31

Config 9a3f9e35a4, commit 379bc65. Setups: S1, S4, S5, S11, S20, S19, S12, S22, S6, S21, S18, S15, S9.
Gates logged only: none.

## Score

- sessions: 790
- trades: 122
- days_traded: 96
- win_rate: 0.336
- median_stop_frac: 0.001
- mean_R_gross: -0.282
- sum_R_gross: -34.361
- t_R_gross: -2.458
- maxdd_R_gross: 34.717
- mean_R_mini: -0.544
- sum_R_mini: -66.379
- t_R_mini: -4.307
- maxdd_R_mini: 66.379
- mean_R_micro: -2.165
- sum_R_micro: -264.189
- t_R_micro: -7.609
- maxdd_R_micro: 264.189
- mean_R_micro_now: -0.487
- sum_R_micro_now: -59.393
- t_R_micro_now: -3.959
- maxdd_R_micro_now: 59.393
- usd_micro: -2164.960
- usd_at_1k_risk_micro_costs: -264189.324
- usd_at_1k_risk_mini_costs: -66379.422

## By setup (R after Schwab micro costs)

| setup | n | win | mean_R | sum_R |
|---|---|---|---|---|
| S1 | 19 | 37% | -3.716 | -70.6 |
| S11 | 9 | 11% | -3.121 | -28.1 |
| S12 | 10 | 40% | -2.162 | -21.6 |
| S18 | 5 | 0% | -2.723 | -13.6 |
| S19 | 1 | 0% | -2.640 | -2.6 |
| S20 | 13 | 23% | -2.101 | -27.3 |
| S21 | 6 | 17% | -4.053 | -24.3 |
| S4 | 16 | 44% | -0.997 | -15.9 |
| S5 | 30 | 43% | -1.111 | -33.3 |
| S6 | 7 | 57% | -1.241 | -8.7 |
| S9 | 6 | 17% | -3.005 | -18.0 |

## By exit

| reason | n | win | mean_R | sum_R |
|---|---|---|---|---|
| be_stop | 5 | 100% | 0.413 | 2.1 |
| stop | 67 | 0% | -3.150 | -211.0 |
| target | 3 | 100% | -1.501 | -4.5 |
| target2 | 6 | 100% | 1.463 | 8.8 |
| time_test | 6 | 17% | -1.822 | -10.9 |
| trail_stop | 35 | 74% | -1.387 | -48.5 |

## By year

| year | n | win | mean_R | sum_R |
|---|---|---|---|---|
| 2010.000 | 4.000 | 0% | -3.539 | -14.2 |
| 2011.000 | 36.000 | 14% | -2.507 | -90.3 |
| 2012.000 | 37.000 | 41% | -1.934 | -71.5 |
| 2013.000 | 45.000 | 47% | -1.960 | -88.2 |

## Loss study on R before costs: cuts whose trades did worst against the rest (day-clustered t, worst first)

28 cuts were tried, so a few |t| above 2 are expected by chance alone.

| cut | n | share_of_trades | mean_R | mean_R_rest | diff | t | win | share_of_losses | sum_R |
|---|---|---|---|---|---|---|---|---|---|
| weekday Tue | 25 | 20% | -0.835 | -0.139 | -0.695 | -3.46 | 16% | 29% | -20.9 |
| reward to risk at entry: highest third | 43 | 35% | -0.633 | -0.090 | -0.543 | -2.66 | 26% | 43% | -27.2 |
| entry inside a macro | 40 | 33% | -0.670 | -0.092 | -0.577 | -2.39 | 20% | 46% | -26.8 |
| year 2011 | 36 | 30% | -0.524 | -0.180 | -0.344 | -1.69 | 14% | 30% | -18.9 |
| daily overlap: lowest third | 43 | 35% | -0.408 | -0.213 | -0.195 | -0.83 | 28% | 40% | -17.5 |
| daily overlap: highest third | 41 | 34% | -0.387 | -0.229 | -0.158 | -0.70 | 34% | 36% | -15.9 |
| displacement: lowest third | 26 | 21% | -0.387 | -0.253 | -0.133 | -0.49 | 31% | 23% | -10.1 |
| bias age: lowest third | 62 | 51% | -0.318 | -0.244 | -0.073 | -0.33 | 32% | 49% | -19.7 |
| against the bias | 23 | 19% | -0.355 | -0.265 | -0.091 | -0.29 | 30% | 20% | -8.2 |
| FAILS L04_side | 23 | 19% | -0.355 | -0.265 | -0.091 | -0.29 | 30% | 20% | -8.2 |
| weekday Thu | 25 | 20% | -0.316 | -0.273 | -0.043 | -0.17 | 32% | 21% | -7.9 |
| year 2012 | 37 | 30% | -0.290 | -0.278 | -0.012 | -0.05 | 41% | 32% | -10.7 |
| levels at the entry: lowest third | 62 | 51% | -0.274 | -0.289 | 0.015 | 0.07 | 31% | 50% | -17.0 |
| day tag nfp_week | 20 | 16% | -0.251 | -0.288 | 0.036 | 0.13 | 40% | 16% | -5.0 |
| stop distance: lowest third | 41 | 34% | -0.255 | -0.295 | 0.041 | 0.15 | 29% | 36% | -10.4 |
| entry 07:00-09:29 | 28 | 23% | -0.244 | -0.293 | 0.049 | 0.17 | 32% | 22% | -6.8 |
| second or later trade of the day | 26 | 21% | -0.247 | -0.291 | 0.044 | 0.18 | 35% | 19% | -6.4 |
| bias age: highest third | 60 | 49% | -0.244 | -0.318 | 0.073 | 0.33 | 35% | 51% | -14.7 |
| short | 55 | 45% | -0.238 | -0.317 | 0.079 | 0.34 | 33% | 41% | -13.1 |
| levels at the entry: highest third | 44 | 36% | -0.233 | -0.309 | 0.076 | 0.35 | 41% | 35% | -10.2 |
| weekday Wed | 33 | 27% | -0.180 | -0.319 | 0.139 | 0.56 | 33% | 26% | -5.9 |
| stop distance: highest third | 41 | 34% | -0.196 | -0.325 | 0.129 | 0.57 | 41% | 27% | -8.0 |
| setup S5 | 30 | 25% | -0.134 | -0.330 | 0.195 | 0.70 | 43% | 22% | -4.0 |
| entry 09:30-09:59 | 63 | 52% | -0.200 | -0.369 | 0.169 | 0.75 | 37% | 52% | -12.6 |
| displacement: highest third | 26 | 21% | -0.110 | -0.328 | 0.219 | 0.82 | 42% | 16% | -2.9 |

## Cuts that did best

| cut | n | share_of_trades | mean_R | mean_R_rest | diff | t | win | share_of_losses | sum_R |
|---|---|---|---|---|---|---|---|---|---|
| reward to risk at entry: lowest third | 41 | 34% | 0.107 | -0.478 | 0.586 | 2.32 | 49% | 25% | 4.4 |
| year 2013 | 45 | 37% | -0.023 | -0.433 | 0.410 | 1.61 | 47% | 33% | -1.0 |
| weekday Fri | 34 | 28% | -0.013 | -0.385 | 0.372 | 1.34 | 47% | 21% | -0.4 |
| displacement: highest third | 26 | 21% | -0.110 | -0.328 | 0.219 | 0.82 | 42% | 16% | -2.9 |
| entry 09:30-09:59 | 63 | 52% | -0.200 | -0.369 | 0.169 | 0.75 | 37% | 52% | -12.6 |
| setup S5 | 30 | 25% | -0.134 | -0.330 | 0.195 | 0.70 | 43% | 22% | -4.0 |
| stop distance: highest third | 41 | 34% | -0.196 | -0.325 | 0.129 | 0.57 | 41% | 27% | -8.0 |
| weekday Wed | 33 | 27% | -0.180 | -0.319 | 0.139 | 0.56 | 33% | 26% | -5.9 |
| levels at the entry: highest third | 44 | 36% | -0.233 | -0.309 | 0.076 | 0.35 | 41% | 35% | -10.2 |
| short | 55 | 45% | -0.238 | -0.317 | 0.079 | 0.34 | 33% | 41% | -13.1 |

## Signals

5752 signals, 231 orders placed, 97 arrived while a position was open.

- blocked by L08_array: 2751
- blocked by L13_done: 2674
- blocked by L16b_level: 2446
- blocked by L16a_calendar: 2027
- blocked by L06_level: 1484
- blocked by L03_calendar: 685
- blocked by L04_side: 680
- blocked by L04_bias: 626
- blocked by L11_target: 599
- blocked by L13_calendar: 579
- blocked by L01_january: 431
- blocked by L10_stop: 229
- blocked by L01_regime: 211
- blocked by L16e_after_stop: 155
- blocked by L16d_add_half: 18
