# 2026 lecture model outline: progress and handoff (updated 2026-12-05, all 13 batches done: 144 of 144; synthesis v1.0 done, the work is complete)

Asked by Mase 2026-12-04 19:27 and 19:28 UTC (thread "Outline an ICT model from the 2026 lectures",
cmsg_01FAHERC1Lsrg2bYtrKuRHmPKDm2CUjt7mQ5Yuk7PWG2Ww). Read `README.md` in this folder first: scope, sources,
extract format, layer tags, batch table.

## Steps
1. Find transcripts and frames: DONE (144 transcripts in the repo; frames for 001-143 on the laptop; 144 has none).
2. Set up the review: DONE (README, `scripts/ict2026_tx.py`, `sheet.py`, extract format).
3. Review every video, one extract each: DONE, 144 of 144 (B01 = 143-139, B02 = 138-129, B03 = 128-121, B04 = 120-115, B05 = 114-107,
   B06 = 106-099, B07 = 098-089, B08 = 088-074, B09 = 073-056, B10 = 055-041, B11 = 040-026, B12 = 025-017 and B13 =
   016-001 and 144 (two parts, PR 459 and the part 2 PR; 144 from its transcript only, it has no frames); B07 to B13 were read
   in the cloud on 2026-12-05). Steps 4 to 6 are DONE (v1.0). Batch table in README. Batches ran ONE AT A
   TIME, each in a fresh thread (coordinator's ruling 19:41 UTC: no parallel threads; Mase's usage and one-laptop-writer rules). From
   B07 the project memory index says frames are being copied per batch to `/mnt/project-files/mentorship/model_2026/frames/` so that
   batches can run in the cloud two or three at once (Mase 2026-12-05 04:45 UTC; thread "Draft upcoming lecture batches from
   transcripts"); ask the coordinator which way your batch runs before starting a laptop reader.
4. DONE: `OUTLINE.md`, v0.1 to v0.11 one batch at a time (PRs 434 to 468), then the final synthesis v1.0, with `MODEL.md` as its short form in layered rules. Write `OUTLINE.md` from the extracts (collate by layer tag, then write; later videos replace earlier ones
   where he changes a rule, and both are cited).
5. DONE: section 7 of `OUTLINE.md`, final in v1.0. Section on what the series leaves out (built from every extract's "Left open" list plus the layers no video fills).
6. DONE: `trades.csv`, 395 rows; the losing-trade finding is in section 4 of `OUTLINE.md` and in `MODEL.md`. Trade list `trades.csv` from every extract's "Trades and dated calls" block; final delivery to Mase.

## How a batch thread works (one batch per thread, one thread at a time)
1. Work on your own branch off `mentorship`. Write `docs/model_2026/extracts/NNN.md` for your videos and
   `docs/model_2026/extracts/BATCH_Bxx.md` (model: BATCH_B01.md). At the end mark your batch DONE in the README
   table, update step 3 and the date in this file, and copy this file to
   /mnt/project-files/mentorship/handoff_model2026_2026-12-04.md.
2. `python scripts/ict2026_tx.py dump /tmp/tx2026`, then for each video, oldest first (highest number first):
   read `/tmp/tx2026/NNN.txt` in full, pick the chart passages, view frames, write the extract, then skim
   `mentorship/notes_2026smc/NNN_*.md` and add anything you missed (check it in the transcript first).
3. Frames: the helper is already on the laptop at
   `$HOME/mnt/bottrading/data/ict_frames/_outline_sheets/sheet.py` (device_bash path). Use YOUR batch as the tag so
   parallel threads do not overwrite each other, for example
   `python3 $HOME/mnt/bottrading/data/ict_frames/_outline_sheets/sheet.py list 138 20` then
   `... sheet.py sheet 138 "7:05 11:40 17:30 23:25 26:40 37:00" 2 768 b02s` (six frames per sheet) and
   `... sheet.py sheet 138 "37:00" 1 1152 b02f` (one full-size frame). Stage
   `C:\Users\mason\bottrading\data\ict_frames\_outline_sheets\b02s1.jpg` and Read it from
   `/mnt/user-data/uploads/bottrading/data/ict_frames/_outline_sheets/`. Stage sheets, never single raw frames
   (staging output is long). Typical use: 8 to 14 frames per video; a full-size frame whenever he shows a
   trade he took, because TradingView prints the fills on the chart ("6 @ 25768.75").
   IF MASE IS NOT AT THE LAPTOP (the connect card is declined; this happened in B02): start a Remote Control
   session in `C:\Users\mason\bottrading` and send it the frame list. It runs
   `data\ict_frames\_outline_sheets\sheet_rc.py` (sheet.py with native Windows paths; same arguments; output in
   `_outline_sheets\b02`, use your own tag) with the Python 3.11 that has Pillow. The laptop's permission check
   REFUSES to push frame images anywhere (do not retry or work around it), so that session reads each frame at
   full size and reports text: date tag, on-screen clock, printed prices, labels, order and position markers,
   "unreadable" where so, axis readings marked "~". Ask one numbered question per chart passage and say which
   spoken numbers to look for. Then check every reading against his words: on 133 the reader took a block's
   midline for half gap. Say in each extract's Coverage line that frames were read on the laptop and reported
   as text. Send follow-up question sets by calling start_remote_control again with the same folder and new
   instructions (B03 did this four times, one or two videos per set); have it save each report as text in
   `_outline_sheets` (B03's are `b03_report_NNN.txt`). Ask it to hover or zoom on order markers: at 1280x720 the
   "1 @ price" labels are mostly unreadable, tooltips are readable. Stop the Remote Control session when the batch's
   frames are done.
   B04 LESSONS: a reader session's context fills after about 45 frame images and it then asks for a fresh session,
   so run ONE reader session per video (two for a video over 90 minutes): wait for its report, call
   stop_remote_control, then start_remote_control with the next question set. Each took 10 to 20 minutes. Put these
   rules in every instruction: frames only; do NOT open price-data files (2023-26 index data is sealed) or
   transcripts; no sections of its own (the first B04 reader added a "what is missing" list and proposed opening
   price files); stop when the report is sent. The readers' notes are in `_outline_sheets`: `b04_handoff.txt`
   (method), `b04_frame_lists.txt` (every saved frame time for 120-115; ask the first reader of a batch for the same
   list), `b04_report_NNN.txt`. Fastest order of work: draft all the batch's extracts from the transcripts first with
   `[chart TBD]` marks, write one numbered question set per video from those marks, then fill each extract as its
   report arrives. Charts of markets the model does not trade (FX, metals, crude, bitcoin) were skipped and are
   marked `[chart shown, not read]`.
   B05 LESSONS: the reader has no transcript and cannot match a spoken phrase to a frame, so every question must
   say what to look for on the chart (which candle, box or line) inside a video time window, and should give the
   levels from the previous report for the same trading day. Say "write ONE file only": a B05 reader still saved a
   "what is missing" file on the side. 51 to 105 saved frames fit one reader (8 to 15 minutes); 113 (531 saved,
   2:10 long) and 107 (117 saved) took two. A live candle's header values change until it closes, so take OHLC
   from a later hover or from the review video (110's 09:30 low read 25,185.75 live and 25,178.00 closed in 109).
   A reader's report reaches the thread only after the thread's turn ends, so end the turn to receive it. B05's
   reports are `b05_report_NNN.txt` (113 and 107 have `a` and `b` parts).
   B06 LESSONS: eleven reader runs, one at a time (106 took two, 103 three, the others one each: 45 to 115 saved
   frames, 17 to 25 minutes). Ask for EVERY saved frame at full size and name every-frame windows around orders.
   TradingView prints exact prices in order notices ("Market order executed ... Sell 1 at ..."), in position, stop
   and limit tags, in execution marks ("N @ price"; a price ending .11 or .13 is an average of several fills) and in
   the hover header (O H L C), so ask for those by name; live Fib labels are unreadable at 720p, so get the anchors
   and do the arithmetic. A paper account can let price pass a stop or a limit without executing (103). Recorded
   reviews run on their own clock (104 at 18:13, 102 at 08:41 two days later, 099 at 11:51 the next day), so give
   the offset and the traded day. Much of what he names is never drawn (the bolo in 099, stops, the second gap in
   100): ask for the candle prices around the place and rebuild it, marked "my reading". Put "no extra sections,
   one message" in every instruction (the 105 reader still sent a second message). A draft assumption written
   before the frames is often wrong (103's "no gap", 104's exit sizes, 099's "sold into 26,711"), so re-read the
   transcript passage against each report before filling. B06's reports are `b06_report_NNN.txt` (106 a and b,
   103 a, b and c) and `b06_frame_lists.txt`.
   B09 LESSONS (cloud, no laptop): unpack the batch tar to /tmp/frames, then per video two `sheet.py sheet` contact
   sheets (six frames each, read with the Read tool) and one to three enlargements of order notices, position tags and
   marks (crop the 1152x720 frame, scale x3). The position line plus an open P&L tag
   gives the average entry and every stop level by arithmetic (P&L / contracts / $20 from the price label). Two review
   videos (062, 056) open with a silent sped-up clip of the trade before the speech starts; 061 is silent throughout.
   B07 LESSONS (cloud): draft every extract from the transcript with `[chart TBD ...]` marks first, then read frames per
   video: contact sheets, a few full frames, zoom strips of one region at several times (crop, scale x3, stack), a grid of
   one crop across many times (to follow a stop or position tag), and a stack of every dark order notice (bottom left)
   across the saved frames, duplicates skipped: the notices give exact fills, the tags give the rest. Fill the TBD marks
   by exact-substring replacement and fail if any remain. Take the date from the time-axis tag or taskbar, and the clock
   offset (video time to ET) from the chart clock per video: recorded reviews and silent clips run on their own clock.
   Quote on-screen text only inside `[chart ...]`; the quote checker strips those and fails on quotes it cannot find in
   the transcript. Record disagreements between videos as open items rather than force them (091 and 092 on the 28 Apr
   open; 091 and 093 on Friday's box). The browser layout varies (091's clock sits elsewhere), so find the clock first.
   B08 LESSONS (cloud): the same method. Frames are 1152x720 (sheet cell 768 wide, so crop at x1.5). Evening and weekend
   recordings (086, 084, 078, 080, 074) need the clock offset from a frame before his words are mapped to candles. When
   he opens a Fib's settings, the Coordinates tab prints both anchors (074 0:46:15); otherwise two Fib labels give the
   anchors by arithmetic (074: 0.5 and 1.25 labels gave 101.005 and 101.356).
4. What to hunt for, beyond the layer list: every trade or dated call with entry, stop, partials, exit and
   clock times (the fidelity anchor); every mention, even in passing, of day of week, news or calendar, Fed and
   rates, DXY, bonds or yields, other markets; every "I would not trade when"; every place he says a rule is
   for beginners only; every place he changes or contradicts an earlier rule (say which video).
5. `BATCH_Bxx.md` (under 6 KB): videos done; the five to ten rules this batch adds or changes; conflicts inside
   the batch; a tally of which context topics appeared (day of week, calendar, Fed, DXY, yields) and where;
   anything that could not be read (missing frames, bad captions).
6. Commit and push at least every 30 minutes, open a PR into `mentorship`, merge it when the batch is done
   (docs only), report to Mase in the thread, and ask the coordinator for a fresh thread for the next batch.
   After B13, the coordinator starts the synthesis thread (steps 4 to 6).
7. Laptop: read-only on frames; only `_outline_sheets` is written (git-ignored scratch). Never C:\Users\mason\X.

## Findings so far
See `extracts/BATCH_B01.md` (ten rules, four conflicts, the context-topic tally, two trades with fills on screen)
and `extracts/BATCH_B02.md` (ten rules, seven conflicts, the tally, trades with fills in 137, 136 and 130, and a list of
differences from the old caption notes, which Mase asked for on 2026-12-04 20:16 UTC: keep that section in
every later batch file). 140 and 139 are now cross-checked against the old notes.
`extracts/BATCH_B03.md` (28 Feb to 13 Mar 2026): ten rules (the regular-hours opening range gap graded in eighths as the
day's grid, first presented gap conditions, lunch and afternoon windows, immediate rebalance, event horizon, parent
and propulsion order blocks, wick-midpoint closes), five conflicts, the tally, one trade with full fills (126, MES long)
and marker-only trades in 124, 123 and 122, and the differences from the old notes (no date errors this batch).
Standing warnings: the old notes' inferred dates were wrong for 141, 138, 136 and 135, so read the date tag and
clock off a frame first; silent videos (137, 130 so far) can hold the most complete trades; DXY appears only as a
daily read beside EURUSD and GBPUSD (132, 131, 127, 125, 122, 121; its one rule, the immediate rebalance, is used
to short currency pairs), never tied to an NQ entry; bond yields and Fed policy have not appeared as rules; his
spoken clock times and day names slip against the frames (128, 125, 124, 123), so take times from the frames;
saved frames are sparse on some videos (128, 123) and 121 shows no order markers at all.
`extracts/BATCH_B04.md` (17 to 28 Mar 2026): ten rules (the first hour's dealing range and its projection, the one-sided
morning and its shallow break, the inversion gap in order, the half rule for every gap, stand-aside conditions, time
distortion, Friday rules, exits in this climate, continuous-contract levels, the lunch macro's early start), eight
conflicts, the tally, one trade with fills (116: Wed 25 Mar MNQ short, sold 24,448.00, added 24,408.50, out at
24,348.25) and the differences from the old notes (117's date was wrong: Wed 25 Mar, not Thu 26). More standing
warnings: check the chart header for a contract month before reading a level (120 and 119 are on the June contract,
117, 116 and 115 on the continuous chart, 118 flips between them); the continuous chart shows the old front months'
own prices, about 200 points under the June contract's for early March; the button he toggles to show or hide daily
volume imbalances is SET (settlement), not back-adjust; his "first presented gap" box is not always the three-candle
gap (116: 09:30 close to 09:32 open), so record the box as drawn.
`extracts/BATCH_B05.md` (6 to 11 Apr 2026, one trading week): ten rules (the opening gap protocol as a daily procedure,
the wick beside a gap, which gap inverts and the reclaimed gap, the one-target plan and protect-the-stop exit on an
809-point gap, the event horizon's general form, time distortion, stand-aside conditions, exit tests, decoupling, the
contract adjustment button), eight conflicts, the tally, one trade with marks (108: three 1-lot MNQ longs bought on
Thu 9 Apr and sold on the CPI spike; the sell label is unreadable) and the differences from the old notes. More
standing warnings: on the continuous chart the B-ADJ button ("Adjust for contract changes") moves every level before
the March roll by 213.75 points, and he used both versions of one daily block in the same week (unadjusted on 8 Apr,
adjusted on 10 Apr), so record which state every daily frame is in; in 107 the button he toggles is B-ADJ, not SET;
the 16 to 17 Mar daily gap he uses as a level in 111 and 110 is the roll itself; the half gap "70% in the first 30
minutes" came inside 30 minutes on one of the four mornings with frames; evening streams exist (113 runs 18:39 to
20:49 ET, 111 from 20:18), so take the clock offset from the first frame before mapping his words to candles; bond
yields again not mentioned, the Fed only as a guess about a new chair in May, DXY only as a daily read.
`extracts/BATCH_B06.md` (13 to 18 Apr 2026, one trading week): ten rules (the opening gap sets the side and its three
draws, what drops the half-gap draw, the lunch macro and its evening twin, no re-entry after targets, TGIF and TGIF
deferred, which gap, the "bolo", handling a real position, the paper drills, event horizon levels), six conflicts,
the tally, real trades with marks in 104 (30 micros short), 102 (35 micros short, 21:50 to 21:54) and 099 (13 then 10
micros long on Fri 17 Apr, about +$3,150 as marked), paper drills in 103 and 101, and the differences from the old
notes. More standing warnings: his account of a trade can differ from the execution marks (099: "tapped off two" is a
buy of six on the chart, the final "stop-out" is a sale at the high), so record the marks; the week's daily targets
26,562.75 and 26,859.00 are B-ADJ-on prices of the 28 Jan 2026 and 30 Oct 2025 highs (off: 26,349.00 and 26,399.50),
and "September 30th" in 100 is 30 October; one target can have three prices (June contract 25,715.00, continuous
25,497.25 off and 25,708.75 on); two "event horizons" were used on 17 Apr (26,711 and 26,835.75); the half gap came
in the first minute on 16 Apr and never on 17 Apr; DXY and bond yields not mentioned, the Fed only as the new chair
in May.
Notes for B07 (098-089): 099 was recorded Sat 18 Apr and he says he is back "Tuesday", so 098 is probably Tue 21 Apr
2026 (check the date tag; the frames say Mon 20 Apr). Levels carried in: daily lines 26,859.00 and 26,562.75 (B-ADJ on); Fri 17 Apr daily
O 26,464.25 H 26,883.00 L 26,443.25 C 26,825.50, last 1-minute price 26,842.00; Thu 16:14 close 26,456.75 and Fri
09:30 open 26,692.75 (gap 236.00, half 26,574.75, never reached); the 09:20 gap ~26,756.75 to ~26,773.0; "Minor
Buyside Liquidity" 26,812.50. The bolo is defined at 099 0:18:00-0:20:00 and is not drawn on any frame; by the
candles it runs from the 09:47 and 09:48 bodies (~26,659.5) to the midpoint of the 09:48 lower wick (~26,646), and
the same construction is drawn on the 10:20 wick (26,741.25 to 26,699.00, midpoint 26,720.25). Entry drills are in
103 and 101.

`extracts/BATCH_B07.md` (Mon 20 Apr to Wed 13 May 2026): ten rules (trading at all-time highs with the contract
adjustment and the longest wick, TGIF carried into Monday, three days of opening gaps as the grid, wicks and gaps graded
by bodies incl. the gray pool, first utilization and inversion, defensive arrays, management in a hand-driven tape, time
tests, re-entry, stand-aside days incl. FOMC), seven conflicts, the tally, trades with fills in 098, 097, 095, 094/093,
092 (MNQ and a US 100 CFD side by side), 090 and 089 (a stop-out and a re-entry, about $4,317 net by arithmetic), and
no trade in 096 and 091. The old caption notes have no dates; all ten dates come from the frames. More standing warnings:
the playlist jumps from 29 Apr (091) to 11 May (090); 094 and 090 are silent clips; his spoken price drops the thousands.
Notes for B08 (088-074): by the frames 089 is Wed 13 May, so 088 is that date or later (check the tag). Levels carried
in from 11 to 13 May: Mon high pool 29,414.50 and 'Sellside Liquidity' 29,279.25 (090); Wed 08:30 candle high 29,361.25,
event horizon 29,336.50, T2 re-entry average ~29,138.2 (089).
`extracts/BATCH_B08.md` (14 May to 28 Jun 2026: late May, the payroll week, 7 to 9 Jun, 18 to 28 Jun): nine rules (event
horizon and nested horizons, the unrealized dealing range projected 1.25 with a low-hanging-fruit and an extreme anchor,
bodies against a midpoint and wick over order block, inversion-gap validation by close and volume imbalances turned
balanced ranges, the B-ADJ toggle for volume imbalances, targets and SMT, the previous day's range rule, clocks incl.
opening range to 10:00 and evening macros, sell-stop entry on refusal, management and risk), seven conflicts, the tally,
fourteen trades in twelve videos (NQ shorts and longs 088 to 075, one ES long 087, one crude short 086, paper in 076 and
074) and the differences from the old notes (dates fixed for 088, 077, 075 and 074). More standing warnings: three
videos are daily-only reviews (080, 077, 074); the dollar index is read for currencies, crude and metals only, and
074's "all the other markets" is its widest form; the Fed appears only as the new chair and a headline; no yields; the
B-ADJ tooltip reads Adjust for contract changes (075, 074), and he uses it to find SMT (074 0:41:30 to 0:49:00).
`extracts/BATCH_B09.md` (29 Jun to 20 Jul 2026: the holiday week, the CPI and PPI week, Mon 20 Jul): nine rules (the week
framed from the daily chart with the opening gap as the premium draw and daily equal lows as the discount draw, release
weeks, day-of-week rules incl. holiday Monday and Friday's time limit, T.G.I.F. measured, grading daily arrays and the
order block trigger, body tests and the three-failure top, event horizon uses, clocks incl. midnight open and the
regular-hours gap, reclaimed gaps, management), six conflicts, the tally, eleven trades in nine videos (E-mini
shorts with no paper label in 073, 072, 067, 064, 062, 061 and 056; paper in 071 and 066) and the differences from the old notes.
More standing warnings: his dollar totals differ from the marks (064, 058); the lunch macro has four clocks across
batches; 062 says no more trades that week and 061 is the next morning's trade; DXY only as a daily read, no yields.
`extracts/BATCH_B10.md` (Tue 21 Jul to Fri 7 Aug 2026: 21-24 Jul, the FOMC week with the Saturday lecture 044/043, NFP
week 042/041): seven items (time-based ranges as the data set with the 07:00 to 09:00 -0.5 projection and the tethering rule,
the 08:30 cut on news days; the regular-hours opening range gap graded with half gap by 10:00 and -0.2/-0.5/-1; the first full
management plan in 043; daily chain of custody and three-day clusters; which gap to pick; management incl. the one-contract
probe and the cookie partial; clocks), eleven conflicts, the tally, fifteen trades in nine videos (E-mini with no paper label
in 055, 053, 052, 051, 050, 048, 045, 042; 041 demo) and the differences from the old notes (055 is Tue 21 Jul; 052 and 048
silent with no notes). Standing warnings: captions misstate chart levels (044 28,400.75 is 28,480.75; 041 -2.05 is -2.5);
he trades NFP Thursday and Friday against his beginner rule; no DXY, yields or Fed-rate rule; 042 says bonds and index
futures have no fundamental driver. B11 was already done, so no levels are carried forward.
`extracts/BATCH_B11.md` (Mon 10 Aug to Tue 25 Aug 2026: CPI/PPI week, 17-22 Aug, Jackson Hole week): ten items (the 07:00 to
09:00 rule stated as a rule with its caveats, grading that range and anchoring arrays to its octants, the -0.5/-1 projection,
the Monday New Week Opening Gap framework and 08:30 expansion, Obsidian, the gap life cycle and its four grades, management
incl. the buy-stop partial, clocks, daily early warnings, part 1's release-week items), five conflicts, the tally, and the
trades (E-mini shorts with no paper label in 033, 032, 030, 027, 026; 040 paper; 029 and 028 none). Standing warnings: his
dollar totals differ from the fills again (027, 026); 031 reviews 033's trade; 029's short is a market-replay demo, not a trade.
Notes for B12 (025-017): starts Wed 26 Aug 2026 or later (Jackson Hole week; check date tags). Levels carried in from Tue 25 Aug:
'NWOG' ~29,373 to ~29,394, 'Sellside Liquidity' 29,304.00 (027 target, not reached by 09:01), 026's low ~29,21x at ~10:24, daily
BISI midpoint 29,211.25 and '0.75 (29,051.50)' (028), the 6 August low 29,241.25 (taken Fri 21 Aug); open calls: the daily
volume imbalance at the BISI's low and a run below it (028 C2), a late-August seasonal pull lower (028).

`extracts/BATCH_B12.md` (Tue 25 Aug to Fri 4 Sep 2026: Jackson Hole week 025-022, payroll week before Labor Day 021-017;
025 is Tue 25 Aug evening, the review of 026; 021 is a back-translated caption, paraphrase only): ten items (Jackson Hole week and
seek and destroy; the Fed chair's 10:00 speech cutting a live trade (022, the first Fed event to do so); payroll-week rules, with
his own Thursday and Friday trades and a first-hour wait on a holiday Friday; layouts kept off the execution chart (monthly macro
keys, new week gaps, Monday and Friday first presented gaps, the regular-hours gap drawn as a 'calculation' line, "five pillars");
the 09:31 first presented gap; -0.5 projections of wicks and bodies; the pyramid rule and stop moves; clocks (10:30, named macros
vs 021's generic ones); arrays (wick grading, inversion validated by closes, shadow, cork, entry drill); the market maker sell
model's second stage as his model; T.G.I.F. 20/25/30% from the week's high), six conflicts, the tally (no DXY, yields or other
markets), trades (E-mini, no paper label: 025 = 026's trade, 024, 022, 018, 017; 021 and 020 hypothetical; 019 a lecture) and
differences from the old notes (018 is Thu 3 Sep; 017 was half covered by a limit, +$15,390 not ~$6.5k; 024's exits). Standing
warnings: 025's fills give exactly his posted $31,150 for 026 (026's tags hid a 4-lot add and a buy-back); his spoken figures
differ from the marks again (018 "$135", 017 "6470").

`extracts/BATCH_B13.md` (Fri 4 Sep to Wed 28 Oct 2026, plus the 28 Nov lecture 144; 010, 009 and 003 silent; 003 is the
execution video of 004's payroll short and completes its fills): eight items (the new-student pillars and, for beginners, all
intraday positions closed by 10:30 (144); the 07:00-09:00 range labelled and projected, 07:00-08:30 on 08:30 news days; first,
displacement and reflection gaps, and two weeks of Monday/Friday gaps kept; event horizon as partial and as entry where a -2.5
projection meets it (004); wick rules and the settlement toggle by widest imbalance or longest wick; news fades for advanced
students only, never holding into payroll, CPI or PPI, FOMC 14:40-14:50; T.G.I.F. carried to Monday, quarterly shifts, the Q4
seasonal low, the pre-election "fluff up", NQ/ES/YM divergence on the front-month
contracts as the sign of a quarterly shift (144); "double tap" exits and defensive arrays (006)), five conflicts, the tally (no DXY, no yields), fourteen trades and
the differences from the old notes (007 is Tue 29 Sep, not Thanksgiving week; 004's event horizon is 31,216.00, not 31,146.75).
Standing warnings: his figures differ from the fills again (004 "just less than $25,000", fills ~$23,000; 144 "No losses" after
a stop-out); 144 dates his midterm call to 27 Oct while 001 was recorded 28 Oct.

## Open decisions
- None.
