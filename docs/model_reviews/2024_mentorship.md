# Model review: 2024 Mentorship (51 videos, 50 spoken)

Written 2026-12-03 for Mase's ask: separate reviews per model series, to make sure nothing is missed about how
each trade is designed and the order of its steps. Template: `docs/model_reviews/README.md`. No backtests were run.

## How to read this

- Sources: the per-video notes `mentorship/notes_2024/NN_*.md` (all 50 read for this review) and the captions in
  `data/ict_captions/PLVgHx4Z63paaM41aubnHOmqfeNjSAoBCV/`. Video 30 is silent (empty caption file). "L29" = lecture 29.
- Timestamps are video positions from the notes. Text in "double quotes" was checked against the captions in this
  review (14 passages). Everything else is the note's paraphrase with the note's timestamp and was not re-checked.
- All times New York. Handles are NQ handles (ICT trades NQ in this series); ES is roughly a quarter.
- Step letters follow the template: a bias / draw, b day and time, c liquidity event, d displacement / shift,
  e PD array, f entry, g stop, h targets, i management.
- Only what is new or different from the 2022 and 2023 reviews is listed. The 2022 chain (pool taken, shift, the
  leg's gap) is used throughout 2024 unchanged and is not repeated.

## The one thing to take away

The 2022 and 2023 series start a trade from a liquidity raid. The 2024 series, taught to a beginner ("Caleb"),
starts from two things that are known at 09:30 before any raid: **the size and side of the opening range gap**
and **the first fair value gap after 09:30**. ICT calls the result a complete model (L29 ~35:10: "you have an
entire trading model right there and you're done in 30 minutes"). Its order is: gap size filter, bias toward the
middle of the gap, first gap 09:31-10:00 in that direction, most of the position off at mid-gap.

The second thing 2024 adds is a long list of **days and mornings not to trade** (after a large range day, small
gap, no news, Monday, holiday, NFP week, decoupled indices, price camping inside gaps). ICT spends more of this
series on when to stand aside than on entries.

Neither exists in the improvement loop. The engine has the pieces as cards and switches but not the model as one
sequence, and its default gap-size rule points the other way from this series (section 3).

---

## 1. The models, step by step

### N1. Opening range gap, mid-gap model (the series' main model)
Videos: L29 (~25:00-59:00, ~1:04, ~1:09, the full statement); also L05 ~1:25, L13 ~38:00-50:00, L14 ~26:00-59:00,
L18 ~8:00-31:00, L22 ~15:00-37:00, L25 ~21:00-49:00, L36 ~1:19-1:27, L40 ~1:24-1:28, L43, L44 ~40:00, L47 ~20:00.
NQ, 1m RTH chart (15s optional).

- Definitions. Opening range gap (ORG) = previous RTH settlement to the 09:30 first print; the settlement is the
  close of the 16:14 1m candle on an RTH chart, Friday's for a Monday (L47 ~5:00-12:00; L34 ~0:15). Opening range
  = 09:30-10:00, never 15 minutes (L10 ~10:01; L49 ~1:44). Open above settlement = premium gap, below = discount
  gap (L14 ~39:30).
- a. Bias comes from the gap alone, for the first 30 minutes only: premium gap = short toward mid-gap, discount
  gap = long toward mid-gap. No daily or session bias needed: "You don't even need to be right on the bias"
  (L13 ~38:54). Never short simply because it opened lower (L47 ~31:00).
- b. Filter first: "you're looking for a gap of 40 handles or more ... the larger above 40 handles the better"
  (L29 ~50:19); "there has to be 40 handles from previous settlement price to where we open" (L29 ~1:09:13).
  Other statements of the threshold: under 30-40 = "little unchanged ... I'm right away going to sit on my hands
  and wait till 10:00" (L17 ~9:38-9:50); 20-30 = "significant" (L18 ~8:00); 45-50 minimum, 75 preferred
  (L44 ~40:00; L36 ~8:00; L40 ~1:26). Window 09:30-10:00.
- c. No raid is required. The profile he likes: price first clears a minor low (discount gap) and then goes to
  mid-gap (L18 ~10:00; L25 ~27:00: on a premium gap "any move below a short-term low sets up a trade to half
  the gap").
- d. None required in the plain form. The inversion form (N2) adds one.
- e. The first fair value gap whose middle candle is 09:31 or later and before 10:00, on the 1m chart, in the
  direction of mid-gap. It cannot use the 09:30 candle (L16 ~20:00; L19 ~1:00; L28 ~1:14; L29 ~34:00, ~55:00).
- f. Limit at the gap's near edge: long at candle 3's low plus one tick, short at candle 3's high minus one tick
  (L28 ~30:00, ~41:00; L14 ~1:53:52, "this candle high ... minus one tick"). At 75+ handles ICT himself enters
  at the first print without waiting for the gap (L44 ~40:00).
- g. Beyond candle 1 (one-contract trader) or candle 2 (maximum leverage) (L28 ~20:00). See N5 for all stop rules.
- h. 50% of the gap. "70% of the time in the first 30 minutes" (L29 ~35:10); it is a strike rate for the level,
  not for the trade: you still need the entry (L14 ~40:00-47:00). After mid-gap is hit and the next low is
  taken, about 80% odds of a three-quarter closure (L14 ~1:34). If an NDOG or NWOG lies inside the gap beyond
  mid-gap, it is the next target (L22 ~33:00); overlapping opening gaps beyond mid-gap mean expect 3/4 or full
  closure (L49 ~1:28).
- i. Once a short-term low breaks, move the stop to cover costs and (with more than one contract) take a partial
  below it. Take "75 to 80% off of the trade at the mid Gap" (L29 ~58:31); the rest may try for the full fill
  with the stop above that short-term low. Hold until stop or target while mid-gap has not traded (L29 ~1:04).
  If mid-gap is not hit by 10:00 it is still the draw later (L25: hit ~10:30; L49 ~1:36). One trade, win or lose.
- Required: the gap size, the first gap after 09:30, the direction toward mid-gap. Invalidations and exceptions:
  - Very large gap (several hundred handles): do not take the first gap; let price make and run the initial high
    of the day, then expect the retracement (L31 ~7:00-11:00).
  - Low-resistance run day with untaken liquidity in the gap's direction: "throw out" the 70% (L48 ~1:00, ~1:23).
  - NFP days break the statistic (L42 ~1:42). Counter-examples shown: L15 (quarter fill only), L22 (Sep 3).
  - Day before FOMC: do not use the near edge; wait for the wick past the gap, sell inside it (L29 ~18:00-36:00).
- Mechanical variants ICT hands out as things to back-test:
  - ORG turtle soup (L40 ~1:26-1:28): gap down, price breaks a minor low; take the down-close candle that pierced
    it; buy stop at that candle's open; target mid-gap; no fill if price keeps falling.
  - Coin-flip baseline (L17 ~1:42): direction by coin, enter at the first return to the ORG, stop at the other end
    of the opening range, risk 0.25%.
  - Premium gap frame (L25 ~21:00-49:00): a bearish array forming between the breaker candle's low and the ORG
    upper quadrant; target mid-gap, then the lower quadrant.

### N2. First presented fair value gap as the day's level (Caleb's model, inversion form)
Videos: L14 (~29:00-38:00, ~1:40-2:02), L16 ~20:00-43:00, L21 ~6:00, L32 (~16:00-52:00, his live trade), L36
~26:00, ~1:40-1:47, L43 ~18:00-35:00, L45 ~56:00. NQ, 1m with 15s for the entry.

- a. As N1 (toward mid-gap), or the NDOG / NWOG draw of N3.
- b. 09:31-10:00 for the gap; the trade can come any time that day. "Cut bait" at 10:15 if nothing (L43 ~39:00).
- c/d. Price must first trade THROUGH the first presented gap, come back to it, hold it from the other side (it
  is now an inversion), and displace away with a body close. "A plain retrace into the FVG is not the trade"
  (L43 ~33:00, note). Do not enter just because price is inside it (L36 ~26:00).
- e/f. The first 15s gap after that displacement is the entry (L43 ~18:00; L36 ~1:40). In L14's form the entry
  is the limit one tick inside the inverted gap's candle.
- g. One tick past the CE of the wick beyond, if an immediate rebalance formed; otherwise beyond the high
  (L14 ~1:57-1:59). If that stop is hit the gap is reclaimed the other way: reverse (L14 ~1:58).
- h. ORG three-quarter level, then the NDOG area (L14 ~2:01); or mid-gap (L43).
- i. A valid inversion leaves part of the old gap open on the return, bodies stay in the near half
  (L14 ~1:41-1:43; L35 ~44:00).
- Carry: extend each day's first presented gap for about three trading days (L21 ~6:00; L32 ~16:00). If 09:30
  opens inside yesterday's, yesterday's governs today and today's own first gap may not matter (L32 ~20:00-25:00).
  Late in a non-trending day price returns to it (L32 ~1:03). Same idea at 00:00-00:30 for London (L14 ~2:29).
- No trade that day once price has "done too much" without returning to it (L20 ~1:05).

### N3. Opening-gap magnet (NDOG / NWOG draw with equal highs or lows in front)
Videos: L03 (~18:00-56:00), L04 (~9:00-34:00), L13 ~6:00, L11 ~3:04-3:18, L16 ~29:00-33:00, L20 ~26:00, L21
~24:00-33:00, L34 ~1:31-1:42, L49 ~1:14-1:30.

- Definitions. NDOG = the 16:59 candle's close to the 18:00 open (Mon-Thu), belongs to the next trading day,
  kept 5 trading days. A second form uses the 16:14 RTH settlement to the 18:00 open; use it when the first has
  no gap (L34 ~1:31-1:42). NWOG = Friday 17:00 to Sunday 18:00, 5 weeks for beginners, 60 trading days maximum
  (L03 ~28:00; L16 ~32:30; L18 ~1:26). CE only marked when the gap is 20+ handles (L11 ~6:00).
- a. Direction = the side where most of the last five NDOGs and NWOGs sit, even if already traded into (L03
  ~38:00-43:00; L04 ~26:00, "80% or higher"). Strongest: relative equal highs just below a gap above (bullish)
  or equal lows just above a gap below (L13 ~6:00); an NDOG nested inside an NWOG (L16 ~29:00).
- b. 08:30 "spools" with or without news (L04 ~9:00). If price is sandwiched between two gaps before 08:30 with
  nothing to lean on, wait (L04 ~12:00).
- c. Give the first 30 minutes after 07:00 / 08:00 / 09:00 a chance to run the wrong way first (L03 ~43:00).
- d/e/f. Then a shift, breaker or inversion gap; entry by N5.
- h. Where are the equal highs; how far beyond = the nearest opening gap; split it into quadrants; exit at the
  nearest quadrant plus one tick, CE is the stretch (L11 ~3:04-3:18). For overlapping gaps the target is the
  nearest extreme of the cluster (L49 ~1:14). "Event horizon" = the midpoint between two gaps (L16 ~30:00).
- Invalidation / filter: several gaps layered close together between price and the target = a high-resistance
  run, chop; widely spaced gaps = clean runs (L20 ~30:00; L21 ~24:00-33:00).

### N4. Beginner bias frame: the 07:00 rule, smooth against jagged
Videos: L01 (~1:08:00-2:06:00), L02 (~49:00-1:38:00), L06 ~9:00, ~36:00, L11 ~1:46-1:50, L24 ~11:00-22:00.
15m / 5m / 1m only; no higher-timeframe draw.

- a. Smooth relative equal highs or lows are the draw; jagged price has already been raided (L01 ~1:09:59, the
  "shark attack" passage). Best pair: the left high slightly higher than the right (L01 ~1:14:00).
- b. Only pools formed at or after 07:00 count for a beginner; at 08:00 or 09:00 look back to 07:00 and no
  further (L02 ~49:00, ~1:38:30). "Pre-market range" = the first 30 minutes of 07:00, 08:00 or 09:00; the
  opening range is the 30 minutes after it (L01 ~1:51:00).
- c. Expect the first 30 minutes of the hour to run opposite the draw. If both sides are smooth, the first side
  taken is the trap and the second is the target (L01 ~1:53:30; L11 ~1:46; L16 ~21:30).
- d-f. After the trap: the first gap inside the leg that ran the stops, used as an inversion, is preferred over
  the breaker (L02 ~1:16:00-1:28:00). Entry zone near equilibrium of target-to-equal-lows (L01 ~2:00:00).
- h. The smooth pool; then stop for the day (L02 ~2:36:30).
- Bellwether version (L24 ~11:00-22:00): mark the 15m equal highs and lows before 08:30; which one the 08:30
  move takes is a clue for 09:30. "Caleb's strongest": a short-term high taken, then a short-term low, then a
  gap or inversion gap in the new direction (L33 ~16:00).

### N5. Entry, stop and management rules (these fill slots e-i of every model above)
Videos: L07 ~2:02-2:30, L08 ~2:12-3:12, L20 ~1:39-1:44, L26 ~1:00-1:02, L28 (whole), L36 ~1:47, L48 ~1:08-1:28,
L49 ~1:40-1:47, L19 ~18:00-57:00, L13 ~30:00.

- e. Which gap or block: draw the dealing range, mark equilibrium and quadrants; a bullish candidate "must be at
  or below the quadrant level" (L48 ~1:12:13); arrays beyond the far quadrant are for management, not entry
  (L48 ~1:24). Frame the trade from the array to the target and enter only in the far half from the target
  (L40 ~1:22). With stacked gaps expect the farther one to be reached (L31 ~21:00; L51 ~10:00).
- e. Requirements on the array: displacement off it before entry (L33 ~8:00); never one array alone (L14 ~1:36);
  CE touched once and left, a second visit is likely to fail (L33 ~48:00); one or two candles inside then leave
  (L34 ~0:57); the far half stays open (L28 ~55:00); bodies never close past CE (L28 ~32:00). An immediate
  rebalance on the very next candle is the one full re-delivery that is strong (L17 ~27:00-33:00).
- f. IOFED = limit at the near edge, one tick in (L07 ~2:02-2:26). Scale: 6 at the edge, 4 at CE (L08 ~2:12);
  Caleb: the gap's low for shorts, no chasing the wick (L49 ~1:47). Re-entry into an array must be on a new
  candle (L37 ~2:06). Order block: the whole run of consecutive opposite candles; the trigger is the opening
  price of the first one being crossed, no close needed (L07 ~2:31; L08 ~1:18; L14 ~2:52-2:58, "trade to it and
  below it one tick that activates"). "Indigo": a block with a volume imbalance on it, into a purge of equal
  lows, stop at the purge low (L38 ~51:00, ~1:15).
- g. Stop by condition: candle 2 plus one tick in low resistance, candle 1 in high resistance or near the range
  extreme (L49 ~1:40); high-resistance day = "at least two times this range" of the gap, likely a micro
  (L36 ~1:48:09); low-resistance day = one tick past CE (L36 ~1:49); advanced = wick CE plus two ticks
  (L08 ~3:02). The stop must allow a stacked second gap (L48 ~40:00). Order block stop at its mean threshold
  (L06 ~1:12) or its high plus a tick (L24 ~2:27). Kill the trade on a body close beyond the stop reference
  (L07 ~1:52), or if the rejection block beyond an order block is taken (L14 ~2:59).
- h. Room: the setup must offer about 20 handles to take 10-15 (L07 ~3:10; L28 ~1:39; L31: 18 = pass). Easy
  targets: one quarter of the range beyond the broken extreme (L08 ~2:40; L18 ~18:30; L51 ~1:30); measured move
  1.0, exit between 1.0 and 1.5 (L05 ~57:30); nearest quadrant of the next opening gap (N3).
- i. Stop management, in his words: "when the trade moves halfway to that first partial if you move your [stop]
  to cover costs" (L20 ~1:42:46); "once they get to 25% of what you think the profit Target is then if you want
  to take it to break even" (L26 ~1:02:32). High resistance: do not trail, cover costs or hold, re-enter if
  stopped (L49 ~1:54). Low resistance: limits at targets, relaxed stop (L48 ~1:39).
- i. Partials: every broken short-term high is a partial candidate, taken instead of moving the stop (L13
  ~30:00); a swing past 50% of the run = partial on the first pass (L10 ~2:34). Targeting a PREVIOUS DAY low:
  no partial on the first pierce, wait for the next short-term low to form and break (L19 ~18:00). Dynamic
  trailed partial: one contract on a stop one tick above each prior 1m candle high, core stays on (L19 ~20:00,
  ~51:00). Runner: one contract off per new swing high (L38 ~1:27). Layered limits just before the target
  (L51 ~7:00).
- i. After the fill: the far half open means price must accelerate; a full fill must be followed at once by
  speed and large candles or the idea is suspect (L08 ~3:02). Past 50% of the range to the target low, delivery
  should speed up (L19 ~41:00). A failed gap is probably an inversion forming: trade it the other way at half
  size (L28 ~52:00). Re-enter after a tight-trail stop-out while the idea stands (L20 ~5:30).

### N6. Days and mornings not to trade (step b for every model)
ICT, L07 ~3:30:00 (note): there has to be a rule for days you are not allowed to touch.

| Condition | Rule | Where |
|---|---|---|
| Morning after a large range day | "not to try to trade the morning session after a large range day because it could be fickle"; trade from 13:30. Large = range above the last three days' average. | L22 ~7:37-7:57 (quote); L27 ~21:00; L48 ~8:00 |
| Small opening gap | under 40: wait for 10:00 or skip; ~12-20: skip the AM, trade lunch / PM / last hour; shrinking before 09:30 = muddy | L17 ~9:38; L32 ~20:00; L44 ~42:00; L27 ~16:00 |
| No medium / high news in the AM | rangy AM; trade the PM, sweet spot 13:30-14:30 | L03 ~4:00, ~1:20:00; L25 ~28:00 |
| No-news Monday | trade 07:00-09:30 only, not the AM | L49 ~6:00-12:00 |
| Monday before CPI / PPI | one early chance, no re-entry | L06 ~11:30-19:00 |
| NFP week | new traders Monday and Tuesday only; done by Wednesday's open | L38 ~12:00; L40 ~3:00; L50 ~8:00 |
| NFP / CPI / PPI / FOMC release | never ahead; 15 minutes minimum; then only when gap CEs are respected again | L24 ~8:00; L40 ~38:00; L42 ~5:00 |
| Fed chair speech | none during and 15 min after; 09:00-10:00 speech = trade before 08:00; PM speech = setup by 10:30 or none | L37 ~5:00, ~1:12 |
| Day before FOMC | AM only, light, wait for the wick | L29 ~11:00-18:00 |
| Holiday | no Friday before a holiday weekend; no day after a holiday; holiday weeks range-bound | L21 ~4:00, ~28:00; L50 ~2:00 |
| Jackson Hole week | early in the week only, partial early | L11 ~30:00; L14 ~53:00 |
| TGIF delivered | week retraced 20% = stop for the week | L10 ~2:00:00 |
| Weekly objective hit | done for the week | L24 ~12:00; L40 |
| Decoupled NQ / ES / YM | no low-risk entry; wait for re-sync, often after lunch | L45 ~7:00; L37 ~1:32 |
| High resistance | price camping in gaps or revisiting them; one contract, wide stop, no trailing | L36 ~2:09; L43 ~51:00; L49 ~1:57 |
| 50 / 50 | both sides can be framed = no trade | L20 ~52:00; L07 ~1:24:00 |
| Nothing by 10:15-10:20; 09:00 hour inside one candle | done for the morning; wait for 10:00 | L43 ~39:00; L07; L51 ~3:30 |

Low-resistance recipe, the positive version (L49 ~2:08, ~2:29, note): medium or high news at 08:30 or within the
first hour, not a Monday, obvious clustered NDOG / NWOG draws, ORG at least 45 handles (75 preferred).

### N7. Smaller named models
- **PM session** (L03 ~1:26:00; L27 ~1:22-1:31; L44 ~47:00; L24 ~1:44). b. Be there at 13:30; 13:30-14:00 is the
  PM opening range and forms the PM's first pools and gaps; if nothing, 14:00-15:00; then 15:00 to the close.
  a. The draw is whichever of the lunch high / low or the day's high / low is obvious; write it down before
  13:30. A bond auction at 13:00 is a driver only on days with no morning news (L03 ~1:08:30).
- **Lunch macro** (L10 ~30:01; L12 ~28:00-34:00; L14 ~2:09). b. 11:30-13:30. c/h. At 11:30 look back for the
  FIRST low (after a bullish morning) formed after 10:00; the lunch run seeks the stops under it; after 13:30
  the morning direction may resume. If the morning gave nothing, fade the morning run from 11:00-11:30 (L09
  ~47:00).
- **Asia protocol** (L05 ~32:00-55:00; L42 ~1:20-1:24). Only when the next New York morning has no 08:30-10:00
  news. 1 no trade at 18:00; 2 price leaves the NDOG and takes a short-term high; 3 crosses back through the
  gap and takes a short-term low (initial buy-side and sell-side set); 4 if it only drifts, skip; 5 at 19:00
  the retrace into the gap is the trigger; 6 entry in the wick below the body of the down-close candle; 7 stop
  below the gap's CE, to break-even once the equal high is taken. Window 19:00-21:00; macros 18:50-19:10 and
  19:50-20:10. Target = measured move 1.0 to 1.5.
- **TGIF, 2024 form** (L05 ~1:36; L06 ~1:06; L10 ~1:56-2:10; L36 ~1:27). Can start at 13:00 Thursday. 20% of
  the weekly range = first partial, 30% = target. If Friday does not deliver it, expect it Monday. If Thursday
  already did, no Friday trade.
- **One shot one kill, held overnight** (L23; L24 ~2:06-3:03; L37 ~8:00). One heaviest-size idea a week from the
  weekly prep. Entry: turtle soup above an hourly high into a bearish order block validated on a lower
  timeframe; stop above the block plus a tick; target the CE of a daily gap; same-day adds only 14:30-15:00
  while the high holds, else after midnight; limit cover a few points early.
- **Wick CE model** (L08 ~5:00-16:00; L26 ~43:00-1:09). Treat every swing wick as a gap; its midpoint is the
  level. Bodies building at a wick CE with everything leaning one way = continuation (L26 ~49:00). Stop one
  tick above the order block's opening price (L26 ~1:00).
- **Overnight range map** (L44 ~9:00-13:00, ~1:05). High and low of 00:01-04:59, quadrants; only when overnight
  was a consolidation; bullish arrays just below a graded level; extensions -0.5 and -1 as targets.
- **London range as the morning draw** (L47 ~14:00-22:00): London high and low 02:00-05:00 are the 09:30-noon
  draws; prefer smooth London equal highs over a nearby single high. Also the last three (L19 ~8:00) or five
  (L44 ~1:10) daily highs and lows, which stay live after being traded through.
- **Macros** (L07 ~2:40-3:08; L48 ~1:12): every hour xx:50 to xx:10; 08:30 is the only 30-minute one; last
  hour 15:15-15:45 and 15:45-16:00. In a macro prefer the gap, else the block, else a short-term high / low.
  ICT also says a "silver bullet" exists in every hour (L48 ~55:00); standing rule 6 applies, so it is not re-proposed.
- **News days**: covered by `docs/ict_news_calendar_rules_2026-12-03.md`. New here: two reports at 08:30 = the
  first run is not the Judas (L46 ~18:00); split 08:30 and 10:00 news = first run fake (L48 ~4:00); FOMC 14:30
  goes opposite to 14:00 about 70% of the time (L11 ~58:01).

---

## 2. Where the 2024 series contradicts another series

| Topic | 2024 Mentorship | Other series |
|---|---|---|
| Trading inside 09:30-10:00 | the main model enters there (L29) | 2023: wait the opening range out, enter from 10:00 (067 ~26:00) |
| What starts a trade | gap size and the first gap after 09:30; no raid needed (L29, L13 ~38:54) | 2022: pool taken first, required (Ep 2); 2023 M1 the same |
| AM session and pools | from 07:00; only pools formed after 07:00 (L02 ~49:00) | 2022: 08:30-11:00, first 15m swing before 08:30 (Ep 5); 2023: 09:30, session-range pools (067) |
| Entry price in a gap | near edge, one tick in (L07, L28) | 2023: CE or near edge by depth rules (102 ~1:09:00) |
| Break-even | cover costs at half-way to the first partial (L20); break-even after 25% of the target (L26) | 2022: cut risk 25% at 50%, break-even at 75% (Ep 41); 2023: after the first partial (032) |
| Order block trigger | cross of the first candle's open, no close (L08, L14) | 2023 early videos: a close; Core Content: the single last candle (cc05_014) |
| Breaker zone | the body, upper half only (L18 ~1:19) | Core Content full range (cc04_005); 2023 A-to-B leg (070) |
| NWOG life | 5 weeks for beginners, 60 trading days maximum (L16 ~32:30) | 2023: 60 trading days (051); the series disagrees with itself until L16 settles it |
| Lunch | 11:30-13:30 (L10 ~30:01) | 2023: 12:00-13:30 (067); 2022: 12:00-13:00 no-trade (Ep 5) |
| Fib for entries | OTE levels inside the dealing-range picker (L48 ~1:08) | 2023: "never for entries" (061 ~1:34:00) |
| Turtle soup | entered through a gap after the pierce (L24 ~2:33) | 2023 M10: no shift needed (022 ~2:47:29) |
| Mondays | skip except NFP week (L06 ~24:00), later "I trade them with rules" (L49 ~9:00) | 2023: both stated (065B, 101) |
| After a large range day | no AM, since "1995, never deviated" (L27 ~21:00) | Core Content agrees (per L22 ~19:00); 2023 engine default trades it |
| Frequency | one trade a day, win or lose (beginner framing) | Mase's standing rule 10 allows several |

Beginner framing matters: one contract, 1% risk, one trade a day, no pre-07:00 levels and the Monday / NFP-week
bans are stated as rules "for Caleb". ICT says experienced traders may ignore most of them (L32 ~28:00).

---

## 3. Gaps against the code

Checked: `mentorship/strategy.py` and `cards_rules.py` for switches (by grep, not a re-audit), and every table in
`runs/loop/`. "Not found" means a search for the obvious names returned nothing.

### 3a. Engine

| Step | ICT (2024) | Engine | Status |
|---|---|---|---|
| N1 order | gap size, then direction, then the first gap after 09:30, with no raid | the ORG is a draw inside the normal raid-shift-array chain (`cards_rules.org_play`, `cards_rules.py:258`; called at `strategy.py:5851`, `:6507`). The gap gives a target, not the direction or the entry | ORDER DIFFERS |
| N1 b size filter | 40+ minimum, 75 "really good", larger is better; several hundred = wait | default `org_size="buckets"` (`strategy.py:2995`): under 20 none, 20-75 play, **75-120 none**, over 120 near quadrant only. `min30` / `min40` modes exist | CONTRADICTS as defaulted (the bucket rule is the scorecard tie pick ORG-SIZE B; it drops the sizes this series likes most) |
| N1 h target and split | mid-gap, 75-80% off there, rest to the full fill | default `org_after_ce="continue"` = far edge (`strategy.py:2996`); "done" = CE; no 75-80% split tied to the ORG play found | SIMPLIFIED |
| N1 deadline | 70% by 10:00 but still the draw later | `org_ce_by=600` drops the draw at 10:00 (`strategy.py:2997`) | SIMPLIFIED |
| N1 e first gap after 09:31 | defined | `fpfvg_def="time"` (`strategy.py:2984`; `cards_rules.fpfvg_of`, `:56`) | SAME |
| N2 inversion form | through it, back, hold, displace, 15s gap | the first presented gap is a PD array and passes `fvg_valid` (`strategy.py:2986`); the through-and-back sequence as a trigger not found | MISSING |
| N2 carry | about 3 days | `fvg_carry_days=20` (`strategy.py:2985`) | SIMPLIFIED (longer) |
| N3 gap-cluster direction | side with most of the last 5 NDOG / NWOG | not found (`gap_cluster`, `ndog_cluster` return nothing); NDOG / NWOG are levels (`nwog_keep=5`, `strategy.py:219`; `ndog_life`, `:3572`) | MISSING |
| N3 h target quadrant | nearest quadrant of the next gap | `event_horizon_target` (`strategy.py:2757`); quadrant-of-next-gap exit not found | SIMPLIFIED |
| N4 07:00 pools | only pools formed after 07:00, first side is the trap | pre-market pools are the 07:00-09:00 high / low (`pm_window`, `strategy.py:2993`); "first side taken is false, second is the target" not found | SIMPLIFIED |
| N5 e dealing-range picker | array at or beyond the far quadrant / equilibrium | premium / discount gates exist (2023 review); the quadrant version not checked | not checked |
| N5 f IOFED | near edge, one tick | `entry="edge"` / `"iofed"` (`strategy.py:109`, `:842`, `:2552`); default `"ce"` | SAME as a switch |
| N5 g stop by condition | candle 1 or 2 by day type; 2x gap on high-resistance days | `stop_mode` has `fvg_candle`, `fvg_c1_low`, `wick_ce` (`strategy.py:110`); no day-type choice | SIMPLIFIED |
| N5 i cover costs at half-way, break-even after 25% | stated | `be_mode` options (`strategy.py:2955`) and `r_be`; neither rule found | MISSING |
| N5 i partial rules | each broken swing; previous-day-low rule; one contract trailed per 1m candle | ladder partials at levels; the trailed-partial and the previous-day-low rule not found | MISSING |
| N6 large range day | no AM the next morning | only in the separate `nar_` model: `nar_day_skip` with `prev_big` at 1.5x the 20-day average (`strategy.py:3654-3656`); main engine: not found | MISSING in the main engine |
| N6 small gap | wait or skip | `org_size` returns no ORG play; the day is still traded by other models | SIMPLIFIED |
| N6 no-news AM, trade PM | stated | `pre_0900_no_news` (`strategy.py:3106`) is a different rule; not found | MISSING |
| N6 Monday, NFP week, holiday, FOMC eve, decoupled, high resistance | stated | `monday_mode` (`:1414`), `nfp_week_block` (`:199`), `holiday_week_skip` (`:3135`), `fomc_eve_risk` (`:1212`), `decoupled_mode` (`:1522`), `skip_high_resistance` (`:2711`) | SAME as switches |
| N7 lunch macro | 11:30-13:30, target the first low after 10:00 | `lunch_macro_entry` on, window 11:50-12:30 (`strategy.py:2522-2523`) | SIMPLIFIED |
| N7 TGIF 2024 | Thursday 13:00 start, deferred to Monday, stop for the week at 20% | `tgif*` switches (`strategy.py:231`, `:1046-1051`, `:1438-1444`); those three additions not found | SIMPLIFIED |
| N7 Asia protocol | 7 steps around the 18:00 NDOG | `asia_session` window (`strategy.py:2269`); the protocol not found | MISSING |
| N7 overnight range map 00:01-04:59 | quadrants as a grid | overnight range exists for other rules (`min_on_range_frac`, `:1398`); the graded map not found | MISSING |
| N7 macros | every hour xx:50-xx:10 | `macro_gate_set` has six windows (`strategy.py:3131`) | SIMPLIFIED |

### 3b. Improvement loop

| Step | ICT (2024) | Loop | Status |
|---|---|---|---|
| N1 whole model | gap size, direction to mid-gap, first gap after 09:31, 75-80% off at mid-gap | no table uses the 09:30 gap at all (the RTH settlement is not a level in `events.py`, `sweeps.py`, `clock.py`). The nearest earlier test is the plain 09:30 gap fade in `runs/single_ideas_2026-11-16/` (+0.02R 2019-22, -0.03R 2023-26, every gap size, entry at the open) | MISSING |
| N1 the 70% claim itself | mid-gap traded 09:30-10:00 on 70% of days with a 40+ gap | never measured | MISSING (a count, not a trade) |
| N2 first presented gap | the day's level, 3-day life, inversion entry | `events.py:180` scores first returns to any gap; the first gap after 09:31 is not marked | MISSING |
| N3 NDOG / NWOG | draw, cluster side, quadrant target | arrays only: first return to an NDOG (5 days) or NWOG (60 days) as an entry zone (`events.py:154`); `nwog_bias` column in `enrich.py:54` | ORDER DIFFERS (the gap is ICT's target, the loop trades it as the entry) |
| N6 day filters | large range yesterday, gap size, news / no news, Monday, holiday, NFP week | `news_big` / `news_any` columns (`enrich.py:29`); no column for yesterday's range, the 09:30 gap size, holiday or NFP week | MISSING |
| N4 post-07:00 equal highs / lows | the pool, with the first side false | sweep levels are previous day / week, overnight, Asia (`sweeps.py`) | MISSING |
| N7 lunch macro | 11:30-13:30 against the morning, to the first swing after 10:00 | `macro.py:40` has 11:50-12:10 as a window with generic exits | SIMPLIFIED |
| N7 PM opening range 13:30-14:00 | sets the PM pools | `clock.py:15` `pm_cont` enters at 13:30 with the AM move | ORDER DIFFERS |
| N5 management | cover costs, partial per swing, trailed partial | fixed exits (2R, 1R, 60 minutes) | MISSING (same finding as the 2023 review) |
| N7 Asia | 19:00 retrace into the 18:00 gap | touches are scored 02:00-15:30 only (`events.py:42`) | MISSING |

Reading: the 2024 series is the least-tested of the three reviewed so far, because its main model is built on a
level the loop does not have (the 09:30 gap against the 16:14 settlement) and on day-type filters the loop has
no columns for. The honest prior is still low: the plain gap fade already measured about zero, and every edge
found so far has been smaller than costs. What is untested is whether the size filter, the first-gap entry and
the day filters change that.

---

## 4. Proposals (each a switch or one new table; nothing run here)

1. **Count the 70% first.** For ES / NQ / YM 2019-22: share of days where the ORG midpoint trades 09:30-10:00,
   by gap size bucket (under 20, 20-40, 40-75, 75-120, over 120 NQ handles), premium against discount, and by
   N6 day type. Also the share reaching 3/4 after mid-gap plus the next low. No trades, no holdout look. If the
   40+ buckets are not clearly above the small ones, proposals 2 and 3 lose most of their case.
2. **ORG mid-gap table (N1).** New loop table: gap of at least X handles (40 / 75); direction toward mid-gap;
   entry A = limit one tick inside the first 1m gap whose middle candle is 09:31-09:59 in that direction, entry
   B = the 09:30 print for 75+; stop beyond candle 1 (and candle 2 as the alternative); 80% off at mid-gap, rest
   to the full fill or the stop at cover-costs; flat 10:00 against flat 12:00. Placebo: the same rule mirrored
   (away from mid-gap). Includes ICT's own coin-flip baseline (L17) as the control row.
3. **Day-type columns for every existing table (N6).** Add to `enrich.py`: `prev_big` (yesterday's range above
   the 3-day average), `org_handles` (bucketed), `no_am_news`, `monday`, `nfp_week_late` (Wed-Fri), `holiday_adj`.
   Then re-read the existing 1,288 hypotheses' AM rows split by `prev_big` and by the L49 low-resistance recipe.
   Cheap, and it tests the part of this series ICT repeats most.
4. **First-presented-gap inversion table (N2).** Price trades through the first gap after 09:31, returns, a 1m
   body closes away from it; entry on the next same-direction gap; stop past the first presented gap; target
   mid-gap or the nearest NDOG / NWOG edge. Also score the previous day's first presented gap as a level on days
   that open inside it (L32).
5. **Engine `org_size="min40"` against the bucket default, plus two exits.** One screen: `org_size` buckets /
   min40 / a new "min40 with over 300 wait" mode; `org_after_ce` done / continue with an 80% split at CE;
   and the two stop rules as exit switches (cover costs at half-way to the first partial; break-even after 25%
   of the target). This checks whether the tie pick ORG-SIZE B is costing the engine its best gap days.

Not proposed: the Asia protocol (needs evening bars and ICT calls it his least favourite session), one shot one
kill (one discretionary idea a week), the high / low resistance label as a filter (it is known only after the
morning has traded), and anything named Silver Bullet (standing rule 6).

## 5. What this review did not do

- It did not re-watch videos. 14 quoted passages were checked against captions; the rest rests on the notes.
- It did not re-audit engine switches; statuses in 3a come from searching switch names and reading their
  comments. "Not found" can mean a different name. The premium / discount quadrant gate was not checked.
- It did not check whether the engine's ORG play was ever screened alone by gap size.
- Video 30 is silent and has no note. The ICT calls from this series were scored earlier (PR #87).
