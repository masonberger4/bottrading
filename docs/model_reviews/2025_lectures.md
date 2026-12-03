# Model review: 2025 Lecture Series (83 videos, 75 spoken)

Written 2026-12-03 for Mase's ask: separate reviews per model series, to make sure nothing is missed about how
each trade is designed and the order of its steps. Template: `docs/model_reviews/README.md`. Method:
`docs/extraction_method.md`. No backtests were run.

## How to read this

- Sources: the topic digest `mentorship/digests/m2025_draft_rules.md` (all of it), the per-video notes
  `mentorship/notes_2025/NN_*.md` (26 model lectures read in full for this review: 02-06, 12, 39, 40, 43, 51, 54,
  56-58, 62, 70, 77, 78, 80, 82, 83; the other 49 only through the digest), and the captions in
  `data/ict_captions/PLVgHx4Z63paYf6xk2a8KKuf2CYJ8SX0Wy/`. Videos 25, 35, 59, 67, 69, 71, 79, 81 are silent.
- "L51" = lecture 51. The playlist runs backward in time: L83 = January 2025, L02 = November 14 2025.
- The 2025 notes carry no timestamps. Every timestamp here was found in the captions with
  `scripts/caption_check.py find` or `show` (about 90 of them), and every passage in "double quotes" is the
  caption text at that time. Known caption mis-hearings are corrected in square brackets ("[SIBI]" for "cibby"). A step with
  "(note)" instead of a time is the note's paraphrase and was not re-checked.
- No frames were read (they are on the laptop), so every level is `[words only]`.
- All times New York. Handles are NQ handles; ES is roughly a quarter.
- Step letters follow the template: a bias / draw, b day and time, c liquidity event, d displacement / shift,
  e PD array, f entry, g stop, h targets, i management.
- Only what is new or different from the finished reviews (2022, 2023, 2024, Core Content, Charter + Trade
  Executions) is listed. The January lectures re-teach the 2024 opening-range-gap model (2024 review, N1 and N2);
  that is not repeated, only its 2025 changes (Y1).

## The three things to take away

