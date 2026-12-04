"""Profit lane X1: score the fifteen pre-registered rows of PREREG_X1.md ONCE and write the registry and result files.

    python3 runs/profit/portfolio_x1.py          # refuses to run again once results/x1_result.json exists
    python3 runs/profit/portfolio_x1.py --again  # reproduces the same rows (never to choose anything)

Every statistic is on daily returns of scored days (the day is the cluster). Dollars: a row is scaled so one day's
standard deviation is $1,000. An exploratory screen on survivor data: no row here is a judged row.
"""
from __future__ import annotations

import csv
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import earn_data as ED  # noqa: E402
import portfolio_e1 as PE  # noqa: E402
import xs_build as XB  # noqa: E402
import xs_data as XD  # noqa: E402

OUT = HERE / "results"
REG = HERE / "registry.csv"
WINDOW = "2010..2013 + 2019-22"
BIG, MID = XB.BIG_ADV, XB.MID_ADV


def pos_each(r: dict) -> bool:
    return bool(r["mean_2010_13_bp"] > 0 and r["mean_2019_22_bp"] > 0)


def describe(x: XB.Row, group: XB.Row | None = None) -> dict:
    tr = float(x.turn.sum())
    d = dict(names_per_leg=round(x.names, 1), dropped_by_guard=int(x.dropped),
             traded_per_day_pct_of_a_leg=round(float(x.turn.mean()) * 100, 1),
             gross_bp_day=round(float(x.gross.mean()) * 1e4, 3),
             cost_bp_day=round(float(x.cost.mean()) * 1e4, 3),
             breakeven_bp_side=round(float(x.gross.sum()) / tr * 1e4, 2) if tr > 0 else None)
    if group is not None:
        g = group.long
        for k, leg in (("long_minus_group", x.long - g), ("group_minus_short", g - x.short)):
            sd = leg.std(ddof=1)
            d[k + "_ann_pct"] = round(float(leg.mean() * 252 * 100), 2)
            d[k + "_t"] = round(float(leg.mean() / sd * np.sqrt(len(leg))), 2) if sd > 0 else None
    return d


