# Forward paper test of portfolio P1 (started 2026-12-03, first counted day 2026-12-04)

Asked by Mase 2026-12-03 ("The goal is to find strategies that can make a profit"); the coordinator ruled the same day to
paper-trade the pair forward instead of spending the last sealed look. Paper only: fills are simulated on the bars, no
order is ever sent, there is no broker code in this folder.

**What is traded.** Portfolio P of `runs/profit/PREREG_P1.md`, rules unchanged:
- S1, intraday momentum outside the noise area on ES, NQ and YM (decisions on the half hours 10:00 to 15:30 New York,
  fill at the next minute's open, flat at 16:00, leverage min(4, 2% / 14-day daily volatility), $5 a side a contract).
- S2, trend on 24 ETFs (side and weight on the last trading day of the month, put on at the next day's close).
- P = each sleeve divided by the standard deviation of its own previous 126 scored days, half of each.
- Apart from P, added 2026-12-03 on the coordinator's ruling: month-end Treasuries (S4 of `runs/profit/PREREG_P2.md`),
  long IEF from the close of the 4th-to-last trading day of each month to the last close, 2 bp a side. On the choosing
  years Sharpe 0.92, $14.5k a year at $1k risk a day, drawdown $19.6k; not confirmed in its basket, sealed years unread.
Backtests: choosing years Sharpe 1.24; sealed 2014-18 Sharpe 0.69, about $11k a year at $1k risk a day, drawdown $32k.

- Apart from both, added 2026-12-03 on the coordinator's ruling after the lane's 2014-18 look passed: the bond-fund trend
  sleeve MF1 (`runs/profit/PREREG_MF1.md`, row 13), the 27 no-load funds bought and sold at NAV on a 21-day trend, held
  more than 30 days, no re-purchase for 30. Registered: 3.32% a year over bills on unlevered money, monthly Sharpe 0.91
  (1.20 on 2014-18). Its paper rules are `PREREG_PAPER_MF1.md`, written before its first order; code `paper_mf1.py`.
  After the independent review (PR #390) it runs as two books: hold 30 on the 23 funds with no redemption fee found
  and open to a new buyer, and hold 90 on 26 funds (the review's tradable form). Each evening a fund whose posted
  payouts of the last year are outside 1% to 12% of its NAV gets no order.

- A separate book, not part of P, added 2026-12-04 on the coordinator's ruling after the forum lane's look passed
  (PR #406): the forum rule FM-C "TQQQ For The Long Term" (`runs/profit/PREREG_FM1.md`), one of TQQQ / UVXY / TECL /
  UPRO / SQQQ / TLT, decided on the prices at 15:50 New York and bought at the close. Judged on alpha over holding
  TQQQ. Its paper rules are `PREREG_PAPER_FMC.md`, written before its code; code `paper_fmc.py`. First decision
  15:50 on 2026-12-04, first earning day 2026-12-07.

- A one-event record, not part of P, added 2026-12-04 on the coordinator's ruling: TL1, the tax-loss rebound in
  municipal closed-end funds (`runs/profit/PREREG_TL1.md`, row 3; not confirmed by the lane's rule). The year's
  losers among the eligible funds are listed from the closes of 2026-12-30, bought at the close of 12-31 and sold at
  the close of 2027-01-29, at 30 bp a side (60 bp for a thin fund). Paper rules `PREREG_PAPER_TL1.md`, written
  before its code; code `paper_tl1.py`. Its fund files are refreshed only from 2026-12-21 until the event closes.
  Replayed on the seen January of 2022 it gives the lane's own figures (53 eligible, 17 in the basket, -6.95%).

- A separate record, not part of P, added 2026-12-04 on the coordinator's ruling (02:17 UTC): S1E, the registered
  intraday rule run on the 1-minute bars of SPY, QQQ and DIA themselves, at Schwab's ETF costs, each ETF at most 3.33
  times. The ETF column of P prices the FUTURES' signal at ETF costs; this record shows whether the ETFs' own bars
  trade the same. Paper rules `PREREG_PAPER_S1E.md`, written before its code and before any ETF minute bar was
  fetched; code `paper_s1e.py`. The bars before its first counted day are the rule's 14-day warm-up only. Not a
  counted try and no pass rule.

**How it runs.** In the cloud, once each weekday evening (after 18:00 New York, when the funds' NAVs are out). No laptop, no paid data, and nothing of the Silver
Bullet paper bot is touched (that bot reads SPY bars from Schwab, which has no futures history, so its feed could not be
reused; the futures bars are free Yahoo 1-minute bars through `runs/paper_h0080/feed.py`).

    pip install pandas pyarrow requests
    python3 runs/paper_p1/run_all.py        # every sleeve; paper_p1.py and paper_mf1.py run their own part alone

| output in `/mnt/project-files/mentorship/paper_p1/` | what |
|---|---|
| `daily.csv` | one row a day, only grows: each sleeve's return, P, $ at $1k risk a day at registered costs, at micro costs, at real costs (`usd_real`), at Schwab's costs on micros and E-minis, and in the ETF form (`usd_schwab_etf`) |
| `s4_daily.csv` | month-end Treasuries, one row a day, only grows: return, held or not, $ at its own $1k risk a day |
| `report.md` | totals against the backtest expectation, drawdown, fills a day, the last 10 days |
| `s1_decisions.csv` | every half-hour decision: price, upper and lower band, VWAP, position before and after, fill |
| `s1_days.csv` | one row a market a day: net, gross, cost, fills, leverage, net at micro costs, minutes of bars |
| `s2_book.csv` | the ETF weights held each month |
| `raw/`, `daily/` | the stored 1-minute futures bars per contract and the paper's own copy of the daily ETF files |
| `fmc/snap.csv`, `fmc/decisions.csv` | TQQQ book: each fund's 15:50 price as first read, and the fund decided each day with its indicators (only grow) |
| `fmc/fmc_daily.csv` | TQQQ book: one row a day, only grows: fund held, net and gross return over bills, cost, TQQQ over bills |
| `tl1/basket.csv`, `tl1/tl1_daily.csv`, `tl1/event.csv` | tax-loss record: the funds listed on 12-30 (written once), one row a hold day (only grows), and the event's result at the exit (written once) |
| `etf/s1e_daily.csv`, `etf/s1e_days.csv`, `etf/s1e_decisions.csv` | ETF own-bars record: one row a day (only grows), one row an ETF a day, every half-hour decision |
| `etf/raw/`, `etf/divs.csv` | the ETFs' stored 1-minute bars (a stored bar keeps its first reading) and each dividend as first read |
| `mf1/h30/`, `mf1/h90/` | bond funds, one folder a book (hold 30, hold 90), each with: |
| `.../orders.csv`, `.../runs.csv` | every order with the time it was written, and one row an evening run (only grow) |
| `.../mf1_daily.csv` | one row a FINAL day (group and basket return over bills, funds held, $); runs up to a month behind |
| `mf1/report_mf1.md`, `mf1/raw/` | the bond-fund part of the report; the paper's own copy of the 27 funds' NAV files |

**Checks done (2026-12-03).**
- The rules are imported from `runs/profit`, not copied. The decision log is rebuilt by `trace`, and every day the run
  stops if its fills or its return differ from `s1_noise.simulate`. On the real 2019-22 bars the paper path with the
  registered 380-minute test gives the registered run exactly (ES 982 days, YM 979 days, every day's log equal to the
  rule); with the paper's 370 it adds the four halt days of March 2020 (376 or 377 minutes) and nothing else.
- Month-end Treasuries: the paper's calendar of scheduled NYSE days equals IEF's real trading days of 2010 to 2026
  except four unscheduled closures (2012-10-29 and 30, 2018-12-05, 2025-01-09), and on every finished month the paper
  path equals `s4_s6.month_end`. December 2026 is held on the 29th, 30th and 31st.
- The ETF book is checked against `s2_tsmom.tsmom` the same way each day.
- Yahoo against Databento on the 18 shared days (2026-09-23 to 10-16, 5-minute bars): volumes identical, VWAP within
  0.1 bp on average, the side of VWAP the price is on agrees on 99.8% of bars or more. No regular-session minute of the
  stored November bars has zero volume.
- 19 tradable days of 1-minute bars are stored before the first counted day (the rule needs 14).
- Bond funds, on the real 2022 files (an open year), evening by evening on the 27 funds at hold 30: 250 evenings, 234
  orders, 4 of 6,723 fund-days differ from the rule run with hindsight, every sale more than 30 days after its
  purchase (115 sales, 103 of them inside 60 days, all inside 90), and the 216 final ledger days equal the registered
  return on the order log's positions. On 2026-12-03 all 27 funds pass the payout check (3.1% to 7.4%).

**Added here, fixed before the first counted day.** The forward series has no 60 days of its own for the equal-risk
divisor. S2's window is seeded with its own 126 days before the start (computed in memory from the closes as a sizing
input; never printed, saved or scored). S1's is seeded with its last 126 scored days of 2022, because no 1-minute bars
of mid-2026 are in the store. Dollars use the registered run's own scale (P's standard deviation 0.7307 = $1,000).

**Changed after the independent review of P1** (`runs/profit/review_p1/REVIEW.md`), before the first counted day.
- Halt days are traded. The registered rule drops a day with fewer than 380 of its 390 minutes, which nobody can know at
  10:00. The paper trades a day with 370 or more, so a 15-minute circuit-breaker halt is in. Each market-day's minutes
  are logged (`bars` in `s1_days.csv`), so the registered test can be re-applied to the ledger. Half days stay out.
- Micro-contract costs are booked beside the registered $5 a side: $13.50 a side in ES terms ($1.35 a micro: exchange
  and broker fees of roughly $0.4 to $0.9 plus half a tick, $0.625 on MES; the review's $12 to $15, and it depends on
  the broker). The ETF costs are the same in both columns.

**Changed after the audit of 2026-12-04** (`runs/profit/audit_2026-12-04/AUDIT.md`, PR #401; coordinator's ruling),
before the first counted row was written.
- The headline of the report and of the weekly summary is P at what a small account pays, not the registered P.
  The registered columns stay in the ledger beside it, unchanged.
- Intraday momentum: the micro-contract cost column ($13.50 a side in ES terms) is the headline.
- ETF trend, real-cost book (`s2_real`, `s2_real_lev`, `s2_fin` in `daily.csv`): the registered weights scaled down
  to at most 2 times gross (the registered book runs about 4, more than a Reg T account allows), the registered
  trading and borrow costs, plus margin interest: bills + 1.5% a year on the longs above 1 times equity and nothing
  earned on short proceeds. Its own previous 126 days set its half of P. On the years already seen (2010-22) the
  capped, financed sleeve has Sharpe 0.20 against 0.38 registered; on 2014-18 -0.08 against 0.06.
- Measured against the audit's figures for P on micros with margin interest: Sharpe 0.15 on 2014-18 and 0.77 on the
  choosing years (the audit did not cap the ETF sleeve), about $2k and $12k a year at $1k risk a day.
- Every forward day is after April 2024, the end of the sample of the paper the intraday rule comes from; the
  report says so. The split of the last sealed look at May 2024 belongs to that look's own pass rule, not here.
- Not done here: real fills. The audit finds a third of the intraday edge in the first minute after the decision;
  only a broker's paper account or tick data can measure that.

**Schwab's costs** (Mase, 2026-12-04 01:07 UTC: "e-mini should be $4.5 round trip. we're on charles schwab"; audit
addendum `runs/profit/audit_2026-12-04/a5_schwab.py`), before the first counted row.
- $4.50 a round trip is Schwab's commission ($2.25 a contract a side, read on Schwab's futures page). On top come
  the exchange and regulatory fees (about $1.40 a side on an E-mini, $0.37 on a micro; the audit's figures, not
  re-read at CME) and half the spread a market order crosses (ES $6.25, NQ and YM $2.50).
- Two columns lead the report, both with the real-cost ETF sleeve: `usd_schwab_micro` (ten micros to an E-mini: ES
  $32.45 a side, NQ / YM $28.70) and `usd_schwab_emini` (ES $9.90, NQ / YM $6.15). `s1_days.csv` has each market-day's
  net at both.
- At $1k of daily risk the rule wants about half an E-mini, so a small account can only use micros, and Schwab's
  flat $2.25 on a micro is ten times the cost per dollar traded. The audit's backtest of the intraday sleeve at
  these costs: Sharpe 0.41 on E-minis over 12 years (0.94 in 2019-22), -1.68 on micros.
- The $13.50 column (`usd_real`) stays as "micros at a broker that prices them by size", and the registered one too.

**The ETF form** (coordinator, 2026-12-04 02:04 UTC; round 3 map, cost fixes A and B; audit addendum
`runs/profit/audit_2026-12-04/a6_etf.py`), before the first counted row. The cost model was pushed before any return
at these costs was read.
- `s1_schwab_etf`: every intraday trade booked as if made in SPY (for ES), QQQ (NQ) and DIA (YM) at Schwab. No
  commission; half the quoted spread a side (one cent wide on SPY and QQQ, two on DIA, on a share price of the
  futures price / 10, / 41, / 100); 0.22 bp a round trip for the fees on the sale (the SEC's $20.60 per million since
  2026-04-04, plus FINRA's). Each market at most 3.33 times (a 30% intraday margin requirement; the rule's own cap
  is 4). Nothing is financed: every position ends at 16:00. At the prices of 2026-12-03 that is about 0.35 bp a round
  trip on SPY, 0.37 on QQQ and 0.61 on DIA, against 0.53 / 0.22 / 0.48 for an E-mini at Schwab and 1.75 / 1.04 /
  2.24 for micros: about what an E-mini costs, with no minimum size, and a third to a fifth of the micros.
- `s2_unlev`, `s2_unlev_lev`: the ETF trend sleeve with nothing borrowed, the registered weights scaled to at most
  1 times gross (about a quarter of the registered size), nothing earned on short proceeds.
- `usd_schwab_etf` = those two at equal risk. It is the first column of the report: the form any account can hold
  at Schwab without futures and without Schwab's margin loan (11.825% a year under $25,000).
- Why now: the $25,000 day-trading minimum ended on 2026-06-04 (FINRA Regulatory Notice 26-10); Schwab stopped
  counting day trades on 2026-06-08 and gives intraday buying power to margin accounts with $2,000 or more.
- Backtest on the years already seen (audit part 6): the intraday sleeve at ETF costs Sharpe 0.67 over 12 years
  (t 2.3; -0.01 in 2010-13, 0.86 in 2014-18, 1.02 in 2019-22), 0.17 at twice the cost; unlevered ETF trend 0.30;
  the pair 1.13 on the choosing years and 0.70 on 2014-18. In one account with nothing borrowed the pair earned 3
  to 8% a year over bills at 5 to 7% volatility, because the unlevered trend sleeve is small.
- What it is not: the rule run on the ETFs' own bars. It is the futures' signal and fills priced at ETF costs. The
  ETFs' own volume-weighted price and opening auction can differ, and Schwab's intraday requirement per ETF was not read.

**Limits.**
- This is a simulation on new bars, not an execution test. It assumes the fill at the next minute's open, as the
  backtest does. Real slippage needs a broker's paper account.
- S1 has no room for extra cost: it was flat at twice the costs in both backtest windows. The rule's $5 a side is for
  the full-size contracts (about 0.3 bp a round trip now). A micro contract costs roughly $1.25 to $2 a side with the
  spread, about three times as much per dollar traded. The report prints P at micro-contract costs beside the registered one.
- Yahoo keeps 1-minute bars about 30 days. If the daily run is missed for more than about 3 weeks, days are lost.
- A day's result is noise: at Sharpe 0.69 the expected day is +$43 against a $1,000 swing, so the forward days alone
  need about 8 years to reach t 2. The test can show sooner that the code misbehaves, that fills a day drift from the
  backtest's 1.76, or that the pair fails badly.
- A half day, or a day a market misses more than 20 of its 390 minutes, is not tradable for S1.
- Month-end Treasuries takes the rest of the running month's trading days from the holiday rules. An unscheduled
  closure in the last days of a month (four in 17 years) would move its days.
- Days from 2026-12-04 did not exist when the rule was fixed, so they are not one of the five looks. Nothing dated
  before the start is printed, saved or scored.

Do not change a rule here. A change is a new counted try in the search thread.
