#!/bin/bash
# Reviewer's wrapper (2026-12-03): the lines of runs/fidelity/fresh_test.sh with ONE orchestration fix. In fresh_test.sh the engine jobs are
# started inside `echo "$YS" | while read ...`, a pipe subshell, so its `wait` returns at once: the gate ran on an empty folder and the real
# and mirrored jobs ran together. Here the loop reads from a here-string, so `wait` waits. Nothing else differs: same BASE, same environment,
# same rep_run.py / gate_compare.py / fresh_day_boot.py commands (frozen hashes of the pre-registration, section 9).
#   runs/fidelity/fresh_2026-12-03/run_set.sh SET OUTDIR
set -e
SET=$1; OUT=$2; F=runs/ict_trades_fresh_2026-12-03/test_$SET.csv
[ -f runs/ict_trades_fresh_2026-12-03/APPROVED ] || { echo "SEALED: no APPROVED file"; exit 2; }
[ -f "$F" ] || { echo "no $F"; exit 2; }
mkdir -p "$OUT"
BASE=$(grep '^BASE=' runs/fidelity/entry_test.sh | sed 's/^BASE="//; s/"$//')
export ICT_TRADES=$F ICT_ORACLE=1 ICT_ENTRY_ONLY=1
YS=$(tail -n +2 "$F" | awk -F'|' '$6=="ES"||$6=="NQ"{print substr($5,1,4)" "$6}' | sort -u)
for M in "" 1; do
  NAME=fresh_${SET}${M:+_m}
  ( [ -n "$M" ] && export ICT_MIRROR=1
    while read y s; do
      python3 runs/ict_replication_2026-11-16/rep_run.py $y $s "$NAME" "dict($BASE)" "$OUT" 1 > "$OUT/log_${NAME}_${y}_$s.txt" 2>&1 &
    done <<< "$YS"; wait )
  tail -qn1 "$OUT"/log_${NAME}_*.txt
done
python3 runs/fidelity/gate_compare.py "$OUT" fresh_$SET fresh_${SET}_m | tee "$OUT/gate_fresh_$SET.txt"
python3 runs/fidelity/fresh_day_boot.py "$OUT/gate_fresh_$SET.txt" "$F" | tee -a "$OUT/gate_fresh_$SET.txt"
for T in 5 15; do GATE_TMIN=$T python3 runs/fidelity/gate_compare.py "$OUT" fresh_$SET fresh_${SET}_m | grep -E "takes|chance" | sed "s/^/  tolerance row, +\/-$T min: /" | tee -a "$OUT/gate_fresh_$SET.txt"; done
