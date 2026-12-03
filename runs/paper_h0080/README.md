# Forward paper test of H0080 (started 2026-12-02)

Asked by Mase 2026-12-02 ("Paper trade the small edge"). Paper only: fills are simulated, no order is ever sent.

**What is traded.** The loop's kept idea H0080 (`runs/loop/ledger.csv`): a 15m breaker, inversion gap or fair value
gap, first touch between 09:30 and 15:30 New York, taken only when the engine's 09:30 daily draw bias points the same
way. Limit at the near edge, stop 0.20% of price away, target 2R, flat at 16:00, $5 a side. ES, NQ and YM.
Backtest 2019-22: +0.039 R a trade, 17,640 trades, $691k at $1k risk, $159k drawdown, t 2.2 (can still be luck).

**How it runs.** In the cloud, once each weekday after the close. No laptop, no paid data.

| file | what |
|---|---|
| `feed.py` | free Yahoo 1m and 5m bars per contract (ESZ26.CME ...), stored and appended in `/mnt/project-files/mentorship/paper_h0080/raw/`; front contract by the engine's roll rule, back-adjusted |
| `bias.py` | the engine's 09:30 bias table (`htf.table`, same call as the 2026-11-16 direction test) on Databento 5m to 2026-10-16 plus the Yahoo 5m bars after it |
| `run.py` | imports the loop's `events.py` unchanged, picks the H0080 rows, adds each finished day to `trades.csv` once, writes `report.md` |

    pip install pandas pyarrow requests
    python3 runs/paper_h0080/run.py

Output: `/mnt/project-files/mentorship/paper_h0080/trades.csv` (one row a trade, only grows) and `report.md`.

**Checks done (2026-12-02).**
- The selection gives the ledger row exactly on 2019-22: 17,640 trades, +0.0392 R, $691,447.
- A 7-week window of 2022 run through `run.day_trades` gives the same trades and the same R as the loop's full event
  table from the third day of the window on (ES 206 of 206, NQ 215 of 215, YM 195 of 195). The first 5 days of bars are
  not counted for that reason.
- The bias table built from mid-2025 on gives the same draw column as the full 2016-26 table on every day of 2026.
- Yahoo against Databento 5m bars, 2026-09-23 to 10-16: highs and lows are the same on 99.4% of bars.

**Limits.**
- Yahoo keeps 1m bars for about 30 days. If the daily run is missed for more than about 3 weeks, days are lost.
- Yahoo is one free source and is not cross-checked after 2026-10-16. A day missing over 10% of its 1m bars is skipped
  and listed in `skipped_days.txt`.
- At +0.039 R a trade the edge is small against the day-to-day swings (about $670 a day expected, $9,800 a day standard
  deviation at $1k risk). It takes roughly 3 years of days for the forward result alone to reach t 2. Until then the
  forward test can show the idea failing badly or the code misbehaving; it cannot prove the edge.
- The first counted day is 2026-11-10. These dates are after the loop's data ends (2026-10-16), so they are not one of
  the loop's five holdout looks.
