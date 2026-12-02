"""ICT's X posts with a dated intraday index call, traded with the same plain entry (2026-12-02).

    python run.py [DATA_DIR]

Rule fixed before collecting (ict_calls_oos_2026-12-02/README.md): score only calls posted at or after 09:30 ET;
his side at the first bar at the post time, stop 0.25% NQ / 0.21% ES, 2R target, flat 12:00, $1,000 risk, no cap.
Uses plain() and load_days() from ../ict_calls_oos_2026-12-02/run.py unchanged."""
import sys
from pathlib import Path
import pandas as pd
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "ict_calls_oos_2026-12-02"))
import run as R

C = pd.read_csv(HERE / "calls_xp.csv", sep="|")
D = {s: R.load_days(s) for s in ("NQ", "ES")}
T = []
for r in C.itertuples():
    g = D[r.sym].get(pd.Timestamp(r.date).date())
    if g is None:
        continue
    m, sign = R.mins(r.ref), {"up": 1, "down": -1}[r.dir]
    for nm, s, late in (("his", sign, 0), ("opp", -sign, 0), ("his_late15", sign, 15), ("his_late30", sign, 30)):
        x = R.plain(g, r.sym, s, max(570, m) + late)
        if x:
            T.append(dict(id=r.id, date=r.date, sym=r.sym, ref=r.ref, before=r.before, scored=m >= 570, variant=nm, **x))
T = pd.DataFrame(T).sort_values(["date", "ref"], kind="stable")
T["usd"] = (T.R * 1000).round(0)
T.to_csv(HERE / "trades.csv", index=False)
out = []
def line(name, t):
    eq = t.usd.cumsum()
    out.append(f"{name:<52} trades {len(t)}  winners {(t.R > 0).mean():.0%}  R/trade {t.R.mean():+.2f}  total ${t.usd.sum():+,.0f}  max drawdown ${(eq - eq.cummax().clip(lower=0)).min():,.0f}")
for v in ("his", "opp", "his_late15", "his_late30"):
    t = T[T.variant == v]
    line(f"{v}: at/after 09:30, side clearly stated", t[t.scored & (t.before == "yes")])
    line(f"{v}: at/after 09:30, incl. side implied", t[t.scored])
    line(f"{v}: before 09:30 (outside the rule)", t[~t.scored])
(HERE / "summary.txt").write_text("\n".join(out) + "\n")
print("\n".join(out))
