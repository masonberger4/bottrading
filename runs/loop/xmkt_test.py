"""Improvement loop, cross-market check (design log D48): score the pre-registered rows of a cross-market batch.

    python3 runs/loop/xmkt_test.py --control runs/loop/batches/c26_xmkt.json   # power only: standard errors, no mean, no sign
    python3 runs/loop/xmkt_test.py runs/loop/batches/c26_xmkt.json             # scores; the batch must be committed as it stands

Nothing here reads or writes the ledger (D48): the rows test one retired idea on other markets, cannot become a candidate
and do not choose anything on ES / NQ / YM 2019-22. Every scored row is listed in the result file.
Statistics: mean net R per trade (each trade risks the same $1k); t with every market's trades on one calendar date as one
cluster; `p_flip` = share of 5,000 runs in which flipping the sign of each date's net R (one coin per date for all markets)
gives a total at least as large as the real one.
"""
from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import xmkt as X  # noqa: E402
import xmkt_data as XD  # noqa: E402

HERE = Path(__file__).resolve().parent
PERIOD = ("2016-01-01", "2022-12-31")
N_PERM, SEED = 5000, 26


def load(folder: Path = X.OUT, syms=None, period=PERIOD) -> pd.DataFrame:
    """Rows of a cross-market table. Default = the D48 table; a batch may name another folder, market list and period (D58)."""
    ev = pd.concat([pd.read_parquet(folder / f"events_{s}.parquet") for s in (syms or XD.SYMS) if (folder / f"events_{s}.parquet").exists()],
                   ignore_index=True)
    ev = ev[(ev["date"] >= period[0]) & (ev["date"] <= period[1])].copy()
    assert not ev["sym"].isin(X.FUT).any() and ev["date"].max() <= pd.Timestamp(period[1])
    if "r" in ev.columns:
        ev["net"] = ev["r"] - ev["cost"]
    ev["year"] = ev["date"].dt.year
    ev["cdate"] = ev["ts"].dt.tz_localize(None).dt.normalize()          # calendar date of the entry (02:00-15:30 New York)
    return ev


def with_outcome(ev: pd.DataFrame, outcome: str, cost: str) -> pd.DataFrame:
    """The table with `r`, `cost` and `net` taken from the named outcome and cost columns (D58: tables with several exits)."""
    if outcome == "r" and cost == "cost":
        return ev
    ev = ev.copy()
    ev["r"], ev["cost"] = ev[outcome], ev[cost]
    ev["net"] = ev["r"] - ev["cost"]
    return ev


def stat(x: pd.Series, dates) -> tuple[float, float, int]:
    """(mean, date-clustered standard error, dates)."""
    n = len(x)
    if not n:
        return 0.0, 0.0, 0
    m = float(x.mean())
    g = x.groupby(np.asarray(dates))
    infl = (g.sum() - m * g.count()) / n
    return m, float(np.sqrt((infl ** 2).sum())), int(len(infl))


def score(ev: pd.DataFrame, query: str, rng, split_year: int = 2018) -> dict:
    sel = ev.query(query)
    real = sel[sel["ctrl"] == 0]
    mirror = ev[ev["ctrl"] == 1].set_index(["sym", "zid"])["net"]            # the mirror of each real trade, by its id (a query on
    key = pd.MultiIndex.from_frame(real[["sym", "zid"]])                    # `dir` must not pick the mirrors of the other side)
    ctrl = pd.DataFrame({"net": mirror.reindex(key).to_numpy()})
    m, se, nd = stat(real["net"], real["cdate"].values)
    dm, dse, _ = stat(pd.Series(real["net"].to_numpy() - ctrl["net"].to_numpy()), real["cdate"].values)
    day = real.groupby("cdate")["net"].sum().sort_index()
    cum = day.cumsum()
    flips = rng.choice([-1.0, 1.0], size=(N_PERM, len(day)))
    by = lambda col: {str(k): round(float(v), 4) for k, v in real.groupby(col)["net"].mean().items()}   # noqa: E731
    early, late = real[real["year"] <= split_year]["net"], real[real["year"] > split_year]["net"]
    bm = real.groupby("sym")["net"].mean()
    return dict(trades=len(real), dates=nd, r_net=round(m, 4), t=round(m / se, 2) if se else 0.0, se=round(se, 4),
                r_gross=round(float(real["r"].mean()), 4) if len(real) else 0.0,
                r_2x=round(float((real["net"] - real["cost"]).mean()), 4) if len(real) else 0.0,
                r_mirror=round(float(ctrl["net"].mean()), 4) if len(ctrl) else 0.0, t_vs_mirror=round(dm / dse, 2) if dse else 0.0,
                p_flip=round(float(((flips @ day.to_numpy()) >= day.sum()).mean()), 4),
                r_2016_18=round(float(early.mean()), 4) if len(early) else None, r_2019_22=round(float(late.mean()), 4) if len(late) else None,
                mkts_pos=f"{int((bm > 0).sum())}/{len(bm)}", r_mkt_equal=round(float(bm.mean()), 4) if len(bm) else 0.0,
                groups_pos=f"{int((real.groupby('group')['net'].mean() > 0).sum())}/{real['group'].nunique()}",
                yrs_pos=f"{int((real.groupby('year')['net'].mean() > 0).sum())}/{real['year'].nunique()}",
                usd_1k=round(float(day.sum() * 1000)), dd_1k=round(float((cum - cum.cummax().clip(lower=0)).min() * 1000)) if len(cum) else 0,
                win_share=round(float((real["net"] > 0).mean()), 3) if len(real) else 0.0,
                by_market=by("sym"), by_group=by("group"), by_year=by("year"))


