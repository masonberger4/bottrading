"""Part 8, supplementary (written AFTER the switch counts, to explain the hold rule's result; not pre-registered): the 45-minute extreme of
leg_extreme.py is often an older low than the one his entry comes off.  Per timed trade, 1m contract bars up to his first entry minute:
(a) the low of the last 10 minutes before him (high for a short): minutes before his entry and ES points from his price;
(b) for a trade BASE takes: the sweep extreme the matched engine fill's stop sits under (the last bar at or before the fill whose low is
    within 1.5 ES points above the stop), minutes from it to the fill and to his entry.
    python3 runs/fidelity/local_extreme.py OUTDIR VARIANT
Entry times and prices only."""
import re, sys
import numpy as np, pandas as pd
out, v = sys.argv[1:3]
ict = pd.read_csv("runs/fidelity/ict_trades.csv", sep="|", dtype=str).fillna("")
m = lambda s: int(s[:2]) * 60 + int(s[3:5])
bars = {s: pd.read_parquet(f"data/mentorship/{s}_1min_dbraw.parquet")[["high", "low"]] for s in ("ES", "NQ")}
TOL = {"ES": 4.0, "NQ": 16.0}
try:
    TAKEN = set(next(ln for ln in open(f"{out}/gate_{v}.txt") if ln.strip().startswith("taken:")).split()[1:])      # the gate's own takes (same-leg test included)
except Exception:
    TAKEN = None
rows = []
for x in ict.itertuples():
    ts = re.findall(r"\d\d:\d\d", x.t_entry)
    if not ts:
        continue
    lo, hi, k = m(ts[0]), m(ts[-1]), (4.0 if x.sym == "NQ" else 1.0)
    sg = 1 if x.side == "long" else -1
    d0 = pd.Timestamp(x.date, tz="America/New_York")
    w = bars[x.sym]
    w = w[(w.index >= d0 + pd.Timedelta(minutes=lo - 60)) & (w.index <= d0 + pd.Timedelta(minutes=hi + 10))]
    tm = np.array([t.hour * 60 + t.minute for t in w.index])
    px = (w.low if sg > 0 else -w.high).to_numpy()
    his = float(x.entry) if x.entry else np.nan
    a = (tm >= lo - 10) & (tm <= lo)
    j = np.flatnonzero(a)[int(px[a].argmin())] if a.any() else None
    row = dict(id=x.id, his_t=ts[0], low10_min_before=(lo - int(tm[j])) if j is not None else np.nan,
               his_from_low10=round((his * sg - px[j]) / k, 2) if j is not None else np.nan)
    t = pd.read_csv(f"{out}/trades_{x.sym}_{v}_{x.date[:4]}.csv")
    t = t[(t.date == x.date) & (t.side == x.side)]
    for r in t.itertuples() if TAKEN is None or x.id in TAKEN else ():
        te = m(str(r.entry_time)[11:16])
        if not (lo - 10 <= te <= hi + 10) or (his == his and abs(r.entry - his) > TOL[x.sym]):
            continue
        b = np.flatnonzero((tm <= te) & (px * 1.0 <= (r.stop * sg) + 1.5 * k) & (px > r.stop * sg))
        if len(b):
            row.update(fill_t=str(r.entry_time)[11:16], kind=r.entry_kind, sweep_ext_to_fill=te - int(tm[b[-1]]), sweep_ext_to_his=lo - int(tm[b[-1]]))
        break
    rows.append(row)
d = pd.DataFrame(rows)
print(d.to_string(index=False))
print(f"{len(d)} timed trades: the low of his last 10 minutes is a median {d.low10_min_before.median():.0f} min before his entry (0 to 2 min: {(d.low10_min_before <= 2).sum()}, "
      f"3 to 5: {((d.low10_min_before > 2) & (d.low10_min_before <= 5)).sum()}, 6 to 10: {(d.low10_min_before > 5).sum()}) and a median {d.his_from_low10.median():.2f} ES pts under his price")
e = d.dropna(subset=["sweep_ext_to_fill"])
print(f"{len(e)} BASE takes with the sweep extreme found: extreme to the engine's fill median {e.sweep_ext_to_fill.median():.0f} min; under 10 min on {(e.sweep_ext_to_fill < 10).sum()}; "
      f"extreme to HIS entry median {e.sweep_ext_to_his.median():.0f} min, under 10 min on {(e.sweep_ext_to_his < 10).sum()}")
