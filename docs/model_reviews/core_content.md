# Model review: 2016-17 Core Content (cc01-cc12, 115 videos)

Written 2026-12-03 for Mase's ask: "separate reviews for the different model series ... make sure that we aren't
missing anything about how these trades are supposed to be designed and what order they should be done in."
Template: `/mnt/project-files/mentorship/model_reviews/README.md`. No backtests were run for this review.

## How this was done, and its limits

- Source: the 115 notes in `mentorship/notes/cc*`, the models digest (`mentorship/digests/models.md`), the engine
  (`mentorship/*.py`, read at branch `mentorship`) and the loop (`runs/loop/`).
- Timestamps are the notes' (video time, "~" = approximate). The Core Content caption files are not in the cloud
  checkout (`data/mentorship/captions/` is laptop-only), so wording could NOT be re-checked against captions here.
  Text in "double quotes" is a phrase the note itself quotes from ICT; everything else is the note's paraphrase.
- Markets: Core Content is taught on forex, with bonds, index futures and stocks in month 10. Pip values are
  forex-only. Month 10 (cc10_010 to cc10_014) is the only part taught directly on ES / NQ / YM.
- Out of scope under standing rules: COT, open interest and volume divergence (rule 12, candle data only), stock
  picking and options (cc10_015-018, cc11_003), commodity and bond mega-trades (cc11_001, cc11_004).

## The one finding that matters most

Core Content never starts a trade from a PD array. Every model runs in the same order:

1. Higher-timeframe condition (what the monthly / weekly / daily is reaching for, and that a higher-timeframe array
   has ALREADY produced a reaction while the opposing array is still unmet).
2. Time (quarter, week profile, day of week, session window).
3. The manipulation against the bias inside that window (run on a low / the open / the Asian range / the lunch range).
4. Only then the PD array, used as the price at which the manipulation should end.
5. Exit by the opposing array one timeframe lower, or by time of day. Never a fixed R multiple.

ICT states the order outright: "condition -> impulse swing -> wait for the retracement -> enter during the
retracement" (cc06_003 ~12:43-14:31), "time first, then price" (cc12_001 ~7:27), and "an OB or old low alone does
not make a swing trade without the sequential" (cc06_004 ~38:37).

What we built runs the other way round in two places:

- The loop's base table is "every FIRST return of price to a PD array" with a fixed 2R target and a 16:00 flat
  (`runs/loop/events.py:1-18`, `:162-178`). Bias, liquidity taken, SMT and the opens are context columns added to
  array touches afterwards (`runs/loop/enrich.py:1-36`). That is array first, condition last.
- The engine's one live sequence is the 2023 chain sweep -> market structure shift -> FVG limit, 09:30-11:00 and
  13:30-15:50 (`mentorship/strategy.py:1-12`, `_scan_core` at `:8564`). Core Content rules were added as about
  2,600 single switches around that chain. No Core Content model exists as an ordered preset, and by the switch
  audit only 30 switches were ever run to the standard, 1,896 only one at a time on 2021, 646 never
  (`/mnt/project-files/memory/results.md`, SWITCH COVERAGE AUDIT 2026-11-17).

So the pieces are nearly all coded, but no Core Content model has been tested the way ICT sequences it.

---

## Model specs, in ICT's order

Step letters follow the template: a bias / draw, b day and time, c liquidity event, d displacement, e PD array,
f entry and order type, g stop, h targets, i management.

### M1. Position trade (monthly, held months): cc05_015, 016, 017, 018

Market: forex daily charts. Checklist order is on the slide at cc05_018 ~0:27-5:57.

| | Step | Source |
|---|---|---|
| a | Seasonal tendency expected, then intermarket agreement (3 of 4 asset classes), then yields confirm. Monthly and weekly PD arrays give the objective. | cc05_018 ~0:27-5:57, ~2:11 |
| b | A quarterly shift is expected: a new intermediate swing every 3-4 months. Aim for the middle of the move, not the turn. | cc05_018 ~3:32-3:58 |
| c | None required. Best after a market structure break already started the trend; "you do not need the turning point". | cc05_017 ~1:25-2:02 |
| d | The daily candle must CLOSE against the trade direction (a down-close day for a long). Not valid while forming. | cc05_016 ~0:36-0:48 |
| e | Not any counter candle: it must sit at a daily PD array (OB, gap traded into, filled void, run through an old low). Prefer at or below equilibrium of the monthly / weekly range. | cc05_017 ~4:23-5:10; cc05_016 ~5:13-5:51 |
| f | Buy STOP at that candle's open (buying strength), or buy LIMIT at its close (deeper). No fill: cancel and move to the next down-close candle. | cc05_016 ~0:50-1:26, ~3:08; cc05_017 ~0:50-1:10 |
| g | Below the lowest low of the last 40 trading days, recomputed daily, only moves in favour. Risk 1% at most. | cc05_018 ~5:13-6:25 |
| h | The monthly / weekly premium array, taking nearer arrays in matrix order on the way. | cc05_015 ~2:19-2:57 |
| i | Start about half size; each new down-close candle is an add. After a big move take some off and put the same size back if price returns to the same open. Tighten the stop to the 20-day extreme late in the move (slide: at 3/4; example: at 50%). No early breakeven. | cc05_016 ~4:37-5:13, ~13:17; cc05_018 ~7:48, ~13:13 |

