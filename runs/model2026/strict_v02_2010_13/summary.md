# strict v0.2: 2010-11-26 to 2013-12-31

Config a8fd0a35de, commit cc9ffc5. Setups: S1, S4, S5, S11, S20.
Gates logged only: L01_january, L03_calendar, L04_side.

## Score

- sessions: 790
- trades: 134
- days_traded: 122
- win_rate: 0.231
- median_stop_frac: 0.001
- mean_R_gross: 0.026
- sum_R_gross: 3.451
- t_R_gross: 0.118
- maxdd_R_gross: 18.837
- mean_R_mini: -0.247
- sum_R_mini: -33.054
- t_R_mini: -1.111
- maxdd_R_mini: 38.016
- mean_R_micro: -1.930
- sum_R_micro: -258.588
- t_R_micro: -6.125
- maxdd_R_micro: 262.798
- mean_R_micro_now: -0.184
- sum_R_micro_now: -24.621
- t_R_micro_now: -0.832
- maxdd_R_micro_now: 30.315
- usd_micro: -2001.980
- usd_at_1k_risk_micro_costs: -258588.235
- usd_at_1k_risk_mini_costs: -33054.036

## By setup (R after Schwab micro costs)

| setup | n | win | mean_R | sum_R |
|---|---|---|---|---|
| S1 | 23 | 17% | -3.916 | -90.1 |
| S11 | 41 | 20% | -2.211 | -90.7 |
| S20 | 14 | 21% | -1.904 | -26.7 |
| S4 | 19 | 32% | -1.061 | -20.2 |
| S5 | 37 | 27% | -0.839 | -31.0 |

## By exit

| reason | n | win | mean_R | sum_R |
|---|---|---|---|---|
| be_stop | 8 | 100% | 0.939 | 7.5 |
| flat | 2 | 100% | 3.566 | 7.1 |
| stop | 91 | 0% | -3.212 | -292.3 |
| target | 6 | 100% | 1.144 | 6.9 |
| target2 | 14 | 100% | 3.013 | 42.2 |
| time_test | 13 | 8% | -2.306 | -30.0 |

## By year

| year | n | win | mean_R | sum_R |
|---|---|---|---|---|
| 2010.000 | 3.000 | 33% | -2.277 | -6.8 |
| 2011.000 | 41.000 | 12% | -2.308 | -94.6 |
| 2012.000 | 46.000 | 28% | -1.444 | -66.4 |
| 2013.000 | 44.000 | 27% | -2.062 | -90.7 |

## Loss study on R before costs: cuts whose trades did worst against the rest (day-clustered t, worst first)

29 cuts were tried, so a few |t| above 2 are expected by chance alone.

