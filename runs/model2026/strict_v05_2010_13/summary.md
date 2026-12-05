# strict v0.5: 2010-11-26 to 2013-12-31

Config 17fb60ae0f, commit 379bc65. Setups: S1, S4, S5, S11, S20, S19, S12, S22, S6, S21, S18, S15, S9.
Gates logged only: L03_calendar, L04_bias, L04_side.

## Score

- sessions: 790
- trades: 197
- days_traded: 151
- win_rate: 0.371
- median_stop_frac: 0.001
- mean_R_gross: -0.211
- sum_R_gross: -41.650
- t_R_gross: -1.965
- maxdd_R_gross: 42.040
- mean_R_mini: -0.487
- sum_R_mini: -96.020
- t_R_mini: -4.183
- maxdd_R_mini: 96.020
- mean_R_micro: -2.193
- sum_R_micro: -431.924
- t_R_micro: -9.200
- maxdd_R_micro: 431.924
- mean_R_micro_now: -0.426
- sum_R_micro_now: -83.852
- t_R_micro_now: -3.732
- maxdd_R_micro_now: 83.852
- usd_micro: -3230.560
- usd_at_1k_risk_micro_costs: -431924.356
- usd_at_1k_risk_mini_costs: -96020.469

## By setup (R after Schwab micro costs)

| setup | n | win | mean_R | sum_R |
|---|---|---|---|---|
| S1 | 22 | 36% | -3.722 | -81.9 |
| S11 | 47 | 34% | -2.653 | -124.7 |
| S12 | 15 | 47% | -2.238 | -33.6 |
| S15 | 2 | 100% | 0.067 | 0.1 |
| S18 | 5 | 20% | -2.409 | -12.0 |
| S19 | 1 | 0% | -2.640 | -2.6 |
| S20 | 19 | 32% | -2.093 | -39.8 |
| S21 | 6 | 17% | -4.053 | -24.3 |
| S4 | 21 | 43% | -1.147 | -24.1 |
| S5 | 37 | 41% | -1.284 | -47.5 |
| S6 | 11 | 45% | -1.300 | -14.3 |
| S9 | 11 | 27% | -2.477 | -27.3 |

## By exit

| reason | n | win | mean_R | sum_R |
|---|---|---|---|---|
| be_stop | 7 | 100% | 0.672 | 4.7 |
| parent | 1 | 100% | -1.120 | -1.1 |
| stop | 109 | 0% | -3.439 | -374.8 |
| target | 7 | 100% | 1.218 | 8.5 |
| target2 | 9 | 100% | 1.373 | 12.4 |
| time_test | 9 | 22% | -1.849 | -16.6 |
| trail_stop | 55 | 85% | -1.180 | -64.9 |

## By year

| year | n | win | mean_R | sum_R |
|---|---|---|---|---|
| 2010.000 | 6.000 | 17% | -3.503 | -21.0 |
| 2011.000 | 50.000 | 18% | -2.653 | -132.7 |
| 2012.000 | 69.000 | 48% | -1.753 | -120.9 |
| 2013.000 | 72.000 | 42% | -2.185 | -157.3 |

## Loss study on R before costs: cuts whose trades did worst against the rest (day-clustered t, worst first)

38 cuts were tried, so a few |t| above 2 are expected by chance alone.