Required: steps a (HTF array beyond price), d, e. Optional: seasonals and intermarket ("not all required").
Invalidation: a daily array failing is NOT invalidation; the next weekly then monthly array is a re-buy
(cc05_015 ~18:45-19:31).

### M2. Swing trade (2 weeks to a month): cc06_001 to cc06_008 ("Million Dollar Swing")

Market: forex and gold, executed on the 4h. Gates are yes / no in this order (cc06_008 ~2:53-13:49).

| | Step | Source |
|---|---|---|
| a1 | Gate 1 seasonal tendency in effect. Gate 2 trending majors (rates or dollar trending AND stocks or commodities trending). Gates 3-6 COT, dollar SMT, commodities, open interest (forex / metals). Any "no" = no swing, drop to short-term or day trades. | cc06_008 ~2:53-11:58 |
| a2 | Market selection: monthly / weekly trending or already out of a consolidation. No ranges, no turtle soups inside a consolidation. | cc06_001 ~2:21-6:19, ~19:07 |
| a3 | Monthly-weekly-daily sequential. A timeframe is bullish when a discount array there "has shown to induce buying" (price displaced up off it). Case A all three bullish: buy every daily and 4h discount array. Case B daily correcting: buy only at or nested in WEEKLY arrays. Case C weekly and daily correcting: buy only at MONTHLY arrays. Avoid when the correcting timeframe has formed a bearish breaker. | cc06_004 ~1:02-7:36 |
| b | 9-18 months of profile; IPDA 20 / 40 / 60-day ranges; a setup about every 4-6 weeks. Setups often frame around the daily close. | cc06_008 ~12:24-13:08, ~33:24; cc06_006 ~4:57 |
| c | Sequence: condition, then an impulse swing with displacement from a point of origin, then WAIT for the retracement. "Do not chase the impulse." | cc06_003 ~12:43-14:31 |
| d | The impulse itself is the displacement. On the 4h, confirmation of real buying is a new higher high after the bounce; without it wait for the next lower level. | cc06_004 ~21:34-22:32 |
| e | Discount arrays inside the range from the point of origin to the intermediate high, in discount only (0.2-0.3 deep discount on the 0 / 0.2 / 0.3 / 0.5 / 0.8 / 0.9 / 1 grid; no new longs at 0.8-0.9). Levels are exact prices: the high and the open of each down-close candle, bodies not wicks. | cc06_003 ~17:02-18:27; cc06_004 ~18:12-19:28, ~31:39-34:53 |
| f | Order type depends on the array: breaker, mitigation block, FVG or void = STOP order; order block, rejection block, beyond an old low = LIMIT order. | cc06_008 ~14:20-16:02 |
| g | Beyond the swing's sell-side liquidity (the prior swing low), "not right under the level". Risk about 1.5%. | cc06_004 ~21:17; cc06_006 ~17:03 |
| h | The first opposing monthly / weekly array in matrix order, with 1.27 / 1.62 extensions that line up with it. At least 3:1 to the NEAREST opposing array on any timeframe or no trade. | cc06_006 ~2:54-3:22; cc06_003 ~22:25; cc06_008 ~28:08 |
| i | Stop untouched until 1/3 of the distance. At 1/4 take 20-30% off, then (never before) breakeven. At 50% add the partial back after a dip. Expect one stop run just after equilibrium and hold through it. Close at the objective or 75-80% of it. Failure: next lower array at 50% size; two failed with-trend signals in a row = the trend is tired. | cc06_008 ~16:20-17:41, ~26:02-33:06; cc06_003 ~23:24; cc06_001 ~8:51 |