| cut | n | share_of_trades | mean_R | mean_R_rest | diff | t | win | share_of_losses | sum_R |
|---|---|---|---|---|---|---|---|---|---|
| displacement: lowest third | 28 | 21% | -0.496 | 0.163 | -0.659 | -1.67 | 14% | 23% | -13.9 |
| daily overlap: lowest third | 45 | 34% | -0.381 | 0.232 | -0.613 | -1.54 | 16% | 38% | -17.2 |
| weekday Tue | 35 | 26% | -0.469 | 0.201 | -0.670 | -1.53 | 14% | 33% | -16.4 |
| entry 07:00-09:29 | 25 | 19% | -0.438 | 0.132 | -0.570 | -1.47 | 16% | 18% | -10.9 |
| day tag nfp_week | 24 | 18% | -0.439 | 0.127 | -0.566 | -1.42 | 21% | 20% | -10.5 |
| setup S1 | 23 | 17% | -0.376 | 0.109 | -0.485 | -1.20 | 17% | 16% | -8.7 |
| levels at the entry: highest third | 47 | 35% | -0.222 | 0.159 | -0.381 | -0.96 | 23% | 37% | -10.4 |
| daily overlap: highest third | 45 | 34% | -0.232 | 0.156 | -0.387 | -0.94 | 24% | 34% | -10.4 |
| year 2011 | 41 | 31% | -0.273 | 0.157 | -0.431 | -0.83 | 12% | 35% | -11.2 |
| reward to risk at entry: highest third | 45 | 34% | -0.228 | 0.154 | -0.382 | -0.72 | 9% | 43% | -10.3 |
| entry inside a macro | 52 | 39% | -0.124 | 0.120 | -0.244 | -0.58 | 21% | 43% | -6.4 |
| levels at the entry: lowest third | 58 | 43% | -0.107 | 0.127 | -0.235 | -0.54 | 17% | 45% | -6.2 |
| entry 09:30-09:59 | 91 | 68% | -0.010 | 0.102 | -0.112 | -0.22 | 24% | 67% | -0.9 |
| bias age: highest third | 65 | 49% | 0.002 | 0.048 | -0.046 | -0.11 | 28% | 49% | 0.1 |
| stop distance: highest third | 45 | 34% | 0.013 | 0.032 | -0.019 | -0.05 | 27% | 28% | 0.6 |
| year 2013 | 44 | 33% | 0.034 | 0.022 | 0.012 | 0.03 | 27% | 32% | 1.5 |
| bias age: lowest third | 69 | 51% | 0.048 | 0.002 | 0.046 | 0.11 | 19% | 51% | 3.3 |
| displacement: highest third | 28 | 21% | 0.120 | 0.001 | 0.119 | 0.25 | 32% | 18% | 3.3 |
| stop distance: lowest third | 45 | 34% | 0.113 | -0.019 | 0.132 | 0.25 | 20% | 37% | 5.1 |
| weekday Thu | 26 | 19% | 0.153 | -0.005 | 0.158 | 0.30 | 27% | 18% | 4.0 |
| setup S5 | 37 | 28% | 0.177 | -0.032 | 0.209 | 0.45 | 27% | 27% | 6.6 |
| setup S11 | 41 | 31% | 0.218 | -0.059 | 0.277 | 0.49 | 20% | 35% | 8.9 |
| weekday Wed | 39 | 29% | 0.232 | -0.059 | 0.291 | 0.52 | 23% | 27% | 9.0 |
| reward to risk at entry: lowest third | 45 | 34% | 0.167 | -0.046 | 0.213 | 0.53 | 38% | 26% | 7.5 |
| weekday Fri | 28 | 21% | 0.337 | -0.056 | 0.393 | 0.76 | 32% | 17% | 9.4 |

## Cuts that did best

| cut | n | share_of_trades | mean_R | mean_R_rest | diff | t | win | share_of_losses | sum_R |
|---|---|---|---|---|---|---|---|---|---|
| short | 62 | 46% | 0.516 | -0.396 | 0.912 | 2.09 | 26% | 42% | 32.0 |
| against the bias | 38 | 28% | 0.526 | -0.172 | 0.699 | 1.17 | 26% | 29% | 20.0 |
| FAILS L04_side | 38 | 28% | 0.526 | -0.172 | 0.699 | 1.17 | 26% | 29% | 20.0 |
| year 2012 | 46 | 34% | 0.284 | -0.109 | 0.393 | 0.85 | 28% | 31% | 13.1 |
| weekday Fri | 28 | 21% | 0.337 | -0.056 | 0.393 | 0.76 | 32% | 17% | 9.4 |
| reward to risk at entry: lowest third | 45 | 34% | 0.167 | -0.046 | 0.213 | 0.53 | 38% | 26% | 7.5 |
| weekday Wed | 39 | 29% | 0.232 | -0.059 | 0.291 | 0.52 | 23% | 27% | 9.0 |
| setup S11 | 41 | 31% | 0.218 | -0.059 | 0.277 | 0.49 | 20% | 35% | 8.9 |
| setup S5 | 37 | 28% | 0.177 | -0.032 | 0.209 | 0.45 | 27% | 27% | 6.6 |
| weekday Thu | 26 | 19% | 0.153 | -0.005 | 0.158 | 0.30 | 27% | 18% | 4.0 |

## Signals

3768 signals, 255 orders placed, 45 arrived while a position was open.

- blocked by L13_done: 1678
- blocked by L16b_level: 1559
- blocked by L08_array: 1313
- blocked by L16a_calendar: 1313
- blocked by L06_level: 893
- blocked by L11_target: 467
- blocked by L04_bias: 410
- blocked by L13_calendar: 387
- blocked by L01_regime: 140
- blocked by L10_stop: 136
- blocked by L16e_after_stop: 115
