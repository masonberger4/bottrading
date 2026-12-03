# Model review: OTE Pattern Recognition Series (20 videos, May-June 2020, 2.7 h)

Written 2026-12-03. Template: `docs/model_reviews/README.md`; method: `docs/extraction_method.md`. No backtests were run.

## How to read this

- Sources: captions in `data/ict_captions/PLVgHx4Z63paaRnabpBl38GoMkxF1FiXCF/` (all 20 read in full) and the per-video
  notes written for this review, `mentorship/notes_ote_prs/NN_<videoId>.md`.
- "V7 03:39" = volume 7, video time. Text in "double quotes" is ICT's spoken words from the auto-captions. Every quote
  here is also in the notes, and `scripts/caption_check.py quotes notes` finds all 155 note quotes in the captions.
  Caption mis-hearings are left as heard ("tradesman level" = retracement level).
- No chart frames were read (the frames are on the laptop). Every price is `[words only]`. Where ICT says "this low",
  "this high" or "this one", the exact candle is not known to us; those places are named in section 1.4.
- All times are New York. Step letters follow the template: a bias / draw, b day and time, c liquidity event,
  d displacement, e the array (here: the leg and its fib), f entry, g stop, h targets, i management.

## The one thing to take away

ICT's OTE in this series is not just a retracement to 62-79% of a swing. It is one fixed day-trade model:

1. the **previous day's high or low** is the level (the target ahead, or a level just run),
2. a **clear displacement leg** on the 5-minute chart points at or through that level,
3. price retraces to **62%** of that leg **between 08:30 and 11:00** and a resting limit is filled,
4. the stop goes a round 10 to 30 pips away, beyond the leg's origin,
5. the position is **scaled out beyond the leg's end**: at the half, one, one-and-a-half and two times projections of
   the leg, all out at two.

V1 25:55: "what makes this optimal okay is the fact that it's occurring at a key time of day"; without the time it is
"just Fibonacci trading". V1 42:24: "it's not the FIB that's creating it the logic is we've traded above the previous
day's high". V16 05:48 gives the whole model in one sentence (quoted in 1.1 step d).

The loop's three OTE cycles kept the retracement levels and dropped the other four parts, and they took all profit at
the leg's end, which in this series is at most the first small partial (section 3).

Caution on the evidence: the 20 examples are ICT's own after-the-fact picks, a different market most days (15 forex,
2 ES, 2 crude oil, 1 bond; V20 03:38: "not every single day is the market that you're following exclusively going to
make a really easy run"). All 22 trades shown reach at least one partial. The project's earlier finding was that ICT's
video examples look selected (calls: 78 video trades +$57.5k, 27 unselected X-post calls -$10.2k), so the series shows
what the pattern is, not how often it works.

---

## 1. The model, step by step

### 1.1 O1. New York session OTE on the previous day's range (the model he made for YouTube, V8 01:33)
Videos: V1 (all rules, 08:12-56:26); one example each in V2-V20. 5-minute chart (V1 15:29). Markets: AUDUSD (V1, V10,
V15), USDJPY (V2, V19), GBPUSD (V4, V7, V8, V14, V17), EURAUD (V9), USDCAD (V11, V13), EURUSD (V20), Mexican peso
futures (V12), ES (V3, V5), crude oil (V6, V16), 30-year bond (V18).

**a. Bias / draw.** The draw is always the previous day's high or low.
- V16 11:56: "you only have to determine if you're going to be looking for the previous day's high or previous day's
  low to be traded to and then you wait for this pattern". Same at V14 04:05.
- Bias is optional (V1 33:58): "many times you don't even need a bias you just wait for the chart to show you what
  it's done does it take out the previous day's high or the previous day's low at this time of day". V1 42:24: "it
  doesn't require bias if you blow out the previous day's high or blow up the previous day's low you still look for
  these general theories to pan out".
