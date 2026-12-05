# study: 2019-03-29 to 2022-12-30

Config 3e138411a3, commit 4cadb2d. Setups: S1, S4, S5, S11, S20.
Gates logged only: L01_january, L01_regime, L03_calendar, L04_bias, L04_side, L06_level, L13_calendar, L13_done, L16a_calendar, L16b_level, L16e_after_stop.

## Score

- sessions: 971
- trades: 999
- days_traded: 666
- win_rate: 0.158
- median_stop_frac: 0.001
- mean_R_gross: -0.217
- sum_R_gross: -216.784
- t_R_gross: -3.036
- maxdd_R_gross: 235.631
- mean_R_mini: -0.272
- sum_R_mini: -271.234
- t_R_mini: -3.778
- maxdd_R_mini: 286.543
- mean_R_micro: -0.608
- sum_R_micro: -607.631
- t_R_micro: -8.020
- maxdd_R_micro: 604.593
- mean_R_micro_now: -0.385
- sum_R_micro_now: -384.959
- t_R_micro_now: -5.308
- maxdd_R_micro_now: 396.087
- usd_micro: -25586.500
- usd_at_1k_risk_micro_costs: -607631.029
- usd_at_1k_risk_mini_costs: -271233.728

## By setup (R after Schwab micro costs)

| setup | n | win | mean_R | sum_R |
|---|---|---|---|---|
| S1 | 162 | 23% | -0.577 | -93.4 |
| S11 | 243 | 16% | -0.414 | -100.5 |
| S20 | 161 | 11% | -0.913 | -147.1 |
| S4 | 74 | 27% | -0.320 | -23.7 |
| S5 | 359 | 12% | -0.677 | -243.0 |

## By exit

| reason | n | win | mean_R | sum_R |
|---|---|---|---|---|
| be_stop | 32 | 100% | 1.585 | 50.7 |
| flat | 16 | 100% | 4.350 | 69.6 |
| stop | 781 | 0% | -1.428 | -1114.9 |
| target | 39 | 100% | 4.158 | 162.2 |
| target2 | 63 | 100% | 4.378 | 275.8 |
| time_test | 68 | 12% | -0.750 | -51.0 |

## By year

| year | n | win | mean_R | sum_R |
|---|---|---|---|---|
| 2019.000 | 224.000 | 14% | -0.910 | -203.7 |
| 2020.000 | 267.000 | 12% | -0.820 | -219.0 |
| 2021.000 | 278.000 | 21% | -0.319 | -88.6 |
| 2022.000 | 230.000 | 16% | -0.418 | -96.2 |

## Loss study: cuts whose trades did worst against the rest (day-clustered t, worst first)

70 cuts were tried, so a few |t| above 2 are expected by chance alone.

