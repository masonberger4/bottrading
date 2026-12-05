# strict: 2010-11-26 to 2013-12-31

Config 856ff5c521, commit cc9ffc5. Setups: S1, S4, S5, S11, S20.
Gates logged only: none.

## Score

- sessions: 790
- trades: 95
- days_traded: 90
- win_rate: 0.189
- median_stop_frac: 0.001
- mean_R_gross: -0.283
- sum_R_gross: -26.868
- t_R_gross: -1.610
- maxdd_R_gross: 36.580
- mean_R_mini: -0.527
- sum_R_mini: -50.061
- t_R_mini: -2.872
- maxdd_R_mini: 55.622
- mean_R_micro: -2.035
- sum_R_micro: -193.349
- t_R_micro: -6.485
- maxdd_R_micro: 197.559
- mean_R_micro_now: -0.476
- sum_R_micro_now: -45.194
- t_R_micro_now: -2.630
- maxdd_R_micro_now: 50.754
- usd_micro: -1820.900
- usd_at_1k_risk_micro_costs: -193348.835
- usd_at_1k_risk_mini_costs: -50061.287

## By setup (R after Schwab micro costs)

| setup | n | win | mean_R | sum_R |
|---|---|---|---|---|
| S1 | 19 | 16% | -3.842 | -73.0 |
| S11 | 7 | 0% | -3.390 | -23.7 |
| S20 | 13 | 15% | -2.297 | -29.9 |
| S4 | 16 | 31% | -1.000 | -16.0 |
| S5 | 40 | 20% | -1.269 | -50.8 |

## By exit

| reason | n | win | mean_R | sum_R |
|---|---|---|---|---|
| be_stop | 4 | 100% | 0.062 | 0.2 |
| stop | 68 | 0% | -2.841 | -193.2 |
| target | 4 | 100% | -0.467 | -1.9 |
| target2 | 10 | 100% | 2.474 | 24.7 |
| time_test | 9 | 0% | -2.586 | -23.3 |

## By year

| year | n | win | mean_R | sum_R |
|---|---|---|---|---|
| 2010.000 | 2.000 | 0% | -3.355 | -6.7 |
| 2011.000 | 28.000 | 11% | -2.278 | -63.8 |
| 2012.000 | 30.000 | 17% | -2.191 | -65.7 |
| 2013.000 | 35.000 | 29% | -1.632 | -57.1 |

## Loss study on R before costs: cuts whose trades did worst against the rest (day-clustered t, worst first)

21 cuts were tried, so a few |t| above 2 are expected by chance alone.

