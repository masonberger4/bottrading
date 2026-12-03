#!/bin/bash
# Fresh-trades D-FIDELITY test (pre-registration: docs/fidelity/prereg_fresh_trades_2026-12-03.md).  NOT TO BE RUN until the coordinator
# has approved the pre-registration with a fresh reviewer: the approval is a file runs/ict_trades_fresh_2026-12-03/APPROVED holding the
# approving message id.  The trade files are sealed until then.
#   runs/fidelity/fresh_test.sh SET OUTDIR      SET = primary | lowconf | tierb   (file runs/ict_trades_fresh_2026-12-03/test_SET.csv)
# Runs BASE (set B of part 7, exactly as runs/fidelity/entry_test.sh) on the symbol-years of the file, real and mirrored, with
# ICT_ENTRY_ONLY=1: the runner writes only the engine's entries on his days (date, side, entry time, entry price, stop), and
# gate_compare.py refuses any trade file with an outcome column.  No exit, P&L or R is produced or read.
set -e
SET=$1; OUT=$2; F=runs/ict_trades_fresh_2026-12-03/test_$SET.csv
[ -f runs/ict_trades_fresh_2026-12-03/APPROVED ] || { echo "SEALED: no APPROVED file (coordinator approval of the pre-registration) - not running"; exit 2; }
[ -f "$F" ] || { echo "no $F"; exit 2; }
mkdir -p "$OUT"
BASE=$(grep '^BASE=' runs/fidelity/entry_test.sh | sed 's/^BASE="//; s/"$//')
export ICT_TRADES=$F ICT_ORACLE=1 ICT_ENTRY_ONLY=1
YS=$(tail -n +2 "$F" | awk -F'|' '$6=="ES"||$6=="NQ"{print substr($5,1,4)" "$6}' | sort -u)
for M in "" 1; do
  NAME=fresh_${SET}${M:+_m}
  ( [ -n "$M" ] && export ICT_MIRROR=1
    echo "$YS" | while read y s; do
      python3 runs/ict_replication_2026-11-16/rep_run.py $y $s "$NAME" "dict($BASE)" "$OUT" 1 > "$OUT/log_${NAME}_${y}_$s.txt" 2>&1 &
    done; wait )
  tail -qn1 "$OUT"/log_${NAME}_*.txt
done
python3 runs/fidelity/gate_compare.py "$OUT" fresh_$SET fresh_${SET}_m | tee "$OUT/gate_fresh_$SET.txt"
python3 runs/fidelity/fresh_day_boot.py "$OUT/gate_fresh_$SET.txt" "$F" | tee -a "$OUT/gate_fresh_$SET.txt"
for T in 5 15; do GATE_TMIN=$T python3 runs/fidelity/gate_compare.py "$OUT" fresh_$SET fresh_${SET}_m | grep -E "takes|chance" | sed "s/^/  tolerance row, +\/-$T min: /" | tee -a "$OUT/gate_fresh_$SET.txt"; done
