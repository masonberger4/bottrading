# Model review: Charter Content (34 videos) and Trade Executions (71 videos, 25 with speech)

Written 2026-12-03 for Mase's ask: "separate reviews for the different model series ... make sure that we aren't
missing anything about how these trades are supposed to be designed and what order they should be done in".
Template: `/mnt/project-files/mentorship/model_reviews/README.md`. No backtests were run for this review.
It lists only what the 2022, 2023 and Core Content reviews in this folder do not already say.

## How this was done, and its limits

- Sources: the 59 notes in `mentorship/notes_te_charter/` (ch01-ch34, 25 te files), the draft rule list
  `mentorship/digests/te_charter_draft_rules.md`, the engine (`mentorship/strategy.py` on branch `mentorship`)
  and the loop (`runs/loop/`).
- Video ids are the note file names (`ch12`, `te62`). Timestamps are video positions from the notes ("~").
- Method: `docs/extraction_method.md` (PR #193). After the first version of this file merged (PR #194), about
  110 of its timestamps were looked up with `scripts/caption_check.py find` (Charter:
  `data/ict_captions/PLVgHx4Z63paasvEhegIwtiaGalrQphFg3/`, Trade Executions:
  `data/ict_captions/PLVgHx4Z63paYhYt0DTyeBBxQomkeCEIq1/`). About 30 were more than two minutes off in the
  notes and are corrected here; the worst were ch32, ch33, ch28, ch12 and ch04, where the note's times ran to
  about double the real position. The steps themselves were all found in the captions, except the three marked
  "not located". Timestamps I did not look up are the notes' own.
- Quotes of a full clause or more are ICT's spoken words as the captions have them (mis-hearings left in).
  Short quoted phrases of two or three words, and anything marked "per the note", are the note's wording.
  te64's captions are a machine back-translation and are not quoted. te61's note has no timestamps.
- **[words only]**: no frame was read for this review. Every level, candle and price in Part B (the trade table
  included) comes from what ICT says, not from the chart, and should not be treated as a confirmed level.
- Scope: Charter numbers are forex pips for the model's own trader type (Models 1, 5, 11, 12 intraday; 2, 8,
  9, 10 within the week; 3, 4 swing and position). Trade Executions is an experienced trader on NQ; ICT says in
  the same videos that new students should not trade most of these days.
