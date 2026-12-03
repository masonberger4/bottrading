"""Draw fidelity (2026-12-03): the engine's locked draw (defaults, 5m) against the target ICT names on each logged call.
    python runs/fidelity/draw_compare.py MARKSDIR  -> draw_calls.csv + counts
Inputs: marks_<SYM>_<YEAR>.csv from draw_run.py; calls_*.csv of runs/ict_calls_2026-11-17 (rows with a target price).
Session of a call: ref >= 13:30 -> PM lock; else the AM lock (the last re-lock at or before ref; a call before 09:30 is
compared with the 09:30 lock, and with a pre-open lock when one exists).  Engine prices are back-adjusted: contract price
= engine price - adj.  Same level: within 0.05% of price (about 2 ES / 8-10 NQ points); "near": within 0.15%."""
import sys, glob, json, os
import pandas as pd
D = sys.argv[1]
HERE = os.path.dirname(os.path.abspath(__file__))
calls = []
for f in sorted(glob.glob(f"{HERE}/../ict_calls_2026-11-17/calls_*.csv")):
    b = os.path.basename(f)
    if "scored" in b or "option_c" in b:
        continue
    d = pd.read_csv(f, sep="|", dtype=str).fillna("")
    d["set"] = b[6:-4]
    if "sym" not in d:
        d["sym"] = "NQ"
    calls.append(d)
calls = pd.concat(calls, ignore_index=True)
calls["tp"] = pd.to_numeric(calls.tgt_px, errors="coerce")
calls = calls[calls.tp.notna() & calls.sym.isin(["ES", "NQ"])].copy()
marks = pd.concat([pd.read_csv(f) for f in glob.glob(f"{D}/marks_*.csv")], ignore_index=True)
mins = lambda s: int(s[:2]) * 60 + int(s[3:5])
out = []
for c in calls.itertuples():
    ref = mins(c.ref) if len(c.ref) >= 5 and c.ref[2] == ":" else 570
    sign = 1 if c.dir == "up" else -1
    m = marks[(marks.day == c.date) & (marks.sym == c.sym)]
    row = dict(id=c.id, set=c.set, date=c.date, sym=c.sym, ref=c.ref, dir=c.dir, end_day=c.end_day, his_target=c.tp, his_words=c.target[:90])
    if ref >= 1080 or not len(m):
        row.update(verdict="no lock (evening call or day not run / blocked)"); out.append(row); continue
    ses = "PM" if ref >= 810 else "AM"
    ms = m[m.session == ses]
    pre = m[(~m.session.isin(["AM", "PM", "LH"])) & (m.t_lock <= ref)]
    if not len(ms):
        row.update(verdict=f"no {ses} lock that day"); out.append(row); continue
    at = ms[ms.t_lock <= max(ref, ms.t_lock.min())].iloc[-1]
    adj, px = at.adj, at.px - at.adj
    tol, near = 0.0005 * c.tp, 0.0015 * c.tp
    mk = [(v - adj, kd, nm, dr) for v, kd, nm, dr in json.loads(at.marked)]
    his_side = [x for x in mk if (x[0] > px) == (sign > 0)]
    hit = [(abs(x[0] - c.tp), k, x) for k, x in enumerate(his_side) if abs(x[0] - c.tp) <= near]
    best = min(hit) if hit else None
    et = at.target - adj if at.side else None
    row.update(session=ses, t_lock=f"{int(at.t_lock) // 60:02d}:{int(at.t_lock) % 60:02d}", px_lock=round(px, 2),
               eng_side={1: "up", -1: "down", 0: "neutral"}[int(at.side)], eng_target=None if et is None else round(et, 2),
               eng_name=at["name"] if at.side else "", n_marked_his_side=len(his_side),
               his_in_marked="" if best is None else f"{best[2][2]} {best[2][0]:.2f} (rank {best[1] + 1}, off {best[0]:.2f})",
               his_rank=None if best is None else best[1] + 1, his_exact=bool(best and best[0] <= tol),
               pre_lock="" if not len(pre) else f"{pre.iloc[-1].session} {['down','neutral','up'][int(pre.iloc[-1].side)+1]}")
    side_ok = int(at.side) == sign
    stale = (c.tp - px) * sign <= 0
    if stale:
        v = "his target already behind price at the lock"
    elif side_ok and abs(et - c.tp) <= tol:
        v = "SAME draw"
    elif side_ok and abs(et - c.tp) <= near:
        v = "same side, draw within 0.15%"
    elif side_ok:
        v = "same side, other level" + (" (his is marked)" if best else " (his not marked)")
    elif int(at.side) == 0:
        v = "engine neutral" + (" (his is marked)" if best else " (his not marked)")
    else:
        v = "OPPOSITE side" + (" (his is marked)" if best else " (his not marked)")
    row.update(verdict=v); out.append(row)
o = pd.DataFrame(out)
o.to_csv(f"{HERE}/draw_calls.csv", index=False)
print(len(o), "calls with a target price on ES / NQ")
print(o.verdict.str.replace(r" \(.*\)", "", regex=True).value_counts().to_string())
print(o.verdict.value_counts().to_string())
day0 = o[o.end_day == "0"]
print("same-day calls:", len(day0)); print(day0.verdict.str.replace(r" \(.*\)", "", regex=True).value_counts().to_string())
print(o.groupby("set").verdict.apply(lambda s: s.str.replace(r" \(.*\)", "", regex=True).value_counts().to_dict()).to_string())
