# strict v0.4: 2010-11-26 to 2013-12-31

Config 9ba4130dc7, commit 69d2b70. Setups: S1, S4, S5, S11, S20, S19, S12, S22, S6, S21, S18, S15, S9.
Gates logged only: L03_calendar, L04_bias, L04_side.

## Score

- sessions: 790
- trades: 201
- days_traded: 151
- win_rate: 0.229
- median_stop_frac: 0.001
- mean_R_gross: -0.028
- sum_R_gross: -5.719
- t_R_gross: -0.157
- maxdd_R_gross: 28.947
- mean_R_mini: -0.301
- sum_R_mini: -60.444
- t_R_mini: -1.623
- maxdd_R_mini: 65.385
- mean_R_micro: -1.983
- sum_R_micro: -398.536
- t_R_micro: -7.220
- maxdd_R_micro: 402.315
- mean_R_micro_now: -0.238
- sum_R_micro_now: -47.776
- t_R_micro_now: -1.291
- maxdd_R_micro_now: 52.716
- usd_micro: -2644.220
- usd_at_1k_risk_micro_costs: -398535.753
- usd_at_1k_risk_mini_costs: -60443.860

## By setup (R after Schwab micro costs)

| setup | n | win | mean_R | sum_R |
|---|---|---|---|---|
| S1 | 22 | 18% | -3.831 | -84.3 |
| S11 | 45 | 20% | -2.358 | -106.1 |
| S12 | 14 | 36% | -1.767 | -24.7 |
| S15 | 2 | 100% | 0.067 | 0.1 |
| S18 | 3 | 33% | -1.612 | -4.8 |
| S19 | 1 | 0% | -2.640 | -2.6 |
| S20 | 19 | 21% | -2.036 | -38.7 |
| S21 | 6 | 33% | -3.883 | -23.3 |
| S4 | 21 | 24% | -1.275 | -26.8 |
| S5 | 35 | 29% | -0.759 | -26.6 |
| S6 | 8 | 12% | -1.350 | -10.8 |
| S9 | 25 | 12% | -1.999 | -50.0 |

## By exit

| reason | n | win | mean_R | sum_R |
|---|---|---|---|---|
| be_stop | 10 | 100% | 0.280 | 2.8 |
| flat | 3 | 100% | 2.945 | 8.8 |
| parent | 2 | 0% | -1.340 | -2.7 |
| stop | 128 | 0% | -3.290 | -421.1 |
| target | 14 | 100% | 2.110 | 29.5 |
| target2 | 15 | 100% | 2.917 | 43.8 |
| time_test | 29 | 14% | -2.059 | -59.7 |

## By year

| year | n | win | mean_R | sum_R |
|---|---|---|---|---|
| 2010.000 | 6.000 | 17% | -3.248 | -19.5 |
| 2011.000 | 54.000 | 17% | -2.399 | -129.5 |
| 2012.000 | 75.000 | 28% | -1.499 | -112.4 |
| 2013.000 | 66.000 | 23% | -2.077 | -137.1 |

## Loss study on R before costs: cuts whose trades did worst against the rest (day-clustered t, worst first)

39 cuts were tried, so a few |t| above 2 are expected by chance alone.