- 41 Trade Executions videos have no speech. Their trades were read from frames earlier (PR #107, 38 trades) and
  are not rule sources. The caption files for TE 01-05 are empty, so they are silent too: the "pending" line in
  the draft rule list can be closed.
- Charter is taught on forex in pips. ICT gives index numbers himself in only three places: Model 8 (25 handles
  a week or 5 a day, ch25 ~10:04-11:07), Model 12 (20 ticks = 5 handles, or 10 handles, ch33 ~23:16, ~26:39) and Model 13
  (taught on index futures). Every other pip-to-point conversion would be ours.
- Out of scope under standing rule 12 (candle data only): COT (Models 3, 4, 6.2), open interest. Sub-minute
  "scouts" (te28, te29, te40, te46) need 5s / 15s data we do not hold.

## The three findings that matter most

1. **In his real trades ICT does not run the 2022 / 2023 order.** The taught order is raid, then a structure
   shift, then the gap that leg left, then the entry. In the 17 chart-level trades with speech (table in Part B)
   the order is: a higher-timeframe level known before the session, then a fast run into it that takes a nearby
   low or high, then an entry at once on how candle BODIES behave at one reference (the CE of the raid wick, or
   a gap that has just been closed through, the inversion gap). Only te09 involves a broken swing first. The
   stop sits a tick or two beyond that same reference, half or more comes off at the nearest pool, and the
   stop goes to "cover costs" straight after.
2. **7 of those 17 trades were entered before 09:30** (07:00-09:00 pre-market or the 08:30 release), 8 between
   09:30 and about 10:30, one in the last hour, one in Asia. The engine's default AM window opens at 09:30
   (`strategy.py:118`). This matches the earlier replication result: 10 of 21 missed video trades armed no order
   because they were at 08:30, pre-market, FOMC PM or Asia (results.md, ICT VIDEO TRADES RERUN, PR #77), and 11
   of 35 silent-video trades were before 09:30 (PR #107).
3. **Charter adds two things no other series has: a fixed management schedule and one new entry sequence.**
   Every Charter plan uses the same stop schedule (25 / 50 / 75% of the way to target) and the same fixed
   targets with about 80% closed at the main one. Model 12 is a different order of steps from the 2022 model:
   order block, then its retest, then an expansion, and only then the gap inside that expansion. Neither
   exists in the engine or the loop. The rest of Charter restates Core Content models as written plans.

Caution on finding 1: these are trades ICT chose to publish, all shown as winners or small scratches, and the
same reference levels would have stopped many unshown trades. Earlier tests of tight 1-minute entries lost
(results.md, 1M ENTRY STUDY, PR #80), and published-video calls looked selected (index, ICT CALLS).

---

## Part A. Charter Content

### A0. The order every Charter plan follows

All twelve written plans (ch03, 05, 07, 10, 13, 19, 23, 25, 27, 29, 31, 33) have the same five stages in the
same order. The models differ only in the numbers.

| # | Stage | What it fixes | Source |
|---|---|---|---|
| 1 | Preparation | The week's medium and high impact events. The dealing range: highest high and lowest low of the last 20 trading days, no Sundays; 40 then 60 only when 20 offers nothing. | ch03 ~12:12-13:16; ch05 ~3:14 |
| 2 | Opportunity discovery | The draw: an old daily high / low or a gap inside that range, far enough to hold the model's fixed target. "No obvious one-sidedness = no trade." | ch03 ~17:44 |
| 3 | Trade planning | A move AGAINST the bias (Judas) at a time the calendar says volatility arrives, into an array on the right side of the day's opening price (longs at or below it). | ch03 ~20:13; ch05 ~5:52 |
| 4 | Execution | Kill zone only (London 02:00-05:00, New York 07:00-10:00). A limit at the array, offset 5 pips for spread; all orders at one price; fixed targets; fixed stop. | ch03 ~24:31-26:43; ch05 ~42:11 |
| 5 | Management | The stop schedule, then the money rules (below). | ch03 ~29:00-35:34 |

New versus the other reviews:

- **Stop schedule, the same in every plan**: "when we are in profit by 25% of our expected objective stop loss
  can be reduced by 25% when we are in profit 50% of our expected objective stop-loss can be reduced by 50%"
  (ch03 ~29:00), and at 75% the stop is at break-even including costs. Later plans shorten it: 25% off at half
  way, break-even at 75% (ch25 ~6:18; ch27 ~7:20; ch29 ~5:36). The 2022 review found the short form in Ep 41;
  Charter is where the full form and the per-model pip versions are (Model 11: at +15 cut 5, at +20 break-even,
  ch31 ~6:36; Model 12: at +10 cut 10, at +15 break-even, ch33 ~10:23).
- **Risk after a streak**: halve risk after a full loss until half of it is recovered (already in the engine),
  and also halve it after 5 wins in a row (ch03 ~35:34). The second half is new.
- **Total risk is split across the orders** of one idea, never per order (ch03 ~26:43).
- **Re-entry depends on the model**: none for Models 1 and 2 ("one and done", ch03 ~27:28; ch05 ~14:15),
  allowed for Models 3 to 7 (ch07 ~42:26; ch13 ~9:30; ch19 ~9:42).
- **Level calibration**: round a level to the nearest 5 or 0 on the side price comes from, then expect a run of
  10 / 20 / 30 pips beyond it; through a big figure, 40 (ch04 ~28:11; ch12 ~24:30-24:50; ch14 ~21:03). Forex
  only; ICT gives no index version.

### A1. The models: what each one is, and where it is already covered

| Model | Videos | What it is | Already reviewed as | New here |
|---|---|---|---|---|
| 1 Intraday scalp | ch01-03 | New York 5m OTE toward a previous day's high / low, 15-20 pips | Core M5 scalps | steps below |
| 2 Weekly expansion | ch04-05 | Tuesday-open entry, held to Thursday's New York open, 50-100 pips | Core M3 (weekly trade), in part | steps below |
| 3 Swing | ch06-07 | Daily pool as draw, 4h OTE, 100-300 pips; bias from COT | Core M2 | COT, out of scope |
| 4 Position | ch08-10 | Old high run with SMT, sell stop at the open of the last up-close daily candle | Core M1 | entry order below |
| 5 Day trade | ch11-14 | London / New York session move; standard deviations of the CBDR / Asian range / flout | Core M4 (forex London) | previous-day-half gap rule below |
| 6 Universal buy side | ch15-20 | Buy side of a market maker model, two buy points | 2023 M2 | stage rules below |
| 7 Universal sell side | ch21-23 | Sell side of a market maker model | 2023 M2 | structure-shift definition below |
| 8 25 pips a week | ch24-25 | One order a week off the Mon-Wed anchor, lock in 25 | not covered | steps below |
| 9 One Shot One Kill | ch26-27 | Catch the weekly high / low Mon-Wed, 50-75 pips | Core M3 | two-order split, stop rule below |
| 10 External liquidity both ways | ch28-29 | Enter at a raid, exit at the opposite raid | 2023 M10 turtle soup | exit rule below |
| 11 30 pips a day | ch30-31 | 60m OTE inside the weekly expansion, 30 pips | Core M5 | weekly-room filter below |
| 12 20 pip scalp | ch32-33 | Order block, retest, expansion, gap in the expansion | not covered | steps below |
| 13 2022 model for index futures | ch34 | The 2022 model with exact entry and stop edges | 2022 review; 2023 M3 | edges and the timing list below |

### A2. Model 12: the one new entry sequence (ch32, ch33) [ICT gives index numbers]

Market and timeframe: taught on forex 5m; "20 ticks = 5 handles ES / NQ, or 10 handles", once per session
(ch33 ~23:16-23:37, ~26:39-26:57).

| | Step in ICT's order | Source |
|---|---|---|
| a | Direction of today's daily candle only (the weekly expansion direction is enough; the close is not forecast). Draw = the previous day's high or low, with at least the target distance left before it. | ch32 ~0:43; ch33 ~2:36, ~17:01 |
| b | The order block may form at any time (even the 05:00-07:00 lull), but the RETURN and the entry must be inside the London or New York kill zone, "otherwise it's not a viable trade". Not in an NFP week after Wednesday's New York session. | ch33 ~6:41-8:04, ~36:06 |
| c | No raid is required. The first event is an order block: the down-close candle at the start of an initial expansion. A gap next to it is not required. | ch32 ~1:47 |
| d | Price RETESTS the order block (its upper half down to the mean threshold). Do not buy the retest. Wait for the expansion swing away from it, "the proof in the price swing". | ch32 ~1:47-1:58, ~5:03, ~11:10 |
| e | The gap INSIDE that expansion swing. For shorts it must be at or above half of the swing: "the high to this low split it in half it has to go above or at the 50% level" (ch32 ~11:40); a gap too far extended is ignored. | ch32 ~7:34, ~11:18-11:40 |
| f | Limit at the gap's near edge plus spread (long: the gap high). | ch32 ~6:08-8:07; ch33 ~9:06 |
| g | Beyond the far side of the gap. Plan: 20 pips, never under 15 for ICT himself. | ch32 ~15:43-16:15; ch33 ~0:47, ~10:48 |
| h | A fixed 20 pips on a resting limit, "don't touch it"; about 80% off there, the rest to the next opposing array. Near an old high: 80% off one pip before it. | ch32 ~10:23; ch33 ~9:22, ~38:26 |
| i | At +10 cut the stop by 10; at +15 break-even (the note adds that setups often give 12-15 and reverse). | ch33 ~10:48-11:46 |

Required: the order (block, retest, expansion, gap), the kill-zone return, the daily direction. The model exists to
answer "which Gap do I buy" (ch32 ~7:34): only the one that follows the block, retest, expansion order
(ch32 ~1:47-1:58). Not required: a liquidity
raid, a structure shift. That is the contradiction with the 2022 model, where the gap must come from the leg
that broke structure after a raid (2022 review, steps 6-8).

### A3. Model 8: 25 a week, one order (ch24, ch25) [ICT gives index numbers]

| | Step | Source |
|---|---|---|
| a | Which way the next weekly candle expands; skip markets expected to range. | ch24 ~5:25, ~15:38 |
| b | Let the Monday, Tuesday or Wednesday high (bearish week) or low (bullish) form: the anchor point. Do not chase and do not try to catch the weekly extreme. Monday may be skipped and used as information. | ch24 ~16:29-20:46; ch25 ~15:08 |
| c | The anchor itself is usually a raid (Wednesday takes Monday's equal highs = probable high of the week, trade Thursday). | ch24 ~19:52, ~21:42 |
| d | A shift off the anchor that leaves a gap. | ch24 ~20:46 |
| e | Anchor range = anchor high down to the low before the run-up. The gap or OTE ABOVE its equilibrium. | ch24 ~33:47-35:16 |
| f | ONE limit order at the array, kill zone, at a calendar volatility time. | ch25 ~4:35-5:47 |
| g | 15 pips. | ch25 ~6:51 |
| h | 25 pips, one target. Index: 25 handles a week, or 5 handles a day in one chosen session. | ch25 ~5:39, ~10:04-11:07 |
| i | At +25 the stop is moved to LOCK IN 25, with no partial until the week's extreme breaks; then scale 10 / 20 / 30 beyond it. After one winner, stop trading for the week. | ch24 ~14:16, ~37:22; ch25 ~26:49 |

New versus other series: the weekly anchor as the range that frames premium and discount, the one-trade-a-week
cap, and "lock in, do not bank" (this contradicts the partial-at-every-pool habit of 2023 and of Part B).

### A4. Model 2: Tuesday open to Thursday's New York open (ch04, ch05)

| | Step | Source |
|---|---|---|
| a | Weekly draw above (bullish) or below the weekly open; the week is matched to a weekly profile from the calendar. | ch04 ~2:11; ch05 ~3:00 |
| b | Tuesday, else Wednesday. No Monday. If Tuesday traded, no Wednesday trade. | ch04 ~10:52; ch05 ~38:12 |
| c | A Judas move against the bias through the day's reference open: Tuesday's midnight New York open (kept on standard time all year, ch04 ~12:12) in the lecture, the 02:00 European open in the plan (ch05 ~5:20). | |
| d | None required. | |
| e | A discount array below that open (15m OTE, or a short-term low), within 3 standard deviations of the Asian range. | ch05 ~7:00-8:02 |
| f | Limit at the array. Alternative "lazy" entry: after 02:00, once the Asian low has been taken, a buy stop one pip above the Asian range high. | ch04 ~41:46; ch05 ~10:53 |
| g | 25 pips beyond the array (limit) or 50 (stop-order entry). | ch05 ~14:12 |
| h | +50, +75, all out at +100. | ch05 ~13:38 |
| i | A hard time exit: "Thursday is the day of the week that we have to close based on time it doesn't matter where you are with the trade" (ch05 ~31:35), at the New York open. One and done. | ch04 ~9:52-13:20; ch05 ~14:12 |

Reversal form (ch04 ~24:23-26:25): once last week reached the weekly objective at a monthly or weekly array,
stop buying below the open and sell above the 06:00 platform open on Tuesday / Wednesday instead.
Statistics ICT states and that can be counted on our data: Tuesday makes the weekly low or high "70%" of the
time (ch10 ~12:46; ch27 ~16:33); Thursday's New York open makes the low of a bearish week (ch28 ~17:54).

### A5. Model 1: the New York OTE scalp (ch01-ch03)

| | Step | Source |
|---|---|---|
| a | The daily has broken a swing high in the last 20 days and price is NOT in the premium of the 20-day range (equilibrium is acceptable). Draw = a previous day's high inside that range, any prior day, not only yesterday. | ch01 ~3:19, ~12:30; ch03 ~47:51 |
| b | Monday to Wednesday; Thursday only if the draw is untaken, at 25-40% size; no Friday. Entry 07:00-10:00 (11:00 when a 10:30 release is due). "No trade after 10:00." | ch01 ~13:43; ch03 ~24:31, ~49:23, ~51:47 |
| c | A retracement against London's move inside the window (not a named raid). Amplified form: a low is run, then a high breaks, then the return to the breaker at or below half of the dealing range. | ch01 ~14:40; ch02 ~15:19-17:10 |
| d | The New York initial swing. A WICK through the short-term swing counts as the break (ch04 ~38:12: "I do not need a close below"). | |
| e | The 62% level of that swing, measured on candle BODIES, "62% only (not 70.5 / 79)". | ch01 ~14:40; ch02 ~18:35 |
| f | Limit at 62% offset 5 pips. | ch03 ~25:21 |
| g | The 07:00-10:00 extreme (the fib anchor) plus 5 pips. | ch03 ~27:28, ~49:26 |
| h | First just before the session's initial high, then the previous high, then the symmetrical swing (the OTE leg projected once). | ch01 ~16:31; ch03 ~50:13 |
| i | Stop untouched until 20 pips are scaled; no re-entry that day after a stop; keep the same protocol on following days until the daily pool is taken. | ch01 ~15:50-22:19 |

Note on ch02 ~14:35: in a premium, after a high is raided and a short-term low breaks, the return is to the
breaker, not to a "62 to 79% retracement level optimal trade entry that's why they never work", because a deep
retracement there means the high gets run.
So ICT's own rule is OTE with the larger range (discount for longs), breaker against it. Standing rule 11 (OTE as
an entry model) was tested on legs and named ranges without this split.

### A6. Smaller new items in the other models

- **Model 4 entry order (ch08 ~9:05; ch10 ~27:11)**: the old daily high must be run first (with SMT), THEN a
  sell stop is placed at the open of that last up-close daily candle, stop at its high plus a pip. The entry is
  a stop order in the trade's direction, no return needed. Adds only at or above half of the range measured from
  the first sell signal to the low, sized 5-3-1 (ch09 ~1:03:00-1:08:49).
- **Model 5 gap location (ch12 ~9:27-9:59)**: "high probability fair value gaps are going to be in the lower
  50 % of the previous daily range when the Market's bearish", and in the upper half for longs; take the first return in a kill zone at the near
  edge; Tuesday to Thursday; skip Thursday when Tuesday and Wednesday were both large days your way
  (ch13 ~7:08). The half-of-yesterday rule reads the opposite way to a plain premium / discount filter.
- **Models 6 and 7 stage rules**: the first buy sits 20-30% of the way from origin to target (ch16 ~15:51);
  no second stage when 30 pips or less remain (ch16 ~31:38); no adds once the first run has passed half of the
  expected range (ch20 ~7:35); with no gap in the consolidation expect the short-term low to be run first
  (ch16 ~7:09). Model 7's structure shift is only the break of the HIGHEST swing low that formed on the way up,
  after the target above was taken; "minor short-term breaks are NOT the MSS" (ch21 ~10:32-13:12, note). If
  price breaks back above the earlier accumulation, there is no sell model (ch22 ~23:32 per the note; I could not locate it in the captions).
- **Model 9 (ch26, ch27)**: "if I'm entering on an external range liquidity, I'm aiming for internal range
  liquidity" and the reverse; "All of my trades, all of them, are framed on one of those two conditions"
  (ch26 ~11:43). The loop tested this (`irl.py`). New: two separate orders on one idea, each 1%: order A is the
  Model 8 trade (partials at the low and 10 pips under it), order B has no partial until one projection of the
  entry swing (ch27 ~20:45-23:37). The stop on B moves only when a lower-timeframe trade would have reached
  its own objective; break-even until Friday, then trail (ch26 ~29:10-35:33). Look-back = 20 WEEKS (ch27 ~2:08).
- **Model 10 exit rule (ch28 ~10:17-11:05)**: no short unless above a short-term high, and "you cannot cover
  unless you cover below old low or a new short-term low"; one partial at each new low taken, the third exit closes
  everything; old lows to the left beat fresh ones.
- **Model 11 filter (ch30 ~9:12, ~21:39)**: at Sunday's open at least 50 pips (ideally 100) must remain to the
  weekly draw; within 30 of it, not this model. The entry is NOT a raid: inside a retracement once the range
  has started to expand (ch30 ~3:50). Exit 10-15 pips before the hard level.
- **Model 13 (ch34)**, beyond the 2022 review: entry "a sell limit order at the high of the discount low of
  the fair value gap" (ch34 ~4:22), meaning the near edge, to be sure of a fill; stop exactly at the far edge
  with no tick added (slide); the audio says "that candle's High that's the stop loss okay not one tick above
  it" (~6:27). Use the first gap found going down 5m, 4m, 3m, 2m, 1m (~7:18, ~12:37). PM raids: AM relative
  equal highs / lows come before lunch-hour swings (~9:52). The times to look, in order: 08:30, 09:30, 10:00, 10:30, 11:00 only Thursday / Friday,
  13:30, 14:00, 14:30, 15:00, 15:30; one setup per session per the note (~17:03-19:05).

### A7. Where Charter contradicts another series

| Charter | Other series | 
|---|---|
| A wick through the swing is a structure break (ch04 ~38:12: "I do not need a close below"). | Agrees with 2022 Ep 3 ~13:00; the 2023 rulebook wants a close. |
| Model 12 needs no raid and no shift. | 2022 Ep 3 ~10:00: the shift matters "only on the basis that we have taken liquidity". |
| Model 1: no trade after 10:00, no Friday, no re-entry. | 2022 Ep 2 / Ep 5: entries to 11:00, PM session too. 2023 M12 TGIF trades Friday. |
| Model 2 bans Monday; Models 3, 4, 9 name Mon / Tue / Wed. | te63 ~13:34 and te64: ICT trades every Monday of NFP week. |
| Model 8: lock in 25 and take no partial. | 2023 M1 and all of Part B: a partial at every pool. |
| Adds only in the premium of the dealing range for shorts (ch09), only above equilibrium (ch27 ~27:35). | Same rule as te62 ~22:22; the 2023 add ladder has no such location test. |
| Model 5: bearish gaps in the lower half of yesterday's range. | 2022 Ep 2 ~36:00: short gaps should sit in the premium half of the range. |
| Midnight open fixed to standard time all year (ch04 ~7:52, ~21:51). | Every later series uses local New York midnight. |
| Model 13 stop exactly at the gap's far edge. | 2022 Ep 2 ~32:00: above the candle that made the gap, or the swing high. |

---

## Part B. Trade Executions: the order ICT actually follows

### B1. The 17 chart-level trades with speech

Micro "scouts" on 5s / 15s charts (te28, te29, te40, te46), the recap te60, the lecture te64 and te23 (no
entry detail) are left out. "Ref" = the reference his entry and stop are built on.

| Video, date | When | Higher-timeframe reason | What price did first | Entry and ref | Stop | First exit |
|---|---|---|---|---|---|---|
| te09 2023-12-07 NQ (Thu, NFP week) | 08:30 release | not stated | sell side below a low taken at 08:30 | breaker / gap with an inversion gap above | below the midpoint of the down-close block | partial at each new short-term high |
| te10 2023-12-08 ES (NFP Fri) | 08:30 release | 4h bullish, 4h gap in discount | 08:30 drop into the 4h gap | inside the 4h gap; watch a 5m close above the raid wick's CE | below the 4h gap | first target, then stop to cover costs |
| te20 2023-12-29 NQ | about 10:30 | sell side under 17,000 called earlier that week | one 08:30 high swept repeatedly | bearish inversion gap / volume imbalance, scaled in | above the day's first high | each new low |
| te25 2024-01-17 NQ | 15:30-16:00 | market-on-close run | three gap limits missed | CE of the latest swing-low wick | below that CE | into 15:50-15:57 |
| te43 2024-05-13 NQ (Mon) | 07:30-08:00 | 15m sell gap overhead | repeated failures at one level | just above the CE of an inversion gap | above the raid wick's CE | minor low, inside a 15m gap |
| te47 2024-06-24 NQ (Mon) | AM | not stated | highs swept (turtle soup) | inside the 1m sell gap, below its midpoint | at the high | low made after 08:00 |
| te51 2024-08-27 NQ | pre-market | deep premium | none named | inside the body of a bearish order block | above the rejection block | minor low, then the new day opening gap |
| te57 2026-08-06 NQ (Thu, NFP week) | 07:00-09:00 | daily inversion gap | sharp drop into it | CE of the last gap of the drop | under the daily wick's CE | relative equal highs |
| te58 2026-08-07 NQ (NFP Fri) | before 08:30 | level tweeted Wednesday | 07:00-08:29 range graded | CE of a buy gap aligned with the range's grades | not stated | just above half way to target |
| te59 NQ (Tue, CPI / PPI week) | AM | session only, "not daily bias" | messy, overlapping gaps | inversion gap after two closes respected it | entry candle's low | below the midnight open (5 of 7) |
| te61 / te62 2026-08-27 NQ (Thu) | 09:50-10:10 | daily buy gap not reached, so back to premium | relative equal lows taken | the candle that made the inversion gap | under the wick | one tick under the morning high (4 of 10) |
| te63 2026-08-28 NQ (Fri) | after 09:30 | targets named the day before | the projected low under the 07:00 range | inside an inversion gap | not stated | mostly out before the 10:00 speech |
| te65 2026-09-01 NQ (Tue), hypothetical | 09:30-10:30 | 400-handle discount opening gap | none named | today's and an older day's first gap after 09:30 | under the candle low | buy-side pools on the way into the gap |
| te66 2026-09-03 NQ (Thu, NFP week) | after 08:30 | market maker sell model | 08:30 rally into the new week opening gap | at that gap's low | just above its high | first sell-side low (2 of 3) |
| te67 2026-09-04 NQ (NFP Fri) | after 09:30 | daily buy gap's high | rally into the 09:30 open (the opening gap's high) | where the two levels coincide | not stated | manual, near target |
| te68 2026-09-08 NQ (Tue), paper | 09:30 | 100-handle premium opening gap | none named | half of a wick | above the wick high | half of the gap |
| te70 2026-09-29 NQ | Asia | prior day's opening-gap levels | none named | inversion gap on a graded level | below the gap's middle candle | "center mass", about half |

Read across the rows:

- **Time.** Before 09:30: te09, te10, te43, te51, te57, te58, te66 (7). 09:30 to about 10:30: te20, te47, te59,
  te61, te63, te65, te67, te68 (8). Last hour: te25. Asia: te70. Nine of the 17 are on days his own rules tell
  new students to avoid: six on an NFP Thursday or Friday, two on Jackson Hole days, one on a 10:00 data day.
- **First event.** A level from a higher timeframe or a prior session is named as the reason before the entry
  in at least 9 of 17 (te10, te43, te57, te61, te65, te66, te67, te68, te70: a daily, 4h or 15m gap, a daily wick
  CE, an opening gap, a prior day's first gap). A run that takes a nearby low or high comes next in 8 (te09, te10,
  te20, te47, te57, te61, te63, te66). A structure shift followed by a new gap, the taught trigger, is not what
  he waits for in any of them.
- **Trigger.** An inversion gap in 8 (te09, te20, te43, te59, te61, te63, te66 add, te70); the CE of a wick or
  of a gap in 5 (te25, te57, te58, te68, te10's confirmation); a higher-timeframe level touched directly in the
  rest. "it is below that low which is the minimum criteria" for buying sell-side (te62 ~15:50).

### B2. The executed sequence, as one ordered spec

Market NQ (ES in 2023-24), 1m chart with daily / 4h / 15m levels carried down.

| | Step in the order he does it | Source |
|---|---|---|
| a | A daily or 4h level decides the side: an unfilled or inverted daily gap, the CE of a daily wick, an opening gap (16:00 close to 09:30 open; new day; new week), a prior day's first gap after 09:30. A daily objective that price FAILED to reach flips the day the other way (te62 ~0:01). Session bias is enough; a daily bias is not required (te59 ~11:20). High probability = only one side can be framed (te20 ~1:06:00). | te57 ~26:35; te62; te65 ~56:55; te67 ~5:46 |
| b | Window: 07:00-09:00 pre-market, the 08:30 release, 09:30-10:30, the macros (last 10 minutes of an hour plus the first 10 of the next). The pre-market range is graded first: 07:00-08:29 on 08:30 news days (te58 ~1:35), 07:00-07:30 in CPI / PPI weeks, 07:00-08:00 otherwise (te60 ~14:35). A run that starts 60 minutes after the open, at 10:30 (te20 ~47:55; te65 ~42:32). | te57 ~3:33; te60; te64 ~64:36 |
| c | A fast run INTO the level that takes the nearest low or high (intraday low, relative equal lows, the pre-market range's projected low). On news days the first move is the fake one (te10 ~8:03; te58 ~10:40). | te61; te62 ~11:39; te63 ~0:00 |
| d | No structure shift. The confirmation is a BODY close: above the CE of the raid wick (te10 ~6:30; te65 ~14:54 per the note), or through the last opposing gap, which makes it an inversion gap; a wick through does not (te65 ~42:32). Strongest when two closes have respected it (te59 ~11:20). | |
| e | Which array: the LAST inefficiency of the run, "it's the last one on this run here" (te57 ~24:35), walking left from the extreme candle; a gap counts more when its edges sit on the graded levels (quarters, eighths) of the higher range (te58 ~3:44; te60 ~7:45). | |
| f | Entry: on the candle that forms the inversion gap (te61), or a limit at the CE of the wick / gap. If gap limits keep missing, the CE of the latest wick (te25 ~0:48). Size is built: a first piece, adds on the retest that "kisses" the inversion gap (te59 ~0:44). | |
| g | Stop: a tick or two beyond the CE of the raid wick (te43 ~0:55; te57 ~9:53), or under the wick. Three arrays behind the entry are named in advance as the defence, "three things I'm looking at that will cancel the trade" (te10 ~83:10): wick CE, the candle or gap edge, the block's body. | te61; te70 ~16:55 |
| h | First exit = the nearest pool, a tick before it, about half or more off: "center mass", then "head shot" (te70 ~5:27). Or just past half way to the target (te58 ~7:17), or the midpoint between two pools (te64 ~68:07). A new short-term high with no partial taken yet = take one (te09 ~19:17; te68 ~10:23). | |
| i | After the confirming close or the first partial: stop to cover costs (te59 ~5:52; te10 ~10:41). Then bodies must stay in the upper half of the reference wick: "I don't want to see any bodies buried south of its consequent encouragement levels" (te59 ~1:17; the caption mis-hears "encroachment"); if one closes there, the next candle must reverse at once. A stop moved into profit is never moved back (te57 ~42:07). Adds only at or below half of the range from the entry low to the target: "After we breach equilibrium" no more (te62 ~22:22). If stopped while the idea holds, re-enter at once at the same size (te62 ~21:13), or at half size on a "suspect rally" day (te20 ~16:43). Flat or funded before a scheduled 10:00 Fed speech (te63 ~6:56). | |

Required: a (a level), b (a window), the body-close test in d, and the stop tied to the same reference.
Optional: the raid (he also enters at the level with none), partial sizes. Invalidation: a body close beyond
the last of the three defence arrays (te57 ~47:14); time spent consolidating at the entry (te64 ~77:43).

### B3. The model he says he trades

"Market maker sell model. Second stage redistribution. Smart money reversal. Low risk sell. First stage
distribution ... that's the model I like to trade" (te67 ~23:02-23:32), and Charter is "very close to ... the
model I trade with predominantly, which is like a universal model" (te67 ~24:06). In te66 the order of his own
entries is: sold at the smart money reversal, added at the low-risk sell, then held through first-stage distribution
into "second stage redistribution ... the longest protraction" (te66 ~16:29-17:00), with the stop anchored to
first-stage distribution. This is Charter Models 6 / 7 and 2023 M2. The 2023 review left the stage entries out
of its proposals because the stage labels shift; the Charter stage rules in A6 (20-30% location, no second
stage under 30 pips, no adds past half) are the only numeric handles ICT gives for them.

### B4. Rules found only in Trade Executions

- **Opening gap** (previous 16:00 close to the 09:30 open): its half is reached by 10:00 about 70% of the time
  (te65 ~56:55: "with 70% likelihood by 10:00 a.m."; also in te64, not quoted). With a large gap, at least attempt the trade into it; a stop-out on the attempt
  often comes before the easier setup (te65 ~24:23). Best target = where a graded level of the gap coincides
  with a daily array level (te65 ~56:55).
- **Day types**: CPI / PPI midweek, so Monday / Tuesday regular hours tend to range and London / pre-market
  trend; only one of AM / PM trends (te60 ~2:01-5:32). After an overnight trend expect AM consolidation
  (te65 ~27:56). Jackson Hole day 1 = both sides swept (te61). After a holiday, one contract or paper (te68).
  NFP week: Monday to Wednesday 11:00 is the clean part (te57 ~2:41); Friday of a holiday NFP week, wait an
  hour (te67 ~24:24). The news-day thread already holds the calendar items.
- **Levels**: Friday's final hour (15:00-16:00) high / low is Monday's liquidity (te60 ~0:00). Weekly range
  retracement 20 / 25 / 30% as targets (te67 ~8:21; the engine has these for TGIF). "Suspension block" = a gap
  with a volume imbalance at both ends, entered at its CE (te57 ~4:18). A gap left partly open = continuation;
  a full fill makes continuation harder (te59 ~9:54).
- **Stops**: after the inversion gap is confirmed by a close, stop to the midpoint of the last opposite candle
  (te66 ~7:22); once the last up-close candles form a block, the stop belongs at that candle's open (te62 ~44:09,
  ICT's own stated mistake); if price retraces and delivers the same range again, stop under that retrace low
  (te65 ~1:09:44). Do not give back more than about half of open profit near the target (te67 ~19:19 per the note; not located in the captions).

### B5. Where Trade Executions contradicts another series

| Trade Executions | Other series |
|---|---|
| No structure shift before entry; the body close at the wick CE or the inversion is the trigger. | 2022 Ep 3 ~10:00-14:00 and 2023 M1 (067): raid, shift with displacement, then the leg's gap. 2023 M10 / M11 teach the no-shift entries as separate models. |
| 7 of 17 entries before 09:30; an Asia trade (te70). | 2022 Ep 5: 08:30-11:00 and 13:30-16:00 only; 2023 067: wait out 09:30-10:00. |
| He trades NFP Thursday and Friday (te09, te10, te57, te58, te66, te67). | Charter ch33 ~36:06: avoid NFP weeks after Wednesday. 2022 / 2023 beginner rules say the same. |
| Stop to cover costs right after the first partial or the confirming close. | 2022 Ep 41 ~45:00: the stop "is NOT rushed to break-even"; Charter: break-even only at 75% of the way. |
| Re-enter at once at the same size if stopped (te62 ~21:13). | Charter Models 1-2: one and done; every Charter plan: halve risk after a loss. |
| Half or more off at the first, nearest pool. | Charter Model 8: no partial, lock in. 2022 Ep 2: one nearest target. |
| Fridays optional after a good week (te63 ~13:34). | Charter Model 1: no Friday. 2023 M12: Friday has its own model. |

---

## Gap table against the code

Engine = `mentorship/strategy.py` (`_scan_core`, `strategy.py:8564`, runs pools, sweep, shift, gap, entry in that
order; see the 2023 review). Loop = `runs/loop/`. No switch comment in the engine cites a `ch` or `te` video
(grep of `strategy.py`, `setups.py`, `manage.py`: 0 hits), so every "SAME" below is a 2023 or Core Content
switch that happens to cover the rule. I checked that each switch exists and what its comment says, not its
behaviour.

### Part B, the executed sequence

| Step | ICT | Engine | Loop | Status |
|---|---|---|---|---|
| Whole order | level, run into it, body-close trigger, entry, stop on the same reference | the chain starts at a sweep of a pool and waits for a shift; inversion and wick-CE entries are add-ons after the sweep (`ifvg_entries` `:88`, `wick_ce_entries` `:681`, both off) | `events.py:1-18` starts at the first touch of any array with no raid and no close test; `sweeps.py` enters at the reclaim of a level with no higher-timeframe level behind it | ORDER DIFFERS in both |
| a. Level first | daily / 4h array or opening gap picks the side before anything else | `ifvg_after_htf` (`:675`) gates inversion entries on the sweep reaching a higher-timeframe array; bias gates are applied when the order is finished | higher-timeframe context is a column added after the event (`enrich.py`) | ORDER DIFFERS |
| b. Window 07:00-09:30 | 7 of 17 trades | `am = (570, 660)` (`:118`); `am_from_0830` (`:1263`), `pre_0900` (`:241`), `pre_open.py`, all off | touches count from 02:00 (`events.py:42`), so the hours are in the tables, but no table is built on the pre-market range | SIMPLIFIED in engine; MISSING as a base in loop |
| b. Pre-market range | 07:00-08:29 / 07:00-07:30 / 07:00-08:00 by day type | `pm_window = (420, 540)`, one fixed 07:00-09:00 range (`:2993`) | none | SIMPLIFIED / MISSING |
| d. Trigger = body close over the wick CE | required | `wick_ce_mode = "close"` (`:2234`), `wick_ce_close_test` (`:3019`), `ifvg_hold` (`:673`) | none; entries are limits at an edge or the next bar's open | SAME as switches, off / MISSING |
| d. Inversion needs a close; two closes respected | te65, te59 | inversion gaps are built on closes (`:88`); no count of later respecting closes found | `ifvgs_bounded` (`events.py:74`) | SIMPLIFIED |
| e. Last gap of the run; gap on graded levels | te57, te58, te60 | not found | not found | MISSING |
| g. Stop beyond the wick CE | te43, te57 | `stop_mode = "wick_ce"` is the default (`:110`) | stop one tick beyond the array's far edge, or 0.20% | SAME in engine; SIMPLIFIED in loop |
| g / i. Three-array defence | te10, te57, te70 | `three_array_mode` (`:3022`), `wick_invalidate` (`:503`) | none | SAME as switches |
| h. Half off at the nearest pool | te70 | rungs before the locked draw (`draw_lock_partials`, `:323`), `run_down` (`:958`), `event_horizon_target` (`:2757`) | fixed 2R / 1R / time | SAME as switches / MISSING |
| i. Stop to cover costs after the first partial | most trades | `r_be` is in R (`:2870`); no "after first partial" trigger found | none | SIMPLIFIED |
| i. Adds only below half of entry-to-target | te62 | `add_leg_cut` (`:615`) uses the leg's discount, not entry-to-target | no adds | SIMPLIFIED |
| i. Same-size re-entry | te62 | `reentry_half = True` (`:212`), half size | none | SIMPLIFIED (opposite default) |
| Opening gap half by 10:00 | te64 | `org_ce_by = 600` (`:2997`), `org_reprice` (`:1023`) | the opening gap is not a level in any table (2023 review) | SAME as switches / MISSING |
| NFP Thursday / Friday | he trades them | `nfp_day = True` (`:198`), `nfp_thu = True` (`:202`) | `newsday.py` columns | SAME |

### Part A, Charter

| Step | ICT | Engine | Loop | Status |
|---|---|---|---|---|
| Stop schedule 25 / 50 / 75 | every plan | not found (no stop-reduction switch; `r_be` moves to break-even at one R level) | none | MISSING (also flagged in the 2022 review, step 12) |
| Halve risk after 5 wins | every plan | `loss_halving` (`:893`) covers losses only | n/a | MISSING half |
| Model 12 order: block, retest, expansion, gap in the expansion | ch32 | `ob_retests` (`:2974`) counts retests of the ENTRY block; no "gap of the expansion after the retest" entry found | none | MISSING |
| Model 12 return must be in a kill zone | ch33 | session windows gate the fill | touch-time columns | SAME |
| Model 8 one trade a week, lock in | ch24-25 | `max_trades_week` (`:206`, 0 = off); no lock-at-target stop found | none | SIMPLIFIED |
| Model 8 / 9 / 10 weekly anchor (Mon-Wed extreme) as the range | ch24, ch26, ch28 | `thu_fri_break` (`:1423`) uses the Mon-Wed extreme for side only | `swing.py` has multi-day OTE and internal / external bases, none anchored on the Mon-Wed extreme | MISSING |
| Model 2 Tuesday-open entry, Thursday time exit | ch04-05 | `tue_open_ref` (`:1833`) is a holiday-week rule, not this; no multi-day hold in the engine | `swing.py` holds across days; no weekday-open entry | MISSING |
| Model 1 OTE: 62% only, bodies, flat rules | ch01-03 | `ote` (`:689`), `ote_band = (0.62, 0.79)` (`:1485`); body-anchored leg not found | `ote.py`, `oter.py` on wick ranges at 61.8 / 78.6 | SIMPLIFIED |
| OTE with the range, breaker against it | ch02 | not found as a rule | not split | MISSING |
| Model 5 gap in the correct half of yesterday's range | ch12 | not found by name | `enrich.py` has premium / discount columns of other ranges | MISSING |
| Model 4 stop-order entry at the up-close candle's open after the old high is run | ch08-10 | `cons_ob_open` (`:1716`) is a different rule | Core review proposal 4 covers it (stop at open vs limit at close) | covered by an existing proposal |
| Model 10 exits only at opposite pools, third closes all | ch28 | `run_down` (`:958`) | `irl.py` e2i targets | SIMPLIFIED |
| Model 11 weekly room at the week's open | ch30 | `htf_resist_min_room` (`:311`) is intraday | none | MISSING |
| Model 13 near-edge entry, far-edge stop, first gap from 5m down to 1m | ch34 | `fvg_pick = "2022"` (2022 review); `stop_mode` has `"fvg_candle"` (`:110`); the timeframe cascade not found | none | SIMPLIFIED |
| 20 / 40 / 60-day range | every plan | `ipda_pools = True` (`:422`) | not a level source | SAME in engine |
| Level calibration, 10 / 20 / 30 sweeps | ch04, ch12, ch14 | not found; forex only | none | MISSING, no index version from ICT |

**Reading.** For Part B the engine holds nearly every piece as a switch but strings them after a sweep and a
shift, and its default clock starts after seven of his seventeen trades were already on. The loop has never
built an event that starts from a higher-timeframe level and enters on a body close. For Part A two things
are simply absent everywhere: the stop schedule and Model 12's order.

## Proposals (each a switch or one new loop table, ranked; none run here)

1. **"Level, run, body close" table** (Part B2; the main ORDER DIFFERS). One event when, between 07:00 and
   10:30, a 1m run takes the session's nearest swing low AND trades into a bullish level known before the run
   (daily or 4h gap, daily wick CE, opening gap edge, new day / new week opening gap, yesterday's first gap after
   09:30). Trigger: the first 1m body close back above the CE of the raid wick. Entry at the next open; switch:
   limit back at the wick CE. Stop one tick under the wick; switch: the 0.20% floor. Exit: half at the nearest
   opposing swing high, the rest at the next; abort on a body close under the CE. Placebos: the same run and
   close with no level behind it, and the same at a level shifted by the day's average range. Honest prior: low.
   Wick stops are tight, so costs per R are at their worst here, and the 1M ENTRY STUDY lost on tight stops.
   What is new is the order and the body-close trigger, which no table has.
2. **Model 12 table** (A2). 5m: an order block at the start of an expansion, a later retest into its upper
   half, an expansion away, then a limit at the near edge of the gap inside that expansion, only if the gap is
   at or beyond half of the expansion and the fill is in 02:00-05:00 or 07:00-10:00, on the side of the daily
   draw column. Stop beyond the gap's far side. Exit switch: ICT's own index numbers, 5 handles and 10 handles on
   ES and NQ, 80% off there; against the loop's fixed 2R. Placebo: the same gap with no retest before it.
3. **Stop schedule as an exit slot for every table** (A0). At 25 / 50 / 75% of entry-to-target: stop risk cut
   by 25%, by 50%, then break-even plus costs. Variants: the short form (25% at half way, break-even at 75%),
   which is the 2022 review's proposal 4, and "cover costs after the first partial" from Part B. One build
   serves all three and can be re-scored on the saved stack-grid rows.
4. **Weekly swing bases for loop part 9** (A3, A4). (a) Tuesday: with the weekly-draw column bullish, a limit at
   or below Tuesday's 00:00 open during 02:00-10:00, stop 0.5%, no target, flat at Thursday 08:30 (switch:
   09:30; Friday). Placebo: the same from Monday's and from Wednesday's open. (b) Model 8: after the Monday to
   Wednesday high forms by a raid of an earlier high of the week, a limit in the first gap above half of the
   anchor range, one trade a week, target = lock in a fixed distance then trail. Wide stops keep costs near
   0.01R, which is where the loop is heading. Count first, with no trades: how often Tuesday makes the week's
   low or high (ICT: 70%), and how often Thursday's New York session makes the low of a down week.
5. **Pre-market range table for release days** (B2 step b). On 08:30 release days the range is 07:00-08:29; the
   release takes one side; entry on the first 1m close back inside; target the other side; plus the fade at two
   projections of the range inside 08:50-09:10 (te58). Send this to the news-day thread rather than building it
   twice. Placebo: the same on non-release days.

Not proposed: the market maker stage entries (B3; still no rule for labelling stages that a machine can
apply), level calibration and the standard-deviation "Grail" of Model 5 (forex pips, no index version from
ICT), COT models (rule 12), sub-minute scouts (no data), and OTE with-range / breaker against-range (A5),
which is better folded into the next OTE batch as one extra column than run as its own table.

## What this review did not do

- It did not view frames. "This candle / that level" in the 17 trades is resolved from the notes; entry prices
  and exact minutes are in the notes only where ICT spoke them.
- About 110 timestamps were looked up in the captions and about 30 corrected (see the top). The rest, mostly in
  A6 and B4, are the notes' own and may be minutes off.
- Engine switches were checked for existence and comment, not for behaviour. "Not found" means a search of
  `strategy.py` by the obvious names found nothing, which is weaker than proof of absence in 10,865 lines.
- The 41 silent Trade Executions videos were not re-read; their trades are in `runs/ict_calls_2026-11-17/`
  (PR #107).
