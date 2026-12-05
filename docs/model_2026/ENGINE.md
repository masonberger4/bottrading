# The engine built from the 2026 lecture model (v0.1)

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
- One position at a time. No adds (S9 is not built).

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

Built: S1, S4, S5, S11 (simple form), S20, with every gate in the table above.

Not built yet, in the order I would add them: S19 release morning; S12 lunch macro; S22 Monday run to the new week
opening gap; S6 first hour's range; S21 inside a graded daily array; S23 macro trap; S18 last hour; S9 adds (with
L16d); S15 short near the all-time high. Also not built: ES and NQ divergence (R1.6), structure-based stop trails
(R12.3), the evening session, the 2010-13 calendar.

## Run it

```
python -m model2026 run --mode study  --out runs/model2026/study_2019_22     # context gates logged only
python -m model2026 run --mode strict --out runs/model2026/strict_2019_22    # every gate enforced
python -m pytest tests/test_model2026.py -q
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
