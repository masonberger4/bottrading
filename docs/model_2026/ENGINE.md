# The engine built from the 2026 lecture model (v0.1 to v0.3)

2026-12-05. Asked by Mase: "Let's move forward with building the trading engine based on the outline."
Code: `model2026/`. Tests: `tests/test_model2026.py`. Source of every rule: `MODEL.md` v1.0 and `OUTLINE.md` v1.0
in this folder. Backtest only; it places no orders. Nothing here is taken from other ICT series.

## How it is put together

A trade needs a setup to form (L05, L07, L09) and then every gate to pass. Each gate is scored and written to the
trade log on every trade whether or not it is enforced. That is what makes the loss study possible: run with the
context gates logged only ("study" mode) and the log holds, side by side, the trades each layer would have
blocked and the ones it lets through.

| Layer | Where in the code | Gate name in the log |
|---|---|---|
| L00 scope | `config.py` (NQ, 1-minute, flat by 15:55), `data.py` | none: fixed |
| L01 long-horizon | `context.py` (daily overlap), `engine.py` | `L01_regime`, `L01_january` |
| L02 week | `context.py` (new week opening gap), weekday in the log | part of `L03_calendar`, `L16a_calendar` |
| L03 calendar | `cal.py` | `L03_calendar` |
| L04 daily bias | `context.py` `_daily_arrays`, draw in `Context.build` | `L04_bias`, `L04_side` |
| L05 clock | each setup's window in `setups.py`; macro flag in the log | detector |
| L06 levels | `context.py` `Context.build` | `L06_level` |
| L07 setups | `setups.py`: S1, S4, S5, S11, S20 | detector |
| L08 array | `arrays.py` (gaps, swings, displacement) | `L08_array` |
| L09 entry | `setups.py` (order type and price), fills in `engine.py` | detector |
| L10 stop | `setups.py`, minimum and maximum in `engine.py` | `L10_stop` |
| L11 targets | `setups.py` (`nearest_pools`), partial in `engine.py` | `L11_target` |
| L12 management | `engine.py` step 2 | not a gate |
| L13 stand aside | `cal.py`, `engine.py` | `L13_calendar`, `L13_done` |
| L14 risk and size | `engine.py` `_gates` | `L14_size` |
| L16 loss filter | `cal.py`, `engine.py` | `L16a_calendar`, `L16b_level`, `L13_done` (c), `L16e_after_stop`; (f) is the `stop_mode` switch |

## Every number we had to fix ("our interpretation")

MODEL.md: "Anyone turning it into rules a computer can run must fix a number for each term judged by eye, pick one
reading for each open conflict, set one entry, stop and partial rule per setup". These were all written before the
first scored run. Each is a field of `Config`, so each is a switch. Fractions are of the traded price, so a setting
means the same thing at 7,000 and at 25,000.

