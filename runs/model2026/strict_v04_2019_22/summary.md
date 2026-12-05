# strict v0.4: 2019-03-29 to 2022-12-30

Config 9ba4130dc7, commit 69d2b70. Setups: S1, S4, S5, S11, S20, S19, S12, S22, S6, S21, S18, S15, S9.
Gates logged only: L03_calendar, L04_bias, L04_side.

## Score

- sessions: 971
- trades: 137
- days_traded: 122
- win_rate: 0.241
- median_stop_frac: 0.001
- mean_R_gross: 0.001
- sum_R_gross: 0.074
- t_R_gross: 0.003
- maxdd_R_gross: 27.294
- mean_R_mini: -0.053
- sum_R_mini: -7.273
- t_R_mini: -0.284
- maxdd_R_mini: 33.416
- mean_R_micro: -0.384
- sum_R_micro: -52.663
- t_R_micro: -1.959
- maxdd_R_micro: 71.240
- mean_R_micro_now: -0.168
- sum_R_micro_now: -22.962
- t_R_micro_now: -0.886
- maxdd_R_micro_now: 46.928
- usd_micro: -685.800
- usd_at_1k_risk_micro_costs: -52663.073
- usd_at_1k_risk_mini_costs: -7273.271

## By setup (R after Schwab micro costs)

| setup | n | win | mean_R | sum_R |
|---|---|---|---|---|
| S1 | 14 | 29% | -0.798 | -11.2 |
| S11 | 30 | 27% | 0.230 | 6.9 |
| S12 | 10 | 10% | -1.188 | -11.9 |
| S18 | 2 | 100% | 1.580 | 3.2 |
| S19 | 2 | 0% | -1.876 | -3.8 |
| S20 | 14 | 14% | -0.905 | -12.7 |
| S21 | 2 | 50% | -0.452 | -0.9 |
| S4 | 14 | 43% | -0.127 | -1.8 |
| S5 | 40 | 20% | -0.330 | -13.2 |
| S6 | 1 | 0% | -1.310 | -1.3 |
| S9 | 8 | 12% | -0.758 | -6.1 |

## By exit

| reason | n | win | mean_R | sum_R |
|---|---|---|---|---|
| be_stop | 7 | 100% | 0.772 | 5.4 |
| flat | 2 | 100% | 1.451 | 2.9 |
| stop | 95 | 0% | -1.455 | -138.2 |
| target | 6 | 100% | 2.765 | 16.6 |
| target2 | 15 | 100% | 4.476 | 67.1 |
| time_test | 12 | 25% | -0.538 | -6.5 |

## By year

| year | n | win | mean_R | sum_R |
|---|---|---|---|---|
| 2019.000 | 34.000 | 24% | -0.788 | -26.8 |
| 2020.000 | 35.000 | 20% | -0.317 | -11.1 |
| 2021.000 | 41.000 | 29% | -0.408 | -16.7 |
| 2022.000 | 27.000 | 22% | 0.072 | 1.9 |

## Loss study on R before costs: cuts whose trades did worst against the rest (day-clustered t, worst first)

29 cuts were tried, so a few |t| above 2 are expected by chance alone.

