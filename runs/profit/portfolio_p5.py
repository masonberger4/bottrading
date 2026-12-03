"""Profit lane P5: score the pre-registered rows of PREREG_P5.md once; write results/p5_* and append registry.csv.

    python3 runs/profit/portfolio_p5.py

S9 (the turn of the month in stocks, SPY), its control and B5 = S1 + S2 + S4 + S9 for the trader's view. No
confirmatory slot, no look. Statistics are P1's. Scored once; do not run again to choose.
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
import s9_tom as S9  # noqa: E402

OUT = HERE / "results"
PREREG = "P5 screen (PREREG_COMMIT)"
D88 = "2010-09..2013 + 2019-22"
D88_START = pd.Timestamp("2010-09-01")


def d88(x):
    return x[x.index >= D88_START]


def main() -> None:
    OUT.mkdir(exist_ok=True)
    s9, s9x, ctl = S9.sleeve_s9(), S9.sleeve_s9(2.0), S9.sleeve_s9(other_days=True)
    s1, s1x = S1.sleeve(True), S1.sleeve(True, 2.0)
    win = s1.index
    on = lambda x: x.reindex(win).dropna()                        # noqa: E731
    s2, s2x = S2.sleeve_s2(), S2.sleeve_s2(cost_mult=2.0)
    s4, s4x = S46.sleeve_s4(), S46.sleeve_s4(2.0)
    a, ax = d88(s9["net"]), d88(s9x["net"])
    four = [s1["net"], on(s2["net"]), on(s4["net"]), on(s9["net"])]
    fourx = [s1x["net"], on(s2x["net"]), on(s4x["net"]), on(s9x["net"])]
    B5, B5x = PF.combine(four), PF.combine(fourx)

    g = d88(s9)
    hold = g["w"] != 0
    eh, eo = g["e"][hold], g["e"][~hold]
    welch = float((eh.mean() - eo.mean()) / np.sqrt(eh.var(ddof=1) / len(eh) + eo.var(ddof=1) / len(eo)))
    turn_id = (hold & ~hold.shift(1, fill_value=False)).cumsum()[hold]
    per_turn = g["net"][hold].groupby(turn_id).sum()

    rows = [
        PF.row("S9 turn of the month, SPY, all days  [LEAD ROW]", a, ax),
        PF.row("S9 on S1's scored days", on(s9["net"]), on(s9x["net"])),
        PF.row("S9 control: SPY on all other days", d88(ctl["net"])),
        PF.row("S9 on its own window (1993-02..2013 + 2019-22)", s9["net"], s9x["net"]),
        PF.row("B5 = S1 + S2 + S4 + S9 equal risk (holds seen sleeves)", B5, B5x),
    ]
    lead = rows[0]
    ea, ez = PF.split(a)
    is_lead = lead["t"] >= 2 and ea.mean() > 0 and ez.mean() > 0 and lead["t_2x"] > 0 and welch >= 2
    lead["verdict"] = "LEAD (to the coordinator; not a confirmed result)" if is_lead else "not a lead: closed"
    lead["counted_bar"] = f"t {lead['t']} against {PF.BAR}"
    windows = [D88] * 3 + ["1993-02..2013 + 2019-22", D88]

    usd_year = lambda x: {str(y): round(float(v)) for y, v in (x / x.std(ddof=1) * 1000).groupby(x.index.year).sum().items()}  # noqa: E731
    mkt = S2.sleeve_s3()["mkt"]
    allc = pd.concat({"S1": s1["net"], "S2": on(s2["net"]), "S4": on(s4["net"]), "S9": on(s9["net"])}, axis=1).dropna()
    go = s9
    ho = go["w"] != 0
    extra = {
        "turn days: n, mean bp a day; other days: n, mean bp a day; Welch t of the difference":
            [len(eh), round(float(eh.mean() * 1e4), 2), len(eo), round(float(eo.mean() * 1e4), 2), round(welch, 2)],
        "the same by period (2010-13, 2019-22): turn bp, other bp":
            [[round(float(x[x.index < PF.EARLY_END].mean() * 1e4), 2) for x in (eh, eo)],
             [round(float(x[x.index >= PF.LATE_START].mean() * 1e4), 2) for x in (eh, eo)]],
        "turns, mean bp a turn net, share in profit": [int(len(per_turn)), round(float(per_turn.mean() * 1e4), 1), round(float((per_turn > 0).mean()), 3)],
        "own window: turn days mean bp, other days mean bp": [round(float(go["e"][ho].mean() * 1e4), 2), round(float(go["e"][~ho].mean() * 1e4), 2)],
        "S9 gross": PF.stats(g["gross"]),
        "S9 against SPY": PF.alpha_t(a, mkt),
        "S9 by year ($ at $1k risk a day)": usd_year(a),
        "correlations (S1's scored days)": allc.corr().round(3).to_dict(),
        "B5 against SPY": PF.alpha_t(B5, mkt),
        "B5 by year ($ at $1k risk a day)": usd_year(B5),
        "S1 + S2 + S4 on the same days (for comparison)": PF.row("S1+S2+S4", PF.combine(four[:3]).reindex(B5.index)),
    }
    cols = ["name", "days", "sharpe", "t", "t_nw", "t_2x", "sharpe_2010_13", "sharpe_2019_22", "usd_year", "usd_total", "dd", "verdict"]
    tab = pd.DataFrame(rows).reindex(columns=cols)
    pd.set_option("display.width", 250)
    print(tab.to_string(index=False))
    print(json.dumps(extra, indent=1, default=str))
    tab.to_csv(OUT / "p5_rows.csv", index=False)
    (OUT / "p5_result.json").write_text(json.dumps({"rows": rows, "extra": extra}, indent=1, default=str))
    pd.DataFrame({"S9": a, "S9_control": d88(ctl["net"]), "B5": B5}).to_csv(OUT / "p5_daily.csv")

    reg = HERE / "registry.csv"
    if "PR0035" not in reg.read_text():
        with reg.open("a", newline="") as f:
            w = csv.writer(f)
            for k, (r, wn) in enumerate(zip(rows, windows)):
                w.writerow([f"PR{35 + k:04d}", "2026-12-03", PREREG, r["name"], wn, r["days"], r["sharpe"], r["t"], r["t_nw"],
                            r.get("t_2x", ""), r["sharpe_2010_13"], r["sharpe_2019_22"], r["usd_year"], r["usd_total"], r["dd"],
                            "screen lead row" if k == 0 else "no", r.get("verdict", "reported")])


if __name__ == "__main__":
    main()