1. **The series changes its own main array during the year, and the engine built the early version.** In January
   the first presented fair value gap is the first gap by the clock after 09:30 (L77 0:24:50: "it can't be the Gap
   if it forms on 9:30 candle you have to wait that was the rules for Caleb"). By March ICT skips a small first
   gap for a larger one in the narrative's direction (L54 0:52:18), and by November the gap only qualifies after a
   raid and a structure shift: "it's because we have shifted market structure lower after buy side taken"
   (L03 0:14:36). The late form is the 2022 chain (pool, shift, gap) run inside a fixed 30-minute window. The
   engine's default is the January form, `fpfvg_def="time"` (`strategy.py:2984`).
2. **Late 2025 adds a two-key gate that no test here has used as one rule: price on a graded line AND a macro
   time.** "They have to agree. Entries must occur on time and price." (L04 2:13:27). A gap that does not sit on a
   quadrant of a graded range is "just a common gap ... 5050" (L04 2:07:43); a gap that does is carried forward
   "until you get to a macro time" (L04 2:14:13). The engine has each half as a separate switch; the loop tested
   macro windows with no level, and levels with no window.
3. **The Venom model is built but almost never fires** (2 trades in 8 years, cards screen 2026-11-09), because
   the build joins two lectures into one stricter rule than either. Details in Y3 and the gap table.

The honest prior is unchanged: 1,304 loop hypotheses, none passing. What this review adds is three rules whose
ORDER has not been tested, not a reason to expect an edge.

---

## 1. The models, step by step

### Y1. January model: opening range gap by size, blended with the weekly gap (changes to 2024 N1 only)
Videos: L82 (Jan 6), L80, L78, L77, L70, L66 (digest), L51. NQ, 1m RTH chart.

- b. Opening range = 09:30-10:00, "that's the only range the algorithm worries about" (L82 0:18:51).
- b. Size decides the play, and the buckets differ from 2024's "40 or more, bigger is better":
  - 20-75 handles: "if we are trading in between 20 and 75 handles with an opening range Gap" (L78 0:09:14) he
    wants mid-gap at least.
  - 75-120: "between 75 and 120 handles where it can go either direction" (L78 0:12:53); he may sit until 10:00.
  - 120+: "120 handles is a good ballpark number where it could potentially keep the Gap unfilled" (L78 0:05:22);
    a return usually stops at the quadrant nearest the open (L82 0:27:22 names the upper quadrant as the
    high-probability draw).
- c. NEW ORDER for a premium gap of 20-75: price first runs buy side (a pre-market 06:00-09:30 high, a London
  high or relative equal highs), THEN trades back to mid-gap (L78 0:10:00, note for the detail). 2024 N1 needed
  no raid.
- a. The draw is named before the session: "knowing where the Market's going to draw to that's the most
  important critical thing" (L77 0:09:14). With the weekly gap: blend the NWOG and ORG quadrants; support where
  they converge; the NWOG CE is the draw (L70, note).
- e/f. "Failure then inversion" entry (L70): "we're waiting for them to set the snare ... I want to see something
  in my PD [arrays] fail" (L70 0:05:02). Order: a bullish array fails, price recovers above the 09:31 first gap
  and through a bearish gap, buy the retrace to that inverted gap's CE (volume imbalance included).
- g. Set only after the next candle leaves: "once it leaves the [inversion] fair value Gap it should not come
  back down into it" (L70 0:08:43); about 20 handles in the example.
- h. Partials above the highs, final at the NWOG CE (L70, note). Mid-gap by 10:00 is "always a 70% likelihood"
  (L57 0:02:20); after an extreme gap expect only a modest return (L51, note).
- Midnight opening range (L80): mark 00:00-00:30, "if it's less than 30 minutes it ain't algorithmic"
  (L80 0:10:10); grade the largest displacement inside it; project the range by -0.5 and -1 for "a rough idea
  what the algorithm is going to do" (L77 0:14:59) about the day's high or low. London: "at 3:30 that's your
  sweet spot" (L80 0:37:22). Weaker on NFP, FOMC and CPI days (L77, note). It is a level map, not an entry.
- Fallback: if pre-market ignores the levels, wait out the opening range and trade from 10:00 (L77, note; he
  names the Silver Bullet, which standing rule 6 keeps closed).
- Beginner framing: one market, micros, $1,000 minimum, 3:1 to 5:1 preferred (L82, note).

### Y2. First presented gap of a 30-minute opening range, late-2025 form
Videos: L03 (Nov 11, the full statement), L54 (Mar 22), L09 and L63 (digest), L39. Any market; 1m.

- a. Not required from higher timeframes: "it's not dependent on daily bias. It's not dependent on weekly bias"
  (L03 0:08:54). Direction comes from which side was raided going into the range.
- b. Five fixed ranges: 00:00-00:30 (L80); London "1:30 in the morning, Eastern time to 2:00 in the morning"
  (L03 0:10:14); New York open kill zone 07:00-07:30, "Why am I showing you 7:00 to 7:30 and not 6:30 to 7?"
  (L03 0:20:57), the one kill zone whose range starts at its open, the others use the 30 minutes before (note);
  09:30-10:00; 13:30-14:00 (L54, L51).
- c. A raid first, always: "[low] resistance liquidity runs always have an opposing run in direction before it
  happens. Meaning, if you're bearish, there has to be some measure of buy side" taken (L03 0:23:55). Read what
  06:30 did to know which side is left (note).
- d. Displacement through the swing low that followed the raid; the gap "engages that low" (note). This is what
  qualifies the gap: "it's because we have shifted market structure lower after buy side taken" (L03 0:14:36).
  An earlier tick-sized gap is not used.
- e. That gap, with its volume imbalance, is the array (he calls it a bearish suspension block when it has a
  volume imbalance at each end).
- f. The first return into it. "90% of the time that's going to be an inversion fair value gap. That's bearish.
  Why? Buy side's been taken" (L03 0:17:43): price rolls back over it and should stop at its CE with no bodies
  beyond. The 90% is his figure with no sample.
- g. At the CE; the far half stays untouched (note).
- h. The opposite side's liquidity, or the higher-timeframe level's CE.
- Selection rule from March: skip the first gap when it is tiny or against the narrative, "wouldn't it be
  favorable to see a larger fair value Gap than this one that's in an opposing direction" (L54 0:52:18).
- Carry: Monday's first gap "should extend through the week and it should be used every time it gets to it"
  (L39 0:03:30), until the last 30 minutes of Friday (note).
- Required: the raid, the shift, displacement. Invalid: bodies in the far half; a first gap that nothing
  respects means "trouble waters", sit out (L11, digest).

### Y3. Venom
Videos: L62 (teaser), L51 (Apr 3, first lesson), L43 (Apr 30), L39 (May 12). NQ. ICT says the full model is
withheld for a book.

- a. Needs a market predisposed one way from the weekly / daily draw (L51, note): "if you're bullish you're
  looking for the sell side in that 90-minute window at 9:30" (L51 0:17:03).
- b. L51 frames the pools from 08:00-09:30, "this very specific 90[-minute]" window (L51 0:10:26). L43 and L39
  do not use that window: the pool is whatever sell side sits under a market that has "been dropped all day"
  (L43, note) or the low under the day's range (L39).
- c/d. The signature, three wordings in ICT's order:
  - L51 (bearish): the raid candle "has to close above these relative equal highs" (L51 0:14:23) with a gap on
    the way up; the next candle closes back below, leaving a second gap: "these are the two fangs they're your
    telltale signs ... you treat that as a real turtle soup" (L51 0:14:52). Two candles.
  - L43 (bullish): down through the low with a SIBI, "Then they do a few candles down here and then they send it
    ripping right back up" (L43 0:10:16), the single candle back above being a BISI: "fang one, fang two, then
    leaves" (L43 0:10:50).
  - L39: "Do we have a single candle run below the [sell-side liquidity] pool?" (L39 0:06:01); "[SIBI] first and
    then a [BISI] leaving it or it's not a venom" (L39 0:10:57).
- f. Three entries, most to least aggressive: into the raid itself (L51, note); a limit at the reversal candle's
  open, "the Venom order block that is your change in the state of delivery" (L51 0:20:38), in L43 "you can be
  buying at this candlestick's open or less. Okay, so it's a power three type of entry model" (L43 0:11:53), or
  a buy stop at that candle's high (L43, note); in L39 "You got to enter below the second candle closing price
  or it's not a" Venom (L39 0:10:57). Fallback when none fills: the first gap after the raid (L51, note).
- g. Two rules, not reconciled: "Running my stop down below the candlestick that pierces back above the low"
  (L39 0:10:42), against just below the CE of the two gaps together, because "this venom model is a balanced
  price range and it should not come back down here. If it does, it's not a venom" (L43 0:13:01).
- h. The opposite pool; exit as the high is poked (L39, note). L43's practice target was "30 in the morning, 20
  in the afternoon" handles (L43 0:13:29).
- Timeframe: "I framed it with the five minute candlestick for liquidity purposes" (L39 0:10:34); the L51 and
  L43 walk-throughs are on the 1m.
- Required: the pool, a gap on each side of the turn, context. Invalid: mid-range after several large candles
  (L51, note); a return below the pair's CE.

### Y4. New York lunch macro
Videos: L57 (the rules), L58 (the live trade), L54 0:57-1:00, L51. NQ, 1m.

- b. Day filter first: "after a very large down day on Friday I teach my students to avoid the morning session"
  (L57 0:01:16); "from 9:30 to 10:30 you can't take any trades" (L57 0:04:35). Same in L58 0:01:25.
- c. The morning must run one way with no minor pool taken against it: "no short-term high was taken in any of
  this drop" (L57 0:07:10). The first hour is "the 1 hour dealing range" (L58 0:04:44).
- a/h. The target is fixed by the clock before any entry: "your time filter is 10:00 a.m." (L57 0:07:31); walk
  right from 10:00, "what's the first High you come to" (L57 0:07:56). Mirror: first low after 10:00 on an up
  morning.
- d. The swing low made after 10:00 must hold on the next pass: "fail to break that low real important"
  (L57 0:09:11). If it breaks, no lunch trade; afternoon only. A shift needs no close: "I don't need it on a
  closing basis" (L57 0:14:35).
- b. Window: 11:30-13:30, "collectively referred to by me as the New York lunch" (L54 0:59:10). The live entry
  in L58 was inside the 10:50-11:10 macro (note), so the entry may come before 11:30.
- e/f. Immediate rebalance (the next candle trades back to the prior candle's high, which is the gap's low), an
  inversion gap, or a turtle soup (L57, L54, notes). Timing aid: with a bullish day, price trading down inside
  the 09:30-10:00 range to its upper quadrant marks the entry (L54 0:57:36-0:59:15).
- g/i. Above an inversion gap "we want to see it stay away from the lower half of it" (L58 0:04:58).
- h. Beyond the first swing: the opening range's projections, "one standard deviation 1.5 standard deviation"
  (L54 1:00:01), 2.5 in the afternoon (note).

### Y5. PM opening range and the 14:50 macro
Videos: L51, L54, L57, L04, L82. Mostly covered by 2024 N7 (PM session). New in 2025:

- b. 13:30-14:00 is static; its first prominent displacement gap is the PM array (L54, L50 digest).
- c/d. If price fails to make a new high by 13:30, the morning's bullish arrays invert and become the sell-side
  references (L57 0:17:57, note for the inversion).
- f. Wait for the 14:50-15:10 macro: price trades into the PM gap, bodies respect it, the first gap that forms
  after is the entry (L51, note). L04's form: carry a quadrant gap forward to the macro, look left for a lower
  low under equal highs, buy the raid with bodies holding the gap's lower quadrant (L04 2:12:28-2:14:13).
- h/i. Last-hour trades are small: "You are a cookie cutter shark in the last hour trading" (L04 2:22:10).

### Y6. Graded range: 20 days, wick quadrants, and the price-and-time gate
Videos: L04 (Oct 18, the full statement), L06, L16 (digest), L46. Every market.

- a. Step one of every analysis (L04 0:16:40): the last 20 daily candles, "count that day as one"
  (L04 0:12:08), highest high to lowest low, quadrants. "I don't ever need to look to 40 days or 60 days"
  (L04 0:13:30), except in a parabolic market (note).
- a. Where trades form: between the lower and upper quadrant, "Inside this area in here is where 90% of what
  you're going to look for as a trade is going to form" (L04 1:58:26). Ignore the outer quarter in the bias
  direction until a daily close breaches the quadrant (note).
- e. Inside the window: "Inefficiencies and wicks is the two first things I'm looking for" (L04 1:09:43). A
  wick is graded like a gap from the body to the extreme (25 / 50 / 75); only wicks on the path of the draw
  count; a premium wick price is above acts as a discount array (L06, note).
- e. The test for a gap: some part of the gap-forming candles must lie on a quadrant of a graded range (20-day
  range, daily wick, ORG, NDOG, NWOG). "Every high probability fair value gap, every one of them lays on top of a
  quadrant" (L06 1:36:45). Otherwise "It's just a common gap ... 5050" (L04 2:07:43).
- b/f. Then time: "They have to agree. Entries must occur on time and price." (L04 2:13:27). A quadrant gap
  that forms at the wrong time is extended, "keep extending it to the right until you get to a macro time"
  (L04 2:14:13), and traded there.
- d. After a shift, bullish order flow means two things: down-close candles hold and bodies stay above the
  quadrant (note). Order block = the whole same-colour series; below its mean threshold on a close the odds
  "[fall] off precipitously" (L04 1:08:24).
- i. "Once you trade to 40 handles in profit, you roll your stop to break even plus commission costs"
  (L04 1:34:27; the example risks 10 to make 100). Lower half of a bullish array must be clean; in the upper half
  stop hunts are allowed (note).
- Big-day override: after a huge daily candle its own range replaces the 20 days, "wait for that band of
  volatility to be taken out" (L04 1:55:38).
- Invalid: price hovering between quadrants (note); a daily body close through the quadrant.

### Y7. Unfinished business (the 07:00-10:00 model)
Videos: L06 0:47-1:05, L05. Every market; 5m and 1m.

- b. "This is the ICT New York open kill zone 7 o'clock to 10 o'clock in the morning for all markets"
  (L06 0:47:25). "You can make your entire career just with this" (L06 0:47:35). "So, it's 3-hour window. You
  can do all the setup hunting you'd ever want to do in those three hours" (L05 0:07:30).
- a. The draw is a pool that was only wicked: "Unfinished business is a run on liquidity that was not
  completed" (L06 0:48:21). Rule: "anytime [a] liquidity pool when it's bullish if buy side's been taken but
  [no body's] been left above it it's unfinished expected to come back for it again" (L06 1:04:00). Best when
  the right-hand high is slightly lower than the left (note).
- c. Order: swing low, price drops and clears the sell side, then leaves (note).
- e/f. The drop ends in a discount array (an order block in the example); enter there (the 08:15 5m / 1m area).
- h. The unfinished high; the run is complete when a body is left beyond it.
- Reading the target: bodies sitting over the draw wick's quadrants = it runs through; no bodies in its upper
  half = turtle soup back down (note).
- Related entry rules (L06): "I do not like to buy a full closure of a fair value gap" (L06 0:29:46); a failed
  long is cut below the gap's upper quadrant and rebuilt later "with half the position I took as a initial
  loss" (L06 0:33:01).

### Y8. Market maker model, 2025 statement (stages, trigger, target)
Videos: L02 (Nov 14), L03, L77. Taught on the daily DXY chart, "everything is fractal". The 2023 review's M2
covers the model; these are the parts L02 states that M2 does not.

- c. The base is always a raid: the smart money reversal (turtle soup, any false break, not only 20 days).
- d. The trigger is a price, not a close or a swing: the opening price of the candle that took the low. "soon
  as it comes back to opening price and trades one tick above it, you're immediately inside of a new buy
  program" (L02 1:05:25). Every array of the model then forms above that price.
- e/f. Low-risk entry, with a stated priority: "that is a inversion fair value gap or first presented fair
  value gap after the turn or the curve begins. Okay, so it's one or the other. If there's an inversion fair
  value gap there, you use that one. If it's not there, you're going to take the very first fair value gap"
  (L02 2:18:45).
- f (second chance). After first-stage accumulation, "the first retracement back down into inefficiency is
  going to be what? second stage reaccumulation ... That's the unicorn" (L02 2:19:32).
- g/i. Below the reversal low, then under each new swing low once its candle closes (note). Second stage "never
  gets a stop hunt on it" (L02 2:22:09); if it does, exit. On a body close past the CE of the array you hold,
  "collapse half your position and look to another future PDA to reestablish" (L02 2:30:36).
- h. Not the original consolidation: "The easiest draw low hanging fruit if you're trading a market maker buy
  model is 70.5" (L02 1:17:13) of the range from the high before the drop to the reversal low.
- Two daily-chart models built from the same pieces:
  - Purge and revert: "soon as the low is taken, you go back three days. One, two, three. That high right there.
    That's the liquidity it's going to draw" to (L02 1:25:49).
  - "Working class hero": the daily candle opens near an old low, "This opening price to that candlestick's low.
    Close proximity." (L02 0:44:36); wait for the low to trade; "As soon as that low gets taken out, you put a
    good till cancelled buy stop" above it (L02 1:09:55); stop at or just under the low; target 70.5 or the first
    swing high (note). He leaves "settlement price or non-settlement price" (L02 1:01:41) for the student to
    back-test. No bias step is stated.

### Y9. First-gap flip, the model he says he wants for 2025
Video: L56 (Feb 25). NQ, 1m.

- b. Only "after 9:30" (L56 0:07:11).
- c/d. Price trades above the first presented gap, comes back and holds it as a bullish inversion.
- f. Long on the NEXT gap after that, to the buy side. Then flat. Then short if price breaks the first gap
  after the buy side is taken: "a very very easy model setup that I'm trying to employ for 2025" (L56 0:04:46).
- Failure branch (what he traded): the inversion fails to lift, "Failure to Launch off of this inversion fair
  value Gap there's where your entry you can go short there" (L56 0:09:06); stop when price re-enters the upper
  half of the last small gap (note).
- This is 2024 N2 (inversion form) plus a planned reversal. The reversal half is new.

### Y10. Smaller named items (each one line; steps not given by ICT are left out)
- **Inversion fade at highs** (L12): take the last one or two bullish gaps of the run, wait for the break
  through and the return, short there with a small stop. "About 80% of the time, you're going to see inversion
  fair value gaps form like that" (L12 0:08:52).
- **Low-hanging fruit target** (L40): "at opening bell at 9:30 open, start looking to the left. Where is the
  first relative equal highs?" (L40 0:11:40). Pools from 07:00-09:30 only; no weekly or daily gaps needed.
- **Gauntlet** (L40 0:15:08): inside the leg that swept a larger pool, the first opposing gap counted from the
  sweep extreme, volume imbalance included; entry when price closes beyond it and returns.
- **10:50-11:10 drill** (L46, digest): a bearish order block holding a SIBI inside an inversion gap plus a
  premium wick CE = one entry.
- **All-time highs** (L24, L18, L07, digest): keep taking buy signals; "Until the market completely collapses and
  shows you it's reversed, don't look for shorts" (L24 0:17:45); the experienced fade is L12's inversion.
- **Large range** (L54, note): do not require the extremes; 20-25% and 75-80% of the range are the entry and
  target lines.
- **Shallow entry** (L54 0:31:29): with a balanced price range inside the gap, "nine times out of 10 if you're
  bearish it's not going to completely close that in"; enter on a shallow run above its edge.
- **Measuring and breakaway gaps** (L54 0:37:11): a breakaway gap forms "around 20 to 30% of the implied
  dealing range", a measuring gap near half; double the leg for the target.
- **Suspension block, gray pool, wick selection**: arrays, not models. See the digest, Part F.
- **News weeks and withheld items**: digest A3, F2 and A9; `docs/ict_news_calendar_rules_2026-12-03.md`.

---

## 2. Where the 2025 series contradicts another series, or itself

| Topic | 2025 Lectures | Other series |
|---|---|---|
| What makes the first presented gap | late 2025: after a raid and a shift, displaced (L03 0:14:36) | 2024 N1: first by the clock, no raid (L29); January 2025 agrees with 2024 (L77 0:24:50) |
| Gap size | 20-75 is the good one, 75-120 gray, 120+ do not fade (L78) | 2024: 40 minimum, 75 "really good", bigger is better (L29 ~50:19) |
| Raid before the mid-gap trade | premium gap runs buy side first (L78 0:10:00) | 2024: "You don't even need to be right on the bias", no raid (L13 ~38:54) |
| Bias needed | session trade "not dependent on daily bias" (L03 0:08:54) | 2022 Ep 2 and 2023 M1: daily draw first; within 2025, L77 0:09:14 says the draw is "most important" |
| New York opening range | 07:00-07:30 for the kill zone (L03 0:20:57) besides 09:30-10:00 | 2024 L01: pre-market range = first 30 min of 07:00 / 08:00 / 09:00; 2023: 09:30 only |
| Pre-market pools | 08:00-09:30 (L51 0:10:26) or 07:00-09:30 (L40) | 2024: from 07:00; engine default 07:00-09:00 |
| Lunch | entry can come in the 10:50-11:10 macro (L58); window 11:30-13:30 (L54 0:59:10) | 2023: 12:00-13:30 (067); 2024 agrees with 11:30-13:30 |
| Lookback | 20 days is enough (L04 0:13:30) | L43, L46 and 2026 SMC 140: 20 / 40 / 60; Core Content: 20 / 40 / 60 IPDA ranges |
| Unicorn | second-stage reaccumulation of the market maker model (L02 2:19:32) | 2023 M9: a gap overlapping a breaker |
| Market maker target | 70.5 of the range is enough (L02 1:17:13) | 2023 M2: the original consolidation |
| Buying a filled gap | never buy a full closure (L06 0:29:46) | 2024 N5: a full fill is allowed if followed at once by speed (L08 ~3:02) |
| Break-even | at 40% of the way to target (L04 1:34:27) | 2024: half-way to the first partial (L20) or 25% of target (L26); 2022: 75% (Ep 41) |
| Venom stop | below the piercing candle (L39 0:10:42) vs below the pair's CE (L43 0:13:01) | own series; the engine default follows L43 |
| Overnight | never (L02, note) vs a weekend short held (L53, digest) | 2024 one-shot-one-kill holds overnight |
| Shorts at all-time highs | none until a full breakdown (L24 0:17:45) vs inversion fade when seasoned (L12) | 2023 engine default: no top picking only |

Framing: January is "if I were a new student of my 2024 Mentorship" with his son's account (L82, L83). The
autumn live streams (L02, L04, L06) are his own analysis routine. Where they differ, the autumn form is the
experienced one.

---

## 3. Gaps against the code

Checked by searching switch names in `mentorship/strategy.py`, `cards_rules.py`, `venom.py` and reading the
header of every table in `runs/loop/`. "Not found" means the obvious names returned nothing. Much of this series
was already carded on 2026-11-08 (scorecard), so more is built than for 2022 or 2024; the gaps are in ORDER.

### 3a. Engine

| Step | ICT (2025) | Engine | Status |
|---|---|---|---|
| Y2 c/d first gap needs raid + shift | late-2025 definition | `fpfvg_def="time"`: first gap by the clock 09:31-09:59 (`strategy.py:2984`; `cards_rules.fpfvg_of`, `cards_rules.py:56`) | ORDER DIFFERS (array marked with no liquidity event before it) |
| Y2 b five 30-minute ranges | 00:00, 01:30, 07:00, 09:30, 13:30, each with its first gap | `session_ors` gives extra ranges as low-priority pools only (`strategy.py:1774`); a first gap is kept for 09:30-10:00 only | SIMPLIFIED |
| Y2 f first return acts as inversion, stop at CE | stated | an FPFVG is a PD array inside the normal chain (`fvg_valid`, `strategy.py:2986`); no own entry | MISSING as a sequence |
| Y1 b size buckets | 20-75 / 75-120 / 120+ | `org_size="buckets"` (`strategy.py:2995`) | SAME (and opposite to 2024; see the 2024 review) |
| Y1 c premium gap runs buy side first | then mid-gap | `cards_rules.org_play` (`cards_rules.py:258`) sets the draw; the raid-first order not found | MISSING |
| Y1 midnight range projections | -0.5 / -1 as the day's rough extremes | `session_ors` can mark (0, 30); projections not found | MISSING (a map, not a trade) |
| Y3 Venom pool | L51: 08:00-09:30 pools; L39 / L43: any sell-side pool | `venom_window=(480, 570)` only (`strategy.py:3003`) | SIMPLIFIED |
| Y3 Venom signature | L51: two candles, closes beyond and back; L39 / L43: SIBI then BISI, 1m in the examples | `venom.py:1-22`: a 5m SIBI whose middle candle crosses the 08:00-09:30 low, then a 5m BISI closing back above; one per day | SIMPLIFIED into the strictest joint reading; 2 trades in 8 years |
| Y3 entry / stop variants | open or close limit, buy stop; two stops | `venom_entry`, `venom_stop` (`strategy.py:3001-3002`); the buy stop and the first-gap fallback not found | SAME for two of four |
| Y4 lunch target | first swing after 10:00 opposite the morning | `lunch_macro_entry`, window 11:50-12:30 (`strategy.py:2522-2523`) | SIMPLIFIED (same finding as 2024) |
| Y4 conditions | one-way morning, no minor pool taken, the after-10:00 swing holds | not found | MISSING |
| Y4 b morning skip after a large day | 09:30-10:30 | `big_day_am_skip`, AM off until 13:30 or `big_day_am_resume` (`strategy.py:1380`) | SAME as a switch (default on, longer) |
| Y5 PM first gap + 14:50 macro | wait for the macro, then the next gap | `macro_grid="hourly"` (`strategy.py:3138`); PM first gap not found | SIMPLIFIED |
| Y6 graded lines | 20-day range quadrants, daily wick quadrants, ORG / NDOG / NWOG quadrants | `fvg_valid="first_or_grade"`: lines are ORG octants and FPFVG octants only (`strategy.py:2986-2988`; `cards_rules.array_gate`, `cards_rules.py:147`) | SIMPLIFIED (no 20-day or wick lines in the gate) |
| Y6 price AND time | quadrant gap carried to a macro | the grade gate and the macro grid are independent switches | ORDER DIFFERS (never required together, no carry-to-macro) |
| Y6 trade zone | middle half of the 20-day range | `range_regime` uses a 20-80% band for another purpose (`strategy.py:2991`) | MISSING |
| Y6 i break-even at 40% | stated | `be_mode` options (`strategy.py:2955`); 40% not found | MISSING |
| Y7 unfinished pool | wick-only raid, no body beyond = still the draw | `poke_high_cancel` cancels orders after a wick-only poke (`strategy.py:2058`), the opposite use | MISSING |
| Y8 d buy-program trigger | one tick through the open of the candle that took the low | `mmxm_ctx` and stage switches (`strategy.py:734`, `:2363-2364`); this trigger not found | MISSING |
| Y8 e priority | inversion gap if present, else first gap | entry arrays are ordered by `entry_arrays_order`; this rule not found | SIMPLIFIED |
| Y8 h 70.5 target | of the high-to-reversal range | `mmxm_ctx` draws to the parent swing / consolidation | SIMPLIFIED |
| Y8 i cut half on a body past CE | stated | not found | MISSING |
| Y9 flip | long from the inverted first gap, then short on its loss | not found | MISSING |
| Y10 all-time highs | no shorts until breakdown | `ath_rule` with `longs_only` option (`strategy.py:2981`) | SAME as a switch |
| Y10 wick selection | farthest-reaching | `wick_pick="reach"` (`strategy.py:2990`) | SAME |

### 3b. Improvement loop

| Step | ICT (2025) | Loop | Status |
|---|---|---|---|
| Y2 whole sequence | raid, shift, first displaced gap, inside a 30-minute range | no table marks a 30-minute range's first gap. `events.py` scores first returns to any gap; `sweeps.py` scores sweeps with no gap; `shifts.py` scores shifts | ORDER DIFFERS (the three parts were scored apart; this is the "chain" gap already logged for part 10) |
| Y2 07:00-07:30 and 13:30-14:00 ranges | fixed | `clock.py:15` `pm_cont` enters at 13:30 with the morning; nothing at 07:00 | MISSING |
| Y4 lunch | first swing after 10:00 as the target, with conditions | `macro.py` has 10:50-11:10 and 11:50-12:10 with a generic 20-minute-range rule and fixed exits | SIMPLIFIED |
| Y6 price and time | gap on a graded line, entered in a macro | `macro.py` tests windows with no level; `events.py` tests gaps with no window; `enrich.py:14` has `pd20_pos` (position in the 20-day range) but no quadrant-line or daily-wick column | MISSING as a joint test |
| Y3 Venom | two-gap turn at a pool | `sweeps.py` reclaim entry has no gap condition | MISSING |
| Y7 unfinished pool | wick-only raid stays the draw | sweep levels are consumed at the first trade-through | MISSING |
| Y8 daily models | open near an old low; high three days back | `drange.py` (cycle 14): an old daily low taken, trade to the other side of THAT day's range, entered at half-hour opens. Found nothing. The buy stop above the taken low, the open-proximity filter and the three-days-back target were not in it | SIMPLIFIED (close cousin already negative) |
| Y1 gap buckets | size decides | no 09:30 gap in the loop (2024 review, 3b) | MISSING |
| Pre-market pools 07:00-09:30 | the only draws needed (L40) | sweep levels: previous day / week, overnight, Asia (`sweeps.py`) | MISSING |

Reading: the 2025 series is the best-covered in the engine and the least-covered in the loop. The engine took
the January (beginner) definitions as defaults; the autumn (experienced) ones, which put a raid back in front
of the first gap and tie price to time, are the untested part.

---

## 4. Proposals (each a switch or one new table; nothing run here)

1. **Opening-range chain table (Y2).** For each fixed range (07:00-07:30, 09:30-10:00, 13:30-14:00; 00:00 and
   01:30 as a second batch): a pool taken going into or inside the range (prior session high / low, pre-market
   07:00 high / low, equal highs / lows), then a 1m gap whose leg breaks the swing made after the raid; entry at
   the first return to that gap, stop at its CE plus a tick (and its far edge as the alternative), target the
   opposite pool, flat at the session end. Placebo: the January rule, first gap by the clock with no raid, same
   exits. It is one preset of the part-10 "chain" event, so it should cost little to add there.
2. **Price-and-time 2x2 (Y6).** Take the existing gap rows. Add two columns: `on_grade` (any part of the gap on
   a quadrant of the 20-day range, of the last five daily wicks on the draw side, or of the ORG) and `in_macro`
   (first return inside an hourly :50-:10 window). Compare the four cells; ICT's claim is that only on-grade and
   in-macro beats "50 / 50". Second arm: on-grade gaps touched off-time, carried and entered at the next macro.
3. **Lunch target count, then table (Y4).** First a count, no trades: on mornings that run one way from 09:30
   with no opposing minor swing taken by 10:30, how often is the first swing formed after 10:00 traded between
   11:30 and 13:30, against the same statistic on other mornings. If it is clearly higher, the table: entry on
   the first gap or immediate rebalance after 10:50 while the after-10:00 swing on the trade side holds, target
   that first swing, flat 13:30.
4. **Venom as taught, counted first (Y3).** Signals per year on 1m and 5m for three definitions: L51 (two
   candles, close beyond a pool and back, a gap each side), L43 (SIBI through, up to N candles under, BISI back),
   and the engine's current one; pools = pre-market 08:00-09:30 and 07:00-09:30, previous day, equal highs /
   lows. Only definitions with a workable count go on to a trade table with both stops. The current build's 2
   trades in 8 years cannot be judged either way.
5. **Engine switches, one screen.** `fpfvg_def="chain"` (proposal 1's definition) against `"time"`;
   `be_mode="pct40"`; `cut_half_on_body_past_ce`; `mm_target="ote705"`; grade lines extended to the 20-day range
   and daily wicks. Run only if 1 or 2 shows something, since every engine screen so far has moved little.

Not proposed: the daily "working class hero" and purge-and-revert models as a first step (cycle 14's `drange.py`
is a close cousin and found nothing; worth one cheap re-read with the open-proximity filter and the three-day
target only if the loop has spare cycles), the midnight-range projections (a map with no entry), the flip model
Y9 (ICT himself could not trade it on the day he described it), forex-only rules, anything he says is withheld,
and anything named Silver Bullet (standing rule 6).

## 5. What this review did not do

- It read 26 of the 75 notes in full and the rest through the digest. The 46 daily reviews mostly repeat the
  rules above with examples; a named model taught only in one of them could have been missed.
- No frames were read, so no price level is confirmed and "this low / that candle" stays `[words only]`.
- Steps marked "(note)" were not checked against captions. The quoted passages were located by search, which
  confirms the words and the time but not what was on the chart.
- Engine statuses come from searching switch names and reading their comments, not a re-audit. "Not found" can
  mean a different name.
- It did not check why the engine's Venom fires so rarely beyond reading `venom.py`'s rules; proposal 4 would.
