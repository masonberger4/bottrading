"""Draw fidelity runner (2026-12-03): one engine year on ES or NQ at 5m, defaults (or the dict given), recording every
session lock WITH its marked levels (mark_levels wrapped; measurement only, no engine change).
    python runs/fidelity/draw_run.py YEAR SYM OUTDIR ["dict(...)"]
NQ runs as its own book with ES as the partner, as in runs/ict_replication_2026-11-16/rep_run.py."""
import os, sys, json, time
os.environ["MENTORSHIP_SRC"] = "databento"
sys.path.insert(0, os.getcwd())
from dataclasses import replace
import pandas as pd
from mentorship import study as S, backtest as B, strategy as ST

year, sym, out = int(sys.argv[1]), sys.argv[2], sys.argv[3]
kw = eval(sys.argv[4]) if len(sys.argv) > 4 else {}
S.DEC_BASE.update(risk_dollars=1000.0, max_notional=1e12)
rows, mark0 = [], ST.mark_levels


def mark_levels(ctx, row, t_lock, session, p, *a, **k):
    lk = mark0(ctx, row, t_lock, session, p, *a, **k)
    try:
        kl = ctx.start + int((ctx.t[ctx.start:] + ctx.tf <= t_lock).sum())
        adj = float(ctx.adj[kl - 1]) if getattr(ctx, "adj", None) is not None else 0.0
    except Exception:
        adj = 0.0
    rows.append(dict(day=str(ctx.day), sym=sym, session=session, t_lock=int(t_lock), px=lk.get("px"), side=lk.get("side"),
                     target=lk.get("target"), name=lk.get("name"), kind=lk.get("kind"), adj=adj,
                     marked=json.dumps([(round(float(v), 2), kd, nm, int(dr)) for v, kd, nm, dr in lk.get("marked", [])])))
    return lk


ST.mark_levels = mark_levels
t0 = time.time()
if sym == "ES":
    S.DECISIONS["fid"] = kw
    t = S._dec_job((5, year, "fid"))
else:
    df, pa = B.load("ES", 5, source="databento"), B.load("NQ", 5, source="databento")
    a, b = pd.Timestamp(f"{year}-01-01", tz=B.NY), pd.Timestamp(f"{year + 1}-01-01", tz=B.NY)
    lo = a - pd.Timedelta(days=45)
    p = replace(ST.Params(), **{**S.DEC_BASE, **kw})
    q = replace(p, es_pt=round(p.es_pt * float(pa.close.median() / df.close.median()), 2), cost_per_share=0.25)
    t = B.run(pa[(pa.index >= lo) & (pa.index < b)], 5, "NQ", q, df[(df.index >= lo) & (df.index < b)],
              meta=B.load_meta("NQ", 5, "databento"), lock_cuts={} if p.draw_lock == "off" else None)
tag = f"{sym}_{year}"
pd.DataFrame(t.attrs.get("skips", [])).to_csv(f"{out}/skips_{tag}.csv", index=False)
pd.DataFrame(rows).to_csv(f"{out}/marks_{tag}.csv", index=False)
pd.DataFrame(t.attrs.get("locks", [])).to_csv(f"{out}/locks_{tag}.csv", index=False)
t.to_csv(f"{out}/trades_{tag}.csv", index=False)
print(tag, len(rows), "locks", len(t), "trades", round(time.time() - t0), "s", flush=True)
