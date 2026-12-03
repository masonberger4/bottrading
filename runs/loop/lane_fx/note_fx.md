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

## Cycle F3: POWER SCREEN before any builder (2026-12-03, `fx_power3.py`, `results/f03_power.csv`). Nothing built, nothing scored

No mean and no sign of any rule was computed: only trade counts 2019-22, the root-mean-square size of each window's
return, our round-trip costs, and coin-flip sides to cluster by date. "se common" is the worst case for cross-market
correlation (one flip a date, applied as long or short the dollar to all 11). Need 50% = 2 se, need 80% = 2.84 se, net.

| candidate | trades | rms bp | cost bp | se indep / common bp | need 50% / 80% net bp | published gross bp | published net bp | power |
|---|---|---|---|---|---|---|---|---|
| 1 intraday momentum, 7 FX pairs | 7,257 | 6.0 | 1.0 | 0.07 / 0.14 | 0.28 / 0.39 | 0.36 | -0.63 | 0% |
| 1 intraday momentum, gold silver oil | 3,965 | 24.7 | 2.5 | 0.42 / 0.55 | 1.10 / 1.56 | 1.72 | -0.78 | 0% |
| 1 intraday momentum, gold only | 1,001 | 12.5 | 1.0 | 0.40 | 0.79 / 1.12 | 1.72 | +0.72 | 43% (optimistic, see below) |
| 1 intraday momentum, all 11 | 11,222 | 15.5 | 1.5 | 0.14 / 0.24 | 0.47 / 0.67 | 0.84 | -0.68 | 0% |
| 2 next day after a daily move over 0.75 mean daily ranges, all 11 | 2,562 | 187 | 1.5 | 3.9 / 5.3 | 10.6 / 15.0 | none found | | not computable |
| 2 same, over 1.0 mean daily ranges | 1,361 | 203 | 1.5 | 5.9 / 6.9 | 13.9 / 19.7 | none found | | not computable |
| 3 oil, inventory half hour Wed 10:30-10:59 | 414 | 98 | 2.75 | 5.2 / 6.2 | 12.4 / 17.6 | none usable | | not computable |
| 3 oil, inventory day Wed 10:30-14:29 | 414 | 161 | 2.75 | 8.9 / 11.0 | 22.0 / 31.2 | none usable | | not computable |
| 4 gold / silver ratio, one position a day | 1,030 | 134 | 4.5 | 4.2 | 8.3 / 11.8 | none found | | needs net Sharpe 1.0 (50%), 1.4 (80%) |

Published sizes: Baltussen, Da, Lammers and Martens, "Hedging demand and market intraday momentum", Journal of
Financial Economics 2021, table 6, 1974-2020, BEFORE costs: currency futures 0.85 to 0.93% a year (0.36 bp a trade,
Sharpe 0.9), commodity futures 4.34% a year (1.72 bp a trade, Sharpe 1.4 for the 1/N portfolio). In 2000-2020 the
currency coefficient is not significant (t 1.45). The paper says outright that it does not consider transaction costs.

Read:
1. Intraday momentum fails on costs, not on counts: the published move is 0.36 bp a trade on currencies against a 0.8
   to 1.5 bp round trip, and 1.72 bp on commodities against 2.5 to 3.5 bp on silver and oil. Gold alone is the only
   line near 50% (43%), and that figure is optimistic twice over: it gives gold the commodity-average size although
   gold's last half hour is half as volatile as the average commodity's (at the same size relative to volatility gold
   would earn about 0.6 bp, under its 1.0 bp cost), and picking the one market with the lowest cost is a carve-out.
   Not built.
2. Large-move rules need 10 to 14 bp a trade after costs. No published sign: Caporale, Gil-Alana and Plastun (2014 /
   2017) find the next-day counter-move NOT profitable in FX, gold and oil, and report an "inertia" (continuation)
   effect instead, with no size I could convert. Not built.
3. Oil inventory windows need 12 bp in the half hour or 22 bp over the day. The release calendar is NOT in
   data/mentorship/macro_risk_dates.csv (it has NFP, CPI, FOMC, GDP, retail sales, PCE, JOLTS, PPI). The one paper with
   a candle-only sign (Wen, Indriawan, Lien and Xu, Energy Journal 2023: on inventory days the third half hour predicts
   the last) could not be read here, and its quoted Sharpe ratios of 9 to 12 are before costs and not believable as a
   net size. Not built.
4. The gold / silver ratio needs a net Sharpe of 1.0 for 50% power; no published rule is near that after a 4.5 bp
   round trip. Not built.

