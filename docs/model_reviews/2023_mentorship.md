# Model review: 2023 Mentorship (102 videos)

Written 2026-12-03 for Mase's ask: "separate reviews for the different model series ... make sure that we aren't
missing anything about how these trades are supposed to be designed and what order they should be done in".
Template: `/mnt/project-files/mentorship/model_reviews/README.md`. No backtests were run for this review.

## How to read this

- Sources: the per-video notes `mentorship/notes/NNN_*.md` and the models digest `mentorship/digests/models.md`.
  Video numbers are the note file numbers. Times are New York; timestamps are video positions.
- **Quotes.** Text in "double quotes" is ICT's wording, checked against the auto-captions (which carry no
  punctuation and some mis-heard words). Captions for videos 050-105 are in the repo
  (`data/ict_captions/PLVgHx4Z63pabpjlduWBaEsn8VMtALhjGV/`). Captions for 001-049 exist only on the laptop
  (`data/mentorship/captions/`, not in git), so steps from those videos are the note's paraphrase with its
  timestamp, marked *(note)*. Nothing marked *(note)* was re-checked against the video in this review.
- Step letters follow the template: a bias / draw, b day and time, c liquidity event, d displacement / shift,
  e PD array, f entry, g stop, h targets, i management.
- "ES pts" = ES handles.

## The one thing to take away

ICT gives the order himself in video 067 and every 2023 model is that order with one slot filled in differently:

1. Bias = what the weekly candle reaches for. 2. A time window. 3. That window's high and low (the pools).
4. A raid of the pool AGAINST the bias. 5. A structure shift with displacement that leaves a fair value gap.
6. Entry on a PD array of that leg. 7. Target the opposite pool or gap.

The engine (`mentorship/strategy.py`) runs steps 3-7 in that order. The improvement loop (`runs/loop/`) does not:
it starts from step 6 (price returning to an array) or from step 4 or 5 alone, and adds the other steps as
filters that do not have to happen in sequence. Section 3 lists this and the other gaps.

---

## 1. The models, step by step

### M1. The common skeleton ("one setup for life")
Videos: 067 (~12:00-56:00, ~1:29:00-1:33:00); also 063 ~12:22, 065a ~2:28:00. Market ES, charts 5m / 1m / 15s.

- a. Bias from the weekly candle: "look at the weekly chart what is it going to reach for on that Weekly
  Candlestick something above the price or below the price ... there's going to be a fair value gap or liquidity
  ... closest proximity PD array it's probably going to go to that one" (067 ~1:30:32). Price moves for two
  reasons only: "to go up to an inefficiency above market price or it runs up for buy side liquidity buy stops
  that's it" (067 ~1:30:01).
- b. Time windows whose high and low are the pools (067 ~12:40-51:40, charts): previous PM session 13:30-16:00,
  London 02:00-05:00, New York lunch 12:00-13:30, AM session 09:30-12:00, and the opening range gap (previous
  16:00 close to the 09:30 open). The opening range is 09:30-10:00: wait it out, then expect the 10:00
  displacement (067 ~26:00). A Fed chair speech at 10:00 means no AM trade, trade 13:30-16:00 only (067 ~34:00).
- c. Which pool, in order: the previous PM range if price is near it; if price is already beyond it, London's
  range, then the previous AM range. "I'm going to look past the PM session well why would I do that because
  we're already trading below it ... I'm using the am session sell side liquidity" (067 ~52:31-53:05). The raid
  must be against the bias (bullish day: the opening drop takes the PM-session low).
- d. Structure shift with displacement that leaves a fair value gap (067 ~46:00, chart).
- e/f. Any PD array of the leg: "the freedom to be able to pick what your entry model is going to be ... an order
  block a fair value gap optimal trade entry inversion fair value gap turtle soup uh consequent encroachment of a
  wick" (067 ~1:32:06-1:32:36).
- g. Stop under the array used; do not move it up early so limit adds can still fill (067 ~1:19:00).
- h. The opposite pool of the same window, or the gap beyond it. Partials at each pool on the way (067 ~1:19:00).
- i. A second sweep does not have to take the first sweep's low; trading below the swing's lowest close is
  enough (067 ~1:01:00).
- Required: bias, a raid against it, displacement leaving a gap. Optional: which array. No trade when both
  directions can be framed (046 ~0:10; 095 ~27:33 *(note for 046)*), or when there is no draw, no inefficiency
  and no displacement (045 ~0:31 *(note)*). Room: the framework must offer about 10 ES pts (see M4).
