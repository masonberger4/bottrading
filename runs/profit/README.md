# Profit lane (from 2026-12-03, Mase's goal change: "find strategies that can make a profit")

Any strategy family is in scope. What stays from the loop: sealed years (2014-18 and 2023 on), costs, statistics by day,
every scored row is counted, dollars at $1k risk with drawdown, rules written and pushed before a return is read.

- `PREREG_P1.md`: the first pre-registration (three published strategies, one judged portfolio).
- `daily_data.py`: free daily ETF history and its loader (the only module that names the raw folder).
- `s1_noise.py`, `s2_tsmom.py`: the builders. `portfolio.py`: scores the rows. `registry.csv`: every scored row.
- `look_p1.py`: the approved 2014-18 look (run once; do not run again). `results/look_p1_result.json`.
- `results/`: `p1_rows.csv`, `p1_result.json`, `p1_daily.csv` (daily returns of CHOOSE days only).
- `NOTE.md`: results in words, newest last.

P2 (2026-12-03): `PREREG_P2.md`; `s1_limit.py` (S1 through a resting limit order), `s4_s6.py` (month-end Treasuries,
six-currency carry, dollar carry), `portfolio_p2.py` (scores once; do not run again to choose), `results/p2_*`.
Policy rates: BIS file via `daily_data.py download_bis`. Needs `pip install pyarrow`.

Counts: registry 17 scored rows (PR0001-PR0017) plus 9 look rows (PL0001-PL0009, 2014-18). Shared count 1,465. Loop ledger N unchanged at 1,422 (bar 4.14).
Confirmatory rules used: 4 of 5 (P passed; Q of P2 not confirmed). Looks: 4 of 5 used (look 4 = P1 on 2014-18, passed). 2023-26 untouched.
