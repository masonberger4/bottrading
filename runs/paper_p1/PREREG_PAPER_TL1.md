# Paper rules for the forward record of TL1, the tax-loss rebound in municipal closed-end funds (written 2026-12-04 01:48 UTC, before any code and four weeks before the basket)

Asked by the coordinator 2026-12-04 01:46 UTC (lane TL1, PR #420, `runs/profit/PREREG_TL1.md`; handoff
`/mnt/project-files/mentorship/handoff_taxloss_2026-12-04.md`). Paper only: no order is ever sent, there is no
broker code. A separate book: not part of P. Nothing here changes the lane's written rule; this file fixes how its
judged row (row 3, M LOSERS after costs) is run once, forward, on the January of 2027.

## The one event
- Universe M as written: the 68 funds of the closed-end fund lane's list whose name says municipal, tax-free or
  tax-exempt, without the two "Taxable Municipal" ones (`tl_rules.is_muni`). The list is the lane's, fixed today; a
  fund that stops trading before the signal day simply is not eligible.
- Days, from the exchange calendar: base day Y0 = 2025-12-31, signal day s = 2026-12-30, trade day T = 2026-12-31,
  exit day E = 2027-01-29.
- **Form the basket on 2026-12-30**: `tl_rules.signal_table` on the closes to s (the year's price change G, price at
  least $2, median dollar volume of the 63 days before at least $200,000), then `tl_rules.thirds`: LOSERS = the
  third with the lowest G. At least 15 eligible funds, else there is no event. The basket is written once, with the
  time, by the evening run of 12-30 from that day's closes; the list is never changed afterwards.
- **Buy at the close of 2026-12-31**, equal dollars, no rebalancing. **Sell at the close of 2027-01-29.**
- **Costs as written**: a side 30 bp of the traded value for a fund whose 63-day median dollar volume is $1 million
  or more, 60 bp below; the basket's cost a side is the mean over its funds; one buy and one sell.
- Return of a day = the basket's total return (Yahoo's dividend-adjusted close, the lane's bad-print filter; a day
  with no price earns nothing and the next price carries both days) less the bill rate, with one side of costs on
  the first day and one on the last. The event's result is the lane's formula: total return of the basket from T
  to E, less the bills of the hold days, less two sides.

## How it runs
- Inside the existing daily run (no new scheduled task). The run keeps its own copy of the 68 funds' price and NAV
  files and refreshes it from Yahoo each evening from 2026-12-21 until the event is closed; before that it only
  prints the dates.
- If the evening run of 12-30 is missed, the basket is formed by the next run from the same closes to s (the table
  uses nothing dated after s) and marked late. If no basket exists by the evening of 2027-01-05 the event is dropped.
- A day is added to the record once, after its close, and never rewritten. The record only grows.

## What is reported
- The basket (funds, G, cost a side), then each day's return, and at the exit the event's net return over bills
  after costs, in percent and per $10,000 bought.
- Beside it, as description: every eligible fund (ALL) and the WINNERS third over the same days, and the losers'
  discount capture (their return less their own NAVs' return, the lane's row 4) if at least 5 of them have a NAV on
  T and on E.
- To compare with (the lane's judged row on 21 seen Januaries, survivors only): 2.80% a January after costs,
  standard deviation 5.79%, 17 of 21 positive, worst -6.95%, +$280 a year per $10,000; losers beat winners in 19 of
  21. NOT CONFIRMED by the lane's written rule (it failed on 2020-22 and on the rebound against NAV).

## What one event can say
One January is one draw from a distribution with a 5.8% standard deviation around a 2.8% mean: it cannot confirm or
refute the rule. It is the first event with no survivorship in it (the list is fixed before the January) and the
first after every paper on the effect. It is recorded as such and added to nothing.

## Limits
Yahoo's prices are one free source. The fill at the closing price is assumed; a closing auction in a thin municipal
fund can cost more than the written 30 or 60 bp. The year's price change G of 2026 is read as the signal; no
January return of a sealed year (2014-19, 2023-26) is computed, printed or saved. A change of rule is a new counted
try in the search thread.