- When he does give a bias it comes from the daily chart, a different reason each time: a daily order block holding
  (V1 13:05), a daily OTE of a daily swing (V2 00:30, V3 00:53, V13 01:12, V18 00:30), what the week has done (V7
  00:52: "what's the mark have been doing all week it's been reaching for the previous day's low"), a retail pin bar
  to be run (V6 00:54), an unfilled daily gap as a magnet (V16 03:43), retail resistance / equal highs (V17 00:31,
  V19 00:21), an hourly breaker after a false run (V4 02:18).
- Monday (V8 00:32): "if we're trading on monday disregard sunday consider friday".

**b. Day and time.** Monday to Friday. The window is fixed (V1 28:20): "8:30 a.m. to 11 o'clock in the morning New
York time"; V1 34:40: "time is static this is always static it does not change".
- It is not the kill zone (V1 26:36): "it's not the New York kill zone it's the New York session".
- No pattern in the window, no trade (V1 26:57): "if it doesn't occur then you can't do anything with it". After
  11:00 (V1 33:18): "it can form but it's something other than what I'm teaching here".
- What must be inside the window is the fill. V15 00:56: an OTE that formed before 08:30 does not count, "we have to
  incorporate the elements of a time window", and that trade's fill is on the 08:30 candle. V16 07:16: the fill
  candle "it's inside of our time window it fits the criteria". Fills shown: 08:30 (V15), 10:25 (V19), a second leg
  whose low is at 10:55 (V2 04:43), a retrace at 11:00 that is "still time to take another trade" (V4 06:03).
- Why these times: 08:30 news (V1 31:31); 11:00 is about London close and the morning fading (V1 33:18).

**c. The liquidity event.** Two forms are shown, and ICT treats them as one model.
- Form A, the level is run first (V1 17:53, the order as he states it): "we want to see the market go up above it
  and then once it trades to the previous day's high if we're bullish we want to see does it create an optimal trade
  entry". Examples: V1, V6, V10, V11, V20, and V9 on the short side. V20 01:53: a run through the level is not the
  end, "many times it just is the very perfect setup".
- Form B, the level is still ahead and is the target (V2 03:20): "we're looking for a reason to get long to target
  this high". Examples: V2, V3, V4, V5, V12, V14, V15, V16, V17, V18. (V7, V8, V13, V19: not clear from words.)
- An earlier shallow poke through the level does not cancel the trade (V9 01:12): "This is what I refer to as a
  shallow run"; it "leaves unfinished business".
- One of two things happens at the level (V1 16:53): price "explodes and never gives you a chance to trade and
  that's just a missed opportunity", or it gyrates there until the window and gives the pattern.
- Optional confluence: the institutional level (00, 20, 50, 80) nearest the previous day's high, with 10 pips either
  side (V1 20:20-22:26); a swept big figure (V3 02:42, ES 2900); equal highs or lows at the level (V1, V8, V19).

**d. Displacement: the leg.** V16 05:48: "between 8:30 in the morning 11 o'clock in the morning we're looking for a
rally higher a sharp rally higher and then a pullback in to that down to the 62% retracement level that's the optimal
trade entry and it has to occur between 8:30 and 11:00 a.m. if it doesn't we don't do anything".
- Bullish (V1 32:35): "we want to use a short term low - the short term high so this range is the range prior to the
  formation of the New York session of 8:30". Bearish: a short-term high to a short-term low.