Verdict: NO candidate clears the reviewer's 50% line. Shared count unchanged at the last figure the main runner gave.
The arithmetic behind every line is the same: four years give t = 2 x the net Sharpe ratio, so only a rule with a net
Sharpe near 1.0 has an even chance of reaching t 2 on 2019-22 (1.4 for 80%), and no published candle-only rule on
these 11 markets is near that after our costs. Two levers remain, both the coordinator's to decide:
(a) more years. HistData's free files go back to about 2001 for the FX pairs and about 2009-10 for gold, silver and oil.
    Choosing on 2005-15 plus 2019-22 (15 years; 2016-18 and 2023-26 stay sealed) halves every standard error above, so a
    net Sharpe of 0.5 gets 50% power. This changes Mase's "choose on 2019-22" rule for this lane, so it is not mine to take.
(b) D80's execution track: fewer, longer trades on an effect already measured before costs (F1's Tokyo-fix windows were
    +0.022 R at t 2.89 before costs), entered with resting limit orders so the spread is earned, not paid. HistData is
    bid-only 1-minute bars, so a fill model would be the whole test and the reviewer has to accept it first.

Added after the screen (2026-12-03 06:57 UTC):
- Power in the table is quoted at the upper ("common") standard error for every pooled line, never the kinder one
  (reviewer part 7). Gold alone is one market, so both bounds are the same there.
- Cycle 58 on the futures (loop part 19's ledger, H1311: the same published rule on ES / NQ / YM, 15:30-15:59): 2,905
  trades, net -0.054 R (t -1.86), before costs -0.031 R, about -0.6 bp before costs; 0/3 markets, 0/4 years. The rule
  failed before costs in the asset class where it is published strongest, which lowers the prior for candidate 1 again.
- D83 (coordinator, 06:56 UTC, under AUTONOMY): for the FX lane only, choose on 2005-15 plus 2019-22; 2016-18 and
  2023-26 stay sealed, looks unchanged. `fx_data_long.py` downloads HistData 2005-15 for the 11 markets into a separate
  folder (histdata_xmkt_2005_15); the 2016-22 tables are not rewritten. The screen is re-run on the longer period and
  goes to the reviewer before any builder.

## F3 screen on the longer choosing period (D83: 2005-15 plus 2019-22), `fx_power3.py --long`, `results/f03_power_long.csv`

Still no mean and no sign of any rule. D83 was confirmed to the reviewer by the coordinator directly (06:59 UTC) with
three requirements that bind every batch using 2005-15: (1) clock and bar counts per market and year before any
builder; (2) period costs for 2005-15, fixed before any score; (3) one pooled primary that must also be positive in
each period on its own. Builders must refuse sealed bars on load: `fx_data_long.load_choose` asserts that no bar dated
2016-18 or 2023 on is returned.

Data (`fx_data_long.py`; folder /mnt/project-files/mentorship/data/histdata_xmkt_2005_15, 11 files, 430 MB, not on
GitHub; the 2016-22 tables are untouched): 103 of 121 year-files exist. FX pairs from January 2005 (NZDUSD from
August 2005), gold from March 2009, silver from May 2009, WTI and Brent from November 2010.
Bars a year: FX 235k to 372k (thinner 2005-07: USDCAD 235k to 247k, AUDUSD 264k to 280k, NZDUSD 244k to 266k; all
pairs 365k+ from 2012); gold 346k to 355k from 2010; silver 299k to 347k; WTI 308k to 334k; Brent 271k to 307k.
Clock: (a) the most volatile minute of the day is 08:30 or 10:00 New York (US releases) in winter AND in summer in
every year 2005-15 on EURUSD, USDJPY and USDCAD (gold: 08:20 / 08:30, the COMEX open and releases; WTI: 09:00, 14:28
and 10:30), so the stamps are New York local time with daylight saving, as in 2016-22. (b) Friday's last bar is 16:59
in both seasons from mid-2007 on; in 2005 to mid-2007 the FX files stop at about 16:29 on Fridays (the feed ends half
an hour early; the 08:30 check shows the clock itself is right). Windows that end after 16:29 are short of Friday
bars before mid-2007.
Costs for 2005-15: ASSUMPTION `fx_data_long.COST_MULT_EARLY = 2.0`: every 2005-15 round trip costs twice
xmkt.COST_PCT (EURUSD 1.6 bp, gold 2.0 bp, WTI 5.0 bp). HistData is bid-only, so this cannot be measured here, and I
found no free published spread series for these years; it is a stated assumption for the reviewer to accept or raise.

| candidate | trades | rms bp | cost bp | se indep / high-correlation bp | need 50% / 80% net bp | published gross bp | published net bp | power |
|---|---|---|---|---|---|---|---|---|
| 1 intraday momentum, 7 FX pairs | 25,919 | 9.0 | 1.7 | 0.06 / 0.10 | 0.20 / 0.28 | 0.36 | -1.32 | 0% |
| 1 intraday momentum, gold silver oil | 9,874 | 21.8 | 3.9 | 0.22 / 0.30 | 0.60 / 0.86 | 1.72 | -2.22 | 0% |
| 1 intraday momentum, gold only | 2,703 | 13.4 | 1.6 | 0.26 | 0.52 / 0.73 | 1.72 | +0.09 | 5% |
| 2 next day after a daily move over 0.75 mean daily ranges, all 11 | 8,323 | 138 | 2.3 | 1.4 / 2.2 | 4.4 / 6.2 | none found | | not computable |
| 2 same, over 1.0 mean daily ranges | 4,385 | 148 | 2.3 | 2.3 / 3.0 | 5.9 / 8.4 | none found | | not computable |
| 3 oil, inventory half hour Wed 10:30-10:59 | 946 | 78 | 4.3 | 2.6 / 3.3 | 6.6 / 9.4 | none usable | | not computable |
| 3 oil, inventory day Wed 10:30-14:29 | 946 | 147 | 4.3 | 4.9 / 6.6 | 13.3 / 18.8 | none usable | | not computable |
| 4 gold / silver ratio, one position a day | 2,746 | 129 | 7.3 | 2.5 | 4.9 / 7.0 | none found | | needs net Sharpe 0.6 (50%), 0.86 (80%) |
| 5 local trading hours, EURUSD GBPUSD USDCHF, 02:00-08:00 | 11,662 | 38 | 1.5 | 0.36 / 0.49 | 0.98 / 1.39 | 3.33 | +1.83 | 96% (2005-15 alone 74%, 2019-22 alone 88%) |
| 5 same, 08:00-16:00 | 11,662 | 43 | 1.5 | 0.40 / 0.62 | 1.24 / 1.76 | 3.73 | +2.23 | 95% (2005-15 alone 73%, 2019-22 alone 80%) |

("high-correlation" is the scheme called "common" above: one flip a date applied as long or short the dollar to every
market. It is a high-correlation bound, not strictly the worst case: reviewer part 7.)

Read:
- Candidates 1 to 4: the longer period does not rescue them. Intraday momentum fails on costs at any sample length.
  The other three still have no published size to put against the smaller standard errors. None is built.
- Candidate 5 is new and is the only line that clears 50% (and 80%) at its published size: Breedon and Ranaldo,
  "Intraday patterns in FX returns and order flow" (SNB working paper 2011-4; Journal of Money, Credit and Banking
  2013), EBS data 1997 to June 2007, table 2. A currency falls in its own trading hours: EUR/USD -8.4% a year in the
  European session and +10.0% in the US session at mid quotes; GBP/USD -7.1% / +9.2%; USD/CHF +9.5% / -8.8% (all
  significant at 1%). After EBS bid-ask costs only EUR/USD stayed profitable (Sharpe 1.3 for the morning short, 0.9 for
  the afternoon long). Sessions from its table 1: Europe opens 02:00 New York, the US 08:00 to 16:00; the trade is
  short the European currency against the dollar 02:00-08:00 and long 08:00-16:00. Two trades a pair-day.
- HONEST OVERLAP, for the reviewer to rule on: F1's `pre_e` window (European open to the ECB fix, long the dollar,
  2019-22, all 7 pairs, with a stop) is nearly the 02:00-08:00 leg and scored +0.021 R before costs (about 0.6 bp),
  -0.014 R after. If the effect on these three pairs in 2019-22 is that size, the rule fails after costs and fails
  requirement 3; the power above is at the PUBLISHED size, as the reviewer's rule asks, and at a third of that size the
  power is under 1%. The 08:00-16:00 leg, the no-stop form and the three-pair set were not tried. Also 2005 to
  mid-2007 lies inside the paper's own sample.

