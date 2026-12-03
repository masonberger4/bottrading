"""Fidelity gate for cycle 39 (coordinator rule D-FIDELITY): how many of ICT's 16 checkable OTE example entries each
ote_ny2 variant takes. Takes = same side and entry within 2 pips (1 ES point, 0.06 on WTI as the fidelity script).
No outcome is read. A gate only: the 13 example days are inside 2019-22.

    python3 runs/loop/fidelity_ote_ny2.py
"""
import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "runs" / "loop"))
sys.path.insert(0, str(ROOT / "runs" / "fidelity"))
import ote_examples as F  # noqa: E402
import ote_ny as O  # noqa: E402
import ote_ny2 as N  # noqa: E402
import xmkt as X  # noqa: E402

TOL = {**F.TOL, "ES": 1.0}
RULES = {"ote_ny (cycles 35-36)": dict(scan=O.scan_day), "live": dict(scan=N.scan_live), "noform": dict(scan=N.scan_any),
         "nocap": dict(scan=N.scan_any, cap=10 ** 6)}

if __name__ == "__main__":
    data, took, total = {}, {k: [] for k in RULES}, 0
    for vol, sym, date, side, e_ict, s_ict, tp, tq, pin, note in F.EX:
        if sym not in data:
            d = X.load(sym)
            data[sym] = d[(d.index >= pd.Timestamp("2020-04-20", tz=d.index.tz)) & (d.index < pd.Timestamp("2020-06-10", tz=d.index.tz))]
        off = F.ES_OFF if sym == "ES" else 0.0
        dg = F.diagnose(data[sym], sym, date, side, tp, tq) if tp else {}
        e_ref = e_ict if e_ict is not None else (dg["l618"] - off if dg else None)
        if e_ref is None:
            continue
        total += 1
        for name, kw in RULES.items():
            f = F.our_fills(data[sym], sym, date, **kw)
            if any(g["dir"] == side and abs(g["entry"] - off - e_ref) <= TOL.get(sym, 0.0002) for g in f):
                took[name].append(str(vol))
    for name, v in took.items():
        print(f"{name:<22}: takes {len(v)} of {total} ({', '.join(v)})")
