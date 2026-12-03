"""Which step of "level, run, body close" is missing at each Trade Executions fill?  Independent of lrb.py's state
machine: on 1m contract bars, his side mirrored to a long, reading bars only up to his fill minute + 2.
  run_30 / run_60: a session 5m swing low (3-candle, from 18:00) was traded under in the 30 / 60 minutes before his fill;
  low_age: minutes from the lowest low of the last 60 minutes to his fill; above_low: his price minus that low (points);
  close_ce: after that low's 5m candle completed, a 1m body closed above the middle of its lower wick before his fill.
    python3 runs/fidelity/lrb_trace.py [gate csv]  ->  runs/fidelity/lrb_trace.csv"""
import sys, pandas as pd, numpy as np
g = pd.read_csv(sys.argv[1] if len(sys.argv) > 1 else "runs/fidelity/lrb_gate.csv").fillna("")
g = g[g.in_scope]
data, rows = {}, []
for x in g.itertuples():
    if x.sym not in data:
        data[x.sym] = pd.read_parquet(f"data/mentorship/{x.sym}_1min_dbraw.parquet")
    d = data[x.sym]
    sg = 1 if x.side == "up" else -1
    t = pd.Timestamp(f"{x.date} {x.ref}", tz="America/New_York")
    w = d[(d.index >= t.normalize() - pd.Timedelta(hours=6)) & (d.index <= t + pd.Timedelta(minutes=2))]
    lo = (w.low if sg > 0 else -w.high); hi = (w.high if sg > 0 else -w.low)
    op = w.open * sg; cl = w.close * sg
    f5 = pd.DataFrame(dict(o=op, l=lo, c=cl)).resample("5min", label="left", closed="left").agg(dict(o="first", l="min", c="last")).dropna()
    f5 = f5[f5.index + pd.Timedelta(minutes=5) <= t]
    l5 = f5.l.values
    sw = [(f5.index[k], l5[k]) for k in range(1, len(l5) - 1) if l5[k] < l5[k - 1] and l5[k] < l5[k + 1]]
    out = {}
    for n in (30, 60):
        a = t - pd.Timedelta(minutes=n)
        took = False
        for ts, v in sw:
            if ts + pd.Timedelta(minutes=10) > a:
                continue
            before = lo[(lo.index >= ts + pd.Timedelta(minutes=10)) & (lo.index < a)]
            after = lo[(lo.index >= a) & (lo.index <= t)]
            if (not len(before) or before.min() > v) and len(after) and after.min() < v:
                took = True
        out[f"run_{n}"] = took
    last = lo[lo.index >= t - pd.Timedelta(minutes=60)]
    tl = last.idxmin(); low = last.min()
    k = tl.floor("5min")
    c5 = f5[f5.index == k]
    ce_ok = ""
    if len(c5):
        body = min(c5.o.iloc[0], c5.c.iloc[0]); ce = (body + low) / 2
        aft = cl[(cl.index >= k + pd.Timedelta(minutes=5)) & (cl.index <= t)]
        ce_ok = bool(len(aft) and (aft > ce).any()) if body - low > 0 else "no wick"
    px = float(x.his_px) * sg if x.his_px != "" else np.nan
    rows.append(dict(id=x.id, sym=x.sym, ref=x.ref, side=x.side, takes=x.takes, **out, low_age=int((t - tl).total_seconds() // 60),
                     above_low=round(px - low, 2) if px == px else "", close_ce=ce_ok))
r = pd.DataFrame(rows)
r.to_csv("runs/fidelity/lrb_trace.csv", index=False)
print(r.to_string(index=False))
m = r[~r.takes]
print(f"\nmisses {len(m)}: a swing low run in the last 30 min {int(m.run_30.sum())}, in the last 60 min {int(m.run_60.sum())}; no run in 60 min {int((~m.run_60).sum())}")
