"""Fidelity bound for the lunch-range raid into the PM (2023 mentorship review M7, proposal 2; loop cycle 48, D68)
against ICT's dated trades filled 13:30-15:00 on days with no 14:00 Fed release: E17, E21 (the model's own example,
video 067), N05 (= C23-18), CTS-32, CTS-35, CTS-17. No table is built and no outcome is read: only bars up to his
fill minute + 10 are used. The rule needs, before any entry: the lunch low (for a long; the high for a short) traded
through a tick after the range ends, then a 1m close back inside. So "the raid and the close back happened on his
side by his fill + 10 minutes" is a NECESSARY condition for a take, and its count is an upper bound on the takes.
Printed for the range 12:00-13:29 (the review's) and 12:00-12:59 (raid from 13:00, the E21 reading).
    python3 runs/fidelity/lunchraid_gate.py"""
import sys
from pathlib import Path
import pandas as pd
ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "runs" / "loop"))
import events as E  # noqa: E402
TOL, TMIN = {"ES": 4.0, "NQ": 16.0}, 10
HIS = [("E17", "ES", "2023-05-04", -1, 835, 840, 4085.25), ("E21", "ES", "2023-06-21", 1, 812, 826, 4413.6),
       ("N05", "NQ", "2023-07-07", -1, 850, 850, 15326.0), ("CTS-32", "NQ", "2024-08-26", 1, 857, 857, 19545.25),
       ("CTS-35", "NQ", "2024-09-03", -1, 820, 820, 19161.5), ("CTS-17", "NQ", "2024-01-23", 1, 891, 891, 17485.5)]
f = lambda m: f"{m // 60}:{m % 60:02d}"  # noqa: E731
D = {}
for end in (810, 780):
    n_raid = n_back = n_px = 0
    print(f"\nlunch range 12:00-{f(end - 1)}, raid from {f(end)}")
    for i, s, d, sg, t0, t1, px in HIS:
        if s not in D:
            D[s] = (E.load(s), pd.read_parquet(E.DATA / f"{s}_1min_dbmeta.parquet")["adj"])
        df, adj = D[s]
        x = df[df.index.strftime("%Y-%m-%d") == d]
        y = x[["open", "high", "low", "close"]].sub(adj.reindex(x.index).to_numpy(), axis=0)
        y["m"] = x.index.hour * 60 + x.index.minute
        y = y[y.m <= t1 + TMIN]                                   # nothing after his fill + 10 minutes is read
        L, P = y[(y.m >= 720) & (y.m < end)], y[y.m >= end]
        lvl = L.low.min() if sg > 0 else L.high.max()
        raid = P[(P.low <= lvl - E.TICK[s]) if sg > 0 else (P.high >= lvl + E.TICK[s])]
        txt, ok = "pool on his side not taken", False
        if len(raid):
            n_raid += 1
            r0 = int(raid.m.iloc[0])
            back = P[(P.m >= r0) & ((P.close > lvl) if sg > 0 else (P.close < lvl))]
            txt = f"taken {f(r0)}, no close back inside by his fill + 10"
            if len(back):
                n_back += 1
                b = back.iloc[0]
                ok = int(b.m) + 1 >= t0 - TMIN and abs(b.close - px) <= TOL[s] or bool(len(P[(P.m > b.m) & (P.m >= t0 - TMIN) & (P.low <= px + TOL[s]) & (P.high >= px - TOL[s])]))
                n_px += ok
                txt = f"taken {f(r0)}, close back inside {f(int(b.m))} @{b.close:.2f}; a later entry inside his minutes and price is {'possible' if ok else 'not possible'}"
        print(f"  {i:<7} {d} {s} his {'long' if sg > 0 else 'short'} {f(t0)}" + (f"-{f(t1)}" if t1 != t0 else "") + f" @{px} | lunch {'low' if sg > 0 else 'high'} {lvl:.2f} | {txt}")
    print(f"  upper bound on takes: raid on his side {n_raid} of 6; raid and close back {n_back} of 6; and price / minutes reachable {n_px} of 6 (needs 3 of 6 and above chance)")
