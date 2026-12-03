"""Profit lane BF1, THE LANE'S OWN LOOK AT 2014-18: the registered rows of PREREG_BF1.md (rules frozen at c02a34b,
code at 0259f8c) on 2014-01-01..2018-12-31. Approved by the coordinator 2026-12-03 22:13 UTC (one look, BF frozen, no
purchase). It is outside the project's five holdout looks (a new lane's own sealed window). Written and pushed BEFORE
it is run; it is run ONCE.

    python3 runs/profit/look_bf1.py      # prints the rows for 2014-18 and writes results/look_bf1_result.json

PASS RULE FOR THE LOOK (written before the run): BF (trend + commodity carry + basis-momentum at equal risk, after
costs) has a positive mean with t >= 1 on 2014-18, AND TS (carry + basis-momentum at equal risk, after costs) has a
positive mean on 2014-18. Plain daily t; the day is the cluster.
A pass earns one thing: the case for the exact Databento quote is taken to the coordinator (exchange data, and the
years after 2024-03). A fail closes the family: nothing else is tried on these data.

What is known before the run and cannot be un-known: trend made nothing in 2014-18 (S2 scored 0.04 there in look 4),
so T is expected near zero and the look mostly asks whether the commodity curve half holds up. On the choosing years
BF was 0.77 (t 2.18), T 0.76, TS 0.41 (t 1.17).

How the frozen rules are applied to 2014-18 (decided here, before the run):
- 2014-18 follows 2010-13 without a break, so nothing is warmed up again: signals use the prices before each month
  end as always, and "equal risk" divides a sleeve by the standard deviation of its own previous 126 computed days,
  which for early 2014 are late 2013. Computed days for this module: 2009-01-01..2018-12-31 as one stretch.
- CHECK before any 2014-18 return is formed: the six rows rebuilt on this path with the computed days cut at
  2013-12-31 must equal the registered daily returns in results/bf1_daily.csv on every day of 2010-13.
- Rows looked at (ids BL0001-BL0006): T, C, BM, TS, BF, BFs (three times the costs), twice the costs beside each.
  M and CA were closed on the choosing years and are NOT looked at.
- Nothing dated 2014-18 is written except the result rows (no daily file). 2019-22 is not recomputed; 2023 on stays
  sealed.
"""
from __future__ import annotations

import csv
import json
import subprocess
import sys
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import bf_data as BD  # noqa: E402
import bf_rules as BR  # noqa: E402
import portfolio_bf1 as PB  # noqa: E402

OUT = HERE / "results"
REG = HERE / "registry.csv"
A, Z = pd.Timestamp("2014-01-01"), pd.Timestamp("2019-01-01")
WINDOW = "2014-18 (the lane's own look)"
NAMES = {"T": "BF1 T trend, 47 futures, after costs",
         "C": "BF1 C commodity carry (carry1-12), 22 commodities, rank weights, after costs",
         "BM": "BF1 BM commodity basis-momentum, 22 commodities, rank weights, after costs",
         "TS": "BF1 TS = C + BM at equal risk, after costs",
         "BF": "BF1 BF = T + C + BM at equal risk, after costs [THE LOOK'S ROW]",
         "BFs": "BF1 BFs small-account basket (24 markets, 12 commodities), three times the costs"}


def build(p: dict, end: str) -> tuple[dict, dict, dict]:
    """The six rows at the registered costs and at twice them, with the computed days 2009-01-01..end (exclusive)."""
    BD.in_live = lambda idx: np.asarray((pd.DatetimeIndex(idx) >= "2009-01-01") & (pd.DatetimeIndex(idx) < end))
    out = []
    for mult in (1.0, 2.0):
        d = BR.sleeves(p, mult, detail=(mult == 1.0))
        s = {k: v[0] for k, v in d.items()} if mult == 1.0 else d
        if mult == 1.0:
            detail = d
        b = PB.baskets(s)
        sm = BR.sleeves(p, 3.0 * mult, BD.SMALL, BD.SMALL_COMMOD, 6)
        b["BFs"] = BR.combine([sm["T"]["net"], sm["C"]["net"], sm["BM"]["net"]])
        out.append({k: b[k] for k in NAMES})
    return out[0], out[1], detail


def check(d: dict) -> int:
    reg = pd.read_csv(OUT / "bf1_daily.csv", parse_dates=["date"]).set_index("date")
    reg = reg[reg.index < A]
    for k in NAMES:
        x = d[k].dropna()
        x = x[(x.index >= "2010-01-01") & (x.index < A)]
        if len(x) != len(reg) or not np.allclose(x.to_numpy(), reg[k].to_numpy(), rtol=1e-9, atol=1e-12):
            sys.exit(f"CHECK FAILED for {k}: the look's path does not reproduce the registered 2010-13 days. Nothing "
                     "of 2014-18 was computed.")
    return len(reg)