- Time to work, stated across models: after the fill price should deliver within 2-3 one-minute candles, else
  close it (022 ~1:43:27 *(note)*; 071 ~32:41; 092 ~1:41:14).

### M2. Market maker buy / sell model (MMBM / MMSM)
Videos: 003 (~10:38-1:14:05), 009, 011 ~9:48, 071 ~7:35, 072 ~30:28, 103 ~28:27, 104 (~27:28-57:11, the full
sequence). NQ and ES, 60m / 15m / 5m / 1m. The sell model in ICT's order (104, each label read off the 5m chart):

- a. Draw: the obvious liquidity (relative equal highs), then the nearest inefficiency just beyond it sets how
  far the run goes (104 ~16:18, ~20:37).
- b. Time: return to the original consolidation in London; the run and reversal into the New York open; target
  by London close 10:00-12:00 (104 ~54:30-57:11). The index version in 003/009 enters 09:37-10:02.
- c. Order of the phases: original consolidation, 1st-stage accumulation (order block inside a bullish breaker),
  2nd-stage reaccumulation (gap midpoint), the buy-side run into the higher-timeframe array (104 ~27:28-42:20).
- d. Smart money reversal at the array, then the break lower.
- e/f. Entries in this order, and if one is missed the next becomes the first (104 ~37:12): (1) smart money
  reversal, selling the wicks within a tick or two of the extreme, experts only (104 ~42:41); (2) the low-risk
  short: "that's consequent encroachment of the 60-minute fair value gap ... that's your low risk short ...
  stop loss right above here" (104 ~45:17); (3) 1st-stage distribution, the retrace into the bearish breaker
  (104 ~47:52); (4) 2nd-stage redistribution, the bearish order block's mean threshold, expected to be the
  fastest leg (104 ~49:40); (5) further adds where price retests a buy-side-curve array from below (104 ~53:00).
- g. Stop above the high or the CE of the upper wick (104 ~45:17). Buy model in 003 *(note)*: first entry in the
  order block BEFORE the shift, stop below the block (17.5 pts on NQ), to breakeven right after the shift.
- h. Below the original consolidation's low; about 80% off there (104 ~47:27, ~53:35).
- i. If stopped on the low-risk short: "wait for it to go lower leave the fair value gap low and if it can touch
  the bottom of it again I would use it as my entry" (104 ~45:41). Never widen a stop (003 ~1:14:05 *(note)*).
- Required: the higher-timeframe array reached and bodies respecting it (104 ~15:59). The shift swing must be
  the one that led to the high that ran liquidity (010 ~41:31 *(note)*). Top-picking only in bearish conditions
  (104 ~43:51).
- Contradiction inside the series: 003 enters before the shift; most later videos enter after it.

### M3. The 2022 model
Videos: 022 (~38:38-1:14:21), 042 (~34:53, ~47:20, ~1:09:17), 062 (~34:53-37:28), 074 ~26:53, 082 ~4:45,
087 ~5:50, 094 ~4:43; long mirror 032 ~56:57. ES / NQ, 5m to mark, 1m to enter. Short side:

- a. Bias and draw first; the target is sell-side below the leg's 50%, the larger pool preferred (042 ~1:09:17
  *(note)*).
- b. Any session; shown most at the 09:30 open and 13:30-15:00.
- c. Buy-side is taken first (old high, relative equal highs, weekly opening gap, London high) (022 ~38:38
  *(note)*).
- d. Displacement breaks a short-term low (022 ~38:38 *(note)*).
- e. Inside the displacement leg (the high down to the low that broke), a fair value gap at or above the leg's
  50%. Never the breakout candle's own gap (022 ~42:43-47:56 *(note)*). Which gap: the one lined up with a volume
  imbalance and a bearish order block (022 ~55:00); with two gaps the higher one is allowed (042 ~47:20;
  082 ~5:31); otherwise the first gap above 50% (022 ~1:03:08).
- f. The gap's candle must close, a new candle open, and price trade back into it without first taking the low
  (042 ~34:53 *(note)*). Limit in the gap.
- g. Just above the bearish order block's mean threshold, about 2 pts (022 ~59:02 *(note)*); or above the gap
  candle's high (062 ~37:28); or with two gaps: "when there's two gaps you have to factor in the higher gap ...
  consequent encroachment my stop loss was just above that" (069 ~14:10).
- h. Sell-side below 50% of the range.
- i. Add only in premium; past the 25% level of the leg stop adding, take partials and trail (022 ~49:26
  *(note)*).
