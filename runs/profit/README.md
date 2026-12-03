# Profit lane (from 2026-12-03, Mase's goal change: "find strategies that can make a profit")

Any strategy family is in scope. What stays from the loop: sealed years (2014-18 and 2023 on), costs, statistics by day,
every scored row is counted, dollars at $1k risk with drawdown, rules written and pushed before a return is read.

- `PREREG_P1.md`: the first pre-registration (three published strategies, one judged portfolio).
- `daily_data.py`: free daily ETF history and its loader (the only module that names the raw folder).
- `s1_noise.py`, `s2_tsmom.py`: the builders. `portfolio.py`: scores the rows. `registry.csv`: every scored row.
- `results/`: `p1_rows.csv`, `p1_result.json`, `p1_daily.csv` (daily returns of CHOOSE days only).
- `NOTE.md`: results in words, newest last.

Counts: registry 8 rows (PR0001-PR0008). Shared count 1,448 + 8 = 1,456. Loop ledger N unchanged at 1,422 (bar 4.14).
Confirmatory rules used: 3 of 5 (P). Looks: 3 of 5 used; a 2014-18 look at P would be look 4.
