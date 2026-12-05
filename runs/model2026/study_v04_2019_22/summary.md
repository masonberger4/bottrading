# study v0.4: 2019-03-29 to 2022-12-30

Config 58746b67d8, commit f638c3d. Setups: S1, S4, S5, S11, S20, S19, S12, S22, S6, S21, S18, S15, S9.
Gates logged only: L01_january, L01_regime, L03_calendar, L04_bias, L04_side, L06_level, L13_calendar, L13_done, L16a_calendar, L16b_level, L16d_add_half, L16e_after_stop.

## Score

- sessions: 971
- trades: 1319
- days_traded: 711
- win_rate: 0.174
- median_stop_frac: 0.001
- mean_R_gross: -0.172
- sum_R_gross: -227.410
- t_R_gross: -2.597
- maxdd_R_gross: 226.435
- mean_R_mini: -0.228
- sum_R_mini: -300.455
- t_R_mini: -3.428
- maxdd_R_mini: 298.675
- mean_R_micro: -0.570
- sum_R_micro: -751.737
- t_R_micro: -8.342
- maxdd_R_micro: 748.699
- mean_R_micro_now: -0.342
- sum_R_micro_now: -451.326
- t_R_micro_now: -5.133
- maxdd_R_micro_now: 449.319
- usd_micro: -30516.660
- usd_at_1k_risk_micro_costs: -751736.723
- usd_at_1k_risk_mini_costs: -300455.306

## By setup (R after Schwab micro costs)

| setup | n | win | mean_R | sum_R |
|---|---|---|---|---|
| S1 | 161 | 23% | -0.569 | -91.6 |
| S11 | 235 | 14% | -0.552 | -129.6 |
| S12 | 93 | 14% | -0.612 | -56.9 |
| S15 | 5 | 20% | -0.495 | -2.5 |
| S18 | 35 | 14% | -0.554 | -19.4 |
| S19 | 14 | 14% | -0.734 | -10.3 |
| S20 | 172 | 11% | -0.905 | -155.6 |
| S21 | 46 | 39% | -0.513 | -23.6 |
| S22 | 6 | 33% | 2.037 | 12.2 |
| S4 | 74 | 28% | -0.271 | -20.0 |
| S5 | 318 | 13% | -0.659 | -209.6 |
| S6 | 37 | 24% | -0.320 | -11.8 |
| S9 | 123 | 23% | -0.269 | -33.0 |

## By exit

| reason | n | win | mean_R | sum_R |
|---|---|---|---|---|
| be_stop | 44 | 100% | 1.324 | 58.2 |
| flat | 21 | 100% | 3.668 | 77.0 |
| parent | 6 | 67% | 0.529 | 3.2 |
| stop | 972 | 0% | -1.435 | -1394.7 |
| target | 71 | 100% | 4.263 | 302.7 |
| target2 | 67 | 100% | 4.315 | 289.1 |
| time_test | 138 | 16% | -0.632 | -87.2 |

## By year

| year | n | win | mean_R | sum_R |
|---|---|---|---|---|
| 2019.000 | 317.000 | 16% | -0.784 | -248.4 |
| 2020.000 | 344.000 | 15% | -0.731 | -251.5 |
| 2021.000 | 370.000 | 22% | -0.265 | -98.1 |
| 2022.000 | 288.000 | 16% | -0.534 | -153.7 |

## Loss study on R before costs: cuts whose trades did worst against the rest (day-clustered t, worst first)

76 cuts were tried, so a few |t| above 2 are expected by chance alone.