- Three drives into the liquidity that fail, then the shift, is the same model with a named step c (093 ~10:37;
  074 ~32:49).

### M4. Silver Bullet
Videos: 044 (~0:50, ~1:06:34), 048 (~57:36, ~1:34:31), 054 (whole video), 055, 057 (whole video), 058 (~37:16,
~44:37), 059, 060 (~50:00, ~56:50), 065a ~55:55, 066 ~42:23, 092 (~20:04, ~48:52). ES / NQ, 1m to 5m.
*Standing rule 6 says the Silver Bullet is settled (no edge, not to be re-proposed); it is specified here for
completeness and to show which of its steps other models reuse.*

- a. The draw decides direction: "it's not necessarily the bias you just predominantly have to consider where
  the next draw on liquidity is" (054 ~9:27). Draw list: previous day high / low, previous session high / low,
  previous week high / low, the weekly opening gap, a classic OTE, 2022-model confluence; if already raided
  that morning, a higher-timeframe pool or gap (054 ~4:02-6:50).
- b. 10:00-11:00, 14:00-15:00, and 03:00-04:00 (054 ~8:51-14:14). Order: London, else AM, else PM (054 ~18:18).
- c. A raid first is shown (057: a shallow one-tick run under the sell-side then a retrace, ~4:18) but not
  stated as required.
- d. Displacement toward the draw. A shift before the gap is shown in 054 / 055 / 058, never stated as required.
- e. "taking the first fair value gap that forms inside of and reprices to between 2:00 and 3:00" (054 ~15:20).
  It must sit beyond the level that needed breaking (048 ~1:34:31 *(note)*).
- f. Limit inside the gap near its edge (057 ~1:16). If price leaves without a retrace, move to the next gap in
  the window: "it's better to miss the move than to try to chase it" (057 ~2:16-2:47). Cancel when the target
  trades first: "trades below uh 4203 then I'll just cancel the entire trade" (057 ~3:32).
- g. 2 pts beyond entry, about the top of the gap (057 ~6:41); "below the candle forming the FVG low and below
  the OB MT" (090 ~2:14:00).
- h. "the minimum trade framework should be 10 points or 40 ticks ... this framework is the best case price
  delivery that you expect to see" (054 ~0:33); the take is about 5 pts (054 ~12:00). Layered limits at the
  weekly gap's high / 75% / CE (057 ~7:35).
- i. Only the entry must be inside the window; the exit may come later (054 ~11:27).
- Contradictions inside the series: gap formed inside the window (054, 066) against formed earlier (058 ~44:37,
  060 ~56:50, 065b ~4:48); 10 pts of room against 5 (044, 068, 072); first gap only (048) against evolving (057).

### M5. PM last hour and the market-on-close run
Videos: 001 (~30:48-1:01:00), 013 ~26:20, 014 ~5:19, 030 ~20:06, 032 (~47:41-1:01:00), 047 ~11:15, 056 ~14:57,
069 ~19:52. ES, 1m with 60m / 4h levels pre-drawn. All from videos whose captions are laptop-only *(note)*,
except 056 and 069.

- a. A higher-timeframe target not yet delivered. No run if it was already hit (014 ~5:19; 030 ~20:06).
- b. 15:00-16:00, setup 15:15-15:45. No setup by about 10 minutes before the close means no trade (001 ~1:00:01).
- c. Version A (001): none; a pre-selected 60m / 4h gap is the zone. Version B (030, 032 ~56:57): sell-side taken
  inside 15:15-15:45. Version C (013): an old low is tagged.
- d. A: 1m bodies refuse to close beyond the 60m gap's edge, then a fast candle leaves a breakaway gap
  (001 ~39:03-41:00). B: a shift one tick through.
- e/f. A: buy the dip into the breakaway gap, add in the gap and on a breaker (001 ~42:19-45:02). B: the volume
  imbalance / order block / gap of the leg. With no setup at all, wait to ~15:40-15:45 and expect a 5-8 pt run
  (032 ~1:01:00).
- g. Just below the gap candle's bodies, then trailed (001 ~42:19).
- h. One exit at the draw, no partial (001 ~45:20). Liquidity not yet engaged that day.
- i. Do not fade or add in the last ~15 minutes; flat by 16:00 (026 ~1:59:50; 027 ~58:22). 069 ~19:52: the 15:45
  run delivers the higher-timeframe target after lunch repriced to the opening range gap's CE.

### M6. PM reversal, the "2:00 macro"
Video: 015 (~31:57-36:20) *(note)*. ES, 1m. Bearish case, in ICT's numbered order:

- a. Bias is bullish, a higher-timeframe objective still above, an intraday high already taken.
- b. After lunch, around 14:00.
- c. Price breaks an old intraday high and leaves a 1m bullish gap at that high (which may be bought for the
  run to the objective). Price reaches the objective: stop buying.
- d. A short-term low breaks and price trades DOWN through that gap (it inverts).
- e/f. Short the first return up into the inverted gap; "take the very next sell opportunity".
- g. Just above the gap's high; the retrace should leave part of it unfilled.
- h. Nearby liquidity, the old daily high, then the lunch-hour relative equal lows.
- Required order: objective reached BEFORE the inversion counts.

### M7. PM long / short off the lunch range
Videos: 067 (~40:40-51:00, ~1:01:00-1:21:40, with his 30-lot trade), 010 ~56:30, 046 ~2:03:21, 064 ~1:45:41,
068 ~12:42. ES, 5m to mark, 15s / 1m to enter.

- a. Weekly / daily bias as M1.
- b. Lunch range 12:00-13:30. "begins at 1:30 that sets the tone and pace for the 2 o'clock to 3:00 Silver
  Bullet" (067 ~45:50). If nothing by 14:30, skip the PM (044 ~1:55:03 *(note)*).
- c. "we want to see when we're bullish the market drop down and take out the New York lunch lows" (067 ~46:22).
  Short: a run above the lunch high into the opening range gap.
- d. Shift with displacement back through, leaving a gap.
- e/f. The leg's gap (2022 model) or a 15s order block / inversion gap (his trade: 30 lots 13:32-13:46).
- g. Under the reclaimed block / inversion gap; held there while adds fill (067 ~1:19:00).
- h. The lunch high, then the gap above. Partials at each high (067 ~1:19:00).
- 13:30 open as the PM's "midnight open": Judas above it into premium, then sell (010 ~56:30 *(note)*).

### M8. Opening range gap repricing
Video: 069 (~8:05-17:26); pools in 067 ~29:40. ES, 1m.

- a. Bearish; shorts form above the midnight open (069 ~8:38).
- b. 09:30-10:00, the Judas inside the opening range.
- c. Buy-side run first: London session highs and the previous day's New York highs (069 ~8:05, ~16:49).
- d. Shift lower. It need not take the most recent low if the prior high was not pierced and price already
  failed above the midnight open (069 ~13:07-14:41).
- e/f. "Silver bullet logic": swing low to high, find equilibrium, sell a gap in premium (069 ~13:11); add at
  the lower gap formed in the drop (069 ~16:08).
- g. Above the CE of the higher of two gaps (069 ~14:10, quoted in M3).
- h. The opening range gap's near edge (he exited at its upper edge, 069 ~14:50).
- Gap = prior RTH close (the 16:14 candle, the 16:15 ES close) to the 09:30 open; levels high, CE, low
  (069 ~10:06-11:19).

### M9. Breaker family: classic, advanced, unicorn, Reaper
Videos: classic 033 ~57:56, 048 ~1:06:07; advanced 070 (~34:59-1:08:31); unicorn 007 (~15:27-23:35), 018, 101
~84:31; Reaper 076 (~18:30-22:20). ES, 5m with 1m refinement.

- a. Bias must be "on side" for the early entries (070 ~37:51).
- b. Time decides whether it is a breaker at all; the shape at the wrong time is "time distortion" (070 ~6:24).
  Unicorn: strongest right after a sell-side run at the 09:30 open (007 ~22:39 *(note)*).
- c. Low A, high B, a lower low that runs A's stops. Best when that lower low also reaches a higher-timeframe
  pool (070 ~40:50).
- d. Classic: the move back above B. Advanced: not needed.
- e. Classic: the breaker candle, bodies respected (033, 048 *(note)*). Advanced: only the A-to-B leg. Unicorn:
  a gap inside the breaker's range. Reaper: "the fair value gap must be in a discount relative to that low to
  that high" of the breaker's first leg; price trades down through it to run the stops, then returns
  (076 ~18:30-19:01).
- f. Advanced: "you don't need it to come down into this level here and trade back up ... I'm not a break and
  retest trader" (070 ~37:51); a fill at the mean threshold needs one tick through (070 ~56:01). Reaper: wicks
  stab it, bodies hold above its CE, a reaction candle is the entry (076 ~22:20).
- g. Classic: beyond the sweep extreme. Unicorn: may enter the breaker but not below its mean threshold (018
  *(note)*).
