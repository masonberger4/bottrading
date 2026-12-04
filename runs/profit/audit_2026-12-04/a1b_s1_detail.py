"""Audit part 1b: S1 by period at each cost, break-even cost, the best days, and the YM hole of 2020-06-30. Description only."""
import sys, json
from pathlib import Path
import numpy as np, pandas as pd
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import a1_futures as A
from a1_futures import FH, S1, PF

raw = {s: A.bars(s) for s in FH.SYMS}
mats = {s: S1.day_matrix(raw[s]) for s in FH.SYMS}
PER = {"2010-13": ("2010-09-23", "2014-01-01"), "2014-18": ("2014-01-01", "2019-01-01"), "2019-22": ("2019-01-24", "2023-01-01")}
out = {}
def cut(x, p):
    a, z = PER[p]; return x[(x.index >= a) & (x.index < z)].dropna()
rows = {}
for name, side in (("$5", {s: 5.0 for s in FH.SYMS}), ("E-mini real", A.REAL["emini"]), ("micro real", A.REAL["micro"]), ("none", {s: 0.0 for s in FH.SYMS})):
    x = pd.concat({s: A.sim(mats[s], s, side[s])["net"] for s in FH.SYMS}, axis=1).mean(axis=1)
    rows[name] = {p: PF.stats(cut(x, p))["sharpe"] for p in PER}
out["S1 Sharpe by period and cost"] = rows
# break-even: gross per round trip in bp of price (unlevered), per market and period
be = {}
for s in FH.SYMS:
    d = S1.simulate(mats[s], FH.cost_bp(s, mats[s]["open"][:, 0]), sized=False)
    px = pd.Series(mats[s]["open"][:, 0], index=pd.DatetimeIndex(mats[s]["days"])).reindex(d.index)
    be[s] = {}
    for p in PER:
        g = cut(d["gross"], p); f = d["fills"].reindex(g.index); pp = px.reindex(g.index)
        rt = f.sum() / 2
        be[s][p] = {"gross bp a round trip": round(float(g.sum() / rt * 1e4), 2), "round trips": int(rt),
                    "$5-a-side cost bp": round(float((2 * 5 / (FH.PT_USD[s] * pp) * 1e4 * f).sum() / f.sum()), 2),
                    "break-even $ a side at that price": round(float(g.sum() / rt * (FH.PT_USD[s] * pp.mean()) / 2), 2)}
out["S1 break-even"] = be
x = pd.concat({s: A.sim(mats[s], s, 5.0)["net"] for s in FH.SYMS}, axis=1).mean(axis=1)
x = x[x.index >= "2010-09-23"].dropna()
out["best 10 days"] = {str(k.date()): round(float(v), 4) for k, v in x.sort_values(ascending=False).iloc[:10].items()}
out["worst 5 days"] = {str(k.date()): round(float(v), 4) for k, v in x.sort_values().iloc[:5].items()}
# YM 2020-06-30
t = raw["YM"].index
day = raw["YM"][(t >= pd.Timestamp("2020-06-30 09:30", tz=FH.NY)) & (t < pd.Timestamp("2020-06-30 16:00", tz=FH.NY))]
out["YM 2020-06-30 regular bars"] = {"n": len(day), "first": str(day.index[0]), "last": str(day.index[-1])}
allday = raw["YM"][(t >= pd.Timestamp("2020-06-29 18:00", tz=FH.NY)) & (t < pd.Timestamp("2020-06-30 18:00", tz=FH.NY))]
out["YM 2020-06-30 session bars"] = len(allday)
(HERE / "a1b_result.json").write_text(json.dumps(out, indent=1))
print(json.dumps(out, indent=1))
