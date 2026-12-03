"""Profit lane P2: score the pre-registered rows of PREREG_P2.md once; write results/p2_* and append registry.csv.

    python3 runs/profit/portfolio_p2.py

A. S1L (S1 through a resting limit order) against S1: the paired daily difference (execution track).
B. Q = S4 + S5 + S6 at equal risk (the judged confirmatory row), Q on its own window, B = S1L + S2 + S4 + S5 + S6.
Statistics are P1's (`portfolio.stats`, `row`, `combine`): daily, $ with one day's standard deviation = $1,000.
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
import s1_limit as S1L  # noqa: E402
import s1_noise as S1  # noqa: E402
import s2_tsmom as S2  # noqa: E402
import s4_s6 as S46  # noqa: E402

OUT = HERE / "results"
PREREG = "P2 (67e30c5 + correction)"
D88 = "2010-09..2013 + 2019-22"


def tstat(x: pd.Series) -> float:
    x = x.dropna()
    return float(x.mean() / x.std(ddof=1) * np.sqrt(len(x)))


def plain_mix(sleeves: list[pd.Series]) -> pd.Series:
    df = pd.concat(sleeves, axis=1).dropna()
    return (df / df.std(ddof=1)).mean(axis=1)


def main() -> None:
    OUT.mkdir(exist_ok=True)
    s1 = S1.sleeve(True)
    sl, sl_all, sl2 = S1L.sleeve(True), S1L.sleeve(True, all_taker=True), S1L.sleeve(True, cost_mult=2.0)
    assert sl.index.equals(s1.index)
    win = s1.index
    on = lambda x: x.reindex(win).dropna()                        # noqa: E731
    s2, s2x = S2.sleeve_s2(), S2.sleeve_s2(cost_mult=2.0)
    s4, s4x, s4c = S46.sleeve_s4(), S46.sleeve_s4(2.0), S46.sleeve_s4(other_days=True)
    s5, s5x = S46.sleeve_s5(), S46.sleeve_s5(2.0)
    s6, s6x = S46.sleeve_s6(), S46.sleeve_s6(2.0)

    # A. the execution test
    D = (sl["net"] - s1["net"]).dropna()
    Da, Dz = PF.split(D)
    a_pass = tstat(D) >= 2 and D.mean() > 0 and Da.mean() > 0 and Dz.mean() > 0
    orders = sl[["n_mkt", "n_maker", "n_chase"]].sum()
    be_ratio = float(((sl["gross"] - sl["taker"]).mean() - s1["net"].mean()) / sl["maker_full"].mean())
    exec_test = {
        "D = S1L - S1, mean bp a day": round(float(D.mean() * 1e4), 3), "t": round(tstat(D), 2), "t_nw": round(PF.nw_t(D.to_numpy()), 2),
        "D 2010-13 bp a day, t": [round(float(Da.mean() * 1e4), 3), round(tstat(Da), 2)],
        "D 2019-22 bp a day, t": [round(float(Dz.mean() * 1e4), 3), round(tstat(Dz), 2)],
        "verdict": "PASS (S1L is the execution to confirm on forward fills)" if a_pass else "not confirmed",
        "orders": int(orders.sum()),
        "share maker / marketable / chased": [round(float(orders[k] / orders.sum()), 3) for k in ("n_maker", "n_mkt", "n_chase")],
        "mean price given up on chased orders, bp": round(float(sl["slip_chase_bp"].sum() / orders["n_chase"]), 2),
        "mean price on marketable orders against the limit, bp": round(float(sl["slip_mkt_bp"].sum() / orders["n_mkt"]), 2),
        "fills a market-day (S1L, S1)": [round(float(sl["fills"].sum() / sl["n"].sum()), 2), round(float(s1["fills"].sum() / s1["n"].sum()), 2)],
        "break-even maker cost, $ a side": round(be_ratio * 5.0, 2),
        "S1 (P1, reproduced)": PF.stats(s1["net"]),
        "S1L gross (before costs)": PF.stats(sl["gross"]), "S1 gross": PF.stats(s1["gross"]),
    }

    # B. the basket
    q = [on(s4["net"]), on(s5["net"]), on(s6["net"])]
    qx = [on(s4x["net"]), on(s5x["net"]), on(s6x["net"])]
    Q, Q2 = PF.combine(q), PF.combine(qx)
    own = [s4["net"], s5["net"], s6["net"]]
    common = pd.concat(own, axis=1).dropna().index
    Qown = PF.combine([x.reindex(common) for x in own])
    Qown2 = PF.combine([x.reindex(common) for x in (s4x["net"], s5x["net"], s6x["net"])])
    Bk = PF.combine([sl["net"], on(s2["net"])] + q)
    Bk2 = PF.combine([sl2["net"], on(s2x["net"])] + qx)
    Qplain = plain_mix(q)

    rows = [
        PF.row("S1L intraday momentum through a limit order, sized", sl["net"], sl2["net"]),
        PF.row("S1L with every fill at $5 (fill-price effect only)", sl_all["net"]),
        PF.row("S4 month-end Treasuries (IEF, last 3 days)", on(s4["net"]), on(s4x["net"])),
        PF.row("S4 control: IEF on all other days", on(s4c["net"])),
        PF.row("S5 six-currency carry (ETFs)", on(s5["net"]), on(s5x["net"])),
        PF.row("S6 dollar carry (ETFs)", on(s6["net"]), on(s6x["net"])),
        PF.row("Q = S4 + S5 + S6 equal risk  [JUDGED]", Q, Q2),
        PF.row("Q on its own window (2007-03..2013 + 2019-22)", Qown, Qown2),
        PF.row("B = S1L + S2 + S4 + S5 + S6 equal risk", Bk, Bk2),
    ]
    rows[0]["verdict"] = "execution track: " + exec_test["verdict"]
    qr = rows[6]
    qa, qz = PF.split(Q)
    q_pass = qr["t"] >= 2 and qa.mean() > 0 and qz.mean() > 0 and qr["t_2x"] > 0
    qr["verdict"] = "PASS (ask the coordinator about the last look)" if q_pass else "not confirmed"
    qr["counted_bar"] = f"t {qr['t']} against {PF.BAR}"
    windows = [D88] * 7 + ["2007-03..2013 + 2019-22", D88]

    hold = S46.last_days(S46.DD.closes(("IEF",))["IEF"].index)
    hold = pd.Series(hold, index=S46.DD.closes(("IEF",))["IEF"].index).reindex(win)
    e4 = on(s4["gross"]) + on(s4c["gross"])                        # IEF excess return on every day of the window
    eh, eo = e4[hold.reindex(e4.index)], e4[~hold.reindex(e4.index)]
    welch = float((eh.mean() - eo.mean()) / np.sqrt(eh.var(ddof=1) / len(eh) + eo.var(ddof=1) / len(eo)))
    allc = pd.concat({"S1L": sl["net"], "S2": on(s2["net"]), "S4": q[0], "S5": q[1], "S6": q[2]}, axis=1).dropna()
    usd_year = lambda x: {str(y): round(float(v)) for y, v in (x / x.std(ddof=1) * 1000).groupby(x.index.year).sum().items()}  # noqa: E731
    extra = {
        "A. execution test": exec_test,
        "Q plain mix over all days (description)": PF.row("Q plain mix", Qplain),
        "Q against SPY": PF.alpha_t(Q, S2.sleeve_s3()["mkt"]),
        "B against SPY": PF.alpha_t(Bk, S2.sleeve_s3()["mkt"]),
        "S4: hold days, mean bp a day, other days, mean bp a day, Welch t of the difference":
            [len(eh), round(float(eh.mean() * 1e4), 2), len(eo), round(float(eo.mean() * 1e4), 2), round(welch, 2)],
        "S4 gross": PF.stats(on(s4["gross"])), "S5 gross": PF.stats(on(s5["gross"])), "S6 gross": PF.stats(on(s6["gross"])),
        "S4 own window": PF.row("S4 own", s4["net"], s4x["net"]),
        "S5 own window": PF.row("S5 own", s5["net"], s5x["net"]),
        "S6 own window": PF.row("S6 own", s6["net"], s6x["net"]),
        "S6 share of days long the basket (D88 window)": round(float((on(s6["side"]) > 0).mean()), 3),
        "correlations (D88 window)": allc.corr().round(3).to_dict(),
        "Q by year ($ at $1k risk a day)": usd_year(Q),
        "B by year ($ at $1k risk a day)": usd_year(Bk),
        "S1L by year ($ at $1k risk a day)": usd_year(sl["net"]),
    }
    cols = ["name", "days", "sharpe", "t", "t_nw", "t_2x", "sharpe_2010_13", "sharpe_2019_22", "usd_year", "usd_total", "dd", "verdict"]
    tab = pd.DataFrame(rows).reindex(columns=cols)
    pd.set_option("display.width", 250)
    print(tab.to_string(index=False))
    print(json.dumps(extra, indent=1, default=str))
    tab.to_csv(OUT / "p2_rows.csv", index=False)
    (OUT / "p2_result.json").write_text(json.dumps({"rows": rows, "extra": extra}, indent=1, default=str))
    pd.DataFrame({"S1": s1["net"], "S1L": sl["net"], "S4": q[0], "S5": q[1], "S6": q[2], "Q": Q, "B": Bk}).to_csv(OUT / "p2_daily.csv")

    reg = HERE / "registry.csv"
    have = reg.read_text()
    if "PR0009" not in have:
        with reg.open("a", newline="") as f:
            w = csv.writer(f)
            for k, (r, wn) in enumerate(zip(rows, windows)):
                judged = "yes" if k == 6 else ("execution track" if k == 0 else "no")
                w.writerow([f"PR{9 + k:04d}", "2026-12-03", PREREG, r["name"], wn, r["days"], r["sharpe"], r["t"], r["t_nw"],
                            r.get("t_2x", ""), r["sharpe_2010_13"], r["sharpe_2019_22"], r["usd_year"], r["usd_total"], r["dd"],
                            judged, r.get("verdict", "reported")])


if __name__ == "__main__":
    main()