- h. B plus one times (B minus A); further multiples only where they meet a higher-timeframe level
  (070 ~37:31, ~1:02:49). Leave 0.25-1.5 pts before a level (070 ~1:05:36).
- i. "you just got stopped out you just go in again with half the position size" if nothing changed
  (070 ~38:22-38:52). Scaling 1, 3, 6 when entering early (070 ~36:21), against largest-first elsewhere.

### M10. Turtle soup, 2023 form
Videos: 022 ~2:47:29 *(note)*, 010 ~63:38 *(note)*, 038 ~41:58 *(note)*.

- a. Higher-timeframe order flow and a higher-timeframe array at the level.
- c. Price takes a predefined external level "by a little".
- d. None: no shift is needed (022 ~2:47:29).
- e/f. An SMT plus one PD array (gap, order block or volume imbalance) at the level.
- g. Below that array; or at the nearest weekly / daily opening gap or opening range gap below the old lows
  (038 ~41:58).
- h. The opposite pool.

### M11. Inversion gap, immediate rebalance, CISD block
Videos: 048 ~21:32 *(note)*, 061 ~2:15:00, 075 (~1:16:40, ~1:27:00), 078 ~50:28, 085 ~27:21, 099 ~3:46,
100 (~38:13, ~44:54, ~1:37:18), 102 (~1:09:00, ~1:40:20).

- Inversion gap. Valid only after price closes through an opposing gap, a NEW candle opens, trades back in and
  holds; a spike through and back does not count (048 ~21:32). Entry at its CE or near edge. Depth allowed:
  one pass may reach the far edge; partly re-traded, near edge to CE (102 ~1:09:00). Stop above the CE plus
  3-4 pts; under 2 pts is too tight except on 15s-1m charts (102 ~1:40:20).
- Immediate rebalance. A displacement candle whose next candle touches back with no gap; with bias, enter at
  once with a tight stop (099 ~3:46; 100 ~44:54). Exit if price retraces above the range's 50% (100 ~1:37:18).
- CISD order block. After the shift, the first trade above the open of the last down-close candle validates
  the block; its low must hold; buy at or below the 50% of the range since (075 ~1:16:40).
- All three are step e/f choices inside M1; none has its own bias, time or liquidity step.

### M12. TGIF
Videos: 066 (whole video), 074 ~24:04, 075 ~1:40, 084 ~15:45, 089 ~0:41. NQ / ES; weekly range, 15m to 1m entry.

- a. Required first: a one-sided week that has reached a higher-timeframe array. "the TGIF trade is going to be
  extremely precise if you are anchoring it against some higher time frame premium array or discount array"
  (066 ~1:35). "if it has not reached a higher time frame premium array then it could" keep running
  (066 ~15:38).
- b. Friday only. "we can assume that is the case when we get to about 1:30 or so on the Friday" (066 ~15:07).
  The PM is more likely; the 09:30 Judas can also make the high (066 ~15:10-17:13).
- c. The run that makes the week's high (Judas at the open, or the lunch climb).
- d. A bearish shift confirms the high (075 ~1:40).
- e/f. Any model; he used the 14:00-15:00 gap (066 ~42:23).
- g. Not stated for the model; 089: 12 NQ pts above entry.
- h. 20% to 30% of the weekly range back from the high: "the lowest low of the week all the way up to the
  highest high of the week that's your weekly range" (066 ~13:46). 25% is the midpoint; 40% or more is a
  reversal, not this model (066 ~18:04).
- i. Optional grid: partial at 20%, most at 25%, then trail (066 ~47:41). The target can extend until 16:00.

### M13. Ma Deuce
Video: 091 (~4:09-26:47). Index futures, daily to frame, 1m to enter.

- a. A daily gap (one big up-close daily candle) expected to be re-delivered lower, and price in its premium
  half (091 ~17:29, ~19:02). Do not trade an index while it sits inside that daily range with both cases open
  (091 ~6:12).
- b. Before the 08:30 release; do not short the first break, wait until 08:00.
- c. None named.
- d. The lower timeframe breaks down through a bullish 1m gap, which inverts.
- e/f. "this is simply an inversion fair value gap how I use that fair value gap is a model ... we get this
  market structure in agreement and then time of price we're expecting an 8:30 delivery we can get in here ...
  and enter before the news" (091 ~21:56-22:31). Second entry: a second rejection, or a new small bearish gap
  just before 08:30 (091 ~20:00, ~26:31).
- g. Never stated.
- h. The daily gap's CE, then its lower quarter, then the 60m gap's low (091 ~23:31).

