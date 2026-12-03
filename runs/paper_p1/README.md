# Forward paper test of portfolio P1 (started 2026-12-03, first counted day 2026-12-04)

Asked by Mase 2026-12-03 ("The goal is to find strategies that can make a profit"); the coordinator ruled the same day to
paper-trade the pair forward instead of spending the last sealed look. Paper only: fills are simulated on the bars, no
order is ever sent, there is no broker code in this folder.

**What is traded.** Portfolio P of `runs/profit/PREREG_P1.md`, rules unchanged:
- S1, intraday momentum outside the noise area on ES, NQ and YM (decisions on the half hours 10:00 to 15:30 New York,
  fill at the next minute's open, flat at 16:00, leverage min(4, 2% / 14-day daily volatility), $5 a side a contract).
- S2, trend on 24 ETFs (side and weight on the last trading day of the month, put on at the next day's close).
- P = each sleeve divided by the standard deviation of its own previous 126 scored days, half of each.
Backtests: choosing years Sharpe 1.24; sealed 2014-18 Sharpe 0.69, about $11k a year at $1k risk a day, drawdown $32k.

**How it runs.** In the cloud, once each weekday after the close. No laptop, no paid data, and nothing of the Silver
Bullet paper bot is touched (that bot reads SPY bars from Schwab, which has no futures history, so its feed could not be
reused; the futures bars are free Yahoo 1-minute bars through `runs/paper_h0080/feed.py`).

    pip install pandas pyarrow requests
    python3 runs/paper_p1/paper_p1.py

| output in `/mnt/project-files/mentorship/paper_p1/` | what |
|---|---|
| `daily.csv` | one row a day, only grows: each sleeve's return, P, $ at $1k risk a day, the same at twice the costs |
| `report.md` | totals against the backtest expectation, drawdown, fills a day, the last 10 days |
| `s1_decisions.csv` | every half-hour decision: price, upper and lower band, VWAP, position before and after, fill |
| `s1_days.csv` | one row a market a day: net, gross, cost, fills, leverage |
| `s2_book.csv` | the ETF weights held each month |
| `raw/`, `daily/` | the stored 1-minute futures bars per contract and the paper's own copy of the daily ETF files |

**Checks done (2026-12-03).**
- The rules are imported from `runs/profit`, not copied. The decision log is rebuilt by `trace`, and every day the run
  stops if its fills or its return differ from `s1_noise.simulate`. On the real 2019-22 bars the paper path gives the
  registered run exactly (ES 982 days, YM 979 days, every day's log equal to the rule).
- The ETF book is checked against `s2_tsmom.tsmom` the same way each day.
- Yahoo against Databento on the 18 shared days (2026-09-23 to 10-16, 5-minute bars): volumes identical, VWAP within
  0.1 bp on average, the side of VWAP the price is on agrees on 99.8% of bars or more. No regular-session minute of the
  stored November bars has zero volume.
- 19 tradable days of 1-minute bars are stored before the first counted day (the rule needs 14).

**Added here, fixed before the first counted day.** The forward series has no 60 days of its own for the equal-risk
divisor. S2's window is seeded with its own 126 days before the start (computed in memory from the closes as a sizing
input; never printed, saved or scored). S1's is seeded with its last 126 scored days of 2022, because no 1-minute bars
of mid-2026 are in the store. Dollars use the registered run's own scale (P's standard deviation 0.7307 = $1,000).

**Limits.**
- This is a simulation on new bars, not an execution test. It assumes the fill at the next minute's open, as the
  backtest does. Real slippage needs a broker's paper account.
- S1 has no room for extra cost: it was flat at twice the costs in both backtest windows. The rule's $5 a side is for
  the full-size contracts (about 0.3 bp a round trip now). A micro contract costs roughly $1.25 to $2 a side with the
  spread, about three times as much per dollar traded. The report prints P at twice the costs beside the registered one.
- Yahoo keeps 1-minute bars about 30 days. If the daily run is missed for more than about 3 weeks, days are lost.
- A day's result is noise: at Sharpe 0.69 the expected day is +$43 against a $1,000 swing, so the forward days alone
  need about 8 years to reach t 2. The test can show sooner that the code misbehaves, that fills a day drift from the
  backtest's 1.76, or that the pair fails badly.
- A half day, or a day a market misses more than 10 of its 390 minutes, is not tradable for S1 (the rule's own test).
- Days from 2026-12-04 did not exist when the rule was fixed, so they are not one of the five looks. Nothing dated
  before the start is printed, saved or scored.

Do not change a rule here. A change is a new counted try in the search thread.
