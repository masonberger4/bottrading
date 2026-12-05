# Testing the 2026 engine (2026-12-05)

Mase lifted the testing pause for this engine on 2026-12-05 18:39 UTC ("1. Start it"). Choose years only: 2019-22 and
2010-09 to 2013 (D88). 2014-18 and 2023 on are never read. Every scored run is a row in `runs/model2026/ledger.csv`.

All R figures: "before costs" still includes the unkind fills (one tick given up on market and stop orders, a limit
needs a tick through). "E-mini" and "micro" are after Schwab costs ($2.25 a side plus exchange fees).

## 1. Engine check (step 2)

- The first study run reproduces exactly from the code (999 trades, same R on every trade).
- 14 trades across the five setups were checked by hand against the 1-minute bars: gap edges, entry price, candle-one
  stop, fill bar, exit bar and exit reason all match ENGINE.md.
- The 16% win rate is arithmetic, not a fault. The first target sits 3 to 10 times the stop away (median 3.4 R for S1,
  2.9 R for S4, 4.0 R for S20, 7.0 R for S5, 7.3 R for S11). A coin flip at those distances reaches the first target
  13% to 27% of the time; the engine's trades reach it 11% to 24% of the time. Winners average +4.6 R.
- 186 of 781 stop-outs happen on the entry bar. For the limit entries (80 of them) the order of events is certain:
  price had to pass the limit to reach the stop. For S5 it is not: 77 of S5's 359 trades are a stop-order fill and a
  new extreme inside one 1-minute bar, and v0.1 books every one as a loss. Dropping all 77 moves S5 from -0.40 R to
  -0.23 R, so S5 loses either way. `s5_entry="close"` (a market order after a 1-minute close back through the open
  of the candle at the level) removes the guess.
- One real defect, never triggered in the 999 trades and now fixed: an order could fill on a bar that opened beyond
  its stop. Such an order is now cancelled.
- Costs: a micro round trip at Schwab is 2.62 NQ points. The median stop in 2019-22 was 5 to 14 points, so costs are
  0.39 R a trade on micros and 0.05 R on an E-mini. That is the gap between -0.22 R and -0.61 R.

## 2. Runs on 2019-22

| Run | Trades | Winners | R before costs (t) | R, E-mini (t) | R, micro (t) | R, micro at NQ 25,000 |
|---|---|---|---|---|---|---|
| Study v0.1 (context layers logged only) | 999 | 16% | -0.22 (-3.0) | -0.27 (-3.8) | -0.61 (-8.0) | -0.39 |
| Strict v0.1 (every layer enforced) | 80 | 20% | -0.16 (-0.7) | -0.20 (-0.9) | -0.46 (-1.9) | -0.29 |

t is day-clustered over all 971 sessions. 80 trades in four years cannot tell -0.16 R from zero.

By setup, study run, before costs: S1 +0.03 (162), S11 +0.06 (243), S4 -0.12 (74), S5 -0.40 (359), S20 -0.53 (161).

## 3. What the 2019-22 losers share (study run, R before costs)

| Cut | Trades in the cut | Their mean R | The rest | t of the difference |
|---|---|---|---|---|
| Entered 09:30 to 09:59 | 726 | -0.32 | +0.06 | -2.4 |
| Setup S20 | 161 | -0.53 | -0.16 | -2.6 |
| Setup S5 | 359 | -0.40 | -0.12 | -2.1 |
| Long | 552 | -0.36 | -0.04 (shorts) | -2.3 |
| Eve of CPI, PPI or payrolls | 125 | -0.54 | -0.17 | -2.3 |
| Bank holiday | 31 | -0.70 | -0.20 | -2.8 |
| Fails L16a (his poor-calendar days) | 336 | -0.38 | -0.13 | -1.8 |
| Fails L01 regime (high resistance) | 35 | -0.62 | -0.20 | -2.0 |
| Fails L16b (no pre-marked level) | 486 | -0.30 | -0.14 | -1.2 |
| Fails L13 done (after the day's target) | 556 | -0.27 | -0.15 | -0.8 |
| Fails L13 calendar (roll week, Holy Week) | 88 | -0.39 | -0.20 | -1.1 |
| Fails L06 (between levels) | 300 | -0.28 | -0.19 | -0.6 |
| Fails L16e (after a stop-out) | 212 | -0.26 | -0.21 | -0.3 |
| Fails L04 side (against the daily bias) | 266 | -0.05 | -0.28 | +1.3 (the wrong way) |
| Fails L03 calendar | 122 | -0.13 | -0.23 | +0.4 (the wrong way) |
| Fails L01 January | 75 | -0.02 | -0.23 | +0.7 (the wrong way) |
| Fails L04 bias (no daily bias) | 98 | -0.16 | -0.22 | +0.2 (the wrong way) |

70 cuts were tried, so three or four |t| above 2 are expected by chance. Nothing here is a finding on its own.
Also: 57% of stop-outs come within two minutes of the entry, and the stop is a median 1 to 2.5 times the 1-minute
range of the half hour before. Stop size against that noise does not separate winners from losers before costs.

## 4. Written before 2010-13 is run: how v0.2 will be chosen

2010-09 to 2013 has not been through this engine. It is used to check the table above, not to find new cuts.
The calendar for those years is new (`data/mentorship/macro_risk_dates_2010_13.csv`, from ALFRED release dates and
the Fed's pages; its one-release-a-month rule reproduces the official 2017-22 dates exactly, 72 of 72 for each of
CPI, PPI and payrolls).

Caveat fixed in advance: NQ traded near 2,000 to 3,500 in 2010-13, so one tick is three to five times bigger as a
share of price than in 2019-22 and far bigger than at 25,000. R after the one-tick fills will be lower there for
that reason alone. The test is the difference between a cut and the rest, not the level.

Runs: study v0.1 and strict v0.1 on 2010-13, same code and numbers as 2019-22.

The rule for v0.2, fixed now:
1. A cut from section 3 becomes a rule change only if its difference has the same sign in 2010-13, the pooled
   day-clustered |t| over both periods is 2 or more, and the change can be said in the lectures' own words (a setup
   he shows less of set aside, a window he names, a gate he states).
2. A gate that points the wrong way in both periods becomes logged-only.
3. No number in `Config` is re-tuned.
4. `s5_entry="close"` is adopted whatever it scores, because it removes a guess inside a bar. Both forms are reported.
5. v0.2 is then run strict on both periods. That score is in-sample: the rules were chosen on those years. It is not
   a claim, and any claim needs unseen data (the coordinator's call).