### Reviewer part 7's ruling on candidate 5 (2026-12-03 07:09 UTC): RULED OUT, do not re-propose
- On 2019-22 the local-trading-hours rule is already read in substance by cycle F1's stored windows on the 7 pairs,
  and unfavourably: `pre_e` (long the dollar, European open to the ECB fix) +0.021 R before costs, -0.014 after;
  `e_l` (long the dollar, ECB fix to London fix) +0.017 R before costs, so the reverse leg after 08:00 starts negative;
  `post_l` (short the dollar, London fix to 16:30) -0.008 R before costs, -0.044 after. That is about a fifth of the
  published 3.3 bp on the first leg and the wrong sign on most of the second, against a 1.5 bp cost.
- So "positive in each period on its own" is already known to fail for 2019-22. The 96% / 95% power above is at the
  published size and is NOT an honest figure here: the published-size rule is for rules with no direct reading on our
  data. No pre-registration on the pooled periods, no D72 row, no confirmatory slot. A 2005-15-only test would be a
  replication inside and just after the paper's own sample with no period left to check it; advised against.
- Costs: 2x COST_PCT for 2005-15 is ACCEPTED as the base assumption; every 2005-15 result is also printed at 3x, and
  "positive at 3x in 2005-15" is part of any pass rule.
- General rule from this: before quoting published-size power, check every stored table for a window that already
  reads the candidate on 2019-22 and quote that figure beside it.

Standing after both screens: NO candidate qualifies on 2019-22 or on 2005-15 plus 2019-22. Lane registry 4 rows.