Required: a2, a3, c, e (discount), h (3:1). Optional: seasonal, COT, intermarket ("more is better; not all are
required", cc06_002 ~0:24) but cc06_008 turns them into hard gates; the two lessons disagree.

### M3. One Shot One Kill, the weekly trade: cc07_001 to cc07_008

Market: forex, 1h execution ("do not trade OSOK below the 1h", cc07_006 ~18:30). The 13-step slide is at
cc07_008 ~6:20-10:10.

| | Step | Source |
|---|---|---|
| a | Quarterly shift, then HTF arrays inside the 20 / 40 / 60-day ranges, then rates, seasonals. From the active monthly (weekly) array, the target is the opposing array ONE TIMEFRAME LOWER. | cc07_008 steps 1-4; cc07_001 ~9:29-10:15 |
| b | Anticipate the weekly profile (12 templates). The week's low (bullish) forms Monday-Wednesday about 70% of the time; the retracement into the discount array comes Mon-Wed inside a kill zone (London or NY open). Skip "Seek and Destroy" weeks. | cc07_008 ~1:35 and step 6; cc07_001 ~27:49-30:15; cc07_002 ~7:42 |
| c | The weekly Judas: price "hovers" near the HTF array on Monday without reaching it, then Tuesday / Wednesday drives into it. Price dips below the week's open first. | cc07_002 ~1:00-3:42; cc07_008 step 7 |
| d | Step 9 "wait for volatility": enter when ranges are small so a large range can follow. | cc07_008 ~8:49-9:10 |
| e | Weekly / daily / 4h array in a discount sub-range (halves, quadrants, eighths of the 60-day BODY range). Prefer arrays not yet traded to. The middle of the range is where you get chopped. | cc07_005 ~3:10-6:05, ~22:50-23:43 |
| f | Do not try to pick the exact weekly extreme: a small piece Monday, add when Tuesday / Wednesday fails to make a new extreme. | cc07_008 ~29:33-30:07 |
| g | Not given in month 7. | - |
| h | Opposing array one timeframe lower that overlaps a 1.27 / 1.68 extension or a 100% measured move of the early-week swing. The weekly high is expected by Thursday's NY session. | cc07_003 ~2:40-3:01, ~13:02, ~27:01-31:00 |
| i | Scale out but leave a piece for the full range. A Thursday / Friday break of the Mon-Wed extreme = aggressive expansion to target. Hold the weekly idea unless a midweek reversal shows: Mon / Tue far above the 5-day average range into an HTF array against you. The higher-timeframe model always wins. Missed Mon-Wed: do not chase Thu / Fri. | cc07_001 ~8:54, ~42:44-44:39; cc07_007 ~20:45, ~26:06; cc07_006 ~24:29 |

Required: a, b (a template of the bias direction; "if no template fits, day trade, scalp or do nothing",
cc07_003), e. Optional: seasonals, COT, intermarket (never a trigger alone, cc07_008 ~22:06).

### M4. London-session day trade: cc08_001 to cc08_007 [forex only]

| | Step | Source |
|---|---|---|
| a | Daily and / or 4h direction is "highest importance". The daily has ALREADY reacted at a discount array and has a clear, unobstructed path to the opposing premium array. | cc08_007 ~0:34, ~6:45-7:13; cc08_006 ~20:42-23:21 |
| b | Day filters rank ABOVE the bias: skip after a day over 2x the 5-day ADR, the 4th day after 3 same-way closes, NFP, post-whipsaw FOMC, pre-holiday, sessions with several big releases. Ideal Mon / Tue / Wed. CBDR (14:00-20:00) under 40 pips and Asian range (20:00-00:00) 20-30 pips. | cc08_006 ~1:22-7:32, ~19:14; cc08_007 ~7:17-7:24 |
| b2 | Weekly open filter: bullish week = price dips below the week's open early, then buy each day while above it, until an opposing daily array is reached. | cc08_001 ~22:58-29:03 |
| c | The Judas: a decline right after 00:00 into 02:00 (normal protraction) or a retracement at or after 02:00 (delayed), 1-2 CBDR deviations, under the Asian low. Neither appears = no trade. | cc08_005 ~11:31-17:10, ~20:26 |
| d | None required. | - |
| e | One of nine entry locations, all a discount array where the Judas ends (under the Asian low, FVG or OB below a prior NY-session short-term low, deviation plus array, first retracement into a 15m / 5m OB, second run on a low). | cc08_007 ~8:10-11:28 |
| f | Buy 02:00-04:00 seeking the low of day, on 15m / 5m. | cc08_007 ~7:39-7:58 |
| g | Fixed per setup (30 pips for raids, 40 under the Asian range, 10 beyond the day's low for the OB retrace, otherwise the Asian low minus half the ADR). No breakeven before 40-50% of the ADR is made. | cc08_007 ~13:57-16:01 |
| h | Something off at 20-30 pips; every 2 deviations; the prior day's high; 60-80% off by the 5-day ADR; time-based pieces at 05:00, before 07:00 and in the 10:00-11:00 leg. Skip NY if London already made about 80% of the ADR. | cc08_007 ~16:32-19:41; cc08_001 ~13:41 |
| i | The stop-out is information: if the planned buy is stopped, sell the next day from above the open. | cc09_008 ~36:23-37:24 |

Variants with the same order: the 0 GMT open entry for HTF trades (precondition the daily reacted the day before,
buy the open or 10-20 pips under it, half and half, stop one 5-day ADR away, cc08_008 ~8:56-17:07) and the
sentiment effect (daily / 4h array in play, 50-60 pips of room, a decline under BOTH the midnight open and the
Asian low into a 15m array, a sharp exit from it, cc09_001 ~3:22-5:52).

### M5. Scalps: cc09_003 to cc09_007

All need the daily / 4h order flow first; "never fade an old high / low just because price traded beyond it"
(cc09_005 ~03:12).

| Scalp | Order of steps | Source |
|---|---|---|
| NY expansion ("20 pips", he says it also works on ES / YM / QQQ) | London has already made the day's low; the 5-day ADR is unfilled; before 10:00 price trades under a 5m short-term low formed in the NY open; buy below it; fixed target = fixed stop. | cc09_003 ~11:36-17:08 |
| NY continuation (bread and butter) | London made the low; no HTF premium array hit, ADR not reached; the drop after the 08:20 open is the NY Judas; long at a discount array, "think OTE"; target the 5-day ADR high; 80% off if reached before 10:00. | cc09_006 ~18:28-20:46 |
| London close reversal | London and NY moved the same way; the ADR is met (ideally 125% or more); time 10:30-13:00; 5m failure swing at the high; sell the last up candle; stop beyond the day's high; target 20-30% of the day's range. | cc09_006 ~23:06-25:46; cc09_005 ~11:16 |
| Consolidation fade | Daily / 4h bias; a 1h / 15m consolidation; buy under its low (or under a short-term low below its midpoint); first target the midpoint. | cc09_004 ~5:31-12:47 |
| Prior-day low raid | Only inside an expansion swing in the bias direction, as a retracement runs under the prior day's low INTO a discount array. | cc09_005 ~15:10-18:56 |
| NY reversal | Only when price reaches an unmet HTF array at the NY open; otherwise NY continues London. | cc09_005 ~10:36-11:05 |

Scalp limits: 5m, kill zones only, 1-2 hours, about 1:1, risk 0.5-1%, market order in, limit order out
(cc09_006 ~3:54-7:18).

### M6. Index futures session model (ES, NQ, YM): cc10_010 to cc10_014

This is the only Core Content model taught on our markets.

| | Step | Source |
|---|---|---|
| a | Daily + 4h order flow and where price sits against 4h / daily arrays pick one of six day profiles (two-session up / down close, AM move with PM reversal x2, consolidation x2). "Higher-timeframe bias first: daily, then 4h / 1h arrays, then SMT as the footprint." | cc10_013 ~1:21-15:43; cc10_011 ~11:25 |
| b | True day 09:30-16:00. AM session 09:30-12:00; the day's high or low forms 09:30-10:30 (the opening range is the full hour). Lunch 12:00-13:00. PM session 13:00-16:00, the move usually starts about 14:00; the other end of the day's range tends to print 15:00-16:00. | cc10_010 ~3:07; cc10_011 ~0:52; cc10_012 ~0:34-2:00, ~11:27 |
| c | AM: between 05:00 and 09:30 the three indices are compared at their lows (bullish). One fails to make the lower low the others make. Often London ran an old low first. PM: the same comparison on the lunch low and the swing right after 13:00; the PM raids the LUNCH extreme, or the intraday extreme when the AM move did not start from a 4h / daily array. | cc10_011 ~8:01-13:04, ~6:25; cc10_014 ~2:19-3:01; cc10_013 ~13:09-13:52 |
| d | None required; "displacement" only as the expansion away from the array at the open. | cc10_011 ~2:38-5:48 |
| e | At or just after 09:30 price trades INTO an array (a down-close candle, the FVG left in London, a breaker left by a London stop run) and expands away. PM: an order block formed in the AM or at lunch. | cc10_011 ~2:38-6:25; cc10_012 ~3:37-7:07 |
| f | Two entries, neither preferred: a buy STOP above the high of the down-close candle, or on the index that made the lower low a turtle-soup buy below the old low. He trades ES only; the others are reference. | cc10_011 ~15:32-16:46; cc10_012 ~10:17 |
| g | NOT GIVEN ("no explicit stop rules", note cc10_014). | - |
| h | The session's extreme is usually a 15m / 60m array. A wide opening range gets its far end run. | cc10_014 ~4:15-4:48; cc10_010 ~6:08-7:05 |
| i | "Rely on time of day." AM: hold at least to 10:30, ideally 11:00. PM: hold at least to the 15:00 bond close, ideally 16:00, except consolidation profiles (out about 14:00). A session reversal needs the 15m / 60m array NESTED in a 4h / daily array. | cc10_014 ~1:32, ~3:01-4:15, ~10:48, ~13:17 |

Required: a, c (SMT; "if it is not obvious, assume it is not there", a few times a week, cc10_011 ~16:59), e.
Optional: volume confirmation (out of scope). Invalidation: none stated beyond the profile failing.

### M7. Bond opening-range model: cc10_006 to cc10_009

Same shape as M6 on bonds: true day 08:00-15:00, opening range 08:00-09:00, a stop run beyond it then reversal or an
order block inside it (cc10_006 ~3:46-9:29). Trending-day recipe, in order: small or contracting daily ranges, price
at a daily array, 08:30 news, then a divergence between the 30-year, 10-year and 5-year at the 08:00-08:30 lows
(cc10_009 ~1:17-6:31). Consolidation days: scalps before 11:00 only (cc10_008 ~9:01-17:19). No bond data is held;
the day-type rules (small range before large range, array reached = pause) carry over to indices.

### M8. The intraday checklist and the "only" setups: cc12_001 to cc12_004

Top-down order, each feeding the next: monthly (9 steps, cc12_001 slide ~11:20) -> weekly (8 steps, cc12_002
~2:42-8:22) -> daily (9 boxes, cc12_003 ~8:40) -> intraday (cc12_004 ~3:20-4:20):
day of week -> true day (bulk of volume 03:00-10:00) -> kill zone -> CBDR deviations -> Asian range deviations ->
Flout -> intraday profile -> dealing range and rounded key levels -> 5-day ADR. "Only trade if one of these is
clearly visible" (cc12_004 ~37:20):

| Pattern | Order of steps | Source |
|---|---|---|
| 1, internal range, his "favorite" | HTF bias and a bounce off an HTF array; an impulse leaves an FVG near the swing; a short-term low forms after equal or higher highs; price retraces INTO the FVG and UNDER that short-term low; buy there. Four things together: OTE 62 / 70.5 / 79 + FVG + swept short-term low + bullish OB. Target external range liquidity. Without the short-term low it is lower probability. | cc12_004 ~26:28-29:30 |
| 2, external range turtle soup | Price stops short of the expected HTF discount array (a false low); later it drops into the array and raids the stops under the false low; buy there, not the early bounce. | cc12_004 ~29:35-33:20 |
| 3, contingency | Missed pattern 2: the rally breaks the short-term high, which becomes a breaker; buy its retest or pyramid there. Do not expect a deeper retrace. | cc12_004 ~33:23-36:30 |

Note what is absent: no market structure shift is required before entry in patterns 1 and 2. The entry IS the run on
the low, inside an array that already exists. Execution is 15m minimum, 5m best; he "dislikes 1m" (cc12_004
~4:20-6:15). Close the bulk 10:00-11:00 (~8:25).

### M9. Early-month setups: cc01_004 / 005, cc02_001 / 002 / 005, cc03_001

- OTE (cc01_004): impulsive leg; wait for a CONFIRMED swing high (the "fourth candle", ~9:44); wait for 50% or
  deeper (62-79%, sweet spot 70.5%); never reaching 50% = no trade; stop under the leg's low; exit above an old
  short-term high; price must leave discount quickly.
- Turtle soup into a daily order block (cc02_001 ~17:41-25:21; cc02_002): daily array first, then a 1h sweep of an
  old low into it, then a trade back above the last 1h down candle, limit at its open, the SAME stop under the sweep
  low while the entry is refined on 15m / 5m; half at 1R, breakeven after 2R, runner to 5R.
- Re-entry after a stop (cc02_005 ~3:18-7:58): idea still valid, a new down candle forms and is traded above, buy
  its open at HALF the risk, wider stop under that block; 2R on the re-entry repays the loss.
- His three setups (cc03_001 ~45:15): a return into a void for a run to the old high; a run above an old high; a
  return to an order block. Which of the last two to use "is taught later".

---

## Where Core Content contradicts other series

| Topic | Core Content | Other series (per the notes' own flags) |
|---|---|---|
| Structure shift before entry | Not required: entry is the stop run into an existing array (cc12_004 patterns 1-2; cc08_007; cc10_011) | 2023 Mentorship: sweep, then MSS with displacement, then the new FVG (022, 067) |
| Opening range | 09:30-10:30, and the AM entry is taken AT the 09:30 open inside it (cc10_010 ~3:07; cc10_011 ~2:38) | 2023: 09:30-10:00, and our decisions.md keeps "no trades inside it" |
| AM / PM sessions | AM 09:30-12:00, PM 13:00-16:00 (cc10_011, cc10_012) | 2023 rules: AM 08:30-11:00, PM 13:30 / 14:00-16:00 |
| PM exit | Hold to 15:00, ideally 16:00 (cc10_014 ~3:01) | 2023 rules: done by 15:00, last hour retraces |
| Day trader's day ends | Out by 14:00 (cc03_001 ~13:12); true day closes 15:00 (cc08_002 ~5:15) | 2023 trades 15:00-16:00 |
| Execution timeframe | 15m minimum, 5m best, dislikes 1m (cc12_004 ~4:20) | 2023: 1m / 5m |
| Fib as an entry | OTE 62-79% is the favourite entry (cc01_004; cc12_004) | 2023 ep 061 ~1:34:00: "fib only for premium / discount, never for entries" |
| Breakeven | Never before the first partial; none early on swings (cc06_008; cc05_018; cc08_007) | 2023 Ep 03 moved to breakeven right after the MSS |
| Scalp order type | Market in, limit out (cc09_006 ~7:06) | 2023 Ep 01: limit at the FVG |
| FOMC | A tiny-size limit under the Mon / Tue low is allowed on the Thursday template (cc07_003 ~24:00); the AM may be traded (cc10_009 ~3:48) | 2023 Ep 03: stand aside |
| London kill zone | 01:00-05:00; NY 07:00-10:00 (cc08_002) | 2023 Ep 06: 02:00-05:00; 07:00-09:00 |
| OB mean threshold | Bodies only (cc06_005 ~5:45; cc07_004 ~10:02) | 2023 Ep 02: high to low with wicks |
| Seasonal / COT gates | Optional in cc06_002, hard gates in cc06_008 | Inside Core Content itself |
| 40-to-20-day stop switch | Slide: at 3/4 of the move; example: at 50% (cc05_018) | Inside Core Content itself |

---

## Gap table against the code

SAME = the order and rule match. SIMPLIFIED = the rule exists but reduced. MISSING = not there. ORDER DIFFERS = the
pieces exist but run in a different sequence. "Switch" = exists in the engine, off by default.
Engine paths are under `mentorship/`; loop paths under `runs/loop/`.

### Across all models

| ICT's step | Engine | Loop | Mark |
|---|---|---|---|
| HTF array has already reacted and the opposing array is unmet, BEFORE anything else (cc08_007 ~6:45; cc08_008 ~8:56; cc09_001 step 1; cc06_004 ~1:02) | Bias comes from the 09:30 table columns (`bias_day.py` `want_at`); "already reacted, opposing unmet" exists only as tags and per-setup needs (`strategy.py:1476` react_tf_tag, `:2463` lc_rev_need_htf, `:399` ts_need_htf) | `nest60 / nest240 / nestD` = the entry sits inside a live HTF array (`enrich.py:33-35`); "reacted earlier, opposing unmet, room to it" is not a column | SIMPLIFIED (engine), MISSING (loop) |
| Manipulation first, then the array as where it ends | 2023 chain: sweep -> MSS -> NEW FVG (`strategy.py:1-12`, `:8564`). Entry at the sweep with no MSS is a switch: `turtle_soup` "cc_limit" / "cc_1h_ob" / "or60" / "external" (`strategy.py:384-396`) | Array first: one row per first return to an array; `swept`, `on_swept`, `lsw60` are filters on it (`events.py:1-18`; `enrich.py:14-24`) | ORDER DIFFERS |
| Target = opposing array one timeframe lower, or time of day | Switches: `matrix_tf_lower` (`strategy.py:1475`), `smt_hold_until` (`:1141`), `pm_consol_exit` (`:1144`) | Fixed 2R and flat at 16:00 (`events.py:162-178`); swing table uses the range end or the nearest gap, capped 0.5-6R (`swing.py` header) | SIMPLIFIED (loop), switch never run in sequence (engine) |
| Day filters rank above bias (cc08_006 ~19:14) | Switches for each filter (`strategy.py:1384`, `:1409`, `:1416`, `dwc2.py:158`) | `news_big`, `news_any` only (`enrich.py:26`); no "after 2x ADR day", "4th day after 3 closes", "small range before" in the base table (`vol.py` adds 20-day range regime only) | SIMPLIFIED |

### M6 index session model (the one on our markets)

| ICT's step | Engine | Loop | Mark |
|---|---|---|---|
| a. Six profiles from daily + 4h | `cc_profile` (`strategy.py:787`; classifier `setups.py:1283`), classified at 13:30 | none | Switch, never run to the standard; MISSING in loop |
| b. AM 09:30-12:00, high / low by 10:30; PM from 13:00 | AM 09:30-11:00, PM 13:30-15:50 (`strategy.py:1-12`); `am_trend_end` (`:3150`) | touches 02:00-15:30, no session model (`events.py:10`) | SIMPLIFIED |
| c. Three-index SMT scouted 05:00-09:30, resolved at the open | `smt_entry` (`strategy.py:695`; `setups.py:814`), pool "l0500" (`setups.py:62`); which index fills is the `fixed_es` / `swept` pick (`backtest.py:1012`). Whether the standard runs passed all three indices to it was not checked here | `smt.py`: first minute any time 02:00-15:30 where one index makes a new 5-minute session low and another has not in 60 minutes; entry at that bar's open (`smt.py:8-17`). Not the 05:00-09:30 window, not at the 09:30 open, no bias first, no array | ORDER DIFFERS (loop); switch (engine) |
| e. At 09:30 price trades into a pre-existing array | `sm7.py:337` am-trend start (London FVG / prior array first touch 09:30-10:30) | not combined with SMT; cycles 2-6 used `smt_al` as a layer on array touches from any hour (`enrich.py:20-22`) | Switch; ORDER DIFFERS in loop |
| f. Buy stop above the down-close candle, or turtle soup on the index that made the low; trade ES only | `smt_entry` buy stop, `smt_turtle`, `smt_entry_syms` (`strategy.py:695-699`) | `held` flag only (`smt.py:13`) | Switch |
| g. Stop | ICT gives none | r_a one tick beyond the session extreme, r_b 0.20% | Our interpretation either way |
| i. Hold to 10:30-11:00 (AM), 15:00-16:00 (PM) | `smt_exit` 660 (`strategy.py:698`), `smt_hold_until` (`:1141`) | r_d = flat after 60 minutes; others 2R (`smt.py:18-19`) | SIMPLIFIED |
| PM: SMT on the lunch low and the first swing after 13:00; raid of the LUNCH extreme; entry off an AM / lunch order block | `sm2.py:569`, `pm_lunch_raid` (`strategy.py:2144`), `pm_ob_entry` (`:1279`), `pm_lunch_target` (`:660`) | none | Switch; MISSING in loop |
| Session reversal only when the 15m / 60m array is nested in a 4h / daily one | `sm2.py:2406`, `setups.py:1134` | `nest240 / nestD` exist as columns, never used with a session reversal | Switch; SIMPLIFIED |

### M8 intraday patterns and M9

| ICT's step | Engine | Loop | Mark |
|---|---|---|---|
| Pattern 1: FVG + OTE + swept short-term low + OB, all at one price, after an HTF bounce | `sm7.py:1221` (OTE limit kept only inside a live FVG) | `ote.py`, `oter.py`: OTE levels on a leg or a named range, each alone; cycle result "nothing found". The four-way confluence with the swept short-term low was not built | SIMPLIFIED (loop tested the level, not the sequence) |
| OTE needs the confirmed swing high first, and "no retrace to 50% = no trade" | `strategy.py` ote switches; digest 1.8 | `swing.py` leg = a 3-bar swing high exceeding the prior one, known when the next candle closes (header) | SAME |
| Pattern 2: false low short of the HTF array, later run into the array | `turtle_soup="external"` (`strategy.py:395`) | none | Switch; MISSING in loop |
| Pattern 3: breaker retest / pyramid after a missed soup | `ts_breaker_pyramid` (`strategy.py:634`), `sm7.py:1740` | none | Switch |
| Turtle soup into a daily OB, same stop across 1h / 15m / 5m | `turtle_soup="cc_1h_ob"` (`strategy.py:389-391`) | `sweeps.py`: the first sweep-and-reclaim of each old low per session as the event; a daily array is not required first | ORDER DIFFERS in loop |
| Half-risk re-entry on the next block | `manage.py`, `es3.py` re-entry switches; `bh7s.py:353` pick_reentry (study) | none | Switch |
| 15m minimum, 5m best | `es2.py:441` entry_fvg_min_tf | 1m to daily all pooled (`events.py:39-40`) | Switch |

### M1-M3 position, swing, weekly

| ICT's step | Engine | Loop | Mark |
|---|---|---|---|
| Daily counter-close candle at a daily array, stop order at its open / limit at its close | `bh6t.py:245` daily_candle_entries, STUDY ONLY, no live branch | none | MISSING as a tested model |
| 40-day then 20-day stop | `htf.py:1114` swing_stop; `strategy.py:2942` "SPEC ONLY" | swing table: stop beyond the range origin, floor 0.5% (`swing.py` header) | SIMPLIFIED |
| Monthly-weekly-daily sequential, cases A / B / C | `bh6t.py:518` swing_entries (study), `strategy.py:1499` mwd columns | none (`htft.py` only re-aims 5m / 15m array touches at 60m / 240m gaps) | MISSING as a gate before the swing entry |
| Impulse first, then wait, then discount array in the impulse range | `bh6t.py:485` sequence_states (study) | `swing.py` fam "ote": limit on a leg, no HTF condition before it | ORDER DIFFERS |
| Order type by array (stop on breaker / FVG, limit on OB) | `bh6t.py:339` order_type_report (study) | all limits | MISSING |
| Management: 20-30% at 1/4, breakeven only after, re-add at 50%, hold through the equilibrium stop run | `bh7s.py:668` swing_readd, `:733` daily_stop_model (study) | single target, no partials | MISSING |
| 3:1 minimum to the NEAREST opposing array | switch-level room rules only | kept when the target is 0.5-6R away (`swing.py` header) | SIMPLIFIED |
| OSOK: weekly profile, Mon-Wed entry in a kill zone on 1h, target one timeframe lower, Thu / Fri break rule | `bh7s.py:134` osok_core (study); `mon_wed_extreme`, `thu_fri_break`, `pool_mon_wed` (`strategy.py:1421-1423`); `weekly_open` (`:1502`) | fam "ote" tf "pw" (previous week's range) only; `wk_disc` column | SIMPLIFIED |
| Earlier swing package (OSOK and month 6 on ES / NQ / YM, PR #1, closed unmerged 2026-11-01) | separate `swing/` package, old data, month 5 never coded | - | Tested once before the engine was finished; "no consistent edge"; Mase asked 2026-10-21 for a retest that has not happened |

### M4-M5 and M7 (forex and bonds)

| ICT's step | Engine | Loop | Mark |
|---|---|---|---|
| CBDR / Asian / Flout deviations, nine London entries, fixed pip stops | helpers in `dwc3.py`, FX thresholds unscaled | none; index markets only | MISSING for forex; not applicable to indices as written |
| NY expansion scalp: London made the low, ADR unfilled, run on a 5m low before 10:00 | pieces: `london_adr_skip` (`strategy.py:1409`), London-low guard (`dwc2.py`) | `lsw60` and `on_swept` as layers on array touches | SIMPLIFIED, ORDER DIFFERS |
| London close reversal after 125% of ADR | `lc_mode`, `london_close` (`strategy.py:2454-2463`) | none | Switch |
| Weekly open filter until an opposing daily array is reached | `weekly_open`, `weekly_open_array` (`strategy.py:1502`, `:3529`) | `wk_disc` layer | SIMPLIFIED |
| Bond opening range and yield divergence | none (no bond data) | none | MISSING, needs data |

---

## Proposals (each a switch or a loop base, ranked; none run here)

1. **Index AM session model as an ordered loop base** (M6). New parent-less event family: daily + 4h bias first;
   then a three-index divergence between 05:00 and 09:30; then, from 09:30 to 10:30, the first trade into an array
   that existed before 09:30; entry (a) stop above that down-close candle or (b) limit under the swept low on the
   index that made it, ES only and also all three; exit by time at 10:30 and at 11:00 (no R target). Placebos:
   the same with no divergence, and the same divergence with a coin-flip side. Everything needed is candle data we
   hold (ES, NQ, YM 1m). The engine equivalent is the preset `smt_entry` + `am_trend` start + `smt_hold_until`,
   which has never been run to the standard.
2. **PM lunch-raid model** (M6). Bias and AM profile first; after 13:00 a raid of the lunch (12:00-13:00) extreme
   against the bias, with the three-index comparison on the lunch low and the first swing after 13:00; entry on the
   return into an AM or lunch order block; exit at 15:00 and at 16:00; consolidation profile exits at 14:00. Switch:
   lunch pool vs intraday extreme by whether the AM move started from a 4h / daily array.
3. **Precondition column for every loop table**: "a daily (or 4h) array on the trade's side was traded into and
   closed away from in the last N sessions, and the nearest opposing daily array is unmet and at least X x ADR5
   away". Use it as the FIRST gate of a base, not as a layer. This is the step every Core Content model starts
   with and the one neither the loop nor the engine has as a gate.
4. **Swing entries in ICT's order for loop part 9** (M1, M2): sequential gate (cases A / B / C) -> impulse ->
   daily down-close candle at a daily array -> stop at its open vs limit at its close (switch) -> 40-day stop
   tightening to 20-day at 50% vs 75% (switch) -> management with the 1/4 partial, breakeven after it and the
   re-add at 50% vs a plain hold (switch). Stops are wide, so costs stay near 0.01R, which fits the loop's
   current direction. This is also the retest of the swing version Mase asked for on 2026-10-21.
5. **No-MSS entry and time-of-day exits as base variants** (M8): pattern 1 as one event (FVG and 62-79% of the
   leg and a short-term low inside the leg all within a tolerance; entry under that low) and pattern 2
   (`turtle_soup="external"`), on 5m and 15m only, with the bulk closed at 10:00-11:00 instead of 2R. Compare
   against the same events entered the 2023 way (wait for the MSS and the new FVG).

Forex London models (M4) are left out of the ranking: they need the HistData forex files and pip-based rules, and
ICT never restates them for indices.