### M14. Sick sister
Videos: 053 (~1:56-10:20), 045 ~1:41 *(note)*, 056, 061, 070 ~18:00.

- a. A consolidation context; in a trending market the same divergence means the opposite (053 ~8:20).
- b. A key time (about 08:00 in the example).
- c. Count the reference highs each of NQ / ES / YM took. Focus "for the one that failed to make a higher high
  ... it's going to try to do it later on and you want to put your focus on the weakest one" (053 ~7:41).
- e/f. Do not buy it while it is up. Wait for deep discount where these overlap: below 50%, the 62-79% zone,
  the order block and the gap (053 ~4:47-5:44).
- h. The highs it failed to take; exit before the final high (053 ~5:52-6:31).
- Contradiction inside the series: trade the leader instead (003; 065b ~5:38; 079 ~12:50; 086; 090 ~31:01).

### M15. News-day Judas
Videos: 064 ~52:12, 073 ~10:42, 021 ~2:40 *(note)*, 065b ~5:30, 105. Covered in full by the news-day thread
(`docs/ict_news_calendar_rules_2026-12-03.md`); listed here only for its order.

- b. Wait for the release. c. The first pool run after it is the false side. d. Then displacement and a gap the
  other way. FOMC: the 14:00 move is the false one, the real move starts about 14:30 (021; 065b).

### M16. Swing entries taught in 2023
- Daily swing short (098 ~19:00-20:00): after a rally into a daily bearish gap, enter on one of the following
  days and "allow for a stop loss that's above this high right there because you're swing trading"
  (098 ~19:33). The note adds: sell-stop at the next midnight open, no breakeven or trail, 1% risk or less.
- Swing power of three (013 ~8:45 *(note)*): if bullish, a tiny limit buy at or below the midnight open, aiming
  for today's high and then the higher-timeframe objective.

---

## 2. Where the 2023 series contradicts another series

| Topic | 2023 Mentorship | Other series (video) |
|---|---|---|
| Opening range | 09:30-10:00 (067 ~26:00; 042; 069) | 09:30-10:30, Core Content cc10_010 ~6:51 |
| PM session start | 13:30 (067 ~42:30; 010) | 13:00, cc10_012 ~0:34; and 2023's own video 001 says 14:00 |
| Fib for entries | "fib only for premium / discount, never for entries" (061 ~1:34:00) | 62-79% OTE is the entry zone, cc01_004 ~9:44, cc01_005 ~2:07 |
| SMT | a qualifier, not a signal (070 ~21:14; 099 ~55:07) | the entry signal itself for the AM, cc10_011 ~8:01-18:36 |
| Which index | laggard (053) and leader (003, 090) both taught | trade only ES off the signal, cc10_012 ~10:17 |
| Shift needs a close | a wick or one tick is enough (075 ~33:20; 012; 026) | body close with displacement, 2023's own first eight videos |
| Breakeven | after the first partial (032, 036, 046) | after 2R, cc02_001; never early on position trades, cc05_018 |
| Reverse after a stop | flip when "absolutely offside" (085; 094) | never in the same session (001) |
| Breaker zone | the A-to-B leg (070) or the candle body (048) | full candle range with wicks, cc04_005; single last candle, cc05_014 |

The 2022, 2024, 2025 and 2026 series are being reviewed in their own threads; cross-checks against them belong
in those reviews once written.

---

## 3. Gaps against the code

Two bodies of code were checked: the engine (`mentorship/strategy.py`, `setups.py`, `sb_model.py`, `manage.py`)
and the improvement loop (`runs/loop/`), which is where edges are being searched for now. The engine was read
for the order of its core scan and for the presence of switches; the 473-rule audit in
`mentorship/digests/rule_coverage.md` was relied on for the detail of each switch and was not repeated.

### 3a. Engine

