"""Profit lane P3: score the pre-registered rows of PREREG_P3.md once; write results/p3_* and append registry.csv.

    python3 runs/profit/portfolio_p3.py

An exploratory screen: S7 (trading ahead of stock and bond rebalancers) and its parts, placebo and late version, and
B3 = S1 + S2 + S4 + S7 for the trader's view. No confirmatory slot, no look. Statistics are P1's (`portfolio.stats`,
`row`, `combine`): daily, $ with one day's standard deviation = $1,000. Scored once; do not run again to choose.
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
import daily_data as DD  # noqa: E402
import portfolio as PF  # noqa: E402
import s1_noise as S1  # noqa: E402
import s2_tsmom as S2  # noqa: E402
import s4_s6 as S46  # noqa: E402
import s7_rebal as S7  # noqa: E402

OUT = HERE / "results"
PREREG = "P3 screen (PREREG_COMMIT)"
D88 = "2010-09..2013 + 2019-22"
D88_START = pd.Timestamp("2010-09-01")


def d88(x):
    """Every trading day of the D88 window (the ETF calendar)."""
    return x[x.index >= D88_START]


def plain_mix(sleeves: list[pd.Series]) -> pd.Series:
    df = pd.concat(sleeves, axis=1).dropna()
    return (df / df.std(ddof=1)).mean(axis=1)


def main() -> None:
    OUT.mkdir(exist_ok=True)
    s7, s7x = S7.sleeve_s7(), S7.sleeve_s7(cost_mult=2.0)
    thr, thrx = S7.sleeve_s7("w_thr"), S7.sleeve_s7("w_thr", cost_mult=2.0)
    cal, calx = S7.sleeve_s7("w_cal"), S7.sleeve_s7("w_cal", cost_mult=2.0)
    plc = S7.sleeve_s7("w_cal", shift_days=10)
    late = S7.sleeve_s7(lag=2)
    s1, s1x = S1.sleeve(True), S1.sleeve(True, 2.0)
    win = s1.index                                                # the lane's earlier window: S1's scored days
    on = lambda x: x.reindex(win).dropna()                        # noqa: E731
    s2, s2x = S2.sleeve_s2(), S2.sleeve_s2(cost_mult=2.0)
    s4, s4x = S46.sleeve_s4(), S46.sleeve_s4(2.0)
    a, ax = d88(s7["net"]), d88(s7x["net"])
    no_mar = a[~((a.index.year == 2020) & (a.index.month == 3))]
    four = [s1["net"], on(s2["net"]), on(s4["net"]), on(s7["net"])]
    fourx = [s1x["net"], on(s2x["net"]), on(s4x["net"]), on(s7x["net"])]
    B3, B3x = PF.combine(four), PF.combine(fourx)

    rows = [
        PF.row("S7 trading ahead of rebalancers (SPY - IEF), all days  [LEAD ROW]", a, ax),
        PF.row("S7 on S1's scored days", on(s7["net"]), on(s7x["net"])),
        PF.row("S7a Threshold part alone, all days", d88(thr["net"]), d88(thrx["net"])),
        PF.row("S7b Calendar part alone, all days", d88(cal["net"]), d88(calx["net"])),
        PF.row("S7b placebo: Calendar windows 10 trading days earlier", d88(plc["net"])),
        PF.row("S7 a day late", d88(late["net"])),
        PF.row("S7 without March 2020", no_mar),
        PF.row("S7 on its own window (2002-08..2013 + 2019-22)", s7["net"], s7x["net"]),
        PF.row("B3 = S1 + S2 + S4 + S7 equal risk (holds seen sleeves)", B3, B3x),
    ]
    lead = rows[0]
    ea, ez = PF.split(a)
    is_lead = lead["t"] >= 2 and ea.mean() > 0 and ez.mean() > 0 and lead["t_2x"] > 0 and no_mar.mean() > 0
    lead["verdict"] = "LEAD (to the coordinator; not a confirmed result)" if is_lead else "not a lead: closed on these ETFs"
    lead["counted_bar"] = f"t {lead['t']} against {PF.BAR}"
    windows = [D88] * 7 + ["2002-08..2013 + 2019-22", D88]

    g = d88(s7)
    wk = d88(cal)
    left, since = S7.month_pos(DD.closes(("SPY", "IEF")).dropna().index)
    pos = pd.DataFrame({"left": left, "since": since}, index=DD.closes(("SPY", "IEF")).dropna().index).reindex(wk.index)
    rev = (pos["since"] == 1)                                     # the day that earns the first-day (reversal) position
    held = wk["w"] != 0
    usd_year = lambda x: {str(y): round(float(v)) for y, v in (x / x.std(ddof=1) * 1000).groupby(x.index.year).sum().items()}  # noqa: E731
    mkt = S2.sleeve_s3()["mkt"]
    allc = pd.concat({"S1": s1["net"], "S2": on(s2["net"]), "S4": on(s4["net"]), "S7": on(s7["net"])}, axis=1).dropna()
    extra = {
        "S7 gross (all days)": PF.stats(g["gross"]),
        "S7 cost, % a year": round(float(g["cost"].mean() * 252 * 100), 2),
        "S7 mean daily change of weight": round(float(g["turn"].mean()), 3),
        "S7 mean weight, mean absolute weight, largest absolute weight": [round(float(g["w"].mean()), 3), round(float(g["w"].abs().mean()), 3), round(float(g["w"].abs().max()), 2)],
        "S7 against SPY": PF.alpha_t(a, mkt),
        "S7 share of days in profit": round(float((a > 0).mean()), 3),
        "S7 by year ($ at $1k risk a day)": usd_year(a),
        "S7 best 5 days, share of the total": round(float(a.nlargest(5).sum() / a.sum()), 3),
        "S7a gross": PF.stats(d88(thr["gross"])), "S7b gross": PF.stats(d88(cal["gross"])),
        "S7b last-week days: n, mean bp a day net": [int((held & ~rev).sum()), round(float(wk["net"][held & ~rev].mean() * 1e4), 2)],
        "S7b first-day reversal: n, mean bp a day net": [int((held & rev).sum()), round(float(wk["net"][held & rev].mean() * 1e4), 2)],
        "S7b placebo gross": PF.stats(d88(plc["gross"])),
        "S7 a day late, gross": PF.stats(d88(late["gross"])),
        "S7 own window, gross": PF.stats(s7["gross"]),
        "correlations (S1's scored days)": allc.corr().round(3).to_dict(),
        "plain mix of S1, S2, S4, S7 over all of S1's days (description)": PF.row("plain mix", plain_mix(four)),
        "B3 against SPY": PF.alpha_t(B3, mkt),
        "B3 by year ($ at $1k risk a day)": usd_year(B3),
        "P = S1 + S2 on the same days as B3 (P1's row, for comparison)": PF.row("P", PF.combine(four[:2]).reindex(B3.index)),
    }
    cols = ["name", "days", "sharpe", "t", "t_nw", "t_2x", "sharpe_2010_13", "sharpe_2019_22", "usd_year", "usd_total", "dd", "verdict"]
    tab = pd.DataFrame(rows).reindex(columns=cols)
    pd.set_option("display.width", 250)
    print(tab.to_string(index=False))
    print(json.dumps(extra, indent=1, default=str))
    tab.to_csv(OUT / "p3_rows.csv", index=False)
    (OUT / "p3_result.json").write_text(json.dumps({"rows": rows, "extra": extra}, indent=1, default=str))
    pd.DataFrame({"S7": a, "S7a": d88(thr["net"]), "S7b": d88(cal["net"]), "S7_placebo": d88(plc["net"]),
                  "S7_late": d88(late["net"]), "B3": B3}).to_csv(OUT / "p3_daily.csv")

    reg = HERE / "registry.csv"
    if "PR0018" not in reg.read_text():
        with reg.open("a", newline="") as f:
            w = csv.writer(f)
            for k, (r, wn) in enumerate(zip(rows, windows)):
                w.writerow([f"PR{18 + k:04d}", "2026-12-03", PREREG, r["name"], wn, r["days"], r["sharpe"], r["t"], r["t_nw"],
                            r.get("t_2x", ""), r["sharpe_2010_13"], r["sharpe_2019_22"], r["usd_year"], r["usd_total"], r["dd"],
                            "screen lead row" if k == 0 else "no", r.get("verdict", "reported")])


if __name__ == "__main__":
    main()
