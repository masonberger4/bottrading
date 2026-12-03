"""Part 8 (entry-timing lane): where does the leg's extreme sit relative to ICT's entry?
For every timed video trade, 1m contract bars from 45 minutes before his first entry minute up to that minute (nothing after his entry is
read): the minute and price of the leg's extreme on his side (the lowest low for a long, the highest high for a short), minutes from it to
his entry, how far his price is from it, how far price had come back off it before he entered (and where his price sits in that rebound:
0 = at the rebound's far end, 1 = at the extreme), and what the engine did on each side of the extreme: `1_sweep` events (traced run),
orders armed (orders_*.csv) and fills.  The same numbers for the OTHER side (highest high for his long) with the mirrored run: the control.
    python3 runs/fidelity/leg_extreme.py OUTDIR VARIANT MIRROR_VARIANT [TRACEDIR] [csv]
Entry times and prices only; no exit, P&L or R is read."""
import re, sys
import numpy as np, pandas as pd
out, v, mv = sys.argv[1:4]
trd = sys.argv[4] if len(sys.argv) > 4 and sys.argv[4] != "-" else None
csv = sys.argv[5] if len(sys.argv) > 5 else None
ict = pd.read_csv("runs/fidelity/ict_trades.csv", sep="|", dtype=str).fillna("")
m = lambda s: int(s[:2]) * 60 + int(s[3:5])
hm = lambda t: f"{t // 60:02d}:{t % 60:02d}"
bars = {s: pd.read_parquet(f"data/mentorship/{s}_1min_dbraw.parquet")[["high", "low"]] for s in ("ES", "NQ")}
_c = {}


def rd(kind, var, sym, y, d=None):
    k = (kind, var, sym, y, d)
    if k not in _c:
        try:
            _c[k] = pd.read_csv(f"{d or out}/{kind}_{sym}_{var}_{y}.csv")
        except Exception:
            _c[k] = pd.DataFrame()
    return _c[k]


rows = []
for x in ict.itertuples():
    ts = re.findall(r"\d\d:\d\d", x.t_entry)
    if not ts:
        continue
    lo, k, y = m(ts[0]), (4.0 if x.sym == "NQ" else 1.0), x.date[:4]
    d0 = pd.Timestamp(x.date, tz="America/New_York")
    w = bars[x.sym]
    w = w[(w.index >= d0 + pd.Timedelta(minutes=lo - 45)) & (w.index <= d0 + pd.Timedelta(minutes=lo))]
    if not len(w):
        continue
    tmin = np.array([t.hour * 60 + t.minute for t in w.index])
    his = float(x.entry) if x.entry else np.nan
    for ctl, var in ((0, v), (1, mv)):
        sg = (1 if x.side == "long" else -1) * (-1 if ctl else 1)        # the side the extreme is measured on (and the engine was given)
        px = (w.low if sg > 0 else -w.high).to_numpy()                   # side-normalised: lower = further against a trade on this side
        j = int(px.argmin())
        ext, te = float(px[j]) * sg, int(tmin[j])
        newx = int((px[1:] < np.minimum.accumulate(px)[:-1]).sum())      # bars that made a new extreme inside the window (crude count of runs)
        reb = float((-(w.high if sg > 0 else -w.low).to_numpy()[j:]).min()) * -1       # far end of the rebound off the extreme up to his minute (side-normalised)
        rebound = (reb - px[j]) / k
        dist = sg * (his - ext) / k
        frac = (reb * sg - his) * sg / (rebound * k) if rebound > 0 and his == his else np.nan
        t = rd("trades", var, x.sym, y)
        t = t[(t.date == x.date) & (t.side == ("long" if sg > 0 else "short"))] if len(t) else t
        ft = np.array([m(str(s)[11:16]) for s in t.entry_time]) if len(t) else np.array([], int)
        o = rd("orders", var, x.sym, y)
        o = o[(o.day == x.date) & (o.side == sg)] if len(o) else o
        ot = np.array([m(s) for s in o.armed]) if len(o) else np.array([], int)
        st = np.array([], int)
        if trd:
            tr = rd("trace", var, x.sym, y, trd)
            if len(tr):
                tr = tr[(tr.day == x.date) & (tr.side == sg) & (tr.label == "f:1_sweep")]
                st = tr.t.to_numpy()
        inw = lambda a: a[(a >= lo - 45) & (a <= lo + 10)]
        ft, ot, st = inw(ft), inw(ot), inw(st)
        rows.append(dict(id=x.id, ctl=ctl, his_t=hm(lo), ext_t=hm(te), min_ext_to_his=lo - te, his_from_ext=round(dist, 2), rebound=round(rebound, 2),
                         his_in_rebound=round(frac, 2) if frac == frac else np.nan, new_ext_bars=newx,
                         sweeps_before=int((st < te).sum()), sweeps_at_after=int((st >= te).sum()),
                         first_sweep_to_ext=(te - int(st.min())) if len(st) else np.nan,
                         orders_before=int((ot < te).sum()), orders_at_after=int((ot >= te).sum()),
                         fills_before=int((ft < te).sum()), fills_at_after=int((ft >= te).sum()),
                         first_fill_vs_ext=(int(ft.min()) - te) if len(ft) else np.nan))
d = pd.DataFrame(rows)
if csv:
    d.to_csv(csv, index=False)
pd.set_option("display.width", 250)
for ctl, nm in ((0, "HIS SIDE (real run)"), (1, "OTHER SIDE (mirrored run): control")):
    a = d[d.ctl == ctl].drop(columns="ctl")
    print(nm)
    print(a.to_string(index=False))
    q = lambda c: f"{a[c].median():.2f} (quartiles {a[c].quantile(.25):.2f} to {a[c].quantile(.75):.2f})"
    print(f"  {len(a)} timed trades. Minutes from the extreme to his entry: median {q('min_ext_to_his')}; "
          f"0 to 2 min: {(a.min_ext_to_his <= 2).sum()}, 3 to 10: {((a.min_ext_to_his > 2) & (a.min_ext_to_his <= 10)).sum()}, "
          f"11 to 30: {((a.min_ext_to_his > 10) & (a.min_ext_to_his <= 30)).sum()}, over 30: {(a.min_ext_to_his > 30).sum()} "
          f"(extreme on the window's first bar: {(a.min_ext_to_his == 45).sum()})")
    print(f"  His price from the extreme, ES pts: median {q('his_from_ext')}; rebound off the extreme before his minute: median {q('rebound')}; "
          f"his place in the rebound (0 far end, 1 extreme): median {q('his_in_rebound')}")
    print(f"  Engine: trades with a sweep event before the extreme {(a.sweeps_before > 0).sum()}, with one at or after it {(a.sweeps_at_after > 0).sum()}; "
          f"with an order armed before {(a.orders_before > 0).sum()}, at or after {(a.orders_at_after > 0).sum()}; "
          f"with a fill before {(a.fills_before > 0).sum()}, at or after {(a.fills_at_after > 0).sum()}; "
          f"first fill before the extreme on {(a.first_fill_vs_ext < 0).sum()} of {a.first_fill_vs_ext.notna().sum()} with a fill")
