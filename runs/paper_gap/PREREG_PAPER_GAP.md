# Forward borrow log for FM-E, the small-cap gap-up short (written 2026-12-04, before the first snapshot)

FM-E (PREREG_FM1.md) made +5.3% a trade before costs on 1,835 trades in 2016-21 (t 6.9) and failed its written test
at twice the posted costs. It is closed as a backtest. The one thing no backtest holds is whether a small account
could have borrowed the shares at the open. This log measures that, forward, and nothing else. It is not a re-test
and it does not re-open 2016-21. Coordinator's ruling 2026-12-04 00:36 UTC: run it in this lane.

## What is collected
`borrow_snapshot.py` on the laptop (Windows Task Scheduler, every 15 minutes, no Claude session): Interactive
Brokers' public shortable-shares file (shares available and indicative fee rate for every US stock) at four times a
weekday (before the open, at the open in summer time, at the open in winter time, near the close), and Nasdaq's
public end-of-day screener. Files in `C:\Users\mason\bottrading\data\ibkr_short\` (not in git; about 3 MB a day).

## What is read from it, once, after 60 trading days of snapshots (about 2027-03-05)
The day's gap-ups by FM-E's own definition (open at least 50% and at most 500% above the prior close in today's
shares, open at least $1; E1: day dollar volume at least $2M), from daily bars with dead tickers (Alpaca, one
request a day per 2,500 symbols, through the thread that holds the key). For each, the snapshot at that day's open:
1. BORROW: the share of gap-ups with at least 1,000 shares available at the open snapshot, and the median
   indicative fee of those.
2. RETURN, forward only: the mean E1 trade return after the posted fills (1% in, 1% out, 2% on a stop) on the
   gap-ups that had shares available, against the mean on those that had none.

## The line, written now
- If fewer than half of the gap-ups have 1,000 shares available at the open, FM-E is closed for good: the backtest's
  trades could not have been made by a small account.
- If at least half do, and their forward mean return after the posted fills is above zero with t >= 1 (by day), FM-E
  earns a paper book in a broker's paper account against live locates. Otherwise it is closed.
- Fewer than 60 gap-ups in the 60 days: wait for 60 gap-ups, at most 120 trading days.

## Limits stated now
Interactive Brokers' availability is one broker's inventory and is indicative: a share shown may be gone when the
order arrives, and a share not shown may be found by a broker that sells locates. Halts are still not modelled. The
laptop must be on; a missed slot is a missing day, not an error. The summer or winter open is chosen at read time
from the calendar, not by the script.

## Set-up status (2026-12-04 00:47 UTC)
The script is on the laptop and works: a manual snapshot saved 20,019 rows (721 KB) from ftp2.interactivebrokers.com
(ftp3 does not answer from the laptop; the script tries ftp2 first). The every-15-minutes Task Scheduler job is NOT
created yet: a new standing job on the laptop needs Mase's own go-ahead, asked in the thread. The command:

    schtasks /Create /TN "IBKR borrow snapshot" /TR "\"C:\Users\mason\bottrading\.venv\Scripts\pythonw.exe\" \"C:\Users\mason\bottrading\runs\paper_gap\borrow_snapshot.py\"" /SC MINUTE /MO 15 /F

To remove it: `schtasks /Delete /TN "IBKR borrow snapshot" /F`. The 60 trading days count from the first scheduled snapshot.