| Step | ICT | Engine | Status |
|---|---|---|---|
| Order of c, d, e, f | raid, then shift, then the leg's gap, then entry | `strategy._scan_core` (`strategy.py:8564`): pools, sweep, shift reference, break, gaps formed after the sweep extreme, pick, entry, stop | SAME |
| a. Bias before anything | weekly draw picks the one side to trade, then the pool against it | both sides are scanned; bias and draw are applied as gates when the order is finished (`setups.finish_gates`, `setups.py:1328`; `draw_lock`, `strategy.py:319`) | ORDER DIFFERS in code, same trades (the two sides keep separate state) |
| b. Opening range wait | no entry 09:30-10:00, raid during it, entry from 10:00 | `am = (570, 660)` (`strategy.py:118`); the wait is only available by changing the tuple; no switch that lets the raid happen 09:30-10:00 while entries start at 10:00 was found | SIMPLIFIED |
| c. Pool order at 09:30 | previous PM range if near, else London, else previous AM range | the lowest level traded through wins (`strategy.py:8595`); London / previous PM / lunch pools exist (`extra_pools`, `strategy.py:99`); the previous AM pool is off by default (`prev_am_pool`, `strategy.py:466`); no time-ordered pick | SIMPLIFIED |
| h. Target = opposite pool of the same window | lunch low raided, target lunch high | targets come from the general level list and `draw_lock`; no rule ties the target to the window whose pool was raided | SIMPLIFIED |
| h. Exit before arrays, beyond pools | 0.25-1.5 pts before an array; just beyond a pool | one setting for all, `exit_before_pts = 0.5` (`strategy.py:103`); no split switch found | SIMPLIFIED |
| i. Time to work | 2-3 one-minute candles | `time_stop_min = 0`, off by default (`strategy.py:195`, `time_stop_bars` `:1131`) | SAME as a switch, off |
| M2 stage entries | five entries in a fixed order | `mmxm_ctx`, `mmxm_breaker`, `mmxm_rel_eq` (`strategy.py:734-778`); the stage order (low-risk short, then breaker, then order block) is not a state machine | SIMPLIFIED |
| M3 2022 model | gap at or above 50% of the leg, not the breakout candle | `fvg_pick = "2022"` (`setups.pick_2022`, `setups.py:333`), `no_breakout_fvg` | SAME as a switch |
| M5 last hour | 15:15-15:45, own rules | `last_hour_setup`, `moc_run` (`strategy.py:641-655`; `setups.pm_ep01` `:1001`, `moc_run` `:1083`) | SAME as switches |
| M6 PM reversal | objective reached, then inversion | `pm_reversal` (`setups.py:1111`) | SAME as a switch |
| M7 lunch raid | lunch pool, PM entry | lunch pool inside `extra_pools`; `lunch` session (`strategy.py:1269`) | SAME |
| M8 gap repricing | Judas away, target the gap's edge | `org_reprice` (`strategy.py:1023`) | SAME as a switch |
| M9 breakers | classic, advanced, unicorn, Reaper | `breaker_entry`, `adv_breaker`, `adv_breaker_pre`, `reaper` (`setups.py:615-725`) | SAME as switches |
| M12 TGIF | Friday, 20-30% of the week | `tgif`, `tgif_zone` (`strategy.py:231`, `:1046`) | SAME as switches |
| M13 Ma Deuce | daily gap, pre-08:30 inversion | `ma_deuce` (`strategy.py:244`); the stop is our inference, ICT gives none | SAME as a switch |
| M14 sick sister | fewest highs taken | `sick_sister` (`strategy.py:700`, `setups.py:1442`) | SIMPLIFIED (the "key time" is ours) |

Reading: the engine has the 2023 models and has them in the right order. What it lacks is small (pool order by
time, target tied to the raided window, the exit split, the opening-range wait as its own switch). The engine's
results stand as recorded: the base sequence loses about 0.14R a trade on 2019-22 and no switch screen so far
found an edge (`runs/switch_screen_2026-11-30/README.md`). I did not find a record of the model switches
(`tgif`, `ma_deuce`, `pm_reversal`, `org_reprice`, `last_hour_setup`, `adv_breaker`, `reaper`) being screened
one at a time to the current standard; that screen covered ranking and selection switches. That is a gap in
testing, not in code.

### 3b. Improvement loop

