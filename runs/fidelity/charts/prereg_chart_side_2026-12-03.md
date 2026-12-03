# Pre-registration: four side rules from ICT's charts (written 2026-12-03 before any count)

For the fidelity thread to count. Written from `side_log.csv` (45 trades) without reading price bars and without running any
rule. Entries only; no outcome is read (2023-26 stays a holdout: `ICT_NO_OUTCOME=1`). Labelled ICT-concept side rules.

## Data and cut
- Calls: the 105 in `../draw_calls.csv` (side = `dir`) and, separately, the 45 trades in `../ict_trades.csv` with a time.
- Each rule reads 1m contract bars strictly before the call minute (`ref` cut of `side_rules.py`) and says up, down or nothing.
- t = the call minute. P = last 1m close before t.

## Rules (all numbers fixed here)
**C1, local raid then reverse.** W = the 45 minutes before t. R = the 120 minutes before W. If W's low is under R's low and W's
high is not above R's high: up. If W's high is above R's high and W's low is not under R's low: down. Both or neither: nothing.
Also nothing unless P is back inside R's range (the run was rejected).

**C2, nearest open daily or weekly gap.** Daily bars = 18:00 to 17:00 sessions completed before today, last 60; weekly bars =
last 26 completed weeks. A gap = a 3-candle fair value gap (candle 1 high under candle 3 low, or the mirror) or a volume
imbalance (the next bar's body opens beyond the prior bar's body with no body overlap). Open = no later bar, including today
before t, has traded to its midpoint. Side = toward the midpoint of the nearest open gap, if it is within 1.5 times the
20-session mean daily range of P. None in reach: nothing.

**C3, opening-gap magnet.** G1 = this week's new week opening gap (Friday's last print before 17:00 to Sunday's 18:00 open);
G2 = today's new day opening gap (17:00 close to 18:00 open). Use each only if at least 2 ES points / 8 NQ points wide and its
midpoint has not traded since 00:00 today. Side = toward the midpoint of the nearer usable one. None: nothing.

**C4, raid that agrees with the gap (the primary rule).** Says a side only when C1 says one and it equals C3's side, or, where
C3 says nothing, C2's side.

## Count and controls (print all of them)
- Per rule: says, right, %, first / second half by date, ES / NQ, and the split **in-sample** (sets 2022, 2023, x: the charts
  these rules were written from) against **out-of-sample** (sets 2024, 2025, 2026, CTS, CTE: not looked at for this).
- Wrong-side control: the mirrored rule (100% minus the rate), as in parts 4 and 5.
- Random control: the same rule evaluated at 200 random minutes of the same day and session window as each call, compared with
  his side; print the 95th percentile of the right-count.
- "Always up" on each rule's decided calls (he said up on 57 of 105).

## Bar (4 rules, so one-sided binomial p under 0.0125 each)
A rule passes only if, on its decided calls: at least 40 are decided; right-count beats 50% at p < 0.0125 (for example 28 of 40,
38 of 60, 49 of 80); it beats the random 95th percentile and "always up"; both date halves are over 50%; and the
out-of-sample part alone is over 50% with at least 20 decided. C4 is the primary; C1 to C3 are read beside it.
A pass is a fit to his calls, not evidence of profit: the next step would be a loop pre-registration scored on 2019-22.

## Left out on purpose
The Friday retracement (fade the week on Friday), the opening range gap midpoint in the first 30 minutes (near `fill_org`,
39 of 68), and "bearish under the week's open" (`vs_week_open`, 43%): his words, but already counted or too few cases.

## Amendment 1 (2026-12-03 06:55 UTC, before any count; raised by fidelity part 5)
The 105 calls have already carried 60 side rules, so a count on all of them is not clean. The DECIDING count is therefore the
out-of-sample part only (sets 2024, 2025, 2026, CTS, CTE): these calls' charts were not read when the rules were written, and
the bar above (p < 0.0125 one-sided, at least 40 decided, over the random 95th percentile and "always up", both date halves
over 50%) applies to that part alone. Fewer than 40 decided there = "too few to judge", not a pass. The in-sample part and the
45 trades are printed for information. Process D50: the counting script is pushed and its hash sent to the loop reviewer before
it is run, and it is run once.
