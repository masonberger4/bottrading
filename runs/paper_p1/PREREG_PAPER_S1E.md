# Paper rules for intraday momentum on the ETFs' own bars, "S1E" (written 2026-12-04 02:25 UTC, before its code and before any ETF minute bar was fetched)

Asked by the coordinator 2026-12-04 02:17 UTC ("Yes to a forward book on SPY/QQQ/DIA's own live minute bars (forward
days only, no historical ETF minutes)"), after audit addendum 2 (`runs/profit/audit_2026-12-04/AUDIT.md`, PR #428)
priced the futures' signal at ETF costs. That row cannot say whether the rule trades the same on the ETFs' own bars
(their own volume-weighted price, their opening print). This book records it forward. Paper only: no order is ever
sent, there is no broker code. A separate book: not part of P, not in P's dollars, not a counted try, no pass rule.

## What is traded
- The rule of `runs/profit/PREREG_P1.md`, section S1, unchanged and imported, not copied (`s1_noise.day_matrix` and
  `simulate`; the decision log by `paper_p1.trace`, checked against `simulate` every day), on the 1-minute bars of
  SPY, QQQ and DIA from Yahoo, regular session 09:30 to 15:59 New York.
- Decisions on the half hours 10:00 to 15:30 on the close of the minute that ends there, fill at the next minute's
  open, flat at the close of the 15:59 bar. Size min(4, 2% / standard deviation of the last 14 daily returns), then
  capped at 3.33 a market (the coordinator's ruling of 02:17 UTC: a 30% intraday margin requirement).
- A day is tradable for an ETF with 370 or more of its 390 minutes and a 09:30 bar (the paper test's own test, so a
  15-minute halt is traded); half days are out. The book's return of a day = the mean over the ETFs tradable that day.

## What the rule does not say for an ETF, fixed here
1. **Dividends.** On an ex-dividend day the ETF opens lower by the dividend, which is not a move. The previous close
   used for the bands and the 14 daily returns used for the size are adjusted for it: every bar before the ex-date is
   lowered by the dividend (the same back-adjustment the futures get at a roll; the source paper adjusts its SPY data
   the same way). Dividends are read from Yahoo each evening and logged once in `divs.csv`. A dividend that Yahoo
   posts only after its ex-date's row was written does not rewrite that row; the report counts such days.
2. **Splits.** None is expected. If Yahoo reports one inside the stored bars the run stops and says so.
3. **Costs**, as in audit addendum 2 but on the ETF's own price: no commission; half the quoted spread a side (one
   cent wide on SPY and QQQ, two on DIA) on the day's 09:30 open; 0.22 bp a round trip for the fees on the sale.
   Nothing is financed: every position ends the same day.
4. **The warm-up.** The rule needs 14 tradable days before its first decision. They are Yahoo's 1-minute bars of the
   last month (it keeps about 30 days), fetched once on the first run, used only as the rule's input (the average
   move by minute, the previous close, the 14 daily returns). No return dated before the first counted day is
   written to a ledger, printed or scored. This is the same warm-up the futures book took from November's bars. If
   the coordinator reads "no historical ETF minutes" as ruling this out too, the first counted day moves to the first
   day with 14 days of bars stored from 2026-12-04 on (about 2026-12-24) and nothing else changes.
5. **The ledger only grows.** A day is added once, after 16:30 New York, when every ETF's stored bars reach 15:59 of
   it, and is never rewritten. The stored bars are appended to, never replaced: a bar already stored keeps its first
   reading.

## Day one
First counted day 2026-12-04, provided this file and the code are merged before 09:30 New York that day; otherwise
the first trading day after the merge.

## What is reported
- One row a day in `etf/s1e_daily.csv`: the book's return, ETFs traded, fills, mean leverage, and dollars in a
  $136,363 account (the account whose day swings $1,000 in addendum 2's ETF form on 2019-22), so the dollars can
  be read beside P's.
- Beside it, the same day's `s1_schwab_etf` of the futures book (the futures' signal at ETF costs): the difference
  in total, the correlation of the daily returns, and the number of market-days on which the two made different
  trades (a different number of fills or a different last position). That tracking is what this book can show
  within weeks.
- The expectation to compare with, on years already seen and on futures bars: Sharpe 0.67 over 12 years (1.02 in
  2019-22, -0.01 in 2010-13), 0.17 at twice the cost. Said before the first day: at 0.67 the forward days alone
  need about nine years to reach t 2, so this book cannot confirm the edge. It can show the ETFs trading differently
  from the futures, the fills a day drifting from the backtest's 1.76, or the rule failing badly.

## Limits
Yahoo's free bars are one source and its minute volume is not the full consolidated tape, so the volume-weighted
price is approximate. Fills are simulated at the next minute's open; the audit found a third of the futures edge in
the first minute after the decision, and only real fills can measure that. Every forward day is after April 2024,
the end of the sample of the paper the rule comes from. A change of rule is a new counted try in the search thread.
