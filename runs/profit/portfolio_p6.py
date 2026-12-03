"""Profit lane P6: score the pre-registered rows of PREREG_P6.md once; write results/p6_* and append registry.csv.

    python3 runs/profit/portfolio_p6.py

S4 (month-end Treasuries) on a 7-year note built from long free yield curves: US 1990-2002 (validation), US 1961-89
(fresh), the proxy check on IEF's days, and the UK, Germany and Japan with their basket. No confirmatory slot, no look.
Statistics are P1's (daily, the day is the cluster). Scored once; do not run again to choose.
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
import s4_long as SL  # noqa: E402
import s4_s6 as S46  # noqa: E402

OUT = HERE / "results"
PREREG = "P6 screen (acb03e1)"
FIRST_ID = 40
D88_START = pd.Timestamp("2010-09-01")
ABROAD = ("UK", "DE", "JP")
WINDOWS = {"UK": "1979-01..2013 + 2019-22", "DE": "1999-01..2013 + 2019-22", "JP": "1974-09..2013 + 2019-22"}
NAMES = {"UK": "UK", "DE": "Germany", "JP": "Japan"}


def row6(name: str, x: pd.Series, x2: pd.Series | None = None) -> dict:
    x = x.dropna()
    r = dict(name=name, **PF.stats(x))
    a, z = PF.split(x)
    r["sharpe_2010_13"] = PF.stats(a)["sharpe"] if len(a) > 60 else ""
    r["sharpe_2019_22"] = PF.stats(z)["sharpe"] if len(z) > 60 else ""
    if x2 is not None:
        r["t_2x"] = PF.stats(x2.dropna())["t"]
    return r


def welch_t(h: pd.Series, o: pd.Series) -> float:
    h, o = h.dropna(), o.dropna()
    return float((h.mean() - o.mean()) / np.sqrt(h.var(ddof=1) / len(h) + o.var(ddof=1) / len(o)))


def hold_other(g: pd.DataFrame) -> dict:
    hold = g["w"] != 0
    eh, eo = g["e"][hold], g["e"][~hold]
    z = PF.scaled(g["e"])
    return {"hold days": int(len(eh)), "hold bp a day": round(float(eh.mean() * 1e4), 2), "other days": int(len(eo)),
            "other bp a day": round(float(eo.mean() * 1e4), 2), "welch_t": round(welch_t(eh, eo), 2),
            "welch_t on returns over their previous 126-day sd": round(welch_t(z[hold], z[~hold]), 2)}


def by_decade(g: pd.DataFrame) -> dict:
    out = {}
    for dec, d in g.groupby(g.index.year // 10 * 10):
        if len(d) < 250:
            continue
        hold = d["w"] != 0
        s = PF.stats(d["net"])
        out[f"{dec}s"] = {"days": s["days"], "sharpe": s["sharpe"], "t": s["t"],
                          "hold bp": round(float(d["e"][hold].mean() * 1e4), 2),
                          "other bp": round(float(d["e"][~hold].mean() * 1e4), 2)}
    return out


def decade_stats(x: pd.Series) -> dict:
    x = x.dropna()
    usd = x / x.std(ddof=1) * 1000
    return {f"{dec}s": {"sharpe": PF.stats(d)["sharpe"], "t": PF.stats(d)["t"], "usd": round(float(usd[d.index].sum()))}
            for dec, d in x.groupby(x.index.year // 10 * 10) if len(d) >= 250}


def basket(series: list[pd.Series]) -> pd.Series:
    """Each sleeve over the sd of its own previous 126 scored days, then the mean over the sleeves present that day."""
    return pd.concat([PF.scaled(s) for s in series], axis=1, sort=True).mean(axis=1, skipna=True).dropna()


def basket_welch(frames: dict) -> float:
    hs, os_ = [], []
    for g in frames.values():
        z, hold = PF.scaled(g["e"]), g["w"] != 0
        hs.append(z[hold])
        os_.append(z[~hold])
    return welch_t(pd.concat(hs, axis=1, sort=True).mean(axis=1, skipna=True), pd.concat(os_, axis=1, sort=True).mean(axis=1, skipna=True))


def monthly(x: pd.Series) -> pd.Series:
    return x.groupby(x.index.to_period("M")).sum()


def main() -> None:
    OUT.mkdir(exist_ok=True)
    V = dict(start="1990-01-01", end="2002-07-30")
    F = dict(end="1989-12-31")
    usv, usv_c = SL.sleeve("US", **V), SL.sleeve("US", other_days=True, **V)
    usf, usf_x, usf_c = SL.sleeve("US", **F), SL.sleeve("US", cost_mult=2.0, **F), SL.sleeve("US", other_days=True, **F)
    usp = SL.sleeve("US", start="2002-07-31")
    ief = S46.sleeve_s4()
    ab = {m: SL.sleeve(m) for m in ABROAD}
    ab_x = {m: SL.sleeve(m, cost_mult=2.0) for m in ABROAD}
    ab_c = {m: SL.sleeve(m, other_days=True) for m in ABROAD}
    A = basket([ab[m]["net"] for m in ABROAD])
    A_x = basket([ab_x[m]["net"] for m in ABROAD])
    A_c = basket([ab_c[m]["net"] for m in ABROAD])
    A_welch = basket_welch(ab)

    rows = [
        row6("S4 on the US curve note, 1990-01..2002-07  [VALIDATION]", usv["net"]),
        row6("control: US curve note on all other days, 1990-01..2002-07", usv_c["net"]),
        row6("S4 on the US curve note, 1961-06..1989-12  [LEAD ROW A1: the fresh years]", usf["net"], usf_x["net"]),
        row6("control: US curve note on all other days, 1961-06..1989-12", usf_c["net"]),
        row6("proxy check: S4 on the US curve note on IEF's days (2002-07-31..2013 + 2019-22)", usp["net"]),
    ]
    windows = ["1990-01..2002-07", "1990-01..2002-07", "1961-06..1989-12", "1961-06..1989-12", "2002-07-31..2013 + 2019-22"]
    for m in ABROAD:
        rows.append(row6(f"S4 on the {NAMES[m]} curve note", ab[m]["net"], ab_x[m]["net"]))
        rows.append(row6(f"control: {NAMES[m]} curve note on all other days", ab_c[m]["net"]))
        windows += [WINDOWS[m]] * 2
    rows.append(row6("ABROAD = UK + Germany + Japan at equal risk  [LEAD ROW abroad]", A, A_x))
    rows.append(row6("control: the three countries on all other days, equal risk", A_c))
    windows += ["1974-09..2013 + 2019-22"] * 2

    ho_v, ho_f = hold_other(usv), hold_other(usf)
    proxy_good = rows[0]["sharpe"] >= 0.5
    a1 = rows[2]
    a1_pass = proxy_good and a1["t"] >= 2 and ho_f["welch_t"] >= 2 and a1["t_2x"] > 0
    a1["verdict"] = ("proxy failed: says nothing" if not proxy_good else
                     "S4 IS OLDER THAN ITS PAPER (to the coordinator; not a confirmed result)" if a1_pass else
                     "not shown before 1990: closed")
    a1["counted_bar"] = f"t {a1['t']} against {PF.BAR}"
    rows[0]["verdict"] = "proxy good" if proxy_good else "proxy failed"
    lead = rows[11]
    alone = sum(float(ab[m]["net"].mean()) > 0 for m in ABROAD)
    ab_pass = lead["t"] >= 2 and A_welch >= 2 and lead["t_2x"] > 0 and alone >= 2
    lead["verdict"] = "S4 HOLDS ABROAD (to the coordinator; not a confirmed result)" if ab_pass else "not shown abroad: closed"
    lead["counted_bar"] = f"t {lead['t']} against {PF.BAR}"

    plain = pd.concat([ab[m]["net"] for m in ABROAD], axis=1, sort=True).mean(axis=1, skipna=True).dropna()
    mon = pd.concat({"US (IEF)": monthly(ief["net"]), **{NAMES[m]: monthly(ab[m]["net"]) for m in ABROAD}}, axis=1)
    both = pd.concat([usp["e"], ief["e"]], axis=1, sort=True).dropna()
    extra = {
        "hold days against other days": {"US 1990-2002": ho_v, "US 1961-89": ho_f, "US on IEF's days": hold_other(usp),
                                         **{NAMES[m]: hold_other(ab[m]) for m in ABROAD}},
        "ABROAD: Welch t, hold dates against other dates (day-clustered, scaled)": round(A_welch, 2),
        "ABROAD: countries positive alone": int(alone),
        "by decade": {"US 1961-89": by_decade(usf), "US 1990-2002": by_decade(usv),
                      **{NAMES[m]: by_decade(ab[m]) for m in ABROAD}},
        "ABROAD by decade (sharpe, t, $ at $1k risk a day)": decade_stats(A),
        "US 1961-89 by decade ($ at $1k risk a day)": decade_stats(usf["net"]),
        "gross": {"US 1990-2002": PF.stats(usv["gross"]), "US 1961-89": PF.stats(usf["gross"]),
                  **{NAMES[m]: PF.stats(ab[m]["gross"]) for m in ABROAD}},
        "at equal risk through time (portfolio.scaled)": {"US 1961-89": PF.stats(PF.scaled(usf["net"])),
                                                         **{NAMES[m]: PF.stats(PF.scaled(ab[m]["net"])) for m in ABROAD}},
        "ABROAD as a plain mean": PF.stats(plain),
        "ABROAD on the D88 window": PF.stats(A[A.index >= D88_START]),
        "ABROAD from 1990 on": PF.stats(A[A.index >= pd.Timestamp("1990-01-01")]),
        "ABROAD before 1990": PF.stats(A[A.index < pd.Timestamp("1990-01-01")]),
        "monthly correlations of S4 returns (months all four have)": mon.dropna().corr().round(3).to_dict(),
        "monthly correlations abroad (months the pair has)": mon[[NAMES[m] for m in ABROAD]].corr().round(3).to_dict(),
        "proxy check: correlation of the curve note's daily excess return with IEF's": round(float(both.corr().iloc[0, 1]), 3),
        "proxy check: IEF's S4 on the same days": PF.stats(ief["net"].reindex(usp.index).dropna()),
    }
    cols = ["name", "days", "sharpe", "t", "t_nw", "t_2x", "sharpe_2010_13", "sharpe_2019_22", "usd_year", "usd_total", "dd", "verdict"]
    tab = pd.DataFrame(rows).reindex(columns=cols)
    pd.set_option("display.width", 250)
    print(tab.to_string(index=False))
    print(json.dumps(extra, indent=1, default=str))
    tab.to_csv(OUT / "p6_rows.csv", index=False)
    (OUT / "p6_result.json").write_text(json.dumps({"rows": rows, "extra": extra}, indent=1, default=str))
    pd.concat({"US_1990_2002": usv["net"], "US_1961_89": usf["net"], "US_on_IEF_days": usp["net"],
               **{m: ab[m]["net"] for m in ABROAD}, "ABROAD": A, "ABROAD_control": A_c}, axis=1).to_csv(OUT / "p6_daily.csv")

    reg = HERE / "registry.csv"
    if f"PR{FIRST_ID:04d}" not in reg.read_text():
        with reg.open("a", newline="") as f:
            w = csv.writer(f)
            for k, (r, wn) in enumerate(zip(rows, windows)):
                w.writerow([f"PR{FIRST_ID + k:04d}", "2026-12-03", PREREG, r["name"], wn, r["days"], r["sharpe"], r["t"], r["t_nw"],
                            r.get("t_2x", ""), r["sharpe_2010_13"], r["sharpe_2019_22"], r["usd_year"], r["usd_total"], r["dd"],
                            "screen lead row" if k in (2, 11) else "no", r.get("verdict", "reported")])


if __name__ == "__main__":
    main()