| cut | n | share_of_trades | mean_R | mean_R_rest | diff | t | win | share_of_losses | sum_R |
|---|---|---|---|---|---|---|---|---|---|
| reward to risk at entry: highest third | 33 | 35% | -0.722 | -0.049 | -0.674 | -2.07 | 9% | 41% | -23.8 |
| weekday Tue | 23 | 24% | -0.702 | -0.149 | -0.553 | -1.68 | 13% | 29% | -16.1 |
| entry inside a macro | 30 | 32% | -0.653 | -0.112 | -0.541 | -1.54 | 10% | 37% | -19.6 |
| year 2012 | 30 | 32% | -0.587 | -0.142 | -0.445 | -1.42 | 17% | 33% | -17.6 |
| year 2011 | 28 | 29% | -0.573 | -0.162 | -0.411 | -1.20 | 11% | 31% | -16.0 |
| bias age: highest third | 40 | 42% | -0.508 | -0.119 | -0.389 | -1.17 | 20% | 46% | -20.3 |
| stop distance: highest third | 32 | 34% | -0.477 | -0.184 | -0.292 | -0.92 | 19% | 33% | -15.2 |
| levels at the entry: lowest third | 32 | 34% | -0.488 | -0.179 | -0.310 | -0.85 | 12% | 37% | -15.6 |
| entry 07:00-09:29 | 21 | 22% | -0.349 | -0.264 | -0.085 | -0.22 | 14% | 20% | -7.3 |
| daily overlap: highest third | 32 | 34% | -0.292 | -0.278 | -0.014 | -0.04 | 19% | 34% | -9.3 |
| weekday Wed | 27 | 28% | -0.203 | -0.314 | 0.111 | 0.27 | 19% | 28% | -5.5 |
| stop distance: lowest third | 32 | 34% | -0.194 | -0.328 | 0.134 | 0.34 | 19% | 33% | -6.2 |
| setup S5 | 40 | 42% | -0.198 | -0.345 | 0.147 | 0.39 | 20% | 44% | -7.9 |
| daily overlap: lowest third | 32 | 34% | -0.049 | -0.402 | 0.353 | 0.89 | 22% | 33% | -1.6 |
| short | 41 | 43% | -0.061 | -0.452 | 0.391 | 1.03 | 20% | 41% | -2.5 |
| weekday Fri | 22 | 23% | 0.113 | -0.402 | 0.516 | 1.05 | 23% | 20% | 2.5 |
| entry 09:30-09:59 | 67 | 71% | -0.166 | -0.562 | 0.396 | 1.16 | 22% | 69% | -11.1 |
| bias age: lowest third | 55 | 58% | -0.119 | -0.508 | 0.389 | 1.17 | 18% | 54% | -6.5 |
| levels at the entry: highest third | 41 | 43% | -0.009 | -0.491 | 0.482 | 1.35 | 27% | 38% | -0.4 |
| reward to risk at entry: lowest third | 32 | 34% | 0.092 | -0.473 | 0.566 | 1.55 | 31% | 26% | 3.0 |
| year 2013 | 35 | 37% | 0.263 | -0.601 | 0.864 | 2.19 | 29% | 33% | 9.2 |

## Cuts that did best

| cut | n | share_of_trades | mean_R | mean_R_rest | diff | t | win | share_of_losses | sum_R |
|---|---|---|---|---|---|---|---|---|---|
| year 2013 | 35 | 37% | 0.263 | -0.601 | 0.864 | 2.19 | 29% | 33% | 9.2 |
| reward to risk at entry: lowest third | 32 | 34% | 0.092 | -0.473 | 0.566 | 1.55 | 31% | 26% | 3.0 |
| levels at the entry: highest third | 41 | 43% | -0.009 | -0.491 | 0.482 | 1.35 | 27% | 38% | -0.4 |
| bias age: lowest third | 55 | 58% | -0.119 | -0.508 | 0.389 | 1.17 | 18% | 54% | -6.5 |
| entry 09:30-09:59 | 67 | 71% | -0.166 | -0.562 | 0.396 | 1.16 | 22% | 69% | -11.1 |
| weekday Fri | 22 | 23% | 0.113 | -0.402 | 0.516 | 1.05 | 23% | 20% | 2.5 |
| short | 41 | 43% | -0.061 | -0.452 | 0.391 | 1.03 | 20% | 41% | -2.5 |
| daily overlap: lowest third | 32 | 34% | -0.049 | -0.402 | 0.353 | 0.89 | 22% | 33% | -1.6 |
| setup S5 | 40 | 42% | -0.198 | -0.345 | 0.147 | 0.39 | 20% | 44% | -7.9 |
| stop distance: lowest third | 32 | 34% | -0.194 | -0.328 | 0.134 | 0.34 | 19% | 33% | -6.2 |

## Signals

4622 signals, 220 orders placed, 33 arrived while a position was open.

- blocked by L13_done: 2102
- blocked by L16b_level: 1954
- blocked by L16a_calendar: 1647
- blocked by L08_array: 1313
- blocked by L06_level: 1240
- blocked by L04_side: 680
- blocked by L11_target: 572
- blocked by L03_calendar: 560
- blocked by L13_calendar: 504
- blocked by L04_bias: 479
- blocked by L01_january: 348
- blocked by L10_stop: 195
- blocked by L01_regime: 182
- blocked by L16e_after_stop: 138
