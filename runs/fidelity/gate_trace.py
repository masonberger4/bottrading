"""Which test of the video-trade gate does each ICT trade fail? For every trade the same-side engine fills of his day are ranked and
the first failing test of the nearest one is printed: none (no same-side fill that day), time (nearest fill is over TMIN from his
minutes), price (in time, outside 4 ES / 16 NQ points), leg (in time and price, its stop traded before his entry), take.
    python3 runs/fidelity/gate_trace.py OUTDIR VARIANT [csv]
Reads entries only (no outcome column)."""
import os, re, sys
import pandas as pd
OUT, V = sys.argv[1], sys.argv[2]
sys.argv = [sys.argv[0], OUT, V]
TMIN = int(os.environ.get("GATE_TMIN", 10))
TOL = {"ES": 4.0, "NQ": 16.0}
ict = pd.read_csv(os.environ.get("ICT_TRADES", "runs/fidelity/ict_trades.csv"), sep="|", dtype=str).fillna("")
_b = {}


def bars(sym):
    if sym not in _b:
        _b[sym] = pd.read_parquet(f"data/mentorship/{sym}_1min_dbraw.parquet")[["high", "low"]]
    return _b[sym]


def mins(s):
    return int(s[:2]) * 60 + int(s[3:5])


def leg_ok(x, r, lo, hi):
    te = mins(str(r.entry_time)[11:16])
    a, b = min(te, lo), max(te, hi)
    d = pd.Timestamp(x.date, tz="America/New_York")
    w = bars(x.sym)
    w = w[(w.index > d + pd.Timedelta(minutes=a)) & (w.index <= d + pd.Timedelta(minutes=b))]
    return True if not len(w) else bool(w.low.min() > r.stop) if r.side == "long" else bool(w.high.max() < r.stop)


rows = []
for x in ict.itertuples():
    try:
        t = pd.read_csv(f"{OUT}/trades_{x.sym}_{V}_{x.date[:4]}.csv")
    except Exception:
        continue
    t = t[(t.date == x.date) & (t.side == x.side)]
    ts = re.findall(r"\d\d:\d\d", x.t_entry)
    timed = bool(ts)
    lo, hi = (mins(ts[0]), mins(ts[-1])) if ts else {"AM": (570, 720), "PM": (720, 960)}.get(x.t_entry, (0, 1440))
    px = float(x.entry) if x.entry else None
    k = 4.0 if x.sym == "NQ" else 1.0
    best = None
    for r in t.itertuples():
        tm = mins(str(r.entry_time)[11:16])
        dt = 0 if lo <= tm <= hi else (tm - hi if tm > hi else tm - lo)
        dp = None if px is None else (r.entry - px) / k
        t_ok = abs(dt) <= (TMIN if timed else 0)
        p_ok = dp is None or abs(dp) <= 4.0
        l_ok = (not timed) or (t_ok and p_ok and leg_ok(x, r, lo, hi))
        why = "take" if t_ok and p_ok and l_ok else "leg" if t_ok and p_ok else "price" if t_ok else "time"
        rank = (["take", "leg", "price", "time"].index(why), abs(dt) + abs(dp or 0))
        if best is None or rank < best[0]:
            best = (rank, why, dt, dp, getattr(r, "setup", ""), getattr(r, "entry_kind", ""))
    rows.append(dict(id=x.id, date=x.date, sym=x.sym, side=x.side, t=x.t_entry, n_fills=len(t), why=best[1] if best else "none",
                     dt_min=best[2] if best else "", dpx_es_pts=round(best[3], 2) if best and best[3] is not None else "",
                     setup=best[4] if best else "", kind=best[5] if best else ""))
d = pd.DataFrame(rows)
print(d.to_string(index=False))
print(d.why.value_counts().to_dict())
if len(sys.argv) > 3:
    pass
d.to_csv(f"{OUT}/gate_trace_{V}.csv", index=False)