def look_row(name: str, x: pd.Series, x2: pd.Series) -> dict:
    x, x2 = x.dropna(), x2.dropna()
    x, x2 = x[(x.index >= A) & (x.index < Z)], x2[(x2.index >= A) & (x2.index < Z)]
    r = dict(name=name, **PB.stats(x))
    r["mean_bp"] = round(float(x.mean() * 1e4), 4)
    r["t_2x"] = round(float(x2.mean() / x2.std(ddof=1) * np.sqrt(len(x2))), 2)
    r["sharpe_2x"] = PB.sharpe(x2)
    r["usd_by_year"] = {str(y): round(float(v)) for y, v in (x / x.std(ddof=1) * 1000).groupby(x.index.year).sum().items()}
    return r


def main(dry: bool = False) -> None:
    res_file = OUT / "look_bf1_result.json"
    if res_file.exists():
        sys.exit("look_bf1_result.json exists: the look was taken once.")
    p = BD.panel()
    n_check = None
    if not dry:
        n_check = check(build(p, "2014-01-01")[0])
        print(f"check passed: the six rows equal the registered run on all {n_check} days of 2010-13")
    d1, d2, detail = build(p, "2019-01-01")
    rows = {k: look_row(NAMES[k], d1[k], d2[k]) for k in NAMES}
    bf, ts = rows["BF"], rows["TS"]
    passed = bool(bf["mean_bp"] > 0 and bf["t"] >= 1 and ts["mean_bp"] > 0)

    desc: dict = {}
    for k in ("T", "C", "BM"):
        c = detail[k][0]
        c = c[(c.index >= A) & (c.index < Z)]
        desc[f"sleeve_{k}"] = dict(gross_pct_year=round(float(c["gross"].mean() * 252 * 100), 2),
                                   cost_pct_year=round(float(c["cost"].mean() * 252 * 100), 3),
                                   vol_pct_year=round(float(c["net"].std() * np.sqrt(252) * 100), 2),
                                   sharpe_gross=PB.sharpe(c["gross"]))
    g = detail["T"][1]
    g = g[(g.index >= A) & (g.index < Z)]
    tn = d1["T"][(d1["T"].index >= A) & (d1["T"].index < Z)]
    desc["T_gross_usd_by_sector"] = {a: round(float(b)) for a, b in
                                     (g * 1000.0 / tn.std(ddof=1)).sum().groupby(pd.Series(BD.SECTOR)).sum().items()}
    w = {k: d1[k][(d1[k].index >= A) & (d1[k].index < Z)] for k in ("T", "C", "BM")}
    plain = pd.concat([v / v.std(ddof=1) for v in w.values()], axis=1).mean(axis=1)
    desc["BF_plain_mean"] = dict(sharpe=PB.sharpe(plain),
                                 t=round(float(plain.mean() / plain.std(ddof=1) * np.sqrt(len(plain))), 2))
    desc["sleeve_corr"] = pd.DataFrame(w).corr().round(2).to_dict()

    head = subprocess.run(["git", "rev-parse", "--short", "HEAD"], cwd=HERE, capture_output=True, text=True).stdout.strip()
    res = dict(look="BF1, the lane's own look at 2014-18", rules="PREREG_BF1.md (c02a34b)", module=head, window=WINDOW,
               check_days_2010_13=n_check, passed=passed, rows=list(rows.values()), description=desc)
    if not dry:
        res_file.write_text(json.dumps(res, indent=1))
        with REG.open("a", newline="") as f:
            wr = csv.writer(f)
            for i, r in enumerate(rows.values(), 1):
                wr.writerow([f"BL{i:04d}", "2026-12-03", f"BF1 (c02a34b), look module {head}", r["name"] + " [free data set]",
                             WINDOW, r["days"], r["sharpe"], r["t"], r["t_nw"], r["t_2x"], "", "", r["usd_year"],
                             r["usd_total"], r["dd"], "no", "look, reported"])
    pd.set_option("display.width", 250)
    show = pd.DataFrame(list(rows.values()))[["name", "days", "sharpe", "t", "t_nw", "t_2x", "usd_year", "dd"]]
    show["name"] = show["name"].str.slice(0, 62)
    print(show.to_string(index=False))
    print("LOOK PASSED" if passed else "LOOK FAILED")
    for r in rows.values():
        print(r["name"][:40], r["usd_by_year"])
    print(json.dumps(desc, indent=1))


if __name__ == "__main__":
    main()
