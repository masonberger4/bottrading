"""Shared by the two looks at sealed 2026 (look_km1, look_km2): capacity-capped dollars and the look rows.
Importing this module reads nothing and sets nothing."""
from __future__ import annotations

import numpy as np
import pandas as pd

from runs.profit.kalshi_model import score_km1 as S


def capped(p: pd.DataFrame, scale: float) -> pd.Series:
    """Dollar result of each position when its size is capped by the contracts in the trade behind the entry.
    scale 1 = $1,000 a day, 0.1 = $100 a day. The taker fee is rounded up to a cent on the order."""
    want = np.maximum(np.floor(p["usd"] * scale / p["cost"] + S.EPS), 1.0)
    c = np.minimum(want, p["count"])
    fee = np.ceil(S.TAKER * c * p["cost"] * (1 - p["cost"]) * 100 - 1e-6) / 100
    return c * (p["payoff"] - p["cost"]) - fee


def capacity_table(p: pd.DataFrame, label: str, by: str = "city") -> pd.DataFrame:
    p = p.copy()
    p["full"] = p["usd"] * p["r"]
    p["cap1000"], p["cap100"] = capped(p, 1.0), capped(p, 0.1)
    span = (p["day"].max() - p["day"].min()).days + 1
    rows = []
    for name, g in [("ALL", p)] + [(k, x) for k, x in p.groupby(by, observed=True)]:
        s = S.stats_of(g)
        rows.append({"set": label, "group": str(name), "n": len(g), "mean_r": s.get("mean_r"), "t": s.get("t"),
                     "usd_year_uncapped_1k": g["full"].sum() / span * 365,
                     "usd_year_capped_1k": g["cap1000"].sum() / span * 365,
                     "usd_year_capped_100": g["cap100"].sum() / span * 365,
                     "covers_1k": float((g["count"] * g["cost"] >= g["usd"]).mean()),
                     "covers_100": float((g["count"] * g["cost"] >= g["usd"] / 10).mean())})
    return pd.DataFrame(rows)


def write_look_rows(R: pd.DataFrame, v: str, prereg: str, lead_id: str) -> None:
    """Appends the two look rows (ids KML, not counted). Other lines are left byte for byte."""
    import csv
    import io
    reg = S.HERE.parent / "registry.csv"
    with open(reg, newline="") as fh:
        lines = [ln for ln in fh.read().splitlines(keepends=True) if not ln.startswith(tuple(R["id"]))]
    if not lines[-1].endswith("\n"):
        lines[-1] += "\n"
    cols = lines[0].strip().split(",")
    buf = io.StringIO()
    w = csv.writer(buf, lineterminator="\n")
    for _, r in R.iterrows():
        row = {"id": r["id"], "date": "2026-12-04", "prereg": prereg, "name": r["name"],
               "window": f"{r['first']}..{r['last']}", "days": str(int(r["days"])), "sharpe": str(round(r["sharpe"], 3)),
               "t": str(round(r["t"], 2)), "usd_year_1k_day": str(int(round(r["usd_year"]))),
               "usd_total_1k_day": str(int(round(r["usd_total"]))), "dd_1k_day": str(int(round(r["dd"]))),
               "judged": "look row (not counted)" if r["id"] == lead_id else "no",
               "verdict": f"LOOK {v}" if r["id"] == lead_id else "reported"}
        w.writerow([row.get(c, "") for c in cols])
    with open(reg, "w", newline="") as fh:
        fh.write("".join(lines) + buf.getvalue())
    print("look rows written:", len(R))
