"""OTE fidelity gate with the leg test (2026-12-03, part 2): how many of ICT's 16 checkable OTE example entries a scan
takes, counted two ways:
  price : same side and entry within 2 pips (1.5 ES points, 0.06 WTI), as ote_examples.py;
  leg   : price, AND the fill comes from ICT's own leg: its origin and its end are each within max(2 pips, 10% of his
          leg's height) of the pinned leg's origin and end. Examples without a pinned leg (Vol. 2, 6, 15 first entry)
          can only pass on price and are counted as NOT passing the leg test.
Also prints the fills on the 13 example days and on every day of 2020-04-20 to 2020-06-09 (how busy the rule is).
    python3 runs/fidelity/ote_gate.py"""
import sys
from pathlib import Path
import numpy as np
import pandas as pd
ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "runs" / "loop")); sys.path.insert(0, str(ROOT / "runs" / "fidelity"))
import ote_examples as F  # noqa: E402
O, X = F.O, F.X
RULES = {"ote_ny (cycles 35-36)": dict(scan=O.scan_day), "live": dict(scan=F.scan_live), "noform": dict(scan=F.scan_live_any),
         "nocap": dict(scan=F.scan_live_any, cap=10 ** 6), "all lower swing lows, no cap": dict(scan=F.scan_stair, cap=10 ** 6),
         "disp (form A / B, cap 2)": dict(scan=F.scan_disp_form), "disp, form A / B, no cap": dict(scan=F.scan_disp_form, cap=10 ** 6),
         "disp_noform (cap 2)": dict(scan=F.scan_disp), "disp_nocap": dict(scan=F.scan_disp, cap=10 ** 6)}

if "--grid" in sys.argv:                                  # end look-back x displacement look-back (fitted on the pinned legs)
    RULES = {f"end {e * 5} min, displacement {d * 5} min, no form, no cap": dict(scan=(lambda *a, e=e, d=d: F.scan_live(*a, lookback=e, need_form=False, disp=d)), cap=10 ** 6)
             for e in (6, 9, 12, 24) for d in (6, 9, 12, 15, 18)}

if __name__ == "__main__":
    data, res, total = {}, {k: dict(price=[], leg=[], mir=[], ex_fills=0, all_fills=0) for k in RULES}, 0
    days_done = set()
    for vol, sym, date, side, e_ict, s_ict, tp, tq, pin, note in F.EX:
        if sym not in data:
            d = X.load(sym)
            data[sym] = d[(d.index >= pd.Timestamp("2020-04-20", tz=d.index.tz)) & (d.index < pd.Timestamp("2020-06-10", tz=d.index.tz))]
        off = F.ES_OFF if sym == "ES" else 0.0
        tol = F.TOL.get(sym, 0.0002)
        dg = F.diagnose(data[sym], sym, date, side, tp, tq) if tp else {}
        e_ref = e_ict if e_ict is not None else (dg["l618"] - off if dg else None)
        if e_ref is None:
            continue
        total += 1
        for name, kw in RULES.items():
            f = F.our_fills(data[sym], sym, date, **kw)
            if (sym, date) not in days_done:
                res[name]["ex_fills"] += len(f)
            ok = [g for g in f if g["dir"] == side and abs(g["entry"] - off - e_ref) <= tol]
            if ok:
                res[name]["price"].append(str(vol))
            if [g for g in f if g["dir"] != side and abs(g["entry"] - off - e_ref) <= tol]:      # part 5 wrong-side control: a fill the OTHER way inside the same price band
                res[name]["mir"].append(str(vol))
            if ok and dg:
                lt = max(tol, 0.1 * abs(dg["end"] - dg["origin"]))
                if any(abs(g["origin"] - dg["origin"]) <= lt and abs(g["end"] - dg["end"]) <= lt for g in ok):
                    res[name]["leg"].append(str(vol))
        days_done.add((sym, date))
    for sym, df1 in data.items():                       # busy-ness on every weekday of the 7 weeks
        for date in sorted({str(t.date()) for t in df1.index if t.dayofweek < 5})[3:-1]:
            for name, kw in RULES.items():
                try:
                    res[name]["all_fills"] += len(F.our_fills(df1, sym, date, **kw))
                except Exception:
                    pass
    for name, r in res.items():
        print(f"{name:<30}: price {len(r['price'])} of {total} ({', '.join(r['price'])}); own leg {len(r['leg'])} of {total} ({', '.join(r['leg'])}); wrong side at his price {len(r['mir'])} ({', '.join(r['mir'])}); "
              f"fills on example days {r['ex_fills']}, on all days of the 7 weeks in these 6 markets {r['all_fills']}")
