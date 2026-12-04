# Paper rules for the forum rule FM-C "TQQQ For The Long Term" (written 2026-12-04 00:49 UTC, before its first decision and before any code)

Asked by the coordinator 2026-12-04 00:48 UTC after the forum lane's look at 2023-01..2026-12-03 passed (PR #406;
`runs/profit/PREREG_FM1.md` section FM-C, `runs/profit/look_fm1.py`; handoff
`/mnt/project-files/mentorship/handoff_forum_2026-12-04.md`). Paper only: no order is ever sent, there is no broker
code. A separate book: not part of P, not in P's dollars. Nothing here changes the frozen rule; this file fixes what
the rule does not say about running it day by day.

## What is traded
- The frozen tree of `fm_rules.ftlt`, imported, not copied: one fund of SPY-timed TQQQ / UVXY / TECL / UPRO / SQQQ / TLT,
  100% of a plain account, no margin. RSI(10) Wilder, SPY's 200-day and TQQQ's 20-day simple averages.
- Costs as frozen: 5 bp a side (UVXY 10, TLT 2), a switch is two sides, charged on the day after the switch
  (`fm_rules.score`). Return of a day = the held fund's total return less the bill rate.

## The day, in order
1. **Signal at 15:50 New York.** The backtest reads the day's close and fills at that same close, which nobody can do.
   The paper decides on the price just before 15:50: each fund's last 1-minute bar that starts at or before 15:49
   (and not before 15:30) stands in for its close of the day; every earlier day is its daily close. On a half day
   (the session ends at 13:00) the same 10 minutes before the close: 12:50.
2. **Fill at the day's official close** (a market-on-close order sent at 15:50), as frozen.
3. The position decided on day d earns from day d+1. Day d+1's row is added once its daily bars are stored, and is
   never rewritten.
4. The decision is a pure function of prices up to 15:50, and fills are simulated, so it is computed at the evening
   run of the existing scheduled task from Yahoo's stored 1-minute bars (kept about a week) rather than by a live job
   at 15:50. Each fund's 15:50 price is logged once with the time it was read, and the first reading stands.
5. A decision needs the 15:50 price of all eight funds. If a day's prices cannot be had (the run missed for more than
   Yahoo keeps them), there is no decision that day and the fund held stands; the day is counted in the report.
6. A 15:50 price that differs from the same day's daily close by more than 20% is refused (a split or a bad bar).

## Day one
The book starts in cash. First decision: 15:50 on 2026-12-04, bought at that close (one side of costs), first day
that earns 2026-12-07. Nothing dated before that is printed, saved or scored; the rule's 2023-01..2026-12-03 is
already spent by the lane's own look.

## What is reported, and how it is judged
- JUDGED ON ALPHA OVER HOLDING TQQQ: the ordinary regression of the book's daily net return over bills on TQQQ's
  return over bills on the same days (alpha a year, its t, and beta), printed from 60 days on. The total return of
  the book and of holding TQQQ over the same days is printed from day one.
- The look's figures to compare with (2023-01..2026-12-03, after costs): Sharpe 1.04, alpha 13.0% a year (t 0.72),
  beta 0.84, TQQQ held on about 90% of days, about 16 switches a year, drawdown 51%.
- Days in each fund, switches, and how many days the 15:50 decision differs from the one the day's actual close
  would have given (the backtest's assumption).
- Power, said before the first day: at 13% a year of alpha and the look's residual risk, t reaches 1 after about
  eight years. This book can show the rule being run wrong, the 15:50 decision drifting from the close decision,
  or the overlay losing to TQQQ; it cannot confirm the alpha in a year or two.

## Limits
A 3x Nasdaq position with an overlay: expect about 63% volatility and drawdowns of half the account. The thresholds
of the tree are as recalled by the lane, not re-read at the source. The closing auction's fill is assumed at the
official close. Yahoo's bars are one free source. A change of rule is a new counted try in the search thread.
