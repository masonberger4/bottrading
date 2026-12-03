#!/bin/bash
# Entry test (side + time given) on the six symbol-years of runs/fidelity/ict_trades.csv, 1m bars, in parallel.
#   runs/fidelity/entry_test.sh NAME "extra=switches" OUTDIR        (MIRROR=1 in the env: the engine is given the other side; an extra switch may override one of BASE)
# Base = the ICT replication set + the part 3 best set + ob_stop='ext' (part 5) + set B of part 7 (no session cap, no FOMC day stop, a limit fills on the touch;
# coordinator ruling 2026-12-03 08:26 UTC: 22 of 45 against 14 mirrored). Then: ICT_NO_OUTCOME=1 python3 runs/fidelity/gate_compare.py OUTDIR NAME
NAME=$1; EXTRA=$2; OUT=$3; mkdir -p "$OUT"
BASE="ob_stop='ext', fomc_no_reentry=False, entry_order='market_on_touch', mot_next_open=False, week_done_on_draw='off', sloppy_tests=(), fed_chair_skip_am=False, skip_holiday_eve=False, holiday_week_skip=False, skip_post_holiday_am=False, ob_entry='both', objective_done_pm='off', big_day_am_skip=False, news_judas='off', two_driver_gate=False, draw_relock=True, pre_0900=True, am=(570,710), lunch=True, draw_lock='off', am_from_0830=True, pool_swings=True, session_trades=99, use_bias=False, ob_valid='any', neutral_5050='off', mss_on_fvg=True, leg_pd=0.0, entry='edge', min_draw_pts=0, min_rr=0, min_risk_pts=0.25, breaker_ll=False, thu_cap=False, london_adr_skip=False"
export ICT_TRADES=runs/fidelity/ict_trades.csv ICT_ORACLE=1
[ -n "$MIRROR" ] && export ICT_MIRROR=1
for ys in "2022 ES" "2022 NQ" "2023 ES" "2023 NQ" "2024 NQ" "2026 NQ"; do
  set -- $ys
  python3 runs/ict_replication_2026-11-16/rep_run.py $1 $2 "$NAME" "{**dict($BASE), **dict($EXTRA)}" "$OUT" 1 > "$OUT/log_${NAME}_$1_$2.txt" 2>&1 &
done
wait
tail -qn1 "$OUT"/log_${NAME}_*.txt