| Term he leaves to the eye, or never gives | What the engine uses | Field |
|---|---|---|
| High resistance (R1.4; 7c items 4, 38) | the last 3 daily ranges share 60% or more of their combined range | `hr_days`, `hr_overlap` |
| Which daily array sets the bias (R4.5, R4.6) | the newest daily fair value gap; bias is its direction while daily closes hold beyond its midpoint, and flips on a close through it | `_daily_arrays` |
| "Both sides can be argued" (R4.3) | no new daily gap or midpoint failure for 10 sessions | `bias_max_age` |
| A "clear" draw (7c item 3) | the nearest of: prior day's high or low, 20/40/60-day high or low, a daily gap's grade, a week or earlier opening gap, at least 0.2% of price away on the bias side | `draw_min_frac` |
| "On a level" (7c item 5) | within 0.02% of price (5 points at 25,000) | `level_tol_frac` |
| Smooth, relative equal highs or lows (7c item 1) | two or more 5-minute swing points within 0.012% of price (3 points at 25,000), midnight to 07:00 | `eq_tol_frac` |
| Displacement (7c item 2) | the gap's middle candle is at least 2x the median 1-minute range of the 30 minutes before, and the move closes through the latest intact three-candle swing | `disp_k`, `disp_window` |
| Entry inside the gap (C1) | a limit a quarter of the way in from the near edge | `entry_depth` |
| How long an order waits | 20 minutes; cancelled if a body closes in the gap's far half (R8.6) or the first target trades first (R9.5) | `order_ttl` |
| Too-small stop (R10.5) | under 0.02% of price the stop is widened to that | `stop_min_frac` |
| Stop the size cannot afford (R10.11) | wider than 0.2% of price (his widest read stop, 48.5 points near 25,000): no trade | `stop_max_frac` |
| "No pool left in range" (L11) | the first target is less than 1x the stop distance away | `min_rr` |
| Partial size (7d item 3) | half at the first target, half runs to the second | `partial_frac` |
| "After a partial, move the stop" (R12.2) | to the entry price | `be_after_t1` |
| "Too many candles" in a gap (R12.25) | more than five 1-minute closes inside the gap after the fill: close at market | `max_candles_in_gap` |
| "The day's target is met" (L16c) | the daily draw trades, or a position reaches its last target | `done_after_target` |
| Account size (7d item 7) | $25,000, used only to count micros at 0.5% risk, capped at 3 | `account_usd`, `risk_frac`, `max_micros` |
| Wait after a release (C4) | no entry before 09:30 on CPI, PPI and payroll days | `print_wait_until` |
| 10:00 news "waited out" (R3.11) | no new entry 09:55 to 10:01 on a 10:00 release day | `news10_block` |
| FOMC (C14) | student rule: decision day and the day before are out. His own first-hour trade is the switch `fomc_mode="first_hour"` | `fomc_mode` |
| Holidays (7d item 12) | bank-closed days and the Monday after a weekend bank holiday are out; the day after a holiday is out under L16a | `cal.py` |
| Sizable opening gap (C37) | 0.2% of price or more | `s4_min_gap_frac` |
| S5 "back through the open of the candle at the level" | a stop order one tick through that candle's open, live 10 minutes, re-anchored on a new extreme | `s5_ttl` |
| S11 inversion gap (C29) | the simple form: a pool is run, the newest gap of that run (within 30 minutes) closes through on a 1-minute close, entry on the return into its near half. His fuller two-touch form is not built | `s11_purge_lookback` |
| S20 stop ("not shown") | a quarter of the pre-market range beyond the projection | `s20_stop_frac` |
| S20 side for a range that drifts higher (7c item 41) | the mirror: projected down and bought | `setups.py` |

Open conflicts, the reading taken: C1 near half (not his deeper fills); C3 candle one; C4 see above; C10 16:14 close;
C14 student; C29 simple form; C36 Mondays are traded by the model and blocked only by L16a; C38 no full gap close;
C47 intraday only.

## Fills and costs (kept unkind on purpose)

- A limit fills only when price trades one tick through it. Market and stop orders give up one tick.
- If one bar touches the stop and a target, the stop is taken. A position can be stopped on the bar it opens.
  With 1-minute candles the order inside a bar is unknown; this takes the worse case every time, which is harshest
  on S5 because its entry bar is fast.
