# All years, at 15:59 and at 15:00 (written and pushed before any price of 2014-18 or 2023 on was read)

Mase, 2026-12-24: "lets run it for all years available" (the three-leg combo and holding one ES, after being told 2014-18
and 2023 on were sealed), then "also run it with entry and exits occuring at 3:00 PM NYT". `allyears.py`.

**Unsealing.** ES 1-minute bars of every year on file, 2010-09-01 to 2026-10-16, are read for this test only: the weekday
holds and holding one ES. After this run 2014-18 and 2023-26 are SEEN for ES weekday holds and for buy-and-hold ES. The
reserved "P + S4" look on 2023-26 can no longer treat ES's direction in those years as unseen. No bar is written to disk.

**Trades.** As `combo.py`: short Fri close to Mon close, long Tue to Wed, long Thu to Fri, one contract, no stop, both days
must be NYSE sessions. Price = open of the 15:59 bar (version A) or of the 15:00 bar (version B), New York time; on a 13:00
early close the 12:59 bar stands in for both. Points from the back-adjusted price, so rolls inside a hold are kept.
A hold with no price (vendor holes, e.g. ES 2014-06-12/13, 09-23..25, 12-31) is dropped and named.
Costs, a round trip at Schwab: one ES $19.80, one MES $6.49. Results in $ for one contract.

**Holding one ES.** Long at every session's mark, at both times; each contract roll charged one round trip, plus one for the
first buy and last sell. Largest drawdown on the session marks with peak, trough and recovery dates; also from 1-minute
highs to later lows (version A span).

**Shown.** For the combo, each leg and the hold: total, $ a trade, t, wins, worst, largest drawdown with dates, for all years,
each of 2010-13 / 2014-18 / 2019-22 / 2023-26, and pooled seen (2010-13 + 2019-22) against unseen (2014-18 + 2023-26).

**Judged (Schwab micro costs, in bp of the traded price):**
- A, a look: the legs were picked on the seen years, so the unseen years test them. PASS if mean > 0 with t >= 2 on
  2014-18 + 2023-26 pooled. Power: about 1,300 trades at about 1.1% a trade gives a standard error near 3 bp, so an edge
  under about 6 bp a trade cannot reach t 2.
- B, new: PASS if mean > 0 with t >= 2 on all years and mean > 0 on the unseen years.
Nothing is tuned; no other minute, day or leg is tried.

**Rows** (`registry.csv`): TW0013-14 version A on the unseen years at E-mini and micro costs (a look: not counted);
TW0015-16 version B combo at E-mini and micro costs, TW0017-19 its three legs at E-mini costs (counted). Shared count
1,753 before, 1,758 after.

**Check before the run (passed):** this path rebuilds `combo.py` on 2010-13 + 2019-22 exactly: 1,068 trades, $55,966,
largest drawdown -$38,507, the same points trade by trade; the 2010-13 bars equal the stored build.
