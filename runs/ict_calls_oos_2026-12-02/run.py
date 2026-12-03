"""ICT's morning calls NOT in the original 63 (PR #97), traded with the same plain entry (2026-12-02).

    python run.py [DATA_DIR]     DATA_DIR holds NQ_1min_db.parquet and ES_1min_db.parquet (fixed-roll, 2026-11-10)

Plain entry, unchanged from runs/ict_calls_am_2026-11-17/run.py (Mkt.plain): his side at the open of the 09:30 bar, or
the first bar at the call time when later; stop 0.25% of price (NQ) / 0.21% (ES) away; 2R target; flat 12:00; stop
first when a bar touches both; costs 0.25 NQ / 0.10 ES points; $1,000 risk, no cap. No engine import needed.
Groups: `orig63` (check: must give +$29.0k), then the calls that were not in it."""
import sys
from pathlib import Path
import numpy as np, pandas as pd

HERE = Path(__file__).resolve().parent
CALLS = HERE.parent / "ict_calls_2026-11-17"
DATA = Path(sys.argv[1]) if len(sys.argv) > 1 else Path("/mnt/project-files/mentorship/data/fixed_roll_2026-11-10")
COST = {"ES": 0.10, "NQ": 0.25}
FRAC = {"NQ": 0.0025, "ES": 0.0021}
SETS = {"2023": "s1-4", "2024": "s1-4", "2025": "s1-4", "2026": "s1-4", "te": "s5_spoken", "x": "s5_spoken", "te2": "s6_silent", "2022": "s7_2022_live"}


def mins(x):
    h, m = str(x).split(":")[:2]
    return int(h) * 60 + int(m)


def load_days(sym):
    df = pd.read_parquet(DATA / f"{sym}_1min_db.parquet")
    df = df[df.index >= "2018-12-20"]
    t = df.index.hour * 60 + df.index.minute
    df = df[t < 975]
    out = {}
    for d, g in df.groupby(df.index.date):
        tt = g.index.hour * 60 + g.index.minute
        r = g[tt >= 570]
        if len(r) >= 0.9 * 390 and tt[-1] >= 959:          # complete sessions only, as backtest.days
            out[d] = g
    return out


def plain(g, sym, sign, start, until=9999, tgt_r=2.0):
    t = (g.index.hour * 60 + g.index.minute).to_numpy()
    i0, i1 = int(np.searchsorted(t, start)), int(np.searchsorted(t, 720))
    if i0 >= i1 or start >= 690 or start >= until:
        return None
    dist = round(float(g.close.iloc[-1]) * FRAC[sym] / 0.25) * 0.25
    o, h, l, c = (g[x].to_numpy(dtype=float) * sign for x in ("open", "high", "low", "close"))
    if sign < 0:
        h, l = l, h
    e = o[i0]
    stop, tgt, pts, why = e - dist, e + tgt_r * dist, None, "time"
    for i in range(i0, i1):
        if l[i] <= stop:
            pts, why = min(stop, o[i]) - e, "stop"; break
        if h[i] >= tgt:
            pts, why = max(tgt, o[i]) - e, "target"; break
    if pts is None:
        pts = (o[i1] if i1 < len(o) else c[-1]) - e
    return dict(entry_time=str(g.index[i0]), entry=e * sign, dist=dist, R=round((pts - COST[sym]) / dist, 3), exit=why)


def main():
    rows = []
    for k, grp in SETS.items():
        c = pd.read_csv(CALLS / f"calls_{k}_scored.csv", sep="|")
        c["set"] = grp
        rows.append(c[["id", "date", "ref", "dir", "end_day", "end", "before", "sym", "win_end", "set"]])
    C = pd.concat(rows, ignore_index=True)
    C["date"] = pd.to_datetime(C.date).dt.date
    C["sign"] = C.dir.map({"up": 1, "down": -1})
    C = C[C.sign.notna()].copy()
    C["ref_m"], C["end_m"] = C.ref.map(mins), C.end.map(mins)
    D = {s: load_days(s) for s in ("NQ", "ES")}
    C = C[C.sym.isin(D)]
    C = C[[(r.date in D[r.sym]) and r.ref_m < 690 and r.end_day == 0 and r.end_m <= 720 for r in C.itertuples()]].copy()   # "am_end"
    C["until"] = 9999
    for (_, _), g in C.groupby(["date", "sym"]):           # a later opposite call the same morning ends the earlier one
        g = g.sort_values("ref_m")
        for a, b in zip(g.index[:-1], g.index[1:]):
            if C.sign[a] != C.sign[b]:
                C.loc[a, "until"] = C.ref_m[b]
    T = []
    for r in C.itertuples():
        for late in (0, 15, 30):
            for side, nm in ((r.sign, "his"), (-r.sign, "opp")):
                if late and nm == "opp":
                    continue
                x = plain(D[r.sym][r.date], r.sym, int(side), max(570, r.ref_m) + late, r.until + late)
                if x:
                    T.append(dict(id=r.id, date=r.date, sym=r.sym, set=r.set, before=r.before, ref=r.ref, win_end=r.win_end,
                                  sign=int(r.sign), variant=nm if not late else f"his_late{late}", **x))
    T = pd.DataFrame(T)
    T["group"] = np.where((T.set == "s1-4") & (T.before == "yes"), "orig63",
                 np.where(T.set == "s1-4", "s1-4_partly_unclear", T.set))
    T.to_csv(HERE / "trades.csv", index=False)
    C.drop(columns=["ref_m", "end_m"]).to_csv(HERE / "calls_used.csv", index=False)


if __name__ == "__main__":
    main()