- Order prices are put on the tick grid the unkind way (limits deeper, protective stops wider).
- Costs at Schwab: $2.25 a side per contract, plus exchange fees ($0.37 a side on a micro, $1.40 on an E-mini; the
  audit's figures, not re-confirmed). `R_micro` is after micro costs at the price of the day; `R_mini` after E-mini
  costs; `R_micro_now` restates the micro cost for the same percentage stop with NQ at 25,000, because the flat fee
  was a much bigger share of a trade when the index was at 7,000; `usd_micro` is dollars on whole micros.
- One position at a time. From v0.3 it can carry up to three S9 adds, one micro each.

## Data and honesty rules

- Bars come only through `runs/loop/fut_hist.py`, whose guard returns 2010-09 to 2013 and 2019-22 and raises `Sealed`
  for anything else. `Bars` calls the guard again on whatever frame it is given. 2014-18 and 2023 on are never read.
- v0.1 runs 2019-22 only: CPI, PPI and payroll dates before 2016 are not in the repo, and the calendar is the
  model's main switch, so `Calendar.tags` refuses earlier dates instead of guessing.
- `test_no_lookahead` cuts the tape mid-morning and checks that nothing decided before the cut changes.
- Every scored run appends a row to `runs/model2026/ledger.csv`.
- A result on 2019-22 is a choosing-years result. Anything tuned from the loss study is tuning, and needs unseen
  data before it is a claim. The project's last free look at 2023-26 is reserved, so that is the coordinator's call.
- Fidelity (decisions.md item 25): this is an ICT-labelled model, so a profit claim also needs it to take at least
  half of his dated examples. His 101 positions are all 2026 dates, inside the sealed years, so that check has not
  been run here.

## Built and not built

Built: all fourteen [H] setups. S1, S4, S5, S11 (simple form), S20 in v0.1; S19, S12, S22, S6, S21, S23, S18, S15
and S9 (adds, with L16d) in v0.3. Every gate in the table above is scored on every trade.

Not built: the [M] and [L] setups (S2, S13, S17, S25; S3, S7, S8, S10, S16, S24); S11's two-touch form; the second
forms of S6 (trend day), S22 (the Judas run after 09:30) and S21 (the opening gap's -2 projection); ES and NQ
divergence (R1.6); entries at a wick's midpoint (R9.8); the evening session. Structure-based stop trails (R12.3)
are built in v0.5, below.

## The nine setups added in v0.3 (2026-12-05)

Written before any of them was run on market data. Each row is one entry, stop and target rule, as MODEL.md asks.
"Ours" marks what the lectures leave to the eye. The numbers are fields of `Config`.

| Setup | When it forms | Entry | Stop | Targets | Ours |
|---|---|---|---|---|---|
| S19 release morning | CPI, PPI or payroll day. After 08:30 price trades to one of two marked arrays, one above and one below the 08:29 close, by 10:30. Both in one bar, or a close beyond the array's far edge, ends it | from 08:45, a limit a quarter of the way into the array reached, placed while price is short of it; may fill to 11:00 | one tick beyond the array's far edge | the low (high) the run started from, then the other marked array | the arrays are the nearest two-edged ones known before the session (week gap, an opening gap of the last five days, a daily gap), at least 0.1% of price away and at least one minimum stop high |
| S12 lunch macro | 10:30 to 13:30. A bar takes the regular session's high (low); the newest 1-minute gap of that run (within 30 minutes) is then closed out through | a limit a quarter into that gap from the other side, as S11 | beyond the candle that closed through it | the first low (high) made after 10:00, else the first hour's midpoint; no target, no trade | "first after 10:00" is the earliest 5-minute swing from 10:00 on that nothing has traded through; one signal a day |
| S22 Monday run to the week gap | Monday. From 20:00 Sunday to 08:30 price never traded back to the new week opening gap, and at 08:29 it is 0.15% to 1% of price away | the first 1-minute gap toward the week gap whose displacement candle prints 08:30 to 09:00, a quarter in; may fill to 09:29 | one tick beyond candle one | the week gap's near edge | the distance band (his "crazy runaway" has no size); a long from below mirrors the short he shows |
| S6 first hour's range | 10:30 to 12:00, with a daily bias. The 09:30 to 10:30 range is graded in quarters | the first displacing 1-minute gap in the bias direction lying on a grade of the matching half (midpoint and up when bullish, midpoint and down when bearish) | candle one | the nearest two pools | quarters as the grades; the window's end; his trend-day form is not built |
| S21 inside a daily array | 07:00 to 11:30. A daily gap at least 0.32% of price high, graded in eighths | the first displacing 1-minute gap inside it that lies on an octant: sold in the array's upper half, bought in its lower half | candle one (C3), not a wick's midpoint | the first octant at least one stop away, then the array's far edge | the minimum height (so that eighths are two level-tolerances apart); the first-target rule |
| S23 macro trap | 09:50 to 10:10, 10:50 to 11:10 or 13:50 to 14:10, with a daily bias. A bar takes a pool against the bias and reaches an unfilled 1-minute gap of the bias direction left earlier in the session, without closing in its far half | a limit at that gap's midpoint; lives 20 minutes, to the macro's end | one tick beyond the gap | the nearest two pools on the bias side | any pool the engine marks (he says relative equal highs); the three macros are the ones his fills show; "trending 07:00 to 09:00" (net move over range of 0.6 or more) is logged, not required |
| S18 last hour | 15:15 to 15:45. At 15:15 exactly one side has a smooth, untaken pool: two or more 5-minute swing points of the regular session within 0.012% of price | the first displacing 1-minute gap toward it formed inside the window, a quarter in | candle one | the pool | "smooth" and "untouched" as numbers; both sides smooth means no trade |
| S15 short near the old high | the prior close is within 1% of the highest high of the last 250 sessions, 5 of the last 7 closes were up, and the session has traded above the prior session's high. 07:00 to 11:30 | the first displacing 1-minute gap down after that run, a quarter in | one tick above the day's high so far | the nearest two pools below | all three numbers; the engine needs 250 sessions of history, so S15 is off for the first year of each period. He says this one is not for inexperienced traders |
| S9 adds | a position is open. A new 1-minute gap in its direction forms after the fill, between the entry and the position's last target | a limit a quarter in, one micro, at most three adds a position, one resting at a time | its own candle one, or the position's stop if that is closer | the position's last target | an add is its own row in the trade log (setup S9); it leaves when the position leaves |

How the adds are scored: an add takes the position's context gates (regime, calendar, bias, level, done, after-stop)
and is scored anew on its own array, stop, target, size and fill minute. `L16d_add_half` is the pyramid rule
(R12.34): the add's price must be in the entry-side half of the range from the position's first stop to its last
target. It is always true for a first entry. An add stopped inside a live run counts as a failed array (R13.14) and
not as a stop-out of the idea (L16e).

"A level cannot vouch for itself": at L06 and L16b the level a setup is built on is left out, so the gate asks
whether a second pre-marked level agrees (S20 its projection, S19 the array it sells, S6 the first hour's grades,
S21 the daily array).

Order of the setups in a session: the five of v0.1 first, then the new ones, so that when two setups rest an
order at the same gap the older setup is the one filled and named.

Regression: `runs/model2026/regress.py` re-runs all ten stored runs of v0.1, v0.2 and v0.2b with the changed engine.
Every trade, price, exit and gate matches. `model_config("v0.3")` is v0.2's gates with all fourteen setups;
`model_config("v0.3s")` enforces every gate. `model_config("v0.4")` and `"v0.4b"` are the versions chosen by the rule
of TESTING.md section 9 (S23 as built set aside; v0.4 logs L04 side, L04 bias and L03 calendar only).

```
python -m model2026 run --mode strict --model v0.4 --period late  --out runs/model2026/strict_v04_2019_22
python runs/model2026/regress.py                                   # the stored v0.1 / v0.2 runs still reproduce
python runs/model2026/pooled_cuts.py study_v03_2019_22 study_v03_2010_13
```

## The management layer added in v0.5 (2026-12-05)

Written before any of it was run on market data. Through v0.4 the engine did nothing between the fill and the
first target: the stop stayed where it was set, half came off at the first target, and only then did the stop move,
to the entry. v0.5 adds what he does after the entry, from three [H] rules: bank something after a fast run or when
a session high or low is cleared (R11.8), move the stop on closes one step at a time (R10.18), and trail on
structure (R12.3, R12.5). `Config.manage` switches the layer on. With it off the engine is v0.4 to the trade.

Everything is decided at the close of a 1-minute candle, starting with the candle after the fill, and takes effect
on the next candle. A stop is never moved back: "never never never want to pull the stop back" (R12.2).

| Rule | His words | What the engine does | Ours |
|---|---|---|---|
| Early partial (R11.8, R12.27) | "three quarters of the gap delivered in a few minutes ... something should have been banked because it can always have a retracement"; "you would want to take something off here because we have done a run on Asian session high" (140); "I just don't want to take a partial below halfway" (041); "Halfway is always always a really good general rule of thumb. Take a partial" (075) | Once a trade, before the first target has traded: a candle closes at or past halfway from the entry to the first target, and either that candle is one of the first five after the fill, or a marked pool beyond the entry on the trade's side has traded since the fill. A third of the position is closed at that close, one tick given up | "a few minutes" = five candles (`fast_run_bars`); a third (`early_partial_frac`: "one of three at each of three levels", 088; three micros is the student's most, R14.3); "session high or low" = any pool the engine marks (the prior day's, the overnight, the pre-market and the first hour's high and low, overnight equal highs and lows) |
| After a partial, move the stop (R12.2, R12.21) | "Roll it. Don't give it any more room to come back" (142); "Put your stop in a position where it covers costs" (043); "Don't just go to break even" (001) | After the early partial, and after the first-target partial, the stop goes to cost if that is tighter. Through v0.4 it went to the entry price, after the first target only | cost = the entry plus the Schwab micro round trip in points with NQ at 25,000 (2.62 points, 0.0105% of price), scaled to the price of the day and rounded up to a tick. No new number: it comes from `comm_side`, `fee_side_micro`, `usd_pt_micro` and `ref_px_now` |
| The stop moved on a close, first step (R10.18) | "if we get a close above that on this candlestick, I'm going to bring the uh risk to positive now, so I'm I get something if I'm knocked out" (024); "to cost after a close over the short-term high" (040); "then to cover commission" (126) | The first 1-minute close through a short-term high (a low for a short) that lies beyond the entry: the stop goes to cost | short-term high = the engine's three-candle swing high: the latest one beyond the entry that no candle has closed through since it formed, looked for in the last 90 candles as the displacement test does |
| Structure trail, every later step (R12.3, R12.5) | "each time a swing low is taken or an elongated candle breaks one, lower the stop"; "Never let a stop loss go stale"; "It doesn't mean strangle it" (142); the stop goes "above the high of the candle that began that leg" (129) | Each later close through another short-term high (low): the stop goes one tick beyond the low (high) that the leg which broke it started from, if that is tighter | the leg's start = the lowest low (highest high) from the candle after the swing to the candle that closed through it; the long side is the mirror of the short he gives (7d item 10) |

How the layer is scored and where it stops:
- One step for each close. The first step is to cost; every later one is to structure. A stop is moved only to a
  price at least one tick away from that close on the losing side (a stop cannot rest through the market). If it
  cannot be, that step waits for the next such close; after an early partial the stop is then left to the next
  step. After the first-target partial the stop goes to cost at once, as it went to the entry before (to the entry
  still, in the rare case that cost is not a tick short of that target).
- R is counted on the first stop distance, as before. The legs: a third at the early partial when there is one; at
  the first target half of what is left when the setup has two targets (`partial_frac`, unchanged: half of the
  whole when no early partial was taken) and all that is left when it has one; the rest at the last exit.
- On whole micros (`usd_micro`): one micro comes off early when the position has two or three. With one micro
  there is no partial (R12.5); it is "managed through the stop loss" (066).
- A stop-out after the stop has been moved is logged `trail_stop` (`be_stop` once the first target has traded, as
  before). It is at cost or better, so it is not counted as a stop-out of the idea (L16e) or as a failed array
  (R13.14). A stop-out at the first stop is `stop`, as before.
- An S9 add takes no partial (one micro, R12.5). Its stop steps by the same two rules from its own entry, and it
  still leaves when the position leaves.
- The fills stay unkind: inside one bar the stop is taken before a target, and every stop and market exit gives up
  a tick. A closer stop is therefore hit more often here than on a tape.
- New columns in `trades.csv`: `m_early` (an early partial was taken), `m_early_px`, `m_early_t`, `m_steps` (stop
  steps taken), `m_stop` (where the stop was at the exit).

Still not built from L12: the clock's effect on the trail (R12.6, R12.7, both [M]); the three-candle trail at the
end of a run (R12.11); one off on a wrong-way close (R12.13), a stall near the target (R12.24), a partial at every
new extreme near the target (R12.23), the "cookie" (R12.31) and the tiered cuts (R12.26), which he judges by eye;
three arrays giving way while in a trade (R12.18); covering costs when the first pool is only touched (R12.21's
trigger; its place for the stop is used above). His own stop handling beyond this is withheld (R12.10).

```
python -m model2026 run --mode strict --model v0.5 --period late  --out runs/model2026/strict_v05_2019_22
python runs/model2026/regress.py        # with the layer off, all twenty stored runs of v0.1 to v0.4b still reproduce
python runs/model2026/layer_effect.py strict_v04_2019_22 strict_v05_2019_22   # the layer's own effect, day by day
```

What it showed (TESTING.md sections 13 to 15): v0.5 was run whole on 2019-22 and 2010-13 after these rules were
committed. Strict v0.5: +0.04 R a trade before costs (t 0.3) and -0.01 R after E-mini costs in 2019-22; -0.21 R
(t -2.0) in 2010-13. The layer saves the trades that came back and shortens the winners by about as much. No edge
shown.

## Run it

```
python -m model2026 run --mode study  --out runs/model2026/study_2019_22     # context gates logged only
python -m model2026 run --mode strict --out runs/model2026/strict_2019_22    # every gate enforced
python -m pytest tests/test_model2026.py tests/test_model2026_setups.py -q
```
Each run writes `trades.csv` (one row per trade with every gate and feature), `signals.csv` (every signal and what
blocked it), `days.csv`, `summary.md` (score, tables, loss study) and `loss_study.csv`.

## The first two runs, written down before they were made

1. Study run, 2019-22: the input to the loss study. Its total is not a claim about the model, because it takes
   trades the model's own layers forbid.
2. Strict run, 2019-22: the model as MODEL.md stacks it.

Judged on mean R per trade after Schwab micro costs with a day-clustered t over every session, with the E-mini row
beside it. No pass or fail is declared from these years.

## What has been run since (2026-12-05, later)

Mase lifted the pause. `TESTING.md` holds the engine check, every run on 2019-22 and 2010-13, the loss cuts and how
v0.2 was chosen. Changes to the engine since v0.1: the 2010-13 release calendar (`cal.py` now reads
`data/mentorship/macro_risk_dates_2010_13.csv`, so the early choose years run); `s5_entry` ("stop" in v0.1, "close"
in v0.2); an order that would fill on a bar opening beyond its stop is cancelled; `model_config("v0.1" | "v0.2" |
"v0.2b")` names the versions; the CLI takes `--model`, `--period early` and `--set FIELD=VALUE`.

```
python -m model2026 run --mode strict --model v0.2 --period late  --out runs/model2026/strict_v02_2019_22
python -m model2026 run --mode strict --model v0.2 --period early --out runs/model2026/strict_v02_2010_13
```

## What had been run before the pause was lifted (2026-12-05)

- The study run was made once, right after the commit that fixed the numbers above (4cadb2d). It is in
  `runs/model2026/study_2019_22/` and in the ledger. 999 trades over 971 sessions, 16% winners, -0.22 R a trade
  before costs (day-clustered t -3.0), -0.27 R after E-mini costs, -0.61 R after micro costs. As section 1 above
  says, this run takes trades the model's own layers forbid, so it is not the model's score.
- It has NOT been examined: no trade was checked by hand, the loss study table was not read, and a 16% win rate
  has not been ruled out as a fault in the engine or its unkind fill rules.
- The strict run has NOT been made. After the study run finished, the coordinator ruled that Mase's pause on
  strategy testing (decisions.md items 49 and 51) still stands and covers 2019-22, so no further run on market data
  is made until Mase says so.
