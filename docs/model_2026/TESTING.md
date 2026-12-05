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

## 5. 2010-13: the same cuts on years the engine had not seen

Study v0.1 on 2010-13: 817 trades over 790 sessions, 15% winners, -0.41 R before costs (t -5.3). Strict v0.1: 95
trades, -0.28 R before costs (t -1.6). The level is lower than 2019-22 for the reason given in advance: the median
stop was 2 points, eight ticks, so the one-tick fills alone cost about 0.15 R a trade.

Each cut of section 3, R before costs, with the pooled day-clustered t (each period's mean removed first):

| Cut | 2019-22: in the cut / the rest | 2010-13: in the cut / the rest | Same sign | Pooled t |
|---|---|---|---|---|
| Eve of CPI, PPI or payrolls | -0.54 / -0.17 | -0.66 / -0.37 | yes | -3.1 |
| Fails L01 regime (high resistance) | -0.62 / -0.20 | -0.79 / -0.39 | yes | -2.7 |
| Fails L16a (his poor-calendar days) | -0.38 / -0.13 | -0.54 / -0.33 | yes | -2.3 |
| Fails L13 calendar (roll week, Holy Week) | -0.39 / -0.20 | -0.69 / -0.37 | yes | -2.1 |
| Setup S5 | -0.40 / -0.12 | -0.46 / -0.38 | yes | -1.9 |
| Entered 09:30 to 09:59 | -0.32 / +0.06 | -0.42 / -0.38 | yes | -1.9 |
| Long | -0.36 / -0.04 | -0.42 / -0.40 | yes | -1.9 |
| Setup S20 | -0.53 / -0.16 | -0.38 / -0.41 | no | -1.7 |
| Fails L16e (after a stop-out) | -0.26 / -0.21 | -0.63 / -0.35 | yes | -1.3 |
| Bank holiday | -0.70 / -0.20 | -0.16 / -0.41 | no | -1.1 |
| Fails L13 done | -0.27 / -0.15 | -0.45 / -0.38 | yes | -0.9 |
| Fails L04 bias (no daily bias) | -0.16 / -0.22 | -0.71 / -0.37 | no | -0.7 |
| Fails L16b (no pre-marked level) | -0.30 / -0.14 | -0.38 / -0.42 | no | -0.7 |
| Fails L06 (between levels) | -0.28 / -0.19 | -0.21 / -0.47 | no | +0.5 |
| Fails L01 January | -0.02 / -0.23 | -0.40 / -0.41 | yes, the wrong way | +0.6 |
| Fails L03 calendar | -0.13 / -0.23 | -0.30 / -0.42 | yes, the wrong way | +0.7 |
| Fails L04 side (against the daily bias) | -0.05 / -0.28 | -0.22 / -0.49 | yes, the wrong way | +2.0 |

What holds in both periods: his calendar and regime layers mark worse days. Trades on the eve of a big release, in
a high-resistance stretch, on his poor-calendar days and in roll or Holy week lose more than the rest, in years
the cuts were not drawn from. Twenty cuts were checked, so only the first (t -3.1) clears a strict bar for that
many tries; the next three are support, not proof. All four are already gates of the model, so they stay as they are.

What does not hold: the setup and clock cuts (S20, S5, the first half hour, longs) were strong in 2019-22 and weak
or reversed in 2010-13. The level gates (L06, L16b) and the daily bias gate show nothing either way.

What points the wrong way in both: trading with the daily bias (L04 side). Trades against it lost less in both
periods. The bias here is our reading (the newest daily gap, held or flipped at its midpoint), so this says that
reading carries no information, not that his does.

## 6. v0.2, by the rule of section 4

- Rule 1 adds nothing new: the four cuts that pass are gates already enforced.
- Rule 2 makes three gates logged-only: L04 side, L03 calendar, L01 January. For the last two the evidence is thin
  (pooled t under 1), and they are among his firmest stated rules, so a second form, v0.2b, keeps them enforced and
  drops only L04 side. He says of the bias himself that it "filters trades; it does not forbid the other side" (R4.8).
- Rule 4: S5 enters on a close back through the open of the candle at the level.
- No number changed. `model_config("v0.2")` in `model2026/config.py`.

Strict runs, every other layer enforced. In-sample: these rules were chosen on these years.

| Run | Years | Trades | Winners | R before costs (t) | R, E-mini (t) | R, micro | R, micro at NQ 25,000 (t) |
|---|---|---|---|---|---|---|---|
| Strict v0.1 | 2019-22 | 80 | 20% | -0.16 (-0.7) | -0.20 (-0.9) | -0.46 | -0.29 (-1.2) |
| Strict v0.2 | 2019-22 | 96 | 26% | +0.22 (+0.9) | +0.17 (+0.7) | -0.13 | +0.06 (+0.3) |
| Strict v0.2b | 2019-22 | 81 | 22% | +0.13 (+0.5) | +0.08 (+0.3) | -0.23 | -0.03 (-0.1) |
| Strict v0.1 | 2010-13 | 95 | 19% | -0.28 (-1.6) | -0.53 (-2.9) | -2.04 | -0.48 (-2.6) |
| Strict v0.2 | 2010-13 | 134 | 23% | +0.03 (+0.1) | -0.25 (-1.1) | -1.93 | -0.18 (-0.8) |
| Strict v0.2b | 2010-13 | 111 | 24% | +0.04 (+0.2) | -0.22 (-1.0) | -1.85 | -0.16 (-0.8) |

In dollars at $1,000 risked a trade, strict v0.2 on 2019-22: +$16,200 over four years after E-mini costs with a
worst drawdown of $14,300, and -$12,700 after micro costs with a worst drawdown of $37,000. On 2010-13: -$33,100
after E-mini costs (drawdown $38,000). The micro rows for 2010-13 are not meaningful for today: a micro round trip
then cost more than the whole stop.

How to read it:
- No row is distinguishable from zero. The best, +0.22 R on 96 trades, has t 0.9 and was picked on its own years.
  Its five best trades add up to +40 R against a total of +21 R.
- After Schwab costs only the E-mini row for 2019-22 is above zero. One E-mini with these stops needs an account
  far above the $25,000 the engine sizes for; on micros the model loses in both periods.
- The change from v0.1 to v0.2 comes almost entirely from S11 once it may trade against the daily bias: against
  the bias +1.68 R (17 trades) in 2019-22 and +0.81 R (29) in 2010-13; with the bias -0.82 R (10) and -1.22 R (12).
  That is a purge of a pool on the bias side followed by a reversal. Forty-six trades found after the fact is a
  lead to test on unseen data, not a result.

## 7. Where this leaves the model

1. The engine is sound, and the first run's poor score was not a fault.
2. As built (5 of his 14 setups, our numbers for every term he judges by eye), the model does not make money on
   2019-22 or 2010-13 before costs with the layers off, and is at zero with them on.
3. His calendar and regime layers do real work as filters. They cut losses; they do not make the entries profitable.
4. The entries are the weak part: a return into a 1-minute gap with a stop behind candle one reaches its first
   target about as often as a coin flip would at that distance.
5. Not yet done: the other nine setups (S19, S12, S22, S6, S21, S23, S18, S9, S15); the fidelity check on his 2026
   example days (entries only, decisions item 25h; the coordinator's call because it touches sealed dates); any look
   at unseen data. Nothing here earns a look at sealed years.

Scored runs in this thread: 9 (ledger rows 2 to 10). The first row is the earlier thread's.

## 8. Written before the fuller model is run (v0.3, all fourteen setups)

2026-12-05, new thread ("Add the missing engine setups"). The nine setups of section 7 item 5 are built; their
rules and every number of ours are in ENGINE.md, "The nine setups added in v0.3". 22 synthetic-bar tests pass, and
the changed engine reproduces all ten stored runs trade for trade. No bar of market data has been through any of
the nine. The coordinator ruled: no fidelity check on his 2026 example days (2023-26 stays sealed), and every
scored run joins the shared count.

Runs on 2019-22, in this order, each a ledger row:
1. Study v0.3: all fourteen setups, every context gate logged only. The input to the loss review.
2. Strict v0.3: v0.2's gates (L04 side, L03 calendar, L01 January logged only).
3. Strict v0.3s: every gate enforced, the model as MODEL.md stacks it.

Judged as before: mean R a trade before costs and after Schwab costs (E-mini and micro rows), day-clustered t over
every session, by setup. No pass or fail is declared from choose years.

Loss review on the 2019-22 study run, by Mase's method (what the losers share, then a layer, then the whole model
again; nothing tested in isolation): every gate, every setup, the adds, the clock, the side, the day tags. Each cut
is its trades against the rest, R before costs, day-clustered t. The cuts with |t| of 2 or more are written down in
section 9 before 2010-13 is run with the new setups.

Known in advance: S15 needs 250 sessions of history, so it cannot trade in 2019 or before late 2011. An add counts
as a trade of its own, so a day with adds carries more than one unit of risk.

## 9. Written after 2019-22 and before 2010-13: how v0.4 will be chosen

The rule is section 4's, unchanged:
1. A cut from the 2019-22 review becomes a rule change only if its difference has the same sign in 2010-13, the
   pooled day-clustered |t| over both periods is 2 or more, and the change can be said in the lectures' own words.
   For a setup that means: set aside, as he sets aside what is not working "for now".
2. A gate that points the wrong way in both periods becomes logged-only.
3. No number in `Config` is re-tuned.
4. v0.4 is then run strict on both periods. That score is in-sample and is not a claim.
5. Only if strict v0.4 is above zero in each period alone, before costs and after E-mini costs, is the coordinator
   asked which unseen data a pre-registered model may use. Otherwise the answer is that the fuller model shows no edge.

### 9a. The 2019-22 runs of v0.3 (ledger rows 11 to 13)

| Run | Trades | Winners | R before costs (t) | R, E-mini (t) | R, micro (t) | R, micro at NQ 25,000 |
|---|---|---|---|---|---|---|
| Study v0.3 (context layers logged only) | 1,341 | 17% | -0.19 (-2.9) | -0.24 (-3.7) | -0.59 (-8.8) | -0.36 |
| Strict v0.3 (v0.2's gates) | 119 | 25% | +0.12 (+0.5) | +0.06 (+0.3) | -0.26 (-1.2) | -0.05 |
| Strict v0.3s (every gate enforced) | 89 | 20% | -0.24 (-1.3) | -0.30 (-1.6) | -0.62 (-3.0) | -0.40 |

By setup, study run, R before costs (trades): S1 +0.04 (161), S11 -0.08 (235), S4 -0.07 (74), S5 -0.40 (318), S20 -0.53
(171); new: S12 -0.02 (93), S21 -0.07 (46), S6 +0.01 (37), S18 -0.18 (35), S23 -1.05 (23), S19 -0.31 (14), S22 +2.61
(6, one trade of +18.4 R), S15 -0.10 (5), S9 adds +0.07 (123).

S23 lost on all 23 trades, 17 of them on the bar it was filled. The cause is our stop, one tick beyond a 1-minute
gap, 1.5 to 6 points in these years. His stop on 20 Aug was about 17 points beyond the gap. That reading of "stop
over it" was fixed before the run, so it stays, and S23 as built goes through the rule below like any other cut.

### 9b. The cuts the rule is applied to (fixed before 2010-13 is run with the new setups)

78 cuts were tried on the 2019-22 study run, so about four |t| of 2 or more are expected by chance. Eleven have it.

Did worse than the rest: setup S23 (t -11.1), setup S20 (-2.8), bank holiday (-2.8), March (-2.7), Thursday (-2.2),
setup S5 (-2.2), entered 09:30 to 09:59 (-2.1).
Did better than the rest: shorts (+2.5), the lowest third by displacement (+2.4), the second or later trade of the
day (+2.1), 2021 (+2.1).

Which of these can be said in the lectures' own words, and so can become a rule if 2010-13 agrees (rule 1):
- S23, S20 or S5 set aside.
- No entry in the first half hour after the bell: "its first 30 minutes raid the near pools on both sides, then the
  real move starts" (R5.8), and the next start after a poor pre-market is 10:00 (R5.9).
- Bank holidays are already out (L03).
March, Thursday, the side, the year, the displacement third and the trade's number in the day are not his rules and
cannot become ours from two periods of choose years. They are reported, not acted on.

Gates (rule 2). In 2019-22 the failing trades did better than the rest for L04 side (+1.9), L01 January (+1.3),
L16d (+0.8), L04 bias (+0.7), L13 calendar (+0.4), L13 done (+0.2) and L03 calendar (+0.1). Each that also points
the wrong way in 2010-13 becomes logged-only in v0.4. As in section 6, a second form, v0.4b, keeps enforced every
gate he states whose pooled t the wrong way is under 2.

Runs on 2010-13, same code and numbers: study v0.3, strict v0.3, strict v0.3s. Then strict v0.4 and v0.4b on both
periods.

## 10. 2010-13 with all fourteen setups, and v0.4 by the rule of section 9

| Run | Years | Trades | Winners | R before costs (t) | R, E-mini (t) | R, micro at NQ 25,000 (t) |
|---|---|---|---|---|---|---|
| Study v0.3 | 2010-13 | 1,243 | 18% | -0.32 (-4.6) | -0.59 (-8.3) | -0.53 (-7.4) |
| Strict v0.3 | 2010-13 | 183 | 21% | -0.07 (-0.4) | -0.35 (-1.8) | -0.28 (-1.5) |
| Strict v0.3s | 2010-13 | 130 | 20% | -0.18 (-1.2) | -0.45 (-2.7) | -0.39 (-2.4) |

By setup, study run, R before costs (trades), 2019-22 then 2010-13:

| Setup | 2019-22 | 2010-13 | Setup | 2019-22 | 2010-13 |
|---|---|---|---|---|---|
| S1 | +0.04 (161) | -0.52 (136) | S12 lunch macro | -0.02 (93) | +0.05 (78) |
| S4 | -0.07 (74) | -0.06 (91) | S6 first hour's range | +0.01 (37) | +0.56 (43) |
| S5 | -0.40 (318) | -0.34 (227) | S21 daily array | -0.07 (46) | -0.61 (66) |
| S11 | -0.08 (235) | -0.47 (198) | S18 last hour | -0.18 (35) | -0.34 (39) |
| S20 | -0.53 (171) | -0.32 (134) | S23 macro trap | -1.05 (23) | -0.86 (37) |
| S9 adds | +0.07 (123) | -0.23 (163) | S19 release morning | -0.31 (14) | -0.23 (15) |
| S15 old high | -0.10 (5) | -0.01 (9) | S22 Monday week gap | +2.61 (6) | -1.31 (7) |

Only S6 is above zero in both periods (+0.01 and +0.56 on 80 trades; pooled t +2.4 against the rest, one of 74
cuts checked across both periods, so it is a lead and not a result). S12 is at zero in both. Every other setup is
below zero in at least one period.

The frozen cuts of 9b on 2010-13 (`runs/model2026/pooled_cuts_v03.csv`; pooled t with each period's mean removed):

| Cut | 2019-22: in the cut / the rest | 2010-13: in the cut / the rest | Same sign | Pooled t | Rule 1 |
|---|---|---|---|---|---|
| Setup S23 | -1.05 / -0.17 | -0.86 / -0.30 | yes | -2.1 | set aside |
| Setup S20 | -0.53 / -0.14 | -0.32 / -0.32 | no difference | -1.9 | stays |
| Entered 09:30 to 09:59 | -0.31 / -0.02 | -0.35 / -0.29 | yes | -1.8 | stays |
| Setup S5 | -0.40 / -0.12 | -0.34 / -0.31 | yes | -1.7 | stays |
| Bank holiday | -0.60 / -0.17 | -0.53 / -0.31 | yes | -2.2 | already out (L03) |
| Thursday | -0.42 / -0.13 | -0.16 / -0.36 | no | -0.5 | not his rule |
| Shorts | -0.01 / -0.34 | -0.36 / -0.28 | no | +1.5 | not his rule |
| Second or later trade of the day | -0.06 / -0.30 | -0.04 / -0.61 | yes | +4.6 | see below |

The calendar layers hold again on the wider model: Holy Week (pooled t -2.9), the eve of a big release (-2.3) and
his poor-calendar days as a set, L16a (-2.1). The second-or-later cut is the adds: an add exists only once the
first entry is working, so it starts from a better place. Among first entries the order in the day shows nothing
(first -0.19, later -0.25 in 2019-22; -0.40 and -0.24 in 2010-13).

Gates, rule 2 (failing trades against the rest, 2019-22 then 2010-13):
- L04 side: +0.30 and +0.14 better, the wrong way in both (pooled t +1.95). Logged only.
- L04 bias: +0.13 and +0.02, the wrong way in both. Logged only.
- L03 calendar: +0.02 and +0.14, the wrong way in both. Logged only.
- L01 January: better in 2019-22, slightly worse in 2010-13. No longer the wrong way in both, so it is enforced again.
- L16d (the pyramid rule): the table of 9a compared adds past the equilibrium with every other trade, which is the
  wrong yardstick for a gate that scores only adds. Among adds: 0.00 against +0.10 in 2019-22 (the right way) and
  +0.11 against -0.37 in 2010-13 (the wrong way). Not the wrong way in both, so it stays enforced. This corrects the
  line in 9b.
- L13 calendar, L13 done, L01 regime, L16a, L16b, L16e, L06: not the wrong way in both. Enforced.

v0.4 (`model_config("v0.4")`): S23 as built set aside; L04 side, L04 bias and L03 calendar logged only; every other
gate enforced; no number changed. v0.4b: S23 set aside and every gate enforced, because no stated gate has a pooled
t of 2 or more the wrong way (L04 side is at 1.95).

S23 is set aside as built, not as taught: 40 of its 60 trades were stopped on the bar they filled, behind a stop of
half a point to 11.5 points. A stop where he put his, well above the array, is a different rule and would need unseen data.

## 11. v0.4 strict on both periods, and what the losing trades share

In-sample: v0.4's rules were chosen on these years.

| Run | Years | Trades | Winners | R before costs (t) | R, E-mini (t) | R, micro | R, micro at NQ 25,000 (t) |
|---|---|---|---|---|---|---|---|
| Strict v0.4 | 2019-22 | 137 | 24% | +0.00 (0.0) | -0.05 (-0.3) | -0.38 | -0.17 (-0.9) |
| Strict v0.4b (every gate) | 2019-22 | 88 | 20% | -0.23 (-1.2) | -0.28 (-1.5) | -0.59 | -0.39 (-2.0) |
| Strict v0.4 | 2010-13 | 201 | 23% | -0.03 (-0.2) | -0.30 (-1.6) | -1.98 | -0.24 (-1.3) |
| Strict v0.4b (every gate) | 2010-13 | 128 | 20% | -0.16 (-1.0) | -0.42 (-2.5) | -2.01 | -0.36 (-2.2) |

In dollars at $1,000 risked a trade, strict v0.4: 2019-22 -$7,300 after E-mini costs (worst drawdown $33,400) and
-$52,700 after micro costs (drawdown $71,200); 2010-13 -$60,400 after E-mini costs (drawdown $65,400).

By rule 5 of section 9 the answer is: the fuller model shows no edge. With all fourteen setups it is at zero before
costs under the chosen gates, below zero with every gate enforced, and below zero after Schwab costs in both
periods on either contract. It does not earn a look at unseen data. Strict v0.4's five best trades add up to +40 R
in 2019-22 and +45 R in 2010-13 against totals of 0 and -6 R.

What the losing trades share, in both periods and in both the study and the strict runs:
- They are stop-outs that come at once. About half of all stop-outs are within two minutes of the fill and a fifth
  to a quarter are on the fill bar. The stop behind candle one is a few points, inside the noise of the minute.
- They were often right first. 22% to 30% of stop-outs had been ahead by the size of the stop or more, and 9% to
  15% by twice it, before coming back (counted on the bars before the one that stopped them). The first target is a median four stops away, and the engine moves nothing
  until that target trades. His own management does: a partial after a fast run (R11.8), the stop moved on closes
  one step at a time (R10.18), trailing on structure (R12.3). That layer, L12 beyond the first stop, is the part of
  the model the series withholds (section 7b of the outline) and the engine has not built.
- Winners are rare and large: 17% to 25% of trades, about +3 R to +3.5 R each. The result rests on a few trades.
- The calendar marks the worse days (section 10). The setup, the clock, the side and the level gates do not
  separate losers from winners in both periods.
- Costs: on an E-mini 0.05 R a trade in 2019-22; on micros 0.4 R. In 2010-13 a micro round trip cost more than the stop.

Leads, not results (each found after the fact on these years, each needs unseen data):
- S11 against the daily bias: +0.13 R (132 trades) and -0.20 R (114) in the study runs against -0.34 R (103) and
  -0.87 R (80) with it. The same lead as section 6, on mostly the same trades.
- S6, the first hour's range: +0.01 R (37) and +0.56 R (43). Its five best trades carry it.
- A management layer in his words (the second bullet above). It would be built and written down first, then run
  whole, as a v0.5.

Scored runs in this thread: 10 (ledger rows 11 to 20), which join the shared count.

## 12. Where this leaves the model

1. All fourteen of his [H] setups are built and tested whole on both choose periods.
2. No version makes money after costs in either period. The best, strict v0.4, is at zero before costs.
3. His calendar and regime layers still do real work as filters. His entries, as we read them onto 1-minute bars,
   do not reach their targets more often than chance at that distance.
4. What is left untested is what he does after the entry. That is where the losing trades point.
5. Nothing here opens 2014-18 or 2023 on, and nothing here asks to.

## 13. Written before v0.5 is run (the management layer)

2026-12-05, new thread ("Add trade management to the engine"). The coordinator chose to go on to v0.5: section 12
item 4, what he does after the entry. The rules and every number are in ENGINE.md, "The management layer added in
v0.5": an early partial (R11.8), the stop to cost on the first close through a short-term high or low (R10.18), the
stop behind the start of each later leg (R12.3, R12.5), and the stop to cost after any partial (R12.2). They were
written and committed before a bar of market data went through the layer. With the layer off the engine must
reproduce all twenty stored runs before anything new is run.

Nothing here is out of sample. Both periods are choose years, v0.4 was chosen on them, and the layer was built
because of what section 11 found in them (22% to 30% of stop-outs had been ahead by one stop first).

Runs, each a ledger row, on 2019-22 and then on 2010-13:
1. Study v0.4: v0.4's setups, context gates logged only, the layer off. The baseline for run 2. It has not been run
   before (the v0.3 study runs include S23).
2. Study v0.5: the same with the layer on. The large sample.
3. Strict v0.5: v0.4's gates with the layer on.
4. Strict v0.5b: every gate enforced, with the layer on.

Judged:
- As before: mean R a trade before costs and after Schwab costs (E-mini, micro, micro at NQ 25,000), with a
  day-clustered t over every session.
- What the layer itself does: each session's R with the layer minus the same session's R without it, and the t of
  that difference over every session (study v0.5 against study v0.4; strict v0.5 against the stored strict v0.4;
  v0.5b against v0.4b). `runs/model2026/layer_effect.py`.
- The rule of section 9 item 5, unchanged: only if strict v0.5 is above zero in each period alone, before costs and
  after E-mini costs, is the coordinator asked which unseen data a pre-registered model may use. Otherwise the
  answer is "no edge shown" and the engine lane stops there (the coordinator's instruction for this thread).
- No number of the layer is changed after these runs, whatever they show.

Known in advance:
- On 1-minute bars the stop is taken before a target inside one bar. A stop moved closer is hit more often under
  that rule than it would be on a tape, so the layer will add small exits and cut some winners short. The question
  is whether what it saves on the trades that came back is more than that.
- Fewer stop-outs at the first stop means the after-stop rule (L16e) and the count of failed arrays (R13.14) trip
  less often, so v0.5 can take trades v0.4 did not. The session-by-session difference includes those.
- The early partial needs the trade halfway to its first target, a median two stops away. Section 11 counted 9% to
  15% of stop-outs that far ahead. The first step of the stop needs only a close through a short-term high or low
  beyond the entry.

## 14. v0.5 on both periods (ledger rows 21 to 28)

In-sample, as section 13 says. The layer's rules were committed (f638c3d) before the first run, and with the layer
off the engine reproduced all twenty stored runs trade for trade. 15 synthetic tests cover the layer (49 in all).

| Run | Years | Trades | Winners | R before costs (t) | R, E-mini (t) | R, micro | R, micro at NQ 25,000 (t) |
|---|---|---|---|---|---|---|---|
| Study v0.4 (layer off) | 2019-22 | 1,319 | 17% | -0.17 (-2.6) | -0.23 (-3.4) | -0.57 | -0.34 (-5.1) |
| Study v0.5 | 2019-22 | 1,265 | 36% | -0.16 (-3.5) | -0.22 (-4.7) | -0.56 | -0.33 (-7.1) |
| Strict v0.5 | 2019-22 | 139 | 36% | +0.04 (+0.3) | -0.01 (-0.1) | -0.34 | -0.12 (-0.8) |
| Strict v0.5b (every gate) | 2019-22 | 90 | 33% | -0.12 (-0.7) | -0.17 (-0.9) | -0.48 | -0.27 (-1.5) |
| Study v0.4 (layer off) | 2010-13 | 1,206 | 18% | -0.30 (-4.3) | -0.56 (-7.9) | -2.17 | -0.50 (-7.1) |
| Study v0.5 | 2010-13 | 1,139 | 31% | -0.28 (-5.4) | -0.55 (-10.0) | -2.19 | -0.48 (-9.0) |
| Strict v0.5 | 2010-13 | 197 | 37% | -0.21 (-2.0) | -0.49 (-4.2) | -2.19 | -0.43 (-3.7) |
| Strict v0.5b (every gate) | 2010-13 | 122 | 34% | -0.28 (-2.5) | -0.54 (-4.3) | -2.17 | -0.49 (-4.0) |

In dollars at $1,000 risked a trade, strict v0.5: 2019-22 +$6,100 before costs, -$1,400 after E-mini costs (worst
drawdown $17,300) and -$47,500 after micro costs (drawdown $54,500); 2010-13 -$41,700 before costs and -$96,000
after E-mini costs (drawdown $96,000).

By the rule of section 13 the answer is: no edge shown. Strict v0.5 is below zero in 2010-13 before costs (t -2.0)
and below zero after E-mini costs in both periods. It does not earn a look at unseen data, and the engine lane
stops here. No number of the layer is changed.

The layer's own effect, session by session (`runs/model2026/layer_effect_v05.csv`):

| Pair | Years | Total R before costs, layer off to on | t of the daily difference |
|---|---|---|---|
| Study v0.4 to v0.5 | 2019-22 | -227 to -203 | +0.4 |
| Strict v0.4 to v0.5 | 2019-22 | +0.1 to +6.1 | +0.5 |
| Strict v0.4b to v0.5b | 2019-22 | -20.4 to -10.4 | +0.9 |
| Study v0.4 to v0.5 | 2010-13 | -365 to -319 | +0.8 |
| Strict v0.4 to v0.5 | 2010-13 | -5.7 to -41.7 | -1.4 |
| Strict v0.4b to v0.5b | 2010-13 | -20.9 to -34.4 | -0.9 |

No pair is distinguishable from zero, and the strict pairs point opposite ways in the two periods.

What the layer did, in both periods:
- It did what his words say. Exits at the first stop fell from 71% to 74% of trades to 59% (study runs), winners
  rose from 17% and 18% to 36% and 31%, and a stop-out after the stop had moved paid +0.7 R on average (336 and 292
  trades). Of the first-stop exits that remain, 18% and 14% had been ahead by one stop (32% and 27% before) and 4%
  and 3% by two (15% and 13%). The trades section 11 pointed at were saved.
- It paid for that out of the winners. Trades of +3 R or more fell from 99 to 63 in 2019-22 (their total from
  +623 R to +345 R) and from 79 to 54 in 2010-13 (+486 R to +267 R); the average winner fell from about +3.3 R to
  +1.4 R. A stop at cost, or behind the start of the last leg, is taken by an ordinary pullback on a 1-minute chart
  before the target is reached.
- The two cancel: +24 R on 1,300 trades in 2019-22 and +45 R in 2010-13 in the study runs.
- It cannot reach the trades that lose at once. Of the first-stop exits that remain, 62% to 65% come within two
  minutes of the fill and about a quarter on the fill bar. That is the entry and the stop behind candle one, not
  management.
- Drawdown after E-mini costs is smaller with the layer in 2019-22 ($17,300 against $33,400 at $1,000 risk) and
  larger in 2010-13 ($96,000 against $65,400).
- Adds: far fewer are taken (52 and 72 against 123 and 162), because the position is often out at cost before a
  new gap forms.
- By setup with the layer on, study runs, R before costs (trades), 2019-22 then 2010-13: S1 -0.04 (161), -0.51
  (136); S4 -0.26 (74), -0.13 (93); S5 -0.28 (318), -0.21 (228); S11 -0.02 (242), -0.40 (212); S20 -0.43 (177),
  -0.40 (135); S12 -0.07 (96), -0.30 (80); S6 -0.02 (38), +0.40 (46); S21 +0.16 (47), -0.45 (66); S18 +0.02 (35),
  -0.35 (40); S19 -0.30 (14), -0.29 (15); S22 +2.46 (6), -0.20 (7); S15 -0.26 (5), 0.00 (9); S9 adds -0.32 (52),
  +0.09 (72). No setup is above zero in both periods.

Scored runs in this thread: 8 (ledger rows 21 to 28), which join the shared count.

## 15. Where this leaves the model

1. All fourteen of his [H] setups and his three [H] management rules (the partial after a fast run, the stop moved
   on closes, the structure trail) are built and tested whole on both choose periods. 28 scored runs.
2. No version makes money after costs in either period. Management changes the shape of the result (more small
   wins, fewer full stop-outs, fewer large wins) and not the total.
3. The loss sits where section 11 put it: the entry, and a stop behind candle one on a 1-minute chart. Most
   stop-outs come within two minutes, before anything can be managed.
4. The engine lane stops here with "no edge shown" (the coordinator's instruction for this thread). Nothing is
   re-tuned. The leads of section 11 (S11 against the daily bias; S6) are still leads found after the fact; the
   layer did not strengthen them, and S6 is no longer above zero in both periods.
5. What is left of L12 he judges by eye or withholds (R12.10, R12.11, R12.13, R12.23, R12.24, R12.26, R12.31).
6. Nothing here opens 2014-18 or 2023 on, and nothing here asks to.

