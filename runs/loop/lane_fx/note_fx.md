# FX lane notes

## Cycle F1 (DF1, under D72): the dollar's reversal around the Tokyo, ECB and London fixes, 7 FX pairs: nothing

ICT-concept rule (ICT's session times plus a pre-registered mechanical direction rule, the coordinator's D72 of
2026-12-03 05:54 UTC; the coordinator asked at 06:17 UTC for rules with a stronger prior), not an ICT model, no
fidelity count. Pre-registered at 972afe4, reviewer part 7 said go at 06:45 UTC, scored once. Table `fx_fixrev`
(`fx_fixrev.py`), batch `f01_fixrev.json`. Source of the direction rule: Krohn, Mueller and Whelan, "Foreign Exchange
Fixings and Returns Around the Clock", Journal of Finance 2024.
Four trades a pair-session 2019-22: long the dollar 18:00 to the Tokyo fix, short from it to the European open, long
from the European open to the ECB fix, short from the London fix to 16:30. Stop 0.382 of the 20-session mean daily
range (median 0.276% of price), no target. Session-date clusters (1,041). $ at $1k risk a trade.

| row | trades | net R | t | gross R (t) | coin flip net | t vs coin | pairs + | years + | 2x costs | $ at $1k | daily DD |
|---|---|---|---|---|---|---|---|---|---|---|---|
| PRIMARY all four windows (FX0001) | 28,937 | -0.021 | -2.80 | +0.015 (1.94) | -0.036 | +1.67 | 1/7 | 0/4 | -0.057 | -$609k | $653k |
| placebo: ECB fix to London fix, long the dollar (FX0002) | 7,256 | -0.018 | -0.91 | +0.017 (0.87) | -0.045 | +1.07 | 2/7 | 1/4 | -0.054 | -$132k | $219k |
| Tokyo fix, both windows (FX0003) | 14,530 | -0.013 | -1.71 | +0.022 (2.89) | -0.025 | +1.17 | 3/7 | 1/4 | -0.049 | -$192k | $247k |
| Europe fixes, both windows (FX0004) | 14,407 | -0.029 | -2.28 | +0.007 (0.53) | -0.048 | +1.24 | 1/7 | 0/4 | -0.065 | -$416k | $458k |

By window, before costs / after: pre-Tokyo +0.022 / -0.014, post-Tokyo +0.023 / -0.013, pre-ECB +0.021 / -0.014,
post-London -0.008 / -0.044. Costs are about 0.036 R a trade.

Verdict (primary): NOTHING. None of the seven conditions is met. The middle class ("there before costs, not tradeable")
does not apply either: before costs the primary is +0.015 R at t 1.94 (under 2.0) and beats the coin flip at t 1.67
(under 2.0). So no limit-order follow-up is opened by this result. The net t of -2.80 is the costs, not a reverse
edge: the mirror would be -0.015 R before costs and about -0.05 R after.
Read: three of the four windows keep the paper's sign at about +0.022 R before costs (roughly 0.6 basis points a
window, a third of the 1999-2019 average), and the Tokyo pair alone is at t 2.89 before costs; the post-London window
has lost its sign in 2019-22. The placebo window is the same size as the real ones before costs, so even the
before-cost figure is not clearly the fix effect on this data. At a round trip of 0.8 to 1.5 basis points it loses
every year. Not tradeable; the fix windows on the 7 pairs are tried and bind both lanes.
Disclosure: the coin-flip rows of the primary are -0.001 R before costs (t -0.15). Gross R is on bid bars at market.
The window tests (entry at most 5 minutes late, exit at most 5 minutes early, bars in half the minutes) and the
usable-session median are known only after the window. Pair-windows dropped by them, of about 7,280 each: pre-Tokyo
24, post-Tokyo 20, pre-ECB 35, placebo 31, post-London 132 (104 of them because the last bar is more than 5 minutes
before 16:30: early closes around holidays, which is why that window has fewer rows). No slicing was done. No 2016-18
read. The 18:00 start and 16:30 end differ from the paper's 17:00 and were fixed before the score.
Counts at the score: ledger N 1,409, main runner's off-ledger rows 15, this lane 0 -> 4: 1,428 tried, bar 4.13.
D72 rules tried +4. Looks 3 of 5; 2023-26 untouched.

## What F2 starts from
- Tried on these markets (both lanes): Asian-range raid fade and fixed-time forms, weekly draw, continuation base,
  yesterday's-range side rules, 12 / 6 / 3-month trend sign, the fix windows above.
- Costs of 0.03 to 0.04 R a trade rule out anything that trades every window of every day for under a basis point.
  The next rule should trade less often for more: for example gold's overnight-against-London-hours drift (one trade
  a day; Blose, Gondhalekar, Kort 2018) or a rule conditioned on a large prior move.

## Cycle F2 (DF2): gold's overnight drift. PRE-REGISTERED, NEVER SCORED, dropped on the reviewer's advice

Pre-registered at 73d1c2e (`fx_goldnight.py`, batch `f02_goldnight.json`, track D72). No mean and no sign of any real
row was seen: only counts, spreads and the coin-flip gate. It adds 0 to the shared count, which stays 1,428.
Why dropped (reviewer part 7, 2026-12-03 06:50 UTC, and my own power line): one trade a day on gold has a standard
error of 2.06 basis points over 2019-22; the published size is about 4 bp a night, about 2 bp after a 1 bp round trip
and 1 bp a night of financing, so the expected result was t about 0.9 and the chance of t 2 about 15%. "Nothing" would
not have shown the drift is absent and a pass would more likely have been luck. It does not qualify as a confirmatory
rule under the coordinator's D80 (80% power needed). The code and batch stay in the repo unscored; scoring it later
needs the coordinator to overrule and the reviewer to review the builder first.

## Rule for every later cycle on this lane (reviewer part 7)
Write the power line BEFORE building: published effect net of our costs, over the standard error the data can give.
Build only at about 50% power or more for a D72 row, 80% for a confirmatory one. Ideas that pool many independent
bets (all 11 markets, or many trades a day) are the ones that can clear it; F1 shows the other side of that: trading
every window pays 0.036 R of costs a trade, which a sub-basis-point effect cannot carry.
