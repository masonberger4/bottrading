"""Fidelity gate for the ote_ny2 / ote_ny3 leg rules (coordinator rule D-FIDELITY): how many of ICT's 16 checkable OTE
example entries each variant takes. No outcome is read. A gate only: the 13 example days are inside 2019-22.
Three counts per rule:
  price : same side and entry within 2 pips (1 ES point, 0.06 on WTI);
  swing : price, and the matched fill comes from HIS swing by the reviewer's test: the fill's leg END is within one 5m
          candle of his pinned leg's end, and the fill is at or after his leg's end;
  leg   : price, and the fill's origin and end PRICES are each within max(the entry tolerance, 10% of his leg's height)
          of his pinned leg (the fidelity thread's test, runs/fidelity/ote_gate.py).
Examples with no pinned leg (Vol. 2, 6, 15 first entry) can pass on price only.
For the rule named by --show (default 'disp') every example is printed with his pinned leg beside the matched fill's leg.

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
BIG = 10 ** 6
RULES = {"ote_ny (cycles 35-36)": dict(scan=O.scan_day), "live": dict(scan=N.scan_live), "noform": dict(scan=N.scan_any),
         "nocap": dict(scan=N.scan_any, cap=BIG), "disp": dict(scan=N.scan_disp, cap=BIG)}


def mins(t: str) -> int:
    return int(t[:2]) * 60 + int(t[3:])


if __name__ == "__main__":
    show = sys.argv[sys.argv.index("--show") + 1] if "--show" in sys.argv else "disp"
    data, took, total, lines = {}, {k: {"price": [], "swing": [], "leg": []} for k in RULES}, 0, []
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
        tol = TOL.get(sym, 0.0002)
        for name, kw in RULES.items():
            ok = [g for g in F.our_fills(data[sym], sym, date, **kw) if g["dir"] == side and abs(g["entry"] - off - e_ref) <= tol]
            sw = [g for g in ok if dg and abs(mins(g["tq"]) - mins(tq)) <= 5 and mins(g["t"]) >= mins(tq)]
            lt = max(tol, 0.1 * abs(dg["end"] - dg["origin"])) if dg else 0.0
            lg = [g for g in ok if dg and abs(g["origin"] - dg["origin"]) <= lt and abs(g["end"] - dg["end"]) <= lt]
            for key, hit in (("price", ok), ("swing", sw), ("leg", lg)):
                if hit:
                    took[name][key].append(str(vol))
            if name == show:
                his = f"his leg {tp}-{tq} {dg['origin'] - off:.5g} to {dg['end'] - off:.5g}" if dg else "his leg not pinned"
                g = (lg or sw or ok or [None])[0]
                ours = (f"our fill {g['t']} at {g['entry'] - off:.6g}, leg {g['tp']}-{g['tq']} {g['origin'] - off:.5g} to {g['end'] - off:.5g}"
                        if g else "no fill on his side within tolerance")
                lines.append(f"  Vol. {vol:<4} {sym} {date} {'long' if side > 0 else 'short'} at {e_ref:.6g} ({pin}): {his} | {ours} | "
                             f"price {'yes' if ok else 'no'}, swing {'yes' if sw else 'no'}, leg {'yes' if lg else 'no'}")
    for name, v in took.items():
        print(f"{name:<22}: price {len(v['price'])} of {total} ({', '.join(v['price'])}); swing {len(v['swing'])} ({', '.join(v['swing'])}); "
              f"leg {len(v['leg'])} ({', '.join(v['leg'])})")
    print(f"\n{show}, example by example:")
    print("\n".join(lines))
