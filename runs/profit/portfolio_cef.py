"""Profit lane, closed-end fund discounts: score the twelve pre-registered rows of PREREG_CEF.md ONCE.

    python3 runs/profit/portfolio_cef.py --dry     # plumbing check on random returns; prints, writes nothing
    python3 runs/profit/portfolio_cef.py           # THE RUN: prints the table, writes results/cef_* and the registry

Do not run again to choose. Every result is an exploratory screen on SURVIVORS (funds listed today).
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
import cef_data as CD  # noqa: E402
import cef_discount as CF  # noqa: E402
import daily_data as DD  # noqa: E402
import portfolio as PF  # noqa: E402

OUT = HERE / "results"
PREREG = "CEF screen (9c323a5)"
SUBS = (("before 2010", "1900-01-01", "2010-01-01"), ("2010-13", "2010-01-01", "2014-01-01"),
        ("2019-22", "2019-01-01", "2023-01-01"))
ICI = {2005: 635, 2010: 624, 2013: 599, 2019: 500, 2022: 441}             # listed funds, ICI Fact Book, from memory


def sub(x: pd.Series, a: str, z: str) -> pd.Series:
    return x[(x.index >= a) & (x.index < z)]


def crow(name: str, x: pd.Series, x2: pd.Series | None = None) -> dict:
    x = x.dropna()
    r = dict(name=name, **PF.stats(x))
    for label, a, z in SUBS:
        seg = sub(x, a, z)
        r[f"sharpe {label}"] = PF.stats(seg)["sharpe"] if len(seg) > 60 else ""
        r[f"mean_bp {label}"] = round(float(seg.mean() * 1e4), 3) if len(seg) else ""
    a, _ = PF.split(x)
    r["sharpe_2010_13"] = PF.stats(a)["sharpe"]                           # registry column: "before 2014"
    r["sharpe_2019_22"] = r["sharpe 2019-22"]
    if x2 is not None:
        r["t_2x"] = PF.stats(x2.dropna())["t"]
        r["mean_2x_bp"] = round(float(x2.mean() * 1e4), 3)
    return r


def intercept_nw(y: pd.Series, x: pd.DataFrame, lags: int = 5) -> dict:
    """y on the ETFs' excess returns of the same day and the day before; Newey-West t of the intercept."""
    x0 = x.reindex(y.index).fillna(0.0)
    x1 = x.shift(1).reindex(y.index).fillna(0.0)
    X = np.c_[np.ones(len(y)), x0.to_numpy(), x1.to_numpy()]
    keep = X.std(axis=0) > 0
    keep[0] = True
    X = X[:, keep]
    b, *_ = np.linalg.lstsq(X, y.to_numpy(), rcond=None)
    u = y.to_numpy() - X @ b
    xu = X * u[:, None]
    S = xu.T @ xu
    for k in range(1, lags + 1):
        g = xu[k:].T @ xu[:-k]
        S += (1 - k / (lags + 1)) * (g + g.T)
    XtXi = np.linalg.inv(X.T @ X)
    V = XtXi @ S @ XtXi
    return dict(alpha_yr_pct=round(float(b[0] * 252 * 100), 2), alpha_t_nw=round(float(b[0] / np.sqrt(V[0, 0])), 2),
                betas_same_day=[round(float(v), 3) for v in b[1:1 + x.shape[1]]])