def main():
    res_file = OUT / "x1_result.json"
    if res_file.exists() and "--again" not in sys.argv:
        sys.exit("x1 has been scored; see results/x1_result.json (PREREG_X1: scored once)")
    m = XB.market(XD.panel(), XD.sectors(), ED.calendar())
    x5 = XB.reversal_signal(m, 5)
    R = {}
    R["w_big"] = XB.reversal(m, x5, 5, BIG, np.inf)
    R["w_big_hold"] = XB.reversal(m, x5, 5, BIG, np.inf, hold_rule=True)
    R["w_mid"] = XB.reversal(m, x5, 5, MID, BIG)
    R["w_mid_hold"] = XB.reversal(m, x5, 5, MID, BIG, hold_rule=True)
    R["w_big_nog"] = XB.reversal(m, x5, 5, BIG, np.inf, guard=False)
    R["w_big_grp"] = XB.reversal(m, x5, 5, BIG, np.inf, whole_group=True)
    R["w_mid_grp"] = XB.reversal(m, x5, 5, MID, BIG, whole_group=True)
    del x5
    x21 = XB.reversal_signal(m, 21)
    R["m_big"] = XB.reversal(m, x21, 21, BIG, np.inf)
    R["m_big_grp"] = XB.reversal(m, x21, 21, BIG, np.inf, whole_group=True)
    del x21
    xp = XB.reversal_signal(m, 5, plain=True)
    R["plain"] = XB.reversal(m, xp, 5, BIG, np.inf)
    del xp
    R["sm"] = XB.season_month(m)
    R["sm_nog"] = XB.season_month(m, guard=False)
    R["sm_grp"] = XB.season_month(m, whole_group=True)
    R["wd"] = XB.season_weekday(m)
    R["wd_nog"] = XB.season_weekday(m, guard=False)
    R["wd_grp"] = XB.season_weekday(m, whole_group=True)
    R["on"] = XB.overnight(m)
    R["on_nog"] = XB.overnight(m, guard=False)
    R["on_grp"] = XB.overnight(m, whole_group=True)

    def unit(x: pd.Series) -> float:
        return float(x.std(ddof=1))

    sl = [R["w_big_hold"], R["m_big"], R["sm"]]
    basket = sum(s.net() / unit(s.net()) for s in sl)
    basket2 = sum(s.net(2.0) / unit(s.net()) for s in sl)
    spec = [
        ("XS0001", "X1 week reversal, BIG, sector-relative ex earnings days, losers minus winners, no costs  [REVERSAL LEAD ROW]", R["w_big"].gross, None),
        ("XS0002", "X1 week reversal, BIG, after costs", R["w_big"].net(), R["w_big"].net(2.0)),
        ("XS0003", "X1 week reversal, BIG, with the hold rule, after costs", R["w_big_hold"].net(), R["w_big_hold"].net(2.0)),
        ("XS0004", "X1 week reversal, MID, no costs", R["w_mid"].gross, None),
        ("XS0005", "X1 week reversal, MID, with the hold rule, after costs", R["w_mid_hold"].net(), R["w_mid_hold"].net(2.0)),
        ("XS0006", "X1 month reversal, BIG, no costs", R["m_big"].gross, None),
        ("XS0007", "X1 month reversal, BIG, after costs", R["m_big"].net(), R["m_big"].net(2.0)),
        ("XS0008", "X1 plain week reversal, BIG, no costs (control)", R["plain"].gross, None),
        ("XS0009", "X1 same-calendar-month seasonality, LIQ, top minus bottom fifth, no costs  [SEASONALITY LEAD ROW]", R["sm"].gross, None),
        ("XS0010", "X1 same-calendar-month seasonality, LIQ, after costs", R["sm"].net(), R["sm"].net(2.0)),
        ("XS0011", "X1 same-weekday seasonality, BIG, top minus bottom fifth, no costs", R["wd"].gross, None),
        ("XS0012", "X1 same-weekday seasonality, BIG, after costs", R["wd"].net(), R["wd"].net(2.0)),
        ("XS0013", "X1 overnight persistence, BIG, top minus bottom fifth, overnight only, no costs", R["on"].gross, None),
        ("XS0014", "X1 overnight persistence, BIG, after costs", R["on"].net(), R["on"].net(2.0)),
        ("XS0015", "X1 basket: rows 3 + 7 + 10 at equal risk (after costs)", basket, basket2),
    ]
    rows, daily = [], {}
    for rid, name, x, x2 in spec:
        r, xs = PE.row(name, x, x2)
        r["id"] = rid
        rows.append(r)
        daily[rid] = xs
    by = {r["id"]: r for r in rows}
    rev_lead = bool(by["XS0001"]["t"] >= 2 and pos_each(by["XS0001"]) and pos_each(by["XS0003"]))
    sea_lead = bool(by["XS0009"]["t"] >= 2 and pos_each(by["XS0009"]) and pos_each(by["XS0010"]))
    wd_lead = bool(by["XS0012"]["t"] >= 2 and pos_each(by["XS0012"]))
    on_lead = bool(by["XS0014"]["t"] >= 2 and pos_each(by["XS0014"]))
    bk_lead = bool(by["XS0015"]["t"] >= 2 and pos_each(by["XS0015"]))
    for rid, lead in (("XS0001", rev_lead), ("XS0009", sea_lead), ("XS0012", wd_lead), ("XS0014", on_lead),
                      ("XS0015", bk_lead)):
        by[rid]["verdict"] = "LEAD (screen only)" if lead else "not a lead: closed on these data"
    for r in rows:
        r.setdefault("verdict", "reported")

    def short(x: pd.Series) -> dict:
        r, _ = PE.row("", x)
        return {k: r[k] for k in ("sharpe", "t", "t_nw", "sharpe_2010_13", "sharpe_2019_22")}

    cor = pd.DataFrame({"XS0003": daily["XS0003"], "XS0007": daily["XS0007"], "XS0010": daily["XS0010"]}).corr()
    desc = {
        "scored_days": int(len(daily["XS0001"])), "symbols": int(len(m.syms)),
        "equity_with_sector": int((m.equity & (m.sector >= 0)).sum()),
        "names_in_group_first_days": {str(m.days[b0].date()): {"BIG": int(m.group(b0, BIG).sum()),
                                                               "MID": int(m.group(b0, MID, BIG).sum())}
                                      for b0, _ in m.blocks},
        "rows": {
            "XS0001": describe(R["w_big"], R["w_big_grp"]), "XS0003": describe(R["w_big_hold"], R["w_big_grp"]),
            "XS0004": describe(R["w_mid"], R["w_mid_grp"]), "XS0005": describe(R["w_mid_hold"], R["w_mid_grp"]),
            "XS0006": describe(R["m_big"], R["m_big_grp"]), "XS0008": describe(R["plain"]),
            "XS0009": describe(R["sm"], R["sm_grp"]), "XS0011": describe(R["wd"], R["wd_grp"]),
            "XS0013": describe(R["on"], R["on_grp"]),
        },
        "without_guard": {"XS0001": short(R["w_big_nog"].gross), "XS0009": short(R["sm_nog"].gross),
                          "XS0011": short(R["wd_nog"].gross), "XS0013": short(R["on_nog"].gross)},
        "corr_rows_3_7_10": {a: {b: round(float(cor.loc[a, b]), 3) for b in cor.columns} for a in cor.index},
        "bar": PE.BAR, "reversal_lead": rev_lead, "seasonality_lead": sea_lead, "weekday_lead": wd_lead,
        "overnight_lead": on_lead, "basket_lead": bk_lead,
    }
    OUT.mkdir(exist_ok=True)
    res_file.write_text(json.dumps({"rows": rows, "description": desc}, indent=1))
    pd.DataFrame(daily).to_csv(OUT / "x1_daily.csv", float_format="%.8f")
    cols = ["id", "name", "days", "sharpe", "t", "t_nw", "t_2x", "sharpe_2010_13", "sharpe_2019_22", "usd_year",
            "usd_total", "dd", "ann_ret_pct", "ann_vol_pct", "verdict"]
    pd.DataFrame(rows).reindex(columns=cols).to_csv(OUT / "x1_rows.csv", index=False)
    if "--again" not in sys.argv:
        import subprocess
        sha = subprocess.run(["git", "log", "-1", "--format=%h", "--", str(HERE / "PREREG_X1.md")],
                             capture_output=True, text=True, cwd=HERE).stdout.strip()
        lead_rows = {"XS0001": "screen lead row", "XS0009": "screen lead row"}
        with REG.open("a", newline="") as f:
            w = csv.writer(f)
            for r in rows:
                w.writerow([r["id"], pd.Timestamp.now(tz="UTC").date().isoformat(), f"X1 screen ({sha})", r["name"], WINDOW,
                            r["days"], r["sharpe"], r["t"], r["t_nw"], r.get("t_2x", ""), r["sharpe_2010_13"],
                            r["sharpe_2019_22"], r["usd_year"], r["usd_total"], r["dd"],
                            lead_rows.get(r["id"], "no"), r["verdict"]])
    pd.set_option("display.width", 250)
    pd.set_option("display.max_colwidth", 70)
    print(pd.DataFrame(rows).reindex(columns=cols).to_string(index=False))
    print(json.dumps(desc, indent=1))


if __name__ == "__main__":
    main()