| cut | n | share_of_trades | mean_R | mean_R_rest | diff | t | win | share_of_losses | sum_R |
|---|---|---|---|---|---|---|---|---|---|
| daily overlap: lowest third | 67 | 34% | -0.543 | -0.041 | -0.502 | -2.49 | 27% | 42% | -36.3 |
| reward to risk at entry: highest third | 66 | 34% | -0.566 | -0.033 | -0.533 | -2.33 | 27% | 44% | -37.3 |
| month 12 | 23 | 12% | -0.591 | -0.161 | -0.430 | -1.97 | 26% | 14% | -13.6 |
| weekday Tue | 49 | 25% | -0.585 | -0.088 | -0.497 | -1.95 | 22% | 34% | -28.7 |
| year 2011 | 50 | 25% | -0.494 | -0.115 | -0.379 | -1.82 | 18% | 29% | -24.7 |
| entry inside a macro | 74 | 38% | -0.430 | -0.080 | -0.350 | -1.65 | 31% | 45% | -31.8 |
| bias age: lowest third | 89 | 45% | -0.394 | -0.061 | -0.333 | -1.61 | 31% | 48% | -35.1 |
| stop distance: lowest third | 66 | 34% | -0.457 | -0.088 | -0.370 | -1.50 | 26% | 44% | -30.2 |
| displacement: lowest third | 52 | 26% | -0.376 | -0.152 | -0.223 | -1.00 | 35% | 28% | -19.5 |
| entry 11:30 on | 22 | 11% | -0.386 | -0.190 | -0.196 | -0.64 | 32% | 12% | -8.5 |
| levels at the entry: lowest third | 87 | 44% | -0.278 | -0.159 | -0.119 | -0.59 | 33% | 44% | -24.2 |
| FAILS L04_bias | 43 | 22% | -0.313 | -0.183 | -0.129 | -0.53 | 42% | 23% | -13.4 |
| year 2013 | 72 | 37% | -0.250 | -0.189 | -0.060 | -0.29 | 42% | 36% | -18.0 |
| month 08 | 20 | 10% | -0.269 | -0.205 | -0.064 | -0.18 | 30% | 12% | -5.4 |
| setup S5 | 37 | 19% | -0.244 | -0.204 | -0.040 | -0.17 | 41% | 17% | -9.0 |
| setup S1 | 22 | 11% | -0.220 | -0.210 | -0.010 | -0.03 | 36% | 11% | -4.8 |
| entry 07:00-09:29 | 33 | 17% | -0.215 | -0.211 | -0.004 | -0.02 | 36% | 15% | -7.1 |
| entry 09:30-09:59 | 103 | 52% | -0.213 | -0.210 | -0.002 | -0.01 | 36% | 54% | -21.9 |
| day tag nfp_week | 31 | 16% | -0.213 | -0.211 | -0.002 | -0.01 | 35% | 17% | -6.6 |
| second or later trade of the day | 46 | 23% | -0.208 | -0.212 | 0.004 | 0.02 | 41% | 20% | -9.6 |
| levels at the entry: highest third | 86 | 44% | -0.199 | -0.221 | 0.022 | 0.11 | 41% | 45% | -17.1 |
| month 02 | 27 | 14% | -0.172 | -0.218 | 0.046 | 0.15 | 37% | 13% | -4.6 |
| month 03 | 25 | 13% | -0.142 | -0.221 | 0.079 | 0.27 | 40% | 13% | -3.6 |
| short | 95 | 48% | -0.168 | -0.251 | 0.083 | 0.40 | 39% | 45% | -16.0 |
| setup S4 | 21 | 11% | -0.104 | -0.224 | 0.120 | 0.43 | 43% | 8% | -2.2 |

## Cuts that did best

| cut | n | share_of_trades | mean_R | mean_R_rest | diff | t | win | share_of_losses | sum_R |
|---|---|---|---|---|---|---|---|---|---|
| reward to risk at entry: lowest third | 66 | 34% | 0.131 | -0.384 | 0.515 | 2.34 | 52% | 23% | 8.7 |
| year 2012 | 69 | 35% | 0.055 | -0.355 | 0.410 | 1.67 | 48% | 31% | 3.8 |
| stop distance: highest third | 66 | 34% | -0.071 | -0.282 | 0.212 | 1.03 | 45% | 25% | -4.7 |
| displacement: highest third | 52 | 26% | -0.001 | -0.287 | 0.286 | 1.03 | 42% | 23% | -0.0 |
| weekday Wed | 48 | 24% | -0.068 | -0.258 | 0.190 | 0.79 | 38% | 22% | -3.2 |
| weekday Fri | 41 | 21% | -0.063 | -0.250 | 0.187 | 0.74 | 46% | 16% | -2.6 |
| daily overlap: highest third | 66 | 34% | -0.103 | -0.266 | 0.163 | 0.68 | 42% | 32% | -6.8 |
| weekday Thu | 50 | 25% | -0.100 | -0.249 | 0.149 | 0.61 | 44% | 23% | -5.0 |
| bias age: highest third | 77 | 39% | -0.135 | -0.261 | 0.126 | 0.55 | 43% | 37% | -10.4 |
| entry 10:00-11:29 | 39 | 20% | -0.107 | -0.237 | 0.130 | 0.52 | 44% | 18% | -4.2 |

## Signals

5803 signals, 359 orders placed, 177 arrived while a position was open.

- blocked by L08_array: 2794
- blocked by L13_done: 2686
- blocked by L16b_level: 2446
- blocked by L16a_calendar: 2027
- blocked by L06_level: 1484
- blocked by L11_target: 601
- blocked by L13_calendar: 579
- blocked by L01_january: 431
- blocked by L10_stop: 230
- blocked by L16e_after_stop: 224
- blocked by L01_regime: 211
- blocked by L16d_add_half: 42