def build(inp: dict, ret: pd.DataFrame, etf_all: pd.DataFrame, etf_x: pd.DataFrame, rf_all: pd.Series) -> dict:
    cal = inp["d"].index
    md = CF.month_days(cal)
    months = CF.scored_months(md[md["T"] >= CF.FIRST_T], DD.in_choose)
    tables, keep, started = {}, [], False
    for i, (s, T) in enumerate(months[["s", "T"]].itertuples(index=False)):
        t = CF.signal_table(inp, s)
        started = started or len(t) >= CF.MIN_FUNDS
        if started:
            tables[T] = t
            keep.append(i)
    months = CF.mark_first(months.iloc[keep])
    books = {k: {} for k in ("L5", "L1", "Z5", "Z1", "C5", "C1", "ALL", "TOP")}
    sides, beta = {}, {k: {} for k in ("L5", "Z5", "C5", "C1", "ALL", "TOP")}
    for s, T in months[["s", "T"]].itertuples(index=False):
        t = tables[T]
        sides[T] = t["side"]
        for sig in "LZC":
            q5, q1 = CF.fifths(t, sig)
            books[sig + "5"][T], books[sig + "1"][T] = CF.equal(q5), CF.equal(q1)
        books["ALL"][T] = CF.equal(t.index.tolist())
        books["TOP"][T] = CF.equal(CF.top(t, "C"))
        for k in beta:
            beta[k][T] = CF.betas(books[k][T].index.tolist(), s, inp["nav_tr"], etf_all, rf_all)
    held = {k: CF.hold(books[k], sides, months, ret) for k in books}
    rf = rf_all.reindex(ret.index)
    hd = {(k, m): CF.hedged(held[k], beta[k], months, etf_x, rf, m) for k in beta for m in (1.0, 2.0)}
    hd0 = {k: CF.hedged(held[k], beta[k], months, etf_x, rf, 0.0) for k in ("L5", "Z5", "C5", "C1", "ALL")}
    return dict(months=months, tables=tables, books=books, beta=beta, held=held, hedged=hd, hedged_gross=hd0, rf=rf)


def rows_of(b: dict) -> list:
    h, hd, rf = b["held"], b["hedged"], b["rf"]
    ls = CF.long_short
    r = [crow("L (level): cheapest fifth minus richest fifth, BEFORE costs (replication)", ls(h["L5"], h["L1"], gross=True)),
         crow("L: cheapest minus richest fifth, after costs and borrow", ls(h["L5"], h["L1"]), ls(h["L5"], h["L1"], 2.0)),
         crow("L: cheapest fifth hedged with ETFs, after costs", hd["L5", 1.0], hd["L5", 2.0]),
         crow("Z (own history): cheapest minus richest fifth, after costs and borrow", ls(h["Z5"], h["Z1"]), ls(h["Z5"], h["Z1"], 2.0)),
         crow("Z: cheapest fifth hedged with ETFs, after costs", hd["Z5", 1.0], hd["Z5", 2.0]),
         crow("C (both): cheapest minus richest fifth, after costs and borrow", ls(h["C5"], h["C1"]), ls(h["C5"], h["C1"], 2.0)),
         crow("C: cheapest fifth hedged with ETFs, after costs (JUDGED)", hd["C5", 1.0], hd["C5", 2.0]),
         crow("C: cheapest fifth minus all eligible funds, after its costs", h["C5"]["gross"] - h["C5"]["cost"] - h["ALL"]["gross"],
              h["C5"]["gross"] - 2 * h["C5"]["cost"] - h["ALL"]["gross"]),
         crow("Control: C richest fifth hedged, after costs", hd["C1", 1.0], hd["C1", 2.0]),
         crow("Control: all eligible funds hedged, after costs", hd["ALL", 1.0], hd["ALL", 2.0]),
         crow("C: 20 cheapest funds hedged, after costs (small account)", hd["TOP", 1.0], hd["TOP", 2.0]),
         crow("C: cheapest fifth unhedged, over bills, after costs", h["C5"]["gross"] - h["C5"]["cost"] - rf.reindex(h["C5"].index),
              h["C5"]["gross"] - 2 * h["C5"]["cost"] - rf.reindex(h["C5"].index))]
    return r


def verdict(rows: list, b: dict, etf_x: pd.DataFrame) -> dict:
    j, y, y2 = rows[6], b["hedged"]["C5", 1.0], b["hedged"]["C5", 2.0]
    ic = intercept_nw(y, etf_x.sub(b["rf"], axis=0))
    c = dict(a_t_at_least_2=bool(j["t"] >= 2),
             b_each_period_positive=bool(all(sub(y, a, z).mean() > 0 for _, a, z in SUBS)),
             c_positive_at_twice_costs=bool(y2.mean() > 0),
             d_intercept_nw_t_at_least_2=bool(ic["alpha_t_nw"] >= 2),
             e_cheap_beats_rich=bool(y.mean() > b["hedged"]["C1", 1.0].mean()))
    return dict(signal_replicates=bool(rows[0]["t"] >= 2), checks=c, intercept=ic,
                judged="PASS (ask for the family's own 2014-18 look and a paper test)" if all(c.values()) else "not confirmed",
                counted_bar=f"t {j['t']} against {PF.BAR}")


