# Crypto lane (from 2026-12-03)

Family 4 of the strategy map: momentum across coins, trend, and a check that funding carry is alive, on Binance's free
public files. Split: CHOOSE first bar..2022-12-31, SEALED 2023-01-01 on (sealed bars sit in separate files the loader
does not open). Registry ids CR0001 on, in `../registry.csv`.

- `PREREG_C1.md`: the pre-registration (rules, costs, power line, pass lines). `NOTE.md`: results in words.
- `crypto_data.py`: downloader and THE LOADER (the only module that names the data folder,
  /mnt/project-files/mentorship/data/binance_vision/). `download` takes about 25 minutes (75,000 small files, cached
  under ~/crypto_raw on the container's own disk).
- `xmom.py`: builders (universe, fifths, seven overlapping one-week tranches, costs, funding). `test_xmom.py`: tests on
  made-up prices (`python3 -m pytest runs/profit/crypto/test_xmom.py`).
- `score_c1.py`: `counts` (coin counts and dates only) and `score` (scored once; do not run again to choose).
- `diag_c1.py`: checks and description of the scored rows. `results/`: `c1_rows.csv`, `c1_result.json`,
  `c1_daily.csv` (CHOOSE days only), `c1_carry_daily.csv`, `c1_diag.json`.

C1 result: M1 (momentum across coins) is a thin lead (Sharpe 1.04, t 2.03); T1 (trend) is a lead (Sharpe 1.24, alpha
t 2.91 against holding); carry is closed. Nothing is confirmed: 2023 on is unread.