| cut | n | share_of_trades | mean_R | mean_R_rest | diff | t | win | share_of_losses | sum_R |
|---|---|---|---|---|---|---|---|---|---|
| stop distance: lowest third | 46 | 34% | -0.439 | 0.223 | -0.662 | -2.01 | 17% | 36% | -20.2 |
| daily overlap: highest third | 46 | 34% | -0.348 | 0.177 | -0.525 | -1.55 | 20% | 35% | -16.0 |
| weekday Thu | 29 | 21% | -0.407 | 0.110 | -0.517 | -1.55 | 24% | 22% | -11.8 |
| levels at the entry: lowest third | 63 | 46% | -0.251 | 0.215 | -0.467 | -1.28 | 19% | 51% | -15.8 |
| FAILS L04_bias | 25 | 18% | -0.262 | 0.059 | -0.321 | -0.87 | 24% | 20% | -6.5 |
| year 2019 | 34 | 25% | -0.192 | 0.064 | -0.256 | -0.56 | 24% | 27% | -6.5 |
| entry 09:30-09:59 | 93 | 68% | -0.072 | 0.155 | -0.227 | -0.54 | 23% | 74% | -6.7 |
| reward to risk at entry: lowest third | 46 | 34% | -0.099 | 0.051 | -0.150 | -0.44 | 35% | 29% | -4.6 |
| year 2021 | 41 | 30% | -0.107 | 0.046 | -0.153 | -0.43 | 29% | 28% | -4.4 |
| bias age: highest third | 50 | 36% | -0.098 | 0.057 | -0.155 | -0.42 | 24% | 36% | -4.9 |
| weekday Tue | 35 | 26% | -0.135 | 0.047 | -0.183 | -0.40 | 14% | 27% | -4.7 |
| setup S5 | 40 | 29% | -0.068 | 0.029 | -0.096 | -0.23 | 20% | 33% | -2.7 |
| reward to risk at entry: highest third | 46 | 34% | -0.065 | 0.034 | -0.099 | -0.22 | 13% | 38% | -3.0 |
| weekday Fri | 28 | 20% | 0.020 | -0.004 | 0.024 | 0.06 | 29% | 19% | 0.6 |
| day tag nfp_week | 29 | 21% | 0.099 | -0.026 | 0.125 | 0.25 | 21% | 22% | 2.9 |
| year 2020 | 35 | 26% | 0.106 | -0.036 | 0.141 | 0.33 | 20% | 24% | 3.7 |
| levels at the entry: highest third | 56 | 41% | 0.101 | -0.069 | 0.170 | 0.43 | 25% | 39% | 5.7 |
| year 2022 | 27 | 20% | 0.270 | -0.066 | 0.336 | 0.64 | 22% | 20% | 7.3 |
| displacement: highest third | 27 | 20% | 0.231 | -0.056 | 0.287 | 0.65 | 33% | 16% | 6.2 |
| daily overlap: lowest third | 47 | 34% | 0.205 | -0.106 | 0.311 | 0.77 | 28% | 33% | 9.6 |
| stop distance: highest third | 46 | 34% | 0.202 | -0.101 | 0.303 | 0.78 | 28% | 31% | 9.3 |
| short | 50 | 36% | 0.208 | -0.119 | 0.327 | 0.84 | 26% | 34% | 10.4 |
| entry inside a macro | 38 | 28% | 0.320 | -0.122 | 0.443 | 0.89 | 26% | 27% | 12.2 |
| displacement: lowest third | 27 | 20% | 0.448 | -0.109 | 0.557 | 1.00 | 33% | 15% | 12.1 |
| setup S11 | 30 | 22% | 0.676 | -0.189 | 0.865 | 1.40 | 27% | 21% | 20.3 |

## Cuts that did best

| cut | n | share_of_trades | mean_R | mean_R_rest | diff | t | win | share_of_losses | sum_R |
|---|---|---|---|---|---|---|---|---|---|
| against the bias | 41 | 30% | 0.611 | -0.260 | 0.871 | 1.75 | 27% | 28% | 25.1 |
| FAILS L04_side | 41 | 30% | 0.611 | -0.260 | 0.871 | 1.75 | 27% | 28% | 25.1 |
| weekday Wed | 40 | 29% | 0.531 | -0.218 | 0.749 | 1.64 | 32% | 26% | 21.2 |
| bias age: lowest third | 69 | 50% | 0.277 | -0.280 | 0.557 | 1.51 | 28% | 49% | 19.1 |
| setup S11 | 30 | 22% | 0.676 | -0.189 | 0.865 | 1.40 | 27% | 21% | 20.3 |
| displacement: lowest third | 27 | 20% | 0.448 | -0.109 | 0.557 | 1.00 | 33% | 15% | 12.1 |
| entry inside a macro | 38 | 28% | 0.320 | -0.122 | 0.443 | 0.89 | 26% | 27% | 12.2 |
| short | 50 | 36% | 0.208 | -0.119 | 0.327 | 0.84 | 26% | 34% | 10.4 |
| stop distance: highest third | 46 | 34% | 0.202 | -0.101 | 0.303 | 0.78 | 28% | 31% | 9.3 |
| daily overlap: lowest third | 47 | 34% | 0.205 | -0.106 | 0.311 | 0.77 | 28% | 33% | 9.6 |

## Signals

7333 signals, 230 orders placed, 178 arrived while a position was open.

- blocked by L13_done: 4227
- blocked by L08_array: 3641
- blocked by L16b_level: 3503
- blocked by L16a_calendar: 2484
- blocked by L06_level: 2261
- blocked by L10_stop: 846
- blocked by L11_target: 780
- blocked by L13_calendar: 685
- blocked by L01_january: 500
- blocked by L01_regime: 249
- blocked by L16e_after_stop: 210
- blocked by L14_size: 63
- blocked by L16d_add_half: 45
