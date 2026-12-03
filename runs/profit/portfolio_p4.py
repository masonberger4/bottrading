"""Profit lane P4: score the pre-registered rows of PREREG_P4.md once; write results/p4_* and append registry.csv.

    python3 runs/profit/portfolio_p4.py

S8 (the VIX futures basis, Simon and Campasano 2014) with its sides, unhedged and late versions, and
B4 = S1 + S2 + S4 + S8 for the trader's view. No confirmatory slot, no look. Statistics are P1's, on daily dollars of
one contract (a flat day is zero). Scored once; do not run again to choose.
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
import portfolio as PF  # noqa: E402
import s1_noise as S1  # noqa: E402
import s2_tsmom as S2  # noqa: E402
import s4_s6 as S46  # noqa: E402
import s8_vixbasis as S8  # noqa: E402

OUT = HERE / "results"
PREREG = "P4 screen (PREREG_COMMIT)"
D88 = "2010-09..2013 + 2019-22"
D88_START = pd.Timestamp("2010-09-01")


def d88(x):
    return x[x.index >= D88_START]


def plain_mix(sleeves: list[pd.Series]) -> pd.Series:
    df = pd.concat(sleeves, axis=1).dropna()
    return (df / df.std(ddof=1)).mean(axis=1)


def trade_table(sim: pd.DataFrame) -> dict:
    tr = S8.trades(sim)
    out = {}
    for name, part in (("short", tr[tr["side"] < 0]), ("long", tr[tr["side"] > 0])):
        if len(part):
            out[name] = {"trades": int(len(part)), "mean $ a trade": round(float(part["net"].mean())),
                         "share of winners": round(float((part["net"] > 0).mean()), 3),
                         "mean days": round(float(part["days"].mean()), 1),
                         "t of the mean": round(float(part["net"].mean() / part["net"].std(ddof=1) * np.sqrt(len(part))), 2),
                         "worst trade $": round(float(part["net"].min())), "best trade $": round(float(part["net"].max()))}
    return out


def main() -> None:
    OUT.mkdir(exist_ok=True)
    s8, s8x = S8.sleeve_s8(), S8.sleeve_s8(cost_mult=2.0)
    sh, lg = S8.sleeve_s8(sides="short"), S8.sleeve_s8(sides="long")
    un, late = S8.sleeve_s8(hedged=False), S8.sleeve_s8(late=1)
    s1, s1x = S1.sleeve(True), S1.sleeve(True, 2.0)
    win = s1.index
    on = lambda x: x.reindex(win).dropna()                        # noqa: E731
    s2, s2x = S2.sleeve_s2(), S2.sleeve_s2(cost_mult=2.0)
    s4, s4x = S46.sleeve_s4(), S46.sleeve_s4(2.0)
    a, ax = d88(s8["net"]), d88(s8x["net"])
    four = [s1["net"], on(s2["net"]), on(s4["net"]), on(s8["net"])]
    fourx = [s1x["net"], on(s2x["net"]), on(s4x["net"]), on(s8x["net"])]
    B4, B4x = PF.combine(four), PF.combine(fourx)

    # the row without its best short and its best long trade (the paper's own check)
    g = d88(s8)
    tr = S8.trades(g)
    trimmed = a.copy()
    for side in (-1, 1):
        part = tr[tr["side"] == side]
        if len(part):
            best = part.loc[part["net"].idxmax()]
            trimmed.loc[best["entry"]:best["exit"]] = 0.0

    rows = [
        PF.row("S8 VIX futures basis, hedged, all days  [LEAD ROW]", a, ax),
        PF.row("S8 on S1's scored days", on(s8["net"]), on(s8x["net"])),
        PF.row("S8 short trades only (hedged)", d88(sh["net"])),
        PF.row("S8 long trades only (hedged)", d88(lg["net"])),
        PF.row("S8 without the hedge", d88(un["net"])),
        PF.row("S8 a day late", d88(late["net"])),
        PF.row("S8 on its own window (2007..2013 + 2019-22)", s8["net"], s8x["net"]),
        PF.row("B4 = S1 + S2 + S4 + S8 equal risk (holds seen sleeves)", B4, B4x),
    ]
    lead = rows[0]
    ea, ez = PF.split(a)
    is_lead = lead["t"] >= 2 and ea.mean() > 0 and ez.mean() > 0 and lead["t_2x"] > 0 and trimmed.mean() > 0
    lead["verdict"] = "LEAD (to the coordinator; not a confirmed result)" if is_lead else "not a lead: closed on these data"
    lead["counted_bar"] = f"t {lead['t']} against {PF.BAR}"
    windows = [D88] * 6 + ["2007..2013 + 2019-22", D88]

    usd_year = lambda x: {str(y): round(float(v)) for y, v in (x / x.std(ddof=1) * 1000).groupby(x.index.year).sum().items()}  # noqa: E731
    raw_year = lambda x: {str(y): round(float(v)) for y, v in x.groupby(x.index.year).sum().items()}  # noqa: E731
    mkt = S2.sleeve_s3()["mkt"]
    allc = pd.concat({"S1": s1["net"], "S2": on(s2["net"]), "S4": on(s4["net"]), "S8": on(s8["net"])}, axis=1).dropna()
    in_paper, after = a[a.index < "2012-01-01"], a[(a.index >= "2012-01-01") & (a.index < "2014-01-01")]
    worst = tr.nsmallest(5, "net")
    extra = {
        "S8 gross (before costs)": PF.stats(g["gross"]),
        "S8 one contract: $ a year net, cost $ a year, daily standard deviation $": [round(float(a.mean() * 252)), round(float(g["cost"].mean() * 252)), round(float(a.std()))],
        "S8 share of days in a trade": round(float((g["q"] != 0).mean()), 3),
        "S8 trades (hedged, D88 window)": trade_table(g),
        "S8 trades without the hedge": trade_table(d88(un)),
        "S8 worst five trades (side, entry, days, $ of one contract)": [[int(r["side"]), str(r["entry"].date()), int(r["days"]), round(float(r["net"]))] for _, r in worst.iterrows()],
        "S8 without its best short and best long trade": PF.stats(trimmed),
        "S8 best 5 days, share of the total": round(float(a.nlargest(5).sum() / a.sum()), 3),
        "S8 worst day, $ of one contract, and in daily standard deviations": [round(float(a.min())), round(float(a.min() / a.std()), 1)],
        "S8 against SPY": PF.alpha_t(a, mkt),
        "S8 without the hedge against SPY": PF.alpha_t(d88(un["net"]), mkt),
        "S8 by year ($ at $1k risk a day)": usd_year(a),
        "S8 by year ($ of one contract)": raw_year(a),
        "S8 2010-09..2011 (inside the paper's sample)": PF.stats(in_paper),
        "S8 2012-13 (after it)": PF.stats(after),
        "S8 own window, trades": trade_table(s8),
        "correlations (S1's scored days)": allc.corr().round(3).to_dict(),
        "plain mix of S1, S2, S4, S8 over all of S1's days (description)": PF.row("plain mix", plain_mix(four)),
        "B4 against SPY": PF.alpha_t(B4, mkt),
        "B4 by year ($ at $1k risk a day)": usd_year(B4),
        "P = S1 + S2 on the same days as B4 (P1's row, for comparison)": PF.row("P", PF.combine(four[:2]).reindex(B4.index)),
        "S1 + S2 + S4 on the same days (for comparison)": PF.row("S1+S2+S4", PF.combine(four[:3]).reindex(B4.index)),
    }
    cols = ["name", "days", "sharpe", "t", "t_nw", "t_2x", "sharpe_2010_13", "sharpe_2019_22", "usd_year", "usd_total", "dd", "verdict"]
    tab = pd.DataFrame(rows).reindex(columns=cols)
    pd.set_option("display.width", 250)
    print(tab.to_string(index=False))
    print(json.dumps(extra, indent=1, default=str))
    tab.to_csv(OUT / "p4_rows.csv", index=False)
    (OUT / "p4_result.json").write_text(json.dumps({"rows": rows, "extra": extra}, indent=1, default=str))
    pd.DataFrame({"S8": a, "S8_short": d88(sh["net"]), "S8_long": d88(lg["net"]), "S8_unhedged": d88(un["net"]),
                  "S8_late": d88(late["net"]), "B4": B4}).to_csv(OUT / "p4_daily.csv")

    reg = HERE / "registry.csv"
    if "PR0027" not in reg.read_text():
        with reg.open("a", newline="") as f:
            w = csv.writer(f)
            for k, (r, wn) in enumerate(zip(rows, windows)):
                w.writerow([f"PR{27 + k:04d}", "2026-12-03", PREREG, r["name"], wn, r["days"], r["sharpe"], r["t"], r["t_nw"],
                            r.get("t_2x", ""), r["sharpe_2010_13"], r["sharpe_2019_22"], r["usd_year"], r["usd_total"], r["dd"],
                            "screen lead row" if k == 0 else "no", r.get("verdict", "reported")])


if __name__ == "__main__":
    main()
