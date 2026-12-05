# study v0.2: 2019-03-29 to 2022-12-30

Config 4cfe0ab51a, commit cc9ffc5. Setups: S1, S4, S5, S11, S20.
Gates logged only: L01_january, L01_regime, L03_calendar, L04_bias, L04_side, L06_level, L13_calendar, L13_done, L16a_calendar, L16b_level, L16e_after_stop.

## Score

- sessions: 971
- trades: 969
- days_traded: 653
- win_rate: 0.159
- median_stop_frac: 0.001
- mean_R_gross: -0.222
- sum_R_gross: -215.081
- t_R_gross: -3.152
- maxdd_R_gross: 217.587
- mean_R_mini: -0.276
- sum_R_mini: -267.163
- t_R_mini: -3.893
- maxdd_R_mini: 266.391
- mean_R_micro: -0.608
- sum_R_micro: -588.932
- t_R_micro: -8.114
- maxdd_R_micro: 585.894
- mean_R_micro_now: -0.387
- sum_R_micro_now: -375.464
- t_R_micro_now: -5.417
- maxdd_R_micro_now: 373.458
- usd_micro: -25268.740
- usd_at_1k_risk_micro_costs: -588931.667
- usd_at_1k_risk_mini_costs: -267163.153

## By setup (R after Schwab micro costs)

| setup | n | win | mean_R | sum_R |
|---|---|---|---|---|
| S1 | 162 | 23% | -0.577 | -93.4 |
| S11 | 239 | 15% | -0.448 | -107.1 |
| S20 | 175 | 11% | -0.912 | -159.6 |
| S4 | 74 | 28% | -0.271 | -20.0 |
| S5 | 319 | 13% | -0.655 | -208.8 |

## By exit

| reason | n | win | mean_R | sum_R |
|---|---|---|---|---|
| be_stop | 29 | 100% | 1.589 | 46.1 |
| flat | 17 | 100% | 3.881 | 66.0 |
| stop | 755 | 0% | -1.420 | -1072.4 |
| target | 39 | 100% | 3.917 | 152.8 |
| target2 | 61 | 100% | 4.424 | 269.8 |
| time_test | 68 | 12% | -0.753 | -51.2 |

## By year

| year | n | win | mean_R | sum_R |
|---|---|---|---|---|
| 2019.000 | 225.000 | 13% | -0.943 | -212.3 |
| 2020.000 | 256.000 | 13% | -0.787 | -201.4 |
| 2021.000 | 269.000 | 21% | -0.294 | -79.2 |
| 2022.000 | 219.000 | 16% | -0.439 | -96.1 |

## Loss study on R before costs: cuts whose trades did worst against the rest (day-clustered t, worst first)

69 cuts were tried, so a few |t| above 2 are expected by chance alone.