def describe(b: dict, inp: dict) -> dict:
    months, tables, held = b["months"], b["tables"], b["held"]
    d = inp["d"]
    n_elig = pd.Series({T: len(t) for T, t in tables.items()})
    by_year = {int(y): int(round(v)) for y, v in n_elig.groupby(n_elig.index.year).mean().items()}
    chg = {q: [] for q in range(1, 6)}
    for T, T_next in months[["T", "T_next"]].itertuples(index=False):
        t = tables[T]
        o = t.sort_values(["C"], kind="mergesort").index.tolist()
        k = len(o) // 5
        dd_ = (d.loc[T_next, o] - d.loc[T, o]) * 100
        for q in range(5):
            chg[q + 1].append(float(dd_.iloc[q * k:(q + 1) * k if q < 4 else len(o)].mean()))
    turn = {k: round(float(held[k]["traded"].sum() / 2 / len(months) * 12), 2) for k in ("L5", "Z5", "C5", "ALL", "TOP")}
    mean_d = {k: round(float(np.mean([tables[T].loc[b["books"][k][T].index, "d"].mean() for T in tables]) * 100), 2)
              for k in ("L5", "L1", "Z5", "Z1", "C5", "C1", "ALL")}
    mean_beta = {k: {c: round(float(np.mean([b["beta"][k][T][c] for T in tables])), 3) for c in CF.HEDGE} for k in ("C5", "ALL")}
    sp = {}
    for label, a, z in SUBS:
        ok = DD.in_choose(d.index) & (d.index >= a) & (d.index < z)
        if ok.sum() > 60:
            e = CF.spread_ar(inp["close"][ok], inp["high"][ok], inp["low"][ok])
            names = sorted({n for T, t in tables.items() if a <= str(T.date()) < z for n in t.index})
            e = e.reindex(names).dropna()
            sp[label] = dict(funds=int(len(e)), median_spread_bp=round(float(e.median() * 1e4), 1),
                             p75_spread_bp=round(float(e.quantile(0.75) * 1e4), 1))
    return dict(months=int(len(months)), first_T=str(months["T"].iloc[0].date()), eligible_by_year=by_year, ici_listed_funds=ICI,
                mean_discount_pct=mean_d, next_month_change_of_d_pct_points_by_C_fifth_rich_to_cheap={q: round(float(np.mean(v)), 3) for q, v in chg.items()},
                turnover_times_a_year=turn, mean_betas=mean_beta, spread_estimate=sp,
                bad_prints_removed=dict(price=inp["n_bad_px"], nav=inp["n_bad_nav"]))