- The leg may be made before the window (V1: in London, after midnight) or early inside it (V16 07:16: "a price run
  here it clears a high and we trade back down into it").
- Which leg, when several exist (the judgment part):
  - V14 01:55: "a price swing that's very clear that has a clear indication that it's trying to drive lower"; V14
    04:25: "it's showing a displacement okay very clear obvious movement lower". Not the leg with "a lot of
    back-and-forth in price action", which is "a little muddy" (V14 02:17).
  - V13 02:14: "I use this one only because it has the direct displacement from this high starting going lower." A
    slightly higher wick high is passed over: "this one's where all the volume is", shown by "the bodies of the
    candle versus this wick".
  - V19 01:23: "I like this one because we've already came back down in a little deep on that and it broke a high."
- V16 10:47: "this rally up we don't want to chase that we want to see it drop".

**e. The fib.** Anchored on the leg's origin and end. Zone 62% to 79%, "the mid point or 70.5 level" the sweet spot
(V1 29:47). Projections of the leg beyond its end at -0.5, -1, -1.5 and -2, which he calls half, one, one and a half
and two standard deviations (V10 01:38). Fib settings beyond this are in the older OTE primer video (V1 02:16), which
is not in this playlist.

**f. Entry.** A resting limit at 62%.
- V1 38:32: "if we use a limit order at 62%" and price trades below it, you are filled. V13 02:55: "62% retracement
  level, that's our standard for this model". V14 05:27: "we always look for the 62 percent retracement level".
  V7 03:39: "that's our suggested entry for studying and back testing this".
- The deeper levels are better prices that often do not fill (V1 37:32: "the less likely you're going to get your
  fill"; V14 05:48: "you're likely to miss the trade").
- The level is rounded to the institutional level or the nearest half pip (V1 37:32, 0.64497 taken as 0.6450; V2
  04:00).
- Price may overshoot the zone a little (V13 01:53: "That's okay").
- More than one entry a day is normal: later legs in the window give more OTEs (V2 04:43, V4 06:03, V7 03:59, V15
  02:18).

**g. Stop.** Beyond the leg's origin (V1 36:49: "this low is where your stop would have to be below that"; V13 02:55:
"Your stop would have to be above the short-term high."), set as a round number of pips: 10 (V2, V10, V15, V19), 15
(V11 "just using a standard 15 pip", V17), 20 (V1, V14), 30 (V20); crude oil 26 and 32 ticks (V16, V6); bonds 6 ticks
(V18). In the examples this is wider than the origin: in V17 the leg is about 28 pips, the origin is about 11 pips
from the entry and the stop is 15; in V19 about 12, 5 and 10; in V11 about 20, 8 and 15 (worked out from his partial
distances, `[words only]`).

**h. Targets.** Scale out at fixed places, measured from the leg:

| Scale | Where | ICT |
|---|---|---|
| optional first | the leg's own end ("old high" / "old low") | V2 04:22, V7 04:21, V14 06:10, V17 02:13; only if it gives the minimum |
| 1 | -0.5 projection | V1 38:32: "this is an area where you take first profit if it allows you 15 pips or more" |
| 2 | -1 projection | V1 38:52: "the negative one level which would be one standard deviation of the range" |
| 3 | -1.5 projection | V10 01:38 |
| all out | -2 projection | V11 01:13: "if it ever goes to two standard deviations you want to take your profits there"; V17 02:34: "the rules for this model says we have to bail on the day trade at two standard deviations" |

- Minimum first partial: 15 pips (forex). If a level gives less, the next level is the first partial (V1 38:32).
- Round toward the entry to the nearest 10 pips (V1 40:58: "we're rounding down to the next 10 level"; V3 05:27, ES:
  "round down to the nearest five level").
- If the previous day's high / low or a big figure sits near a projection, the liquidity is the target, not the fib
  (V10 03:04: "we use the liquidity above this old high as the real framework"; V4 05:42).
- If -2 is more than 100 pips from the entry, take a partial at 100 pips (V1 54:41).
- Targets are not owed (V1 40:38: "do not demand that the price reaches to these levels"). V8: the run stopped short
  of -0.5. V15: the second trade reached only -0.5 and the previous day's high was "an undelivered target".
- In stop units, from his own numbers: the leg's end is about 1 to 1.6 R, -0.5 about 1.3 to 3 R, -1 about 2 to 4 R,
  -2 about 3.3 to 6.7 R (V11, V14, V15, V17, V16, V18, V20).
- V1 41:42: "forget risk to reward we're not teaching that".

**i. Management.**
- After a first partial of 15 pips or more, stop to the middle of the leg (V1 43:06: "reducing your your risk on
  your stop to about mid point of the range that you identified").
- After a second partial, stop to 2 or 3 pips better than the entry (V1 43:49).
- After that, trail under a structural low, not the nearest one (V1 51:55-53:17).
- Size for three partials and a runner (V1 45:15: "if it doesn't let me do that I don't take that trade").
- Runner, only when the daily chart gives a further draw (V16 09:03): "you absolutely have to have 80% off and then
  leave 20% on" at -2.
- Day trade (V1 53:17). No time exit is stated.
- Weekly scope (V7 04:42): "I look personally for 50 to 75 pips a week".

### 1.2 Required and optional
Required: a view of which of the previous day's high or low is in play (stated, or shown by the chart at that time);
a clear displacement leg; the fill between 08:30 and 11:00; the 62% limit; the stop beyond the origin; partials at
the projections with all out at -2 for the day trade.
Optional: a daily bias; a daily OTE; the institutional level; an order block or breaker inside the zone (V3, V4, V5);
70.5% or 79% as better entries; the runner.
Invalid / stand aside: no pattern in the window (V1 26:57); direction not clear (V9 03:35: "if it's not really
clear, just simply stay out"); a market that is not running its previous day's range that day (V20 03:38, use a
watchlist); the trade cannot be sized for the partials (V1 45:15). "Oversold" is not a reason to skip (V13 00:30).

### 1.3 O2. Daily-chart OTE (context only in this series)
V2 00:30, V3 00:53, V13 01:12, V18 00:30. A fib on a daily swing low to swing high; a reaction from 62-79% on the
daily, then a daily candle that trades through the prior day's high, is his reason to expect expansion and to look
for O1 in that direction next day (V2 01:35: "showing a willingness to go higher than the previous day's range").
"you want to work with what range you have available" (V2 01:12). No entry, stop or target rules are given for the
daily OTE itself here.

### 1.4 What words alone do not settle (needs frames, or stays "our interpretation")
- Which candle is the leg's origin in each example, and how far before 08:30 a leg may start.
- How "clear displacement" versus "muddy" would be measured (bodies, number of candles, overlap).
- In Form B, how far from the level a leg may be.
- The exact fill candle in most volumes.

## 2. Where this series differs from other series
- Core Content OTE (models digest 1.8; cc01_004, cc01_005): same zone and stop, but the target there is above the
  old short-term high (the leg's end) and there is no session window. This series adds the 08:30-11:00 rule, the
  previous day's range and the projection targets. The engine's M13 and the loop's exit come from Core Content.
- 2023 Mentorship 061 ~1:34:00 (digest 1.8, its wording, not re-checked here): the fib is only for premium / discount, never for entries. This series enters
  on the fib level with a limit. In V8 04:40 he says his own students "don't require this fibonacci".
- 2022 / 2023 models wait for a market structure shift and enter in a fair value gap. This series needs neither:
  the entry is a limit at a percentage of the leg. An order block or breaker in the zone is a bonus (V3, V4, V5).
- 2022 Mentorship New York session is 08:30 to 11:00 for index futures with the entry after 09:30 in most models;
  here a fill at 08:30 is fine (V15).
- Mase's rule 11 (exit at the opposite end of the range) matches Core Content. In this series the range's end is
  only the optional first partial; the trade is held to the projections.

## 3. Compared with what the loop tested

Cycle 17 (`runs/loop/ote.py`, table `ote`, H0230-H0245), cycle 24 (`runs/loop/oter.py`, table `oter`, H0305-H0315,
low power), cycle 28 (`runs/loop/swing.py`, H1191 / H1193, low power). All on ES, NQ, YM, 2019-22.
Results for the three OTE levels: 15m legs -0.08 to -0.11 R (t -6.5 to -6.9); 60m legs -0.04 to -0.07 R; overnight
range in the New York session -0.09 R (t -1.6); swing legs -0.11 R.

| Step | ICT in this series | Cycle 17 (`ote.py`) | Cycle 24 (`oter.py`), row `on` | Mark |
|---|---|---|---|---|
| a. draw | previous day's high or low, every trade | none: every leg, both directions (`ote.py:55-68`) | none: direction = whichever overnight extreme came last (`oter.py:110`) | MISSING |
| b. time | fill 08:30-11:00 only | fills 02:00-15:30 (`ote.py:108`, `events.py:42`) | fills 08:30-12:00 (`oter.py:46`) | c17 MISSING; c24 SIMPLIFIED (one hour too long) |
| c. liquidity event | leg runs or aims at the previous day's high / low | not used | not used (row `pd` is a different idea: the fib on the whole previous day's range) | MISSING |
| d. leg | one clear 5m displacement leg, short-term low to high, chosen by eye | every 3-bar swing that exceeds the swing before it, on 15m and 60m candles; no 5m; no displacement test (`ote.py:55-68`) | the whole 18:00-08:30 high-low range, often many hours of two-way trade (`oter.py:105-112`) | SIMPLIFIED (c17), DIFFERS (c24) |
| e. zone | 62 / 70.5 / 79 | same levels, each its own row | same | SAME |
| f. entry | limit at 62%, first fill in the window; later legs give more trades | limit, first touch after the leg is known | limit, first touch after the range's end | SAME for 62%; 70.5 / 78.6 as separate trades is not his rule |
| g. stop | round 10-30 pips, beyond the origin, about 1.3 to 2 times the entry-to-origin distance | one tick beyond the origin (`ote.py:97`) | one tick beyond the origin (`oter.py:117`) | SIMPLIFIED (tighter than his) |
| h. target | partials at -0.5, -1, -1.5, all out at -2; the leg's end only an optional first partial | all out at the leg's end (`ote.py:111`) | all out at the range's end | DIFFERS (the main one) |
| i. management | stop to mid-leg after partial 1, to entry plus 2-3 pips after partial 2, then trail | none | none | MISSING |
| order | level, leg, wait for the window, fill | leg, fill; no level, no window | window, fill; no level | ORDER DIFFERS: the loop never asks for the level before the leg |
| markets | forex 15 of 20, ES, crude, bonds | ES, NQ, YM | ES, NQ, YM | DIFFERS |

Cycle 28's swing rows (240m and daily legs, previous week / month range, held for days) have no counterpart in this
series: ICT says "we're looking for day trades" (V1 53:17) and uses the daily OTE only as context (1.3).

Engine: `mentorship/levels.py:1039` (`OTE_LO, OTE_HI, OTE_SWEET`), `mentorship/es1.py:549` (M13 gate and
re-anchoring) and `mentorship/dwc2.py:748` implement the Core Content OTE: the leg is anchored on a sweep extreme and
the band is an entry filter inside the sweep model. There is no preset for O1: no "previous day's level, then leg,
then 62% limit in 08:30-11:00" sequence and no projection scale-out. MISSING.

### What this means for the three losing cycles
The cycles are a fair test of buying any 62-79% retracement and selling at the old high. They are not a test of O1.
Precisely:
1. **Exit.** The loop took everything at the leg's end, 1.6 R at the 62% level with its tight stop. ICT holds for
   projections two to four times further and says the leg's end is a first bite at most.
2. **Context.** No previous-day level was required. ICT says the level is the logic and the fib is only a frame.
3. **Time.** Cycle 17 took fills all day. ICT says outside 08:30-11:00 it is not this model.
4. **Leg.** Cycle 17 used every 15m / 60m 3-bar swing (12,600 trades at one level in four years, about 4 a market
   a day). ICT picks one clear 5m displacement leg, at most a few a day in one market.
5. **Stop.** One tick beyond the origin against his round 10 to 30 pips beyond it.
6. **Markets.** Three index futures against a list that is three-quarters forex.

It is still possible that O1 has no edge either. Cycle 24's `on` row had the window roughly right and still lost
before any of this could matter, and the examples are selected. Items 1, 2 and 4 are the untested parts.

## 4. Proposals (each a switch or one new table; nothing run here)

Ranked. P1 is the model; P2 to P5 are switches on it.

**P1. New table `ote_ny`: O1 as one ordered event.** Parent-less base, so D40 does not block it.
- Level: the previous trading day's high and low (Monday uses Friday; Sunday evening excluded from the day).
- Leg (our interpretation, fixed before any score): on 5m candles, from 00:00 to 11:00, a leg is a 3-bar swing low
  to the highest high after it, where that high is a new high of the day. Form A: the leg's high is above the
  previous day's high. Form B: the previous day's high is untaken and lies within 2 leg-lengths above the leg's high.
  Mirror for shorts.
- Entry: limit at 61.8%, filled by a 1m bar a tick through it (D46), first fill only, between 08:30 and 11:00, before
  the leg's end is exceeded. A new leg after a fill or a new extreme can give a second trade (cap 2 a day).
- Stop: one tick beyond the origin (switch in P3).
- Exit `r_i` (ICT): quarters at -0.5, -1, -1.5, -2; stop to mid-leg after the first, to entry after the second; flat
  16:00. Exit `r_a` (the loop's old exit, all at the leg's end) is kept as the comparison row.
- Placebos: the same event filled 11:00-13:30 (ICT: not the model after 11:00), and limits at 38.2 / 50%.
  Mirrored control as usual.
- Power, stated before the run: at most about one trade a market-day, so ES / NQ / YM give roughly the 800 events a
  level that cycle 24 had, and the planted control failed there. On three markets this is a low-power run. P5 is
  what gives it power.

**P2. Exit switch on the tables already built.** Re-score `ote` (15m, 60m, f618) and `oter` (`on`, f618) with `r_i`
from P1 in place of `r_a`. No new events. It isolates the exit, the largest single difference, and tells whether P1
is worth building. Cheapest; could run first. It counts as tries (4 rows).

**P3. Stop switch on P1.** `stop = origin` against `stop = origin plus 0.5 x (entry to origin)` (his round-pip stops
are about 1.3 to 2 times the origin distance). Two rows.

**P4. Displacement filter on P1.** Keep legs made in 6 or fewer 5m candles in which at least 70% of the leg's height
is candle bodies in the leg's direction (V13 "bodies", V14 "muddy"); against the rest. Numbers are ours and are
fixed before scoring. One split.

**P5. P1 on ICT's own markets.** HistData 1m exists for AUDUSD, EURUSD, GBPUSD, USDCAD, USDJPY and WTI 2016-22
(`/mnt/project-files/mentorship/data/histdata_xmkt/`, PR #175). Run P1 unchanged on those six with costs in pips
(spread about 1 pip) and his 15-pip first-partial minimum. This is where 15 of the 20 examples live and it lifts the
event count about threefold. Check the bars are New York time and that Sunday bars are dropped first.

Not proposed: the institutional-level envelope (00 / 20 / 50 / 80 within 10 pips), the daily-OTE bias and the retail
pin-bar bias. Each is a possible layer on P1 only if P1 is positive on its own (D16 / D23).

## 5. What this review did not do
- No frames were read, so no price or candle is confirmed on a chart. The Form A / Form B split of the examples is
  from words.
- The OTE primer video ICT points to (V1 02:16) is not in the corpus; fib set-up detail may be there.
- No backtest, and no check that P1's leg rule picks the legs ICT drew in the 20 examples. With frames, that check
  is 20 days of 5m data against 20 charts and should be done before P1 is scored.