| Step | ICT | Loop | Status |
|---|---|---|---|
| Whole sequence | raid, then shift, then the gap that leg left, then entry, then the opposite pool | no table chains them. `events.py:180` starts at the first return to ANY array; `sweeps.py:70` enters at the reclaim with no shift or gap; `shifts.py:46` takes a shift with no raid before it; `irl.py` e2i takes a raid then enters at the close back | ORDER DIFFERS |
| c before e | the gap must be made by the displacement AFTER the raid | the stack grid's "swept" slot (`enrich.py:227`) only asks whether the previous day's low was traded through at some point this session before the touch; the array may be older than the raid | ORDER DIFFERS |
| b/c. Pools by time window | previous PM 13:30-16:00, London 02:00-05:00, lunch 12:00-13:30, previous AM, opening range gap | sweep levels are previous day, previous week, overnight 18:00-09:30 and Asia 20:00-00:00 (`sweeps.py` header); `oter.py` uses the London and AM ranges but for a fib entry, not a raid | MISSING |
| h. Target | the opposite pool of the raided window | fixed 2R / 1R / 60 minutes; previous day's far side (`targets.py`, `pdrange.py`); nearest 60m / 240m gap (`htft.py`) | SIMPLIFIED |
| b. Last hour | entries 15:15-15:45, flat 16:00 | every table stops taking entries at 15:30 (`events.py:42`, `T_LAST = 930`); `macro.py:11` cuts the 15:15-15:45 window to 15:30 | MISSING (half the window) |
| M7 lunch raid into the PM | lunch low taken after 13:30, then shift and gap | none; `clock.py:15` `pm_cont` is a clock-time entry at 13:30 with the AM move | MISSING |
| M12 TGIF | Friday after a one-sided week at a higher-timeframe array | none (no Friday or weekly-range table) | MISSING |
| M13 Ma Deuce | pre-08:30 inversion inside a daily gap | none | MISSING |
| M6 PM reversal | objective reached, then inversion | none | MISSING |
| M8 gap repricing | Judas away from the opening range gap, target its edge | none (the opening range gap is not a level in any loop table) | MISSING |
| i. Time to work, body-close abort | out after 2-3 candles without delivery | exits are fixed; trade D holds 60 minutes | MISSING |
| a. Bias = weekly draw | nearest weekly gap or pool | `b_draw` and other bias columns in `enrich.py` | SIMPLIFIED |
| M10 turtle soup | raid, SMT, one array, no shift | `sweeps.py` plus the `smt_al` layer, tested in cycles 2-6 | SIMPLIFIED, done |
| M11 inversion gap | as an entry array | array type in `events.py` and the stack grid | SAME |
| OTE, internal to external | Mase's standing rule 11 | `ote.py`, `oter.py`, `irl.py`, `swing.py` | done |

---

## 4. Proposals (each a switch or one new table; nothing run here)

Ranked by how much of ICT's design is currently untested against how little work it takes.

1. **Last-hour table.** Lift the 15:30 entry cut-off for one new loop table: entries 15:15-15:45, flat at the
   15:59 bar, both forms of M5 (sell-side taken inside the window then a one-tick shift; and the "no setup by
   15:40" run toward a pool not touched that day), with the same placebo windows the macro table uses. The
   engine's own by-setup split had the last hour and lunch as its only positive slots (+$3.1k and +$5.8k in the
   2026-11-12 weekly-rule screen), so this is the least-tested place with any prior hint.
2. **Lunch-raid table (M7).** Lunch range 12:00-13:30; from 13:30 to 15:00 the lunch low (high) is taken
   against the bias, a 1m close back inside, entry on the leg's first gap, stop beyond the raid, target the
   other side of the lunch range. Placebo: the same rule on the 10:30-12:00 range.
3. **Sequence table with time-window pools (M1).** One event type that chains the steps: the pool is the
   previous PM range, else London, else the previous AM range (ICT's order); raid against the weekly-draw
   column; shift within N minutes; the first gap of that leg at or above its 50%; target the opposite side of
   the same range. Placebo: the same chain on a shifted level. This is the engine's base model, which lost, so
   the honest prior is low; what is new is the pool order, the tied target and the loop's placebo control.
4. **TGIF table (M12).** Fridays only; the week closed Thursday in its top (bottom) fifth and touched a daily or
   weekly opposing array; short (long) after 13:30 on the first 5m shift; target 20% and 25% of the weekly range
   back from the extreme; flat 16:00. Placebo: the same rule on Thursdays. About 100 Fridays in 2019-22 will
   qualify at most, so the power check comes first.
5. **Time-to-work exit as an exit slot.** Add "out at the close of the third 1m candle after the fill unless
   price has moved at least 0.25R in favour" to the stack table's exit choices. It applies to every model and
   is ICT's most repeated management rule in this series; it will raise the cost share per trade, so it has to
   beat the fixed exits net of costs.

Not proposed: the Silver Bullet (standing rule 6), Ma Deuce (ICT gives no stop, so any result would be about our
stop), and the market maker model's stage entries (the stage labels shift by his own account, 104 ~37:12).

## 5. What this review did not do

- It did not re-watch videos or check charts; steps from videos 001-049 rest on the notes.
- It did not re-audit each engine switch against its rule; the statuses in 3a for "SAME as a switch" mean the
  switch exists and its comment cites the right video, per `rule_coverage.md`.
- It did not confirm from run logs which model switches were ever screened alone; the statement in 3a is based
  on the results memory, which records no such screen.
