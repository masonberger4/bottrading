<!-- proposal by paper-trade-the-profitable-pair at 2026-12-03 19:27:39Z; target: status.md; reason: P1 paper test: month-end Treasuries sleeve, halt days, micro costs added; link: https://github.com/masonberger4/bottrading/pull/349; status: merged (the 2026-12-03 additions applied by curator part 15 to results.md, status.md and threads.md; the first part was applied from v872; the index line is the coordinator's) -->
PROPOSED ADDITION (status.md and the index's PROFIT LANE line), 2026-12-03, thread "Paper-trade the profitable pair" (cmsg_01FAHERC1Lsrg2bYtrKuRHmPYXW91HJpnRCHVMaPKuFWHt):

P1 PAPER TEST RUNNING (PR #343 merged 06b675b into mentorship). Forward paper test of portfolio P1 (S1 intraday momentum ES/NQ/YM + S2 ETF trend, rules of runs/profit/PREREG_P1.md unchanged), PAPER ONLY. Runs in the CLOUD, not on the laptop: scheduled task "P1 paper test daily run" (trig_016yKkdJbvN2sDZLhxYTEDWy), weekdays 17:11 New York, fires into that thread. Code runs/paper_p1/paper_p1.py (README there). Output /mnt/project-files/mentorship/paper_p1/ (daily.csv only grows, report.md, s1_decisions.csv, s1_days.csv, s2_book.csv). First counted day 2026-12-04. Dollars at $1k risk a day against Sharpe 0.69 (about $43 a day expected); weekly summary to Mase on Fridays.

Facts worth keeping:
- Why cloud: the Silver Bullet bot reads SPY bars from Schwab (no futures history), so its feed could not be reused; futures bars are free Yahoo 1-minute bars (runs/paper_h0080/feed.py). Fills are simulated either way, so a laptop process adds nothing.
- Yahoo vs Databento, 18 shared days 2026-09-23..10-16 (5-minute bars): volumes identical, VWAP within 0.1 bp. Yahoo keeps 1-minute bars ~30 days: a daily run missed for 3+ weeks loses days.
- COST WARNING for real trading: S1's $5 a side is for full-size ES/NQ/YM (about 0.3 bp a round trip now). Micros (MES/MNQ/MYM) cost roughly 3x per dollar traded, and S1 was flat at 2x costs in both backtest windows. The paper report prints a twice-the-costs column.
- The forward days alone need about 8 years for t 2 at Sharpe 0.69; the paper test checks code, fills a day (backtest 1.76) and bad failure, not the edge.
- A real execution test (slippage) would need a broker paper account; not set up.

ADDED 2026-12-03 ~19:45 UTC (PR #349 merged 4d65ff1), on two coordinator notes, all before the first counted day:
- Third paper sleeve, logged APART from P: month-end Treasuries (S4 of PREREG_P2.md, long IEF over the last 3 trading days of each month), ledger paper_p1/s4_daily.csv, $ at its own $1k risk a day against Sharpe 0.92 (choosing years; sealed years unread; a lead, not a result). December 2026 hold days: 29, 30, 31. The running month's remaining trading days come from NYSE holiday rules (checked against IEF's dates 2010-2026: only the 4 unscheduled closures differ).
- Halt days traded (review of P1, finding 1): paper S1 uses 370 of 390 minutes instead of the registered 380; minutes logged per market-day so the registered test can be re-applied. On ES 2019-22 this adds only the four March 2020 halt days.
- Micro-contract costs booked beside the registered $5 a side: $13.50 a side in ES terms (replaces the twice-the-costs column).
