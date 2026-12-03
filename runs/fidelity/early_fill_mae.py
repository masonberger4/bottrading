"""Part 7 (Mase: "why re-enter rather than not exit early"): how far did price go AGAINST each early engine fill before ICT's entry minute?
For every same-side engine fill 11 to 45 minutes before his first entry minute: the engine's own stop distance, the worst move against the fill
up to his minute (1m contract bars; nothing after his entry is read) and whether the engine's price was better than his.
    python3 runs/fidelity/early_fill_mae.py OUTDIR VARIANT"""
import re, sys
import numpy as np, pandas as pd
out, v = sys.argv[1:3]
ict = pd.read_csv("runs/fidelity/ict_trades.csv", sep="|", dtype=str).fillna("")
m = lambda s: int(s[:2]) * 60 + int(s[3:5])
bars = {s: pd.read_parquet(f"data/mentorship/{s}_1min_dbraw.parquet")[["high", "low"]] for s in ("ES", "NQ")}
rows = []
for x in ict.itertuples():
    ts = re.findall(r"\d\d:\d\d", x.t_entry)
    if not ts:
        continue
    lo, k = m(ts[0]), (4 if x.sym == "NQ" else 1)
    t = pd.read_csv(f"{out}/trades_{x.sym}_{v}_{x.date[:4]}.csv")
    t = t[(t.date == x.date) & (t.side == x.side)]
    d0 = pd.Timestamp(x.date, tz="America/New_York")
    for r in t.itertuples():
        te = m(str(r.entry_time)[11:16])
        if not (lo - 45 <= te < lo - 10):
            continue
        w = bars[x.sym]
        w = w[(w.index >= d0 + pd.Timedelta(minutes=te)) & (w.index <= d0 + pd.Timedelta(minutes=lo))]
        mae = (r.entry - w.low.min()) / k if x.side == "long" else (w.high.max() - r.entry) / k
        his = float(x.entry) if x.entry else np.nan
        rows.append((x.id, lo - te, round(abs(r.entry - r.stop) / k, 2), round(mae, 2), round((his - r.entry) / k if x.side == "long" else (r.entry - his) / k, 2)))
d = pd.DataFrame(rows, columns=["id", "min_before", "stop_pts", "against_pts", "better_than_his_pts"])
print(d.to_string(index=False))
print(f"{len(d)} early fills on {d.id.nunique()} trades; median stop {d.stop_pts.median()} ES pts; median move against {d.against_pts.median()} ES pts")
for s in (2, 3, 5, 8, 10, 15, 20):
    a = d[d.against_pts < s]
    print(f"  a {s}-point stop: {len(a)} of {len(d)} fills still open at his minute, on {a.id.nunique()} of {d.id.nunique()} trades")
b = d.dropna(subset=["better_than_his_pts"])
print(f"  his price is better than the engine's early fill on {int((b.better_than_his_pts < 0).sum())} of {len(b)} fills (median {b.better_than_his_pts.median()} pts; minus = he got the better price)")
