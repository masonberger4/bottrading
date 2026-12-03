"""Fidelity count for the loop's "level, run, body close" table (runs/loop/lrb.py, cycle 37, D59) against ICT's dated
Trade Executions trades (runs/ict_calls_2026-11-17/calls_te.csv, calls_te2.csv; 2023-12 to 2024-10).
The table is rebuilt here on 2023-06 to 2024-12 ONLY to read entries: every outcome column is dropped before anything is
printed or saved (2023-26 is the loop's holdout; no return is read).
Takes = a real row (ctrl 0), same side, entry within 10 minutes of his fill time, and within 6 ES / 25 NQ / 50 YM points
of his entry price when he gives one (contract prices: table price minus the roll adjustment).
In scope = his fill is between 07:00 and 11:00 New York, the window the table trades.
    python3 runs/fidelity/lrb_gate.py"""
import re, sys
from pathlib import Path
import pandas as pd
ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "runs" / "loop"))
import os
import lrb as L  # noqa: E402
import events as E  # noqa: E402
L.YEARS = ("2023-06-01", "2024-12-31")
import os  # noqa: E402
# Switch run for tracing misses: LRB_SET="CAP=99,T_RUN=120" overrides lrb.py constants, LRB_TMIN the minutes tolerance,
# LRB_TAG the output suffix, LRB_STRICT=1 the D-FIDELITY price test (1 ES / NQ point, 10 YM).  Entries only.
for kv in filter(None, os.environ.get("LRB_SET", "").split(",")):
    setattr(L, kv.split("=")[0], float(kv.split("=")[1]) if "." in kv else int(kv.split("=")[1]))
TMIN = int(os.environ.get("LRB_TMIN", 10))
TAG = os.environ.get("LRB_TAG", "")
TOL = {"ES": 1.0, "NQ": 1.0, "YM": 10.0} if os.environ.get("LRB_STRICT") else {"ES": 6.0, "NQ": 25.0, "YM": 50.0}
KEEP = ["sym", "type", "dir", "ts", "mod", "entry", "lvl", "has_lvl", "sh"]
ev = []
for s in ("ES", "NQ", "YM"):
    x = L.build(s)
    x = x[x.ctrl == 0][KEEP].copy()
    adj = pd.read_parquet(E.DATA / f"{s}_1min_dbmeta.parquet")["adj"]
    x["px"] = x.entry.abs() - adj.reindex(x.ts).to_numpy()
    ev.append(x)
ev = pd.concat(ev, ignore_index=True)
ev["day"] = ev.ts.dt.strftime("%Y-%m-%d")
calls = pd.concat([pd.read_csv(ROOT / f"runs/ict_calls_2026-11-17/calls_{f}.csv", sep="|", dtype=str).fillna("") for f in ("te", "te2")], ignore_index=True)
rows = []
for c in calls.itertuples():
    ref = int(c.ref[:2]) * 60 + int(c.ref[3:5])
    m = re.search(r" at ([\d,]+\.?\d*)", c.trade)
    px = float(m.group(1).replace(",", "")) if m else None
    sg = 1 if c.dir == "up" else -1
    d = ev[(ev.day == c.date) & (ev.sym == c.sym)]
    near = d[(d.dir == sg) & ((d["mod"] - ref).abs() <= TMIN)]
    hit = near if px is None else near[(near.px - px).abs() <= TOL[c.sym]]
    opp = d[(d.dir == -sg) & ((d["mod"] - ref).abs() <= TMIN)]
    mir = opp if px is None else opp[(opp.px - px).abs() <= TOL[c.sym]]      # part 5 wrong-side control: an opposite-side row meeting the same time and price tests
    best = hit.iloc[0] if len(hit) else None
    same = d[d.dir == sg]
    nb = same.iloc[(same["mod"] - ref).abs().argsort()[:1]] if len(same) else same
    nearest = "" if not len(nb) else f"{int(nb['mod'].iloc[0]) // 60:02d}:{int(nb['mod'].iloc[0]) % 60:02d} {nb.type.iloc[0]} @{nb.px.iloc[0]:.2f}"
    rows.append(dict(id=c.id, date=c.date, sym=c.sym, ref=c.ref, side=c.dir, his_px=px, in_scope=420 <= ref < 660,
                     takes=bool(len(hit)), takes_with_level=bool(len(hit[hit.has_lvl == 1])), types=",".join(sorted(set(hit.type))),
                     our=("" if best is None else f"{int(best['mod']) // 60:02d}:{int(best['mod']) % 60:02d} {best.type} @{best.px:.2f} lvl={best.lvl or '-'}"),
                     same_side_rows_that_morning=int((d.dir == sg).sum()), nearest_same_side=nearest, opposite_row_in_his_minutes=bool(len(opp)), mirrored_take=bool(len(mir)), his=c.trade[:90]))
o = pd.DataFrame(rows)
o.to_csv(Path(__file__).with_name(f"lrb_gate{TAG}.csv"), index=False)
s = o[o.in_scope]
print(f"Trade Executions dated trades: {len(o)}; fill between 07:00 and 11:00: {len(s)}")
print(f"table takes his entry: {int(s.takes.sum())} of {len(s)} in scope ({int(o.takes.sum())} of {len(o)} of all); with a level (the model, has_lvl 1): {int(s.takes_with_level.sum())}")
for t in ("mkt", "two", "lim"):
    print(f"  type {t}: {int(s.types.str.contains(t).sum())}")
print(f"an opposite-side row inside his minutes: {int(s.opposite_row_in_his_minutes.sum())} of {len(s)}; no same-side row at all that morning: {int((s.same_side_rows_that_morning == 0).sum())}")
print(f"wrong-side control (an opposite-side row inside his minutes AND his price band): {int(s.mirrored_take.sum())} of {len(s)} in scope  ->  {'above' if s.takes.sum() > s.mirrored_take.sum() else 'NOT above'} chance")
print(f"rows per market-morning in the rebuilt table: {len(ev) / ev.groupby(['sym', 'day']).ngroups:.1f} on {ev.groupby(['sym', 'day']).ngroups} market-mornings")
if not TAG:
    print(s[["id", "date", "sym", "ref", "side", "his_px", "takes", "our", "nearest_same_side"]].to_string(index=False))