| cut | n | share_of_trades | mean_R | mean_R_rest | diff | t | win | share_of_losses | sum_R |
|---|---|---|---|---|---|---|---|---|---|
| setup S20 | 172 | 13% | -0.530 | -0.119 | -0.412 | -2.96 | 11% | 15% | -91.2 |
| day tag bank_holiday | 45 | 3% | -0.605 | -0.157 | -0.448 | -2.84 | 18% | 3% | -27.2 |
| month 03 | 67 | 5% | -0.642 | -0.147 | -0.495 | -2.67 | 9% | 6% | -43.0 |
| setup S5 | 318 | 24% | -0.404 | -0.099 | -0.305 | -2.35 | 13% | 28% | -128.4 |
| entry 09:30-09:59 | 751 | 57% | -0.308 | 0.007 | -0.316 | -2.25 | 15% | 63% | -231.7 |
| weekday Thu | 265 | 20% | -0.402 | -0.115 | -0.288 | -2.21 | 16% | 20% | -106.6 |
| month 10 | 122 | 9% | -0.525 | -0.136 | -0.388 | -1.96 | 13% | 10% | -64.0 |
| month 02 | 79 | 6% | -0.494 | -0.152 | -0.342 | -1.81 | 14% | 6% | -39.0 |
| year 2020 | 344 | 26% | -0.341 | -0.113 | -0.229 | -1.80 | 15% | 26% | -117.4 |
| day tag holiday_eve | 54 | 4% | -0.483 | -0.159 | -0.324 | -1.46 | 11% | 4% | -26.1 |
| after a stop-out that day | 398 | 30% | -0.302 | -0.116 | -0.186 | -1.40 | 13% | 31% | -120.3 |
| FAILS L06_level | 402 | 30% | -0.301 | -0.116 | -0.184 | -1.36 | 13% | 33% | -120.8 |
| day tag nfp_week | 284 | 22% | -0.326 | -0.130 | -0.195 | -1.33 | 12% | 23% | -92.5 |
| levels at the entry: lowest third | 661 | 50% | -0.246 | -0.098 | -0.148 | -1.31 | 15% | 53% | -162.9 |
| stop distance: highest third | 440 | 33% | -0.270 | -0.123 | -0.147 | -1.19 | 19% | 33% | -119.0 |
| day tag fomc | 49 | 4% | -0.446 | -0.162 | -0.284 | -1.13 | 14% | 4% | -21.8 |
| year 2022 | 288 | 22% | -0.283 | -0.141 | -0.142 | -0.97 | 16% | 23% | -81.6 |
| FAILS L16a_calendar | 459 | 35% | -0.250 | -0.131 | -0.119 | -0.89 | 16% | 35% | -114.8 |
| entry inside a macro | 480 | 36% | -0.243 | -0.132 | -0.111 | -0.87 | 16% | 37% | -116.6 |
| day tag heavy_eve | 178 | 13% | -0.307 | -0.151 | -0.156 | -0.84 | 13% | 14% | -54.7 |
| day tag cpi | 52 | 4% | -0.398 | -0.163 | -0.235 | -0.83 | 13% | 4% | -20.7 |
| daily overlap: highest third | 442 | 34% | -0.232 | -0.142 | -0.089 | -0.65 | 17% | 34% | -102.4 |
| day tag ppi | 46 | 3% | -0.293 | -0.168 | -0.125 | -0.56 | 22% | 3% | -13.5 |
| FAILS L16b_level | 632 | 48% | -0.210 | -0.138 | -0.072 | -0.55 | 16% | 49% | -132.8 |
| bias age: highest third | 690 | 52% | -0.191 | -0.152 | -0.039 | -0.29 | 17% | 53% | -131.9 |

## Cuts that did best

| cut | n | share_of_trades | mean_R | mean_R_rest | diff | t | win | share_of_losses | sum_R |
|---|---|---|---|---|---|---|---|---|---|
| short | 614 | 47% | 0.010 | -0.331 | 0.341 | 2.53 | 20% | 45% | 6.1 |
| displacement: lowest third | 273 | 21% | 0.167 | -0.261 | 0.428 | 2.50 | 22% | 18% | 45.5 |
| second or later trade of the day | 608 | 46% | -0.034 | -0.291 | 0.257 | 2.28 | 19% | 46% | -20.7 |
| year 2021 | 370 | 28% | 0.046 | -0.258 | 0.304 | 2.05 | 22% | 27% | 17.2 |
| against the bias | 404 | 31% | 0.019 | -0.257 | 0.276 | 1.76 | 20% | 30% | 7.7 |
| FAILS L04_side | 404 | 31% | 0.019 | -0.257 | 0.276 | 1.76 | 20% | 30% | 7.7 |
| entry 07:00-09:29 | 253 | 19% | 0.087 | -0.234 | 0.322 | 1.56 | 25% | 15% | 22.1 |
| setup S1 | 161 | 12% | 0.040 | -0.202 | 0.242 | 1.53 | 23% | 9% | 6.5 |
| month 06 | 120 | 9% | 0.182 | -0.208 | 0.390 | 1.44 | 22% | 9% | 21.8 |
| month 01 | 102 | 8% | 0.141 | -0.199 | 0.339 | 1.33 | 21% | 7% | 14.4 |

## Signals

8236 signals, 2385 orders placed, 1849 arrived while a position was open.

- blocked by L08_array: 4681
- blocked by L10_stop: 914
- blocked by L11_target: 797
- blocked by L14_size: 67
