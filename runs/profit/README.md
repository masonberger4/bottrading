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

P3 (2026-12-03): `PREREG_P3.md` (an exploratory screen: eleven candidates with power lines, one built); `s7_rebal.py`
(S7, trading ahead of stock and bond rebalancers, SPY minus IEF), `portfolio_p3.py` (scores once; do not run again to
choose), `results/p3_*`. S7 is not a lead and is closed on these ETFs.

P4 (2026-12-03): `PREREG_P4.md`; `vx_data.py` (Cboe's free VIX futures files and their loader; raw files at
/mnt/project-files/mentorship/data/cboe_vx/raw/), `s8_vixbasis.py` (S8, the VIX futures basis rule), `portfolio_p4.py`
(scores once; do not run again to choose), `results/p4_*`. S8 is not a lead and is closed on these data.

P5 (2026-12-03): `PREREG_P5.md`; `s9_tom.py` (S9, the turn of the month in stocks, SPY), `portfolio_p5.py` (scores
once; do not run again to choose), `results/p5_*`. S9 is not a lead and is closed. The search is paused (NOTE.md).

Counts: registry 39 scored rows (PR0001-PR0039) plus 9 look rows (PL0001-PL0009, 2014-18). Shared count 1,487. Loop ledger N unchanged at 1,422 (bar 4.14).
Confirmatory rules used: 4 of 5 (P passed; Q of P2 not confirmed). Looks: 4 of 5 used (look 4 = P1 on 2014-18, passed). 2023-26 untouched.

K1, Kalshi favorites as a maker (2026-12-04, thread "Test Kalshi favorites strategy"): `kalshi/PREREG_K1.md`,
`kalshi/kalshi_data.py` (public tape and market records; raw files at /mnt/project-files/mentorship/data/kalshi/),
`kalshi/score_k1.py` (scored once; do not run `score` again to choose), `kalshi/NOTE_K1.md`, `kalshi/results/`.
Verdict QUEUE-DEPENDENT, not a lead: a resting bid filled only when traded through loses 3.75% a position (t -27);
the first resting fill earns 1.32% (t 13). 2026 sealed and unread. Registry rows KF0001-KF0033 (own prefix; 33 rows
to add to the shared count).