| cut | n | share_of_trades | mean_R | mean_R_rest | diff | t | win | share_of_losses | sum_R |
|---|---|---|---|---|---|---|---|---|---|
| weekday Tue | 49 | 24% | -0.751 | 0.205 | -0.956 | -3.01 | 10% | 32% | -36.8 |
| daily overlap: lowest third | 68 | 34% | -0.604 | 0.266 | -0.870 | -2.82 | 13% | 41% | -41.1 |
| displacement: lowest third | 48 | 24% | -0.519 | 0.125 | -0.644 | -1.90 | 15% | 28% | -24.9 |
| entry inside a macro | 76 | 38% | -0.341 | 0.162 | -0.503 | -1.55 | 18% | 42% | -25.9 |
| setup S9 | 25 | 12% | -0.448 | 0.031 | -0.480 | -1.54 | 12% | 13% | -11.2 |
| stop distance: lowest third | 67 | 33% | -0.317 | 0.116 | -0.433 | -1.29 | 15% | 41% | -21.2 |
| entry 07:00-09:29 | 36 | 18% | -0.329 | 0.037 | -0.366 | -1.19 | 25% | 16% | -11.8 |
| month 03 | 24 | 12% | -0.402 | 0.022 | -0.424 | -1.12 | 21% | 13% | -9.6 |
| month 12 | 20 | 10% | -0.412 | 0.014 | -0.426 | -1.06 | 20% | 11% | -8.2 |
| day tag nfp_week | 32 | 16% | -0.311 | 0.025 | -0.336 | -0.95 | 25% | 17% | -10.0 |
| setup S1 | 22 | 11% | -0.329 | 0.008 | -0.337 | -0.90 | 18% | 10% | -7.2 |
| FAILS L04_bias | 39 | 19% | -0.258 | 0.027 | -0.285 | -0.75 | 26% | 22% | -10.1 |
| setup S4 | 21 | 10% | -0.231 | -0.005 | -0.227 | -0.64 | 24% | 9% | -4.9 |
| month 08 | 20 | 10% | -0.262 | -0.003 | -0.260 | -0.61 | 20% | 11% | -5.2 |
| reward to risk at entry: highest third | 67 | 33% | -0.189 | 0.052 | -0.241 | -0.52 | 12% | 42% | -12.7 |
| year 2013 | 66 | 33% | -0.145 | 0.028 | -0.173 | -0.51 | 23% | 34% | -9.6 |
| year 2011 | 54 | 27% | -0.194 | 0.032 | -0.226 | -0.45 | 17% | 29% | -10.5 |
| entry 09:30-09:59 | 106 | 53% | -0.102 | 0.053 | -0.155 | -0.42 | 22% | 56% | -10.8 |
| month 02 | 29 | 14% | -0.162 | -0.006 | -0.156 | -0.42 | 31% | 13% | -4.7 |
| levels at the entry: highest third | 88 | 44% | -0.099 | 0.026 | -0.125 | -0.36 | 24% | 45% | -8.7 |
| bias age: lowest third | 92 | 46% | -0.085 | 0.019 | -0.103 | -0.28 | 18% | 47% | -7.8 |
| entry 10:00-11:29 | 39 | 19% | -0.093 | -0.013 | -0.080 | -0.21 | 23% | 19% | -3.6 |
| levels at the entry: lowest third | 88 | 44% | -0.044 | -0.016 | -0.027 | -0.09 | 22% | 44% | -3.9 |
| bias age: highest third | 74 | 37% | -0.031 | -0.027 | -0.005 | -0.01 | 27% | 36% | -2.3 |
| daily overlap: highest third | 67 | 33% | -0.005 | -0.040 | 0.036 | 0.10 | 27% | 32% | -0.3 |

## Cuts that did best

| cut | n | share_of_trades | mean_R | mean_R_rest | diff | t | win | share_of_losses | sum_R |
|---|---|---|---|---|---|---|---|---|---|
| second or later trade of the day | 50 | 25% | 0.472 | -0.194 | 0.666 | 1.62 | 26% | 21% | 23.6 |
| short | 101 | 50% | 0.214 | -0.273 | 0.488 | 1.42 | 24% | 47% | 21.6 |
| reward to risk at entry: lowest third | 67 | 33% | 0.242 | -0.164 | 0.406 | 1.25 | 37% | 24% | 16.2 |
| year 2012 | 75 | 37% | 0.226 | -0.180 | 0.405 | 1.13 | 28% | 34% | 16.9 |
| entry 11:30 on | 20 | 10% | 1.026 | -0.145 | 1.171 | 0.99 | 25% | 9% | 20.5 |
| weekday Fri | 41 | 20% | 0.294 | -0.111 | 0.405 | 0.98 | 27% | 18% | 12.0 |
| weekday Wed | 50 | 25% | 0.365 | -0.159 | 0.524 | 0.95 | 26% | 22% | 18.3 |
| setup S5 | 35 | 17% | 0.250 | -0.087 | 0.338 | 0.75 | 29% | 17% | 8.8 |
| setup S11 | 45 | 22% | 0.220 | -0.100 | 0.320 | 0.65 | 20% | 26% | 9.9 |
| stop distance: highest third | 67 | 33% | 0.101 | -0.093 | 0.195 | 0.59 | 28% | 26% | 6.8 |

## Signals

6017 signals, 363 orders placed, 409 arrived while a position was open.

- blocked by L08_array: 2960
- blocked by L13_done: 2713
- blocked by L16b_level: 2447
- blocked by L16a_calendar: 2027
- blocked by L06_level: 1485
- blocked by L11_target: 605
- blocked by L13_calendar: 579
- blocked by L01_january: 431
- blocked by L16e_after_stop: 254
- blocked by L10_stop: 231
- blocked by L01_regime: 211
- blocked by L16d_add_half: 146