| cut | n | share_of_trades | mean_R | mean_R_rest | diff | t | win | share_of_losses | sum_R |
|---|---|---|---|---|---|---|---|---|---|
| stop distance: lowest third | 333 | 33% | -0.956 | -0.434 | -0.522 | -3.49 | 14% | 42% | -318.5 |
| day tag bank_holiday | 31 | 3% | -1.348 | -0.585 | -0.764 | -3.39 | 13% | 4% | -41.8 |
| setup S20 | 161 | 16% | -0.913 | -0.550 | -0.364 | -2.43 | 11% | 18% | -147.1 |
| day tag heavy_eve | 125 | 13% | -0.927 | -0.563 | -0.365 | -2.24 | 13% | 13% | -115.9 |
| year 2019 | 224 | 22% | -0.910 | -0.521 | -0.388 | -2.14 | 14% | 27% | -203.7 |
| FAILS L16a_calendar | 336 | 34% | -0.809 | -0.507 | -0.302 | -2.08 | 14% | 35% | -271.7 |
| year 2020 | 267 | 27% | -0.820 | -0.531 | -0.289 | -1.97 | 12% | 27% | -219.0 |
| FAILS L01_regime | 35 | 4% | -1.002 | -0.594 | -0.408 | -1.82 | 9% | 4% | -35.1 |
| weekday Mon | 209 | 21% | -0.817 | -0.553 | -0.263 | -1.60 | 13% | 22% | -170.7 |
| month 10 | 92 | 9% | -0.891 | -0.580 | -0.311 | -1.56 | 10% | 10% | -81.9 |
| day tag holiday_eve | 43 | 4% | -0.990 | -0.591 | -0.398 | -1.52 | 14% | 5% | -42.6 |
| month 03 | 60 | 6% | -0.903 | -0.589 | -0.313 | -1.52 | 7% | 6% | -54.2 |
| month 09 | 90 | 9% | -0.848 | -0.585 | -0.263 | -1.42 | 12% | 9% | -76.3 |
| day tag nfp_week | 209 | 21% | -0.769 | -0.566 | -0.203 | -1.36 | 12% | 21% | -160.7 |
| month 02 | 62 | 6% | -0.863 | -0.591 | -0.271 | -1.25 | 13% | 6% | -53.5 |
| FAILS L13_calendar | 88 | 9% | -0.786 | -0.591 | -0.195 | -1.08 | 15% | 9% | -69.2 |
| after a stop-out that day | 256 | 26% | -0.735 | -0.564 | -0.171 | -1.03 | 11% | 28% | -188.3 |
| FAILS L16b_level | 486 | 49% | -0.679 | -0.541 | -0.138 | -0.99 | 13% | 49% | -330.1 |
| weekday Thu | 183 | 18% | -0.734 | -0.580 | -0.154 | -0.94 | 14% | 18% | -134.4 |
| entry 09:30-09:59 | 726 | 73% | -0.651 | -0.495 | -0.156 | -0.92 | 14% | 73% | -472.4 |
| daily overlap: highest third | 333 | 33% | -0.699 | -0.563 | -0.136 | -0.88 | 15% | 34% | -232.8 |
| day tag roll_week | 72 | 7% | -0.758 | -0.597 | -0.161 | -0.84 | 14% | 7% | -54.6 |
| setup S5 | 359 | 36% | -0.677 | -0.570 | -0.107 | -0.76 | 12% | 35% | -243.0 |
| day tag fomc | 40 | 4% | -0.830 | -0.599 | -0.231 | -0.76 | 12% | 4% | -33.2 |
| entry inside a macro | 359 | 36% | -0.669 | -0.574 | -0.094 | -0.67 | 16% | 37% | -240.0 |

## Cuts that did best

| cut | n | share_of_trades | mean_R | mean_R_rest | diff | t | win | share_of_losses | sum_R |
|---|---|---|---|---|---|---|---|---|---|
| short | 447 | 45% | -0.406 | -0.772 | 0.367 | 2.59 | 18% | 43% | -181.3 |
| year 2021 | 278 | 28% | -0.319 | -0.720 | 0.401 | 2.46 | 21% | 25% | -88.6 |
| stop distance: highest third | 333 | 33% | -0.454 | -0.685 | 0.231 | 1.74 | 19% | 27% | -151.2 |
| day tag fomc_eve | 20 | 2% | 0.220 | -0.625 | 0.845 | 1.65 | 30% | 2% | 4.4 |
| displacement: lowest third | 164 | 16% | -0.328 | -0.663 | 0.335 | 1.57 | 24% | 15% | -53.8 |
| FAILS L04_side | 266 | 27% | -0.427 | -0.674 | 0.247 | 1.44 | 18% | 26% | -113.6 |
| against the bias | 266 | 27% | -0.427 | -0.674 | 0.247 | 1.44 | 18% | 26% | -113.6 |
| month 05 | 78 | 8% | -0.162 | -0.646 | 0.484 | 1.43 | 22% | 7% | -12.7 |
| month 06 | 86 | 9% | -0.146 | -0.652 | 0.506 | 1.42 | 20% | 8% | -12.6 |
| year 2022 | 230 | 23% | -0.418 | -0.665 | 0.247 | 1.37 | 16% | 20% | -96.2 |

## Signals

5180 signals, 2202 orders placed, 431 arrived while a position was open.

- blocked by L08_array: 1776
- blocked by L11_target: 742
- blocked by L10_stop: 653
- blocked by L14_size: 26