def main(dry: bool = False) -> None:
    p = CD.panel()
    inp = CD.inputs(p)
    etf_all = DD.closes(CF.HEDGE).reindex(inp["d"].index).pct_change(fill_method=None)
    rf_all = (DD.closes((DD.CASH,))[DD.CASH] / 100.0 / 252.0).shift(1).reindex(inp["d"].index).ffill()
    etf_all = etf_all.sub(rf_all, axis=0)                                  # excess returns: SIGNAL INPUT ONLY (betas)
    if dry:
        rng = np.random.default_rng(7)
        idx = inp["d"].index[DD.in_choose(inp["d"].index)]
        ret = pd.DataFrame(rng.normal(0.0, 0.01, (len(idx), inp["d"].shape[1])), index=idx, columns=inp["d"].columns)
        etf_x = pd.DataFrame(rng.normal(0.0, 0.01, (len(idx), len(CF.HEDGE))), index=idx, columns=CF.HEDGE)
    else:
        ret = CD.returns(p)
        etf_x = DD.returns(CF.HEDGE).reindex(ret.index).sub(rf_all.reindex(ret.index), axis=0)
    b = build(inp, ret, etf_all, etf_x, rf_all)
    rows = rows_of(b)
    etf_plain = etf_x.add(b["rf"], axis=0)
    v = verdict(rows, b, etf_plain)
    desc = describe(b, inp)
    j = b["hedged"]["C5", 1.0]
    sd = float(j.std(ddof=1))
    money = dict(long_capital_for_1k_a_day=round(1000.0 / sd), pct_a_year_on_long_capital=rows[6]["ann_ret_pct"],
                 vol_pct_a_year=rows[6]["ann_vol_pct"], usd_a_year_on_25k=round(rows[6]["ann_ret_pct"] / 100 * 25000),
                 before_costs={k: dict(sharpe=PF.stats(x)["sharpe"], t=PF.stats(x)["t"], pct_a_year=PF.stats(x)["ann_ret_pct"])
                               for k, x in b["hedged_gross"].items()},
                 costs_pct_a_year=round(float((b["hedged_gross"]["C5"].mean() - j.mean()) * 252 * 100), 2),
                 by_year_usd_1k_day={int(y): round(float(x.sum() / sd * 1000)) for y, x in j.groupby(j.index.year)})
    if dry:
        print("DRY RUN ON RANDOM RETURNS (nothing written)")
        print(pd.DataFrame(rows)[["name", "days", "sharpe", "t", "t_2x"]].to_string())
        print(json.dumps(dict(verdict=v, describe=desc, money=money), indent=1, default=str)[:3500])
        return
    try:
        P = pd.read_csv(OUT / "p1_daily.csv", index_col=0, parse_dates=True)["P"].dropna()
        both = pd.concat([j, P], axis=1).dropna()
        money["corr_with_P"] = round(float(both.corr().iloc[0, 1]), 3)
        money["days_with_P"] = int(len(both))
    except Exception as e:                                                   # description only
        money["corr_with_P"] = f"n/a ({e})"
    df = pd.DataFrame(rows)
    df.to_csv(OUT / "cef_rows.csv", index=False)
    window = f"{desc['first_T'][:7]}..2013 + 2019-22"
    (OUT / "cef_result.json").write_text(json.dumps(dict(prereg=PREREG, label="EXPLORATORY SCREEN ON SURVIVORS (funds listed today)",
                                                        window=window, rows=rows, verdict=v, describe=desc, money=money), indent=1, default=str))
    names = ["L_ls_gross", "L_ls_net", "L5_hedged", "Z_ls_net", "Z5_hedged", "C_ls_net", "C5_hedged", "C5_minus_all", "C1_hedged",
             "ALL_hedged", "TOP20_hedged", "C5_unhedged"]
    h, ls = b["held"], CF.long_short
    series = [ls(h["L5"], h["L1"], gross=True), ls(h["L5"], h["L1"]), b["hedged"]["L5", 1.0], ls(h["Z5"], h["Z1"]), b["hedged"]["Z5", 1.0],
              ls(h["C5"], h["C1"]), j, h["C5"]["gross"] - h["C5"]["cost"] - h["ALL"]["gross"], b["hedged"]["C1", 1.0], b["hedged"]["ALL", 1.0],
              b["hedged"]["TOP", 1.0], h["C5"]["gross"] - h["C5"]["cost"] - b["rf"].reindex(h["C5"].index)]
    DD.guard(pd.concat(dict(zip(names, series)), axis=1)).to_csv(OUT / "cef_daily.csv")
    print(df[["name", "days", "sharpe", "t", "t_nw", "t_2x", "sharpe before 2010", "sharpe 2010-13", "sharpe 2019-22", "usd_year", "dd",
              "ann_ret_pct", "ann_vol_pct"]].to_string())
    print(json.dumps(dict(verdict=v, describe=desc, money=money), indent=1, default=str))
    reg = HERE / "registry.csv"
    if "PC0001" not in reg.read_text():
        with reg.open("a", newline="") as f:
            w = csv.writer(f)
            for k, r in enumerate(rows):
                w.writerow([f"PC{k + 1:04d}", "2026-12-03", PREREG, r["name"] + " [survivors only]", window, r["days"], r["sharpe"], r["t"],
                            r["t_nw"], r.get("t_2x", ""), r["sharpe_2010_13"], r["sharpe_2019_22"], r["usd_year"], r["usd_total"], r["dd"],
                            "yes" if k == 6 else "no", v["judged"] if k == 6 else "reported"])


if __name__ == "__main__":
    main(dry="--dry" in sys.argv)
