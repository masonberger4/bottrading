"""Profit lane P7: score the pre-registered rows of PREREG_P7.md once; write results/p7_* and append registry.csv.

    python3 runs/profit/portfolio_p7.py

S10 (index-option selling through Cboe's benchmark indexes, stock exposure hedged), the put overlay, the VIX
term-structure timing row and B6 for the trader's view. No confirmatory slot, no look. Statistics are P1's.
Scored once; do not run again to choose.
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
import cboe_idx as CI  # noqa: E402
import portfolio as PF  # noqa: E402
import s1_noise as S1  # noqa: E402
import s2_tsmom as S2  # noqa: E402
import s4_s6 as S46  # noqa: E402
import s10_optidx as S10  # noqa: E402

OUT = HERE / "results"
PREREG = "P7 options screen (1303e79; filed as P6)"
D88 = "2010-09..2013 + 2019-22"
D88_START = pd.Timestamp("2010-09-01")
CRISES = {"2007-10..2009-03": ("2007-10-09", "2009-03-31"), "2020-02-19..2020-04": ("2020-02-19", "2020-04-30")}


def d88(x):
    return x[x.index >= D88_START]


def tail(x: pd.Series) -> dict:
    """Tail figures of a daily return series: percent of the notional, and dollars at $1k of daily risk."""
    x = x.dropna()
    k = 1000.0 / x.std(ddof=1)
    m = x.groupby(x.index.to_period("M")).sum()
    eq = x.cumsum()
    dd = eq - eq.cummax().clip(lower=0)
    out = {
        "worst day": [str(x.idxmin().date()), round(float(x.min() * 100), 2), round(float(x.min() * k))],
        "worst 5 days": [[str(d.date()), round(float(v * 100), 2)] for d, v in x.nsmallest(5).items()],
        "worst month": [str(m.idxmin()), round(float(m.min() * 100), 2), round(float(m.min() * k))],
        "best day": [str(x.idxmax().date()), round(float(x.max() * 100), 2)],
        "skewness": round(float(x.skew()), 2),
        "deepest drawdown: pct of notional, $ at $1k a day, trough": [round(float(dd.min() * 100), 2), round(float(dd.min() * k)),
                                                                     str(dd.idxmin().date())],
    }
    for name, (a, z) in CRISES.items():
        seg = x[(x.index >= a) & (x.index <= z)]
        if len(seg) > 20:
            e = seg.cumsum()
            d = e - e.cummax().clip(lower=0)
            out[f"{name}: sum pct, drawdown pct, drawdown $"] = [round(float(seg.sum() * 100), 2), round(float(d.min() * 100), 2),
                                                                round(float(d.min() * k))]
    return out


def main() -> None:
    OUT.mkdir(exist_ok=True)
    names = ["PUTY", "PUT", "WPUT", "BXMD", "CNDR", "BFLY"]
    H = {n: S10.sleeve_h(n) for n in names}
    H2 = {n: S10.sleeve_h(n, 2.0) for n in names}
    lead, lead2 = H["PUTY"]["net"], H2["PUTY"]["net"]
    un = S10.sleeve_h("PUTY", hedge=False)["net"].reindex(lead.index)
    ov, ov2 = S10.sleeve_overlay()["net"], S10.sleeve_overlay(2.0)["net"]
    tm, tm2 = d88(S10.sleeve_timed("PUT")), d88(S10.sleeve_timed("PUT", 2.0))
    hput_same = H["PUT"]["net"].reindex(tm.index)

    s1, s1x = S1.sleeve(True), S1.sleeve(True, 2.0)
    win = s1.index
    on = lambda x: x.reindex(win).dropna()                        # noqa: E731
    s2, s2x = S2.sleeve_s2(), S2.sleeve_s2(cost_mult=2.0)
    s4, s4x = S46.sleeve_s4(), S46.sleeve_s4(2.0)
    four = [s1["net"], on(s2["net"]), on(s4["net"]), on(lead)]
    fourx = [s1x["net"], on(s2x["net"]), on(s4x["net"]), on(lead2)]
    B6, B6x = PF.combine(four), PF.combine(fourx)
    P = PF.combine(four[:2])

    rows = [
        PF.row("S10 hedged PUTY (2% OTM put selling), own window  [LEAD ROW]", lead, lead2),
        PF.row("S10 hedged PUTY, D88 window", d88(lead), d88(lead2)),
        PF.row("S10 hedged PUT (at the money), 2007-07..2013 + 2019-22", H["PUT"]["net"], H2["PUT"]["net"]),
        PF.row("S10 hedged WPUT (weekly), 2006-08..2013 + 2019-22", H["WPUT"]["net"], H2["WPUT"]["net"]),
        PF.row("S10 hedged BXMD (30-delta call selling), own window", H["BXMD"]["net"], H2["BXMD"]["net"]),
        PF.row("S10 hedged CNDR (iron condor), own window", H["CNDR"]["net"], H2["CNDR"]["net"]),
        PF.row("S10 hedged BFLY (iron butterfly), own window", H["BFLY"]["net"], H2["BFLY"]["net"]),
        PF.row("Put overlay: PPUT minus SPY (5% protective put), own window", ov, ov2),
        PF.row("Timed: hedged PUT only after VIX < 3-month VIX, D88 window", tm["net"], tm2["net"]),
        PF.row("Unhedged PUTY in excess of bills, own window", un),
        PF.row("B6 = S1 + S2 + S4 + hedged PUTY equal risk (holds seen sleeves)", B6, B6x),
    ]
    windows = ["1993-08..2013 + 2019-22", D88, "2007-07..2013 + 2019-22", "2006-08..2013 + 2019-22"] + \
              ["1993-08..2013 + 2019-22"] * 3 + ["1993-02..2013 + 2019-22", D88, "1993-08..2013 + 2019-22", D88]

    # the lead rule
    p1, p2, p3 = lead[lead.index < D88_START], lead[(lead.index >= D88_START) & (lead.index < PF.EARLY_END)], \
        lead[lead.index >= PF.LATE_START]
    L = rows[0]
    is_lead = L["t"] >= 2 and p1.mean() > 0 and p2.mean() > 0 and p3.mean() > 0 and L["t_2x"] > 0
    L["verdict"] = "LEAD (to the coordinator; not a confirmed result)" if is_lead else "not a lead: closed"
    L["counted_bar"] = f"t {L['t']} against {PF.BAR}"

    # the timing rule
    hg, w = tm["h_gross"], tm["w"]
    con, back = hg[w == 1], hg[w == 0]
    welch = float((con.mean() - back.mean()) / np.sqrt(con.var(ddof=1) / len(con) + back.var(ddof=1) / len(back)))
    ta, tz = PF.split(tm["net"])
    ua, uz = PF.split(hput_same)
    t_lead = ta.mean() > ua.mean() and tz.mean() > uz.mean() and welch >= 2
    rows[8]["verdict"] = "LEAD (to the coordinator; not a confirmed result)" if t_lead else "not a lead: closed"

    usd_year = lambda x: {str(y): round(float(v)) for y, v in (x / x.std(ddof=1) * 1000).groupby(x.index.year).sum().items()}  # noqa: E731
    part = lambda x: {"days": int(len(x)), "sharpe": PF.stats(x)["sharpe"], "t": PF.stats(x)["t"],          # noqa: E731
                      "ann_ret_pct": PF.stats(x)["ann_ret_pct"]}
    r87 = CI.returns(("PUTY", "BXMD", "CNDR", "BFLY", "PPUT", "SPX"))
    oct87 = r87.loc["1987-10"]
    allc = pd.concat({"S1": s1["net"], "S2": on(s2["net"]), "S4": on(s4["net"]), "P": P.reindex(win),
                      "hedged PUTY": on(lead), "put overlay": on(ov)}, axis=1).dropna()
    best20 = allc["put overlay"].nlargest(20).index
    Pz = allc["P"] / allc["P"].std(ddof=1)
    extra = {
        "row 1 in three parts (1993-08..2010-08, 2010-09..2013, 2019-22)": [part(p1), part(p2), part(p3)],
        "row 1 gross": PF.stats(H["PUTY"]["gross"]),
        "row 1 cost a year, pct": round(float(H["PUTY"]["cost"].mean() * 252 * 100), 3),
        "row 1 by year ($ at $1k risk a day)": usd_year(lead),
        "beta: mean, min, max": {n: [round(float(H[n]["beta"].mean()), 3), round(float(H[n]["beta"].min()), 3),
                                    round(float(H[n]["beta"].max()), 3)] for n in names},
        "unhedged index against SPY (full-sample regression, excess returns)":
            {n: PF.alpha_t(H[n]["e_idx"], H[n]["e_spy"]) for n in names},
        "gross Sharpe of each hedged row": {n: PF.stats(H[n]["gross"])["sharpe"] for n in names},
        "tail": {**{f"hedged {n}": tail(H[n]["net"]) for n in names}, "put overlay": tail(ov), "unhedged PUTY": tail(un),
                 "SPY in excess of bills (same days as row 1)": tail(H["PUTY"]["e_spy"]), "timed": tail(tm["net"]),
                 "B6": tail(B6)},
        "1987-10-19, pct (unhedged indexes; S&P 500 price index)": (oct87.loc["1987-10-19"] * 100).round(2).to_dict(),
        "October 1987, sum of daily pct": (oct87.sum() * 100).round(2).to_dict(),
        "timing: days held, days flat, switches": [int((w == 1).sum()), int((w == 0).sum()), int(w.diff().abs().sum())],
        "timing: hedged PUT gross bp a day after contango closes, after backwardation closes, Welch t":
            [round(float(con.mean() * 1e4), 2), round(float(back.mean() * 1e4), 2), round(welch, 2)],
        "timing by period (2010-13, 2019-22): timed net bp a day, untimed net bp a day":
            [[round(float(ta.mean() * 1e4), 2), round(float(ua.mean() * 1e4), 2)],
             [round(float(tz.mean() * 1e4), 2), round(float(uz.mean() * 1e4), 2)]],
        "untimed hedged PUT on the timing row's days": PF.row("hedged PUT, D88", hput_same),
        "correlations (S1's scored days)": allc.corr().round(3).to_dict(),
        "P on the put overlay's 20 best days: mean in its own daily standard deviations, share positive":
            [round(float(Pz.loc[best20].mean()), 2), round(float((Pz.loc[best20] > 0).mean()), 2)],
        "S1 the same": [round(float((allc["S1"] / allc["S1"].std(ddof=1)).loc[best20].mean()), 2)],
        "B6 by year ($ at $1k risk a day)": usd_year(B6),
        "S1 + S2 + S4 on the same days (for comparison)": PF.row("S1+S2+S4", PF.combine(four[:3]).reindex(B6.index)),
    }
    cols = ["name", "days", "sharpe", "t", "t_nw", "t_2x", "sharpe_2010_13", "sharpe_2019_22", "ann_ret_pct", "ann_vol_pct",
            "usd_year", "usd_total", "dd", "verdict"]
    tab = pd.DataFrame(rows).reindex(columns=cols)
    pd.set_option("display.width", 250)
    print(tab.to_string(index=False))
    print(json.dumps(extra, indent=1, default=str))
    tab.to_csv(OUT / "p7_rows.csv", index=False)
    (OUT / "p7_result.json").write_text(json.dumps({"rows": rows, "extra": extra}, indent=1, default=str))
    pd.DataFrame({**{f"h_{n}": H[n]["net"] for n in names}, "overlay": ov, "timed": tm["net"], "unhedged_PUTY": un,
                  "B6": B6}).to_csv(OUT / "p7_daily.csv")

    reg = HERE / "registry.csv"
    if "PO0001" not in reg.read_text():
        with reg.open("a", newline="") as f:
            wr = csv.writer(f)
            for k, (r, wn) in enumerate(zip(rows, windows)):
                wr.writerow([f"PO{1 + k:04d}", "2026-12-03", PREREG, r["name"], wn, r["days"], r["sharpe"], r["t"], r["t_nw"],
                             r.get("t_2x", ""), r["sharpe_2010_13"], r["sharpe_2019_22"], r["usd_year"], r["usd_total"], r["dd"],
                             "screen lead row" if k == 0 else "no", r.get("verdict", "reported")])


if __name__ == "__main__":
    main()
