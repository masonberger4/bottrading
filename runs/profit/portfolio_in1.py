"""Profit lane IN1: score the eight pre-registered rows of PREREG_IN1.md ONCE and write the registry and result files.

    python3 runs/profit/portfolio_in1.py --dry    # plumbing test on RANDOM returns: no real return is read or printed
    python3 runs/profit/portfolio_in1.py          # refuses to run again once results/in1_result.json exists
    python3 runs/profit/portfolio_in1.py --again  # reproduces the same rows (never to choose anything)

Every statistic is on daily returns of CHOOSE days (the day is the cluster). Dollars: a row is scaled so one day's
standard deviation is $1,000. An exploratory screen on survivor data: no row here is a judged claim.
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
import earn_event as EE  # noqa: E402
import insider_event as IE  # noqa: E402
from portfolio_e1 import START, BAR, WINDOW, month_t, row, stats  # noqa: E402

OUT = HERE / "results"
REG = HERE / "registry.csv"


def randomize(m: EE.Market, seed: int = 1) -> None:
    """Dry run: overwrite every return and adjusted price with seeded noise. Bars present and traded value stay real."""
    rng = np.random.default_rng(seed)
    shape = m.ret.shape
    m.ret = np.where(m.has, rng.normal(0.0, 0.02, shape), 0.0)
    m.ret_open = np.where(m.has, rng.normal(0.0, 0.015, shape), 0.0)
    m.adj = np.cumprod(1.0 + m.ret, axis=0)


def main():
    dry = any(a.startswith("--dry") for a in sys.argv)
    res_file = OUT / "in1_result.json"
    if res_file.exists() and not dry and "--again" not in sys.argv:
        sys.exit("in1 has been scored; see results/in1_result.json (PREREG_IN1: scored once)")
    m = EE.market()
    if dry:
        randomize(m, int(([a.split("=")[1] for a in sys.argv if a.startswith("--dry=")] or [1])[0]))
    st = IE.streams(m)
    tr = IE.tiers(m)
    ev, ctl, n_elig = {}, {}, {}
    for k in ("ALL", "CLUSTER", "OPP"):
        e = IE.eligible(st[k], m)
        e = e[m.days[e["d0"].to_numpy() + 1] >= START].reset_index(drop=True)
        n_elig[k] = len(e)
        ev[k], ctl[k] = IE.controls(e, st["ALL_RAW"], m, tr)

    def grp(df, g):
        return df[df["group"] == g]

    sm, cs = {k: grp(v, "SMALL") for k, v in ev.items()}, {k: grp(v, "SMALL") for k, v in ctl.items()}
    L = {
        "all63": EE.leg(sm["ALL"], m, 1, 63), "all63_ctl": EE.leg(cs["ALL"], m, 1, 63),
        "all63_nf": EE.leg(sm["ALL"], m, 1, 63, use_filter=False), "all63_ctl_nf": EE.leg(cs["ALL"], m, 1, 63, use_filter=False),
        "cl63": EE.leg(sm["CLUSTER"], m, 1, 63), "cl63_ctl": EE.leg(cs["CLUSTER"], m, 1, 63),
        "opp63": EE.leg(sm["OPP"], m, 1, 63), "opp63_ctl": EE.leg(cs["OPP"], m, 1, 63),
        "all126": EE.leg(sm["ALL"], m, 1, 126),
        "all21": EE.leg(sm["ALL"], m, 1, 21), "all21_ctl": EE.leg(cs["ALL"], m, 1, 21),
        "big63": EE.leg(grp(ev["ALL"], "BIG"), m, 1, 63), "big63_ctl": EE.leg(grp(ctl["ALL"], "BIG"), m, 1, 63),
    }
    H = EE.hedged
    spec = [
        ("IN0001", "IN1 insider buys, SMALL, all, 63 days, minus matched survivors, no costs  [LEAD ROW]", EE.spread(L["all63"], L["all63_ctl"], m), None),
        ("IN0002", "IN1 insider buys, SMALL, all, 63 days, hedged with IWM, after costs  [TRADABLE FORM]", H(L["all63"], m, "IWM"), H(L["all63"], m, "IWM", 2.0)),
        ("IN0003", "IN1 insider buys, SMALL, cluster of 3+, 63 days, minus matched survivors, no costs", EE.spread(L["cl63"], L["cl63_ctl"], m), None),
        ("IN0004", "IN1 insider buys, SMALL, cluster of 3+, 63 days, hedged with IWM, after costs", H(L["cl63"], m, "IWM"), H(L["cl63"], m, "IWM", 2.0)),
        ("IN0005", "IN1 insider buys, SMALL, opportunistic, 63 days, minus matched survivors, no costs", EE.spread(L["opp63"], L["opp63_ctl"], m), None),
        ("IN0006", "IN1 insider buys, SMALL, all, 126 days, hedged with IWM, after costs", H(L["all126"], m, "IWM"), H(L["all126"], m, "IWM", 2.0)),
        ("IN0007", "IN1 insider buys, SMALL, all, 21 days, minus matched survivors, no costs", EE.spread(L["all21"], L["all21_ctl"], m), None),
        ("IN0008", "IN1 insider buys, BIG, all, 63 days, minus matched survivors, no costs", EE.spread(L["big63"], L["big63_ctl"], m), None),
    ]
    rows, daily = [], {}
    for rid, name, x, x2 in spec:
        r, xs = row(name + " [survivors only]", x, x2)
        r["id"] = rid
        if x2 is not None:
            r["mean_2x_bp"] = round(float(x2[x2.index >= START].mean() * 1e4), 3)
        rows.append(r)
        daily[rid] = xs
    r1, r2 = rows[0], rows[1]
    lead = bool(r1["t"] >= 2 and r1["mean_2010_13_bp"] > 0 and r1["mean_2019_22_bp"] > 0
                and r2["mean_2010_13_bp"] > 0 and r2["mean_2019_22_bp"] > 0 and r2["mean_2x_bp"] > 0)
    rows[0]["verdict"] = "LEAD (screen only)" if lead else "not a lead: family closed on free data"
    for r in rows:
        r.setdefault("verdict", "reported")

    ch = m.choose
    iwm = m.ret[:, m.col("IWM")]

    def leg_desc(lg: EE.Leg) -> dict:
        inn = np.isfinite(lg.ret) & ch & (m.days >= START)
        ex = (lg.ret - iwm)[inn]
        return dict(positions=lg.n_pos, filtered=lg.n_filtered, days_in=int(inn.sum()),
                    avg_names=round(float(lg.count[inn].mean()), 1) if inn.any() else 0,
                    vs_iwm_ann_pct=round(float(ex.mean() * 252 * 100), 2) if inn.any() else None,
                    vs_iwm_t=round(float(ex.mean() / ex.std(ddof=1) * np.sqrt(len(ex))), 2) if inn.sum() > 2 else None,
                    cost_ann_pct=round(float(lg.cost[inn].mean() * 252 * 100), 2) if inn.any() else None,
                    largest_position_day_pct=round(lg.big_day * 100, 1),
                    event_abnormal=month_t(lg.ev_ret - lg.ev_iwm, lg.ev_d0, m.days))

    def unhedged(lg: EE.Leg) -> dict:
        x = pd.Series(np.where(np.isfinite(lg.ret), lg.ret - lg.cost, 0.0)[ch], index=m.days[ch])
        return stats(x[x.index >= START])

    r1_nf, _ = row("row 1 without the bad-tick filter", EE.spread(L["all63_nf"], L["all63_ctl_nf"], m))
    by_year = {k: {str(y): int(v) for y, v in pd.Series(m.days[e["d0"].to_numpy()].year).value_counts().sort_index().items()}
               for k, e in sm.items()}
    desc = {
        "filings": st["counts"],
        "event_days_thinned": {k: int(len(st[k])) for k in ("ALL", "CLUSTER", "OPP")},
        "eligible_in_window": n_elig, "with_controls": {k: int(len(v)) for k, v in ev.items()},
        "small_events_by_year": by_year,
        "big_events": int(len(grp(ev["ALL"], "BIG"))),
        "legs": {k: leg_desc(v) for k, v in L.items()},
        "long_leg_unhedged_after_costs": {"all63": unhedged(L["all63"]), "all126": unhedged(L["all126"])},
        "row1_without_filter": {k: r1_nf[k] for k in ("sharpe", "t", "t_nw", "sharpe_2010_13", "sharpe_2019_22")},
        "bar": BAR, "lead": lead,
    }
    p1 = OUT / "p1_daily.csv"
    if p1.exists() and not dry:
        p = pd.read_csv(p1, index_col=0, parse_dates=True)["P"]
        j = pd.concat([daily["IN0002"], p], axis=1, join="inner").dropna()
        desc["corr_row2_with_P"] = round(float(j.corr().iloc[0, 1]), 3)
        desc["corr_days"] = int(len(j))
    cols = ["id", "name", "days", "sharpe", "t", "t_nw", "t_2x", "sharpe_2010_13", "sharpe_2019_22", "usd_year",
            "usd_total", "dd", "ann_ret_pct", "ann_vol_pct", "verdict"]
    pd.set_option("display.width", 250)
    if dry:
        print("DRY RUN ON RANDOM RETURNS: the numbers below are noise; only the counts are real")
        print(pd.DataFrame(rows).reindex(columns=cols).to_string(index=False))
        for k in ("filings", "event_days_thinned", "eligible_in_window", "with_controls", "small_events_by_year", "big_events"):
            print(k, json.dumps(desc[k]))
        print({k: (v["positions"], v["filtered"], v["days_in"], v["avg_names"], v["cost_ann_pct"]) for k, v in desc["legs"].items()})
        return
    OUT.mkdir(exist_ok=True)
    res_file.write_text(json.dumps({"rows": rows, "description": desc}, indent=1))
    pd.DataFrame(daily).to_csv(OUT / "in1_daily.csv", float_format="%.8f")
    pd.DataFrame(rows).reindex(columns=cols).to_csv(OUT / "in1_rows.csv", index=False)
    if "--again" not in sys.argv:
        sha = subprocess.run(["git", "log", "-1", "--format=%h", "--", str(HERE / "PREREG_IN1.md")],
                             capture_output=True, text=True, cwd=HERE).stdout.strip()
        with REG.open("a", newline="") as f:
            w = csv.writer(f)
            for r in rows:
                w.writerow([r["id"], pd.Timestamp.now(tz="UTC").date().isoformat(), f"IN1 screen ({sha})", r["name"], WINDOW,
                            r["days"], r["sharpe"], r["t"], r["t_nw"], r.get("t_2x", ""), r["sharpe_2010_13"],
                            r["sharpe_2019_22"], r["usd_year"], r["usd_total"], r["dd"],
                            "screen lead row" if r["id"] == "IN0001" else "no", r["verdict"]])
    print(pd.DataFrame(rows).reindex(columns=cols).to_string(index=False))
    print(json.dumps(desc, indent=1))


if __name__ == "__main__":
    main()