| cut | n | share_of_trades | mean_R | mean_R_rest | diff | t | win | share_of_losses | sum_R |
|---|---|---|---|---|---|---|---|---|---|
| day tag bank_holiday | 30 | 3% | -0.706 | -0.206 | -0.500 | -2.86 | 13% | 3% | -21.2 |
| setup S20 | 175 | 18% | -0.539 | -0.152 | -0.387 | -2.72 | 11% | 20% | -94.3 |
| month 10 | 91 | 9% | -0.617 | -0.181 | -0.436 | -2.68 | 10% | 10% | -56.2 |
| entry 09:30-09:59 | 697 | 72% | -0.328 | 0.049 | -0.376 | -2.32 | 14% | 77% | -228.3 |
| day tag heavy_eve | 123 | 13% | -0.525 | -0.178 | -0.347 | -2.16 | 12% | 13% | -64.6 |
| day tag holiday_eve | 40 | 4% | -0.625 | -0.205 | -0.420 | -2.11 | 10% | 4% | -25.0 |
| month 03 | 57 | 6% | -0.637 | -0.196 | -0.441 | -2.09 | 7% | 6% | -36.3 |
| setup S5 | 319 | 33% | -0.399 | -0.135 | -0.264 | -1.97 | 13% | 36% | -127.4 |
| FAILS L01_regime | 35 | 4% | -0.625 | -0.207 | -0.418 | -1.90 | 9% | 4% | -21.9 |
| year 2020 | 256 | 26% | -0.408 | -0.155 | -0.253 | -1.75 | 13% | 27% | -104.4 |
| month 02 | 59 | 6% | -0.549 | -0.201 | -0.348 | -1.65 | 14% | 6% | -32.4 |
| weekday Thu | 180 | 19% | -0.413 | -0.178 | -0.234 | -1.60 | 14% | 19% | -74.3 |
| FAILS L16a_calendar | 323 | 33% | -0.373 | -0.147 | -0.226 | -1.58 | 13% | 34% | -120.4 |
| weekday Mon | 202 | 21% | -0.385 | -0.179 | -0.206 | -1.26 | 12% | 22% | -77.7 |
| day tag nfp_week | 204 | 21% | -0.356 | -0.186 | -0.170 | -1.14 | 13% | 21% | -72.6 |
| levels at the entry: lowest third | 522 | 54% | -0.287 | -0.147 | -0.140 | -1.03 | 14% | 56% | -149.6 |
| month 12 | 88 | 9% | -0.408 | -0.203 | -0.204 | -1.01 | 14% | 9% | -35.9 |
| after a stop-out that day | 239 | 25% | -0.337 | -0.184 | -0.153 | -0.94 | 11% | 27% | -80.7 |
| month 09 | 89 | 9% | -0.363 | -0.208 | -0.155 | -0.80 | 13% | 9% | -32.3 |
| daily overlap: highest third | 324 | 33% | -0.297 | -0.184 | -0.113 | -0.75 | 15% | 34% | -96.3 |
| year 2019 | 225 | 23% | -0.315 | -0.194 | -0.121 | -0.74 | 13% | 24% | -70.8 |
| FAILS L13_done | 537 | 55% | -0.268 | -0.165 | -0.103 | -0.73 | 14% | 57% | -143.8 |
| day tag fomc | 41 | 4% | -0.427 | -0.213 | -0.214 | -0.73 | 12% | 4% | -17.5 |
| stop distance: lowest third | 323 | 33% | -0.283 | -0.191 | -0.092 | -0.64 | 14% | 34% | -91.5 |
| entry inside a macro | 385 | 40% | -0.269 | -0.191 | -0.078 | -0.59 | 14% | 40% | -103.6 |

## Cuts that did best

| cut | n | share_of_trades | mean_R | mean_R_rest | diff | t | win | share_of_losses | sum_R |
|---|---|---|---|---|---|---|---|---|---|
| short | 429 | 44% | -0.048 | -0.360 | 0.313 | 2.30 | 18% | 43% | -20.5 |
| displacement: lowest third | 159 | 16% | 0.186 | -0.302 | 0.488 | 2.29 | 24% | 13% | 29.6 |
| year 2021 | 269 | 28% | 0.015 | -0.313 | 0.328 | 2.03 | 21% | 26% | 4.1 |
| month 06 | 83 | 9% | 0.430 | -0.283 | 0.713 | 1.95 | 23% | 8% | 35.7 |
| setup S1 | 162 | 17% | 0.033 | -0.273 | 0.307 | 1.78 | 23% | 12% | 5.4 |
| setup S11 | 239 | 25% | 0.027 | -0.303 | 0.330 | 1.68 | 15% | 26% | 6.3 |
| entry 07:00-09:29 | 173 | 18% | -0.000 | -0.270 | 0.270 | 1.62 | 23% | 13% | -0.0 |
| against the bias | 268 | 28% | -0.045 | -0.289 | 0.244 | 1.47 | 18% | 28% | -12.2 |
| FAILS L04_side | 268 | 28% | -0.045 | -0.289 | 0.244 | 1.47 | 18% | 28% | -12.2 |
| reward to risk at entry: highest third | 323 | 33% | -0.052 | -0.307 | 0.255 | 1.39 | 12% | 36% | -16.9 |

## Signals

4599 signals, 1846 orders placed, 349 arrived while a position was open.

- blocked by L08_array: 1776
- blocked by L10_stop: 596
- blocked by L11_target: 588
- blocked by L14_size: 28