def verdict(p: dict, rule: dict) -> tuple[str, list[str]]:
    mk, gp = (int(v) for v in p["mkts_pos"].split("/")), (int(v) for v in p["groups_pos"].split("/"))
    mk, gp = list(mk), list(gp)
    checks = {
        f"net R above zero with t at least {rule['t_min']}": p["r_net"] > 0 and p["t"] >= rule["t_min"],
        f"beats the mirrored trade at t {rule['t_mirror_min']}": p["t_vs_mirror"] >= rule["t_mirror_min"],
        "positive in the early and in the late years": (p["r_2016_18"] or 0) > 0 and (p["r_2019_22"] or 0) > 0,
        f"positive on at least {rule['mkts_min']} markets and {rule['groups_min']} groups": mk[0] >= rule["mkts_min"] and gp[0] >= rule["groups_min"],
        "positive at twice the costs": p["r_2x"] > 0,
    }
    lines = [f"{'MET' if ok else 'NOT MET'}: {k}" for k, ok in checks.items()]
    if all(checks.values()):
        return "holds", lines
    if p["r_net"] <= 0 or p["t"] < rule["t_fail_below"]:
        return "does not hold", lines
    return "inconclusive (treated as not holding: no look follows)", lines


def committed(path: str) -> bool:
    out = subprocess.run(["git", "status", "--porcelain", "--", path], capture_output=True, text=True, cwd=HERE.parents[1]).stdout
    tracked = subprocess.run(["git", "ls-files", "--", path], capture_output=True, text=True, cwd=HERE.parents[1]).stdout
    return bool(tracked.strip()) and not out.strip()


def main(argv: list[str]) -> None:
    control = "--control" in argv
    path = [a for a in argv if not a.startswith("--")][0]
    batch = json.loads(Path(path).read_text())
    period = tuple(batch.get("period", PERIOD))
    ev0 = load(X.OUT.parent / batch["folder"] if batch.get("folder") else X.OUT, batch.get("markets"), period)
    split = int(batch.get("split_year", 2018))               # the two halves of rule 3; keys r_2016_18 / r_2019_22 = early / late
    pick = lambda row: with_outcome(ev0, row.get("outcome", "r"), row.get("cost", "cost"))   # noqa: E731
    rng = np.random.default_rng(SEED)
    if control:
        for row in batch["rows"]:
            ev = pick(row)
            sel = ev.query(row["query"])
            real = sel[sel["ctrl"] == 0]
            _, se, nd = stat(real["net"], real["cdate"].values)
            print(f"{row['name']}: trades {len(real)}, dates {nd}, markets {real['sym'].nunique()}, standard error {se:.4f} R, "
                  f"smallest edge that reaches t {batch['rule']['t_min']}: {batch['rule']['t_min'] * se:+.3f} R")
        return
    if not committed(path):
        sys.exit("the batch file is not committed exactly as it stands: commit and push it before scoring (pre-registration)")
    res = {"batch": Path(path).name, "period": period, "split_year": split, "markets": sorted(ev0["sym"].unique()), "rows": []}
    for row in batch["rows"]:
        r = score(pick(row), row["query"], rng, split)
        res["rows"].append({"name": row["name"], "role": row["role"], "query": row["query"], "outcome": row.get("outcome", "r"), **r})
        print(f"{row['role']:9s} {row['name'][:58]:58s} n {r['trades']:6d} R {r['r_net']:+.3f} t {r['t']:+.2f} mirror t {r['t_vs_mirror']:+.2f} "
              f"early {r['r_2016_18']} late {r['r_2019_22']} mk {r['mkts_pos']} gr {r['groups_pos']} yr {r['yrs_pos']} 2x {r['r_2x']:+.3f} "
              f"p {r['p_flip']} ${r['usd_1k']:,} dd ${r['dd_1k']:,}", flush=True)
    prim = next(r for r in res["rows"] if r["role"] == "primary")
    res["verdict"], res["checks"] = verdict(prim, batch["rule"])
    print("VERDICT:", res["verdict"])
    print("\n".join(res["checks"]))
    out = HERE / "results" / (Path(path).stem + "_result.json")
    out.write_text(json.dumps(res, indent=1))
    print("wrote", out)


if __name__ == "__main__":
    main(sys.argv[1:])
