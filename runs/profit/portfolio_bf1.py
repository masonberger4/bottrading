"""Profit lane BF1: score the eight pre-registered rows of PREREG_BF1.md ONCE and write the registry and result files.

    python3 runs/profit/portfolio_bf1.py          # refuses to run again once results/bf1_result.json exists
    python3 runs/profit/portfolio_bf1.py --again  # reproduces the same rows (never to choose anything)

Every statistic is on daily returns of CHOOSE days (the day is the cluster). Dollars: a row is scaled so one day's
standard deviation is $1,000. An exploratory screen on a free data set: no row here is a judged row.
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
import bf_data as BD  # noqa: E402
import bf_rules as BR  # noqa: E402

OUT = HERE / "results"
REG = HERE / "registry.csv"
EARLY_END, LATE_START = pd.Timestamp("2014-01-01"), pd.Timestamp("2019-01-01")
BAR = 4.14
WINDOW = "2010..2013 + 2019-22"
# contract multipliers of the small contracts (dollars a price unit of the source); CME specifications from memory
MICRO = {"SP500": 5, "NASDAQ": 2, "DOW": 0.5, "GOLD": 10, "SILVER": 1000, "COPPER": 2500, "CRUDE_W": 100,
         "GAS_US": 1000, "HEATOIL": 4200, "GASOILINE": 4200, "CORN": 5, "WHEAT": 5, "SOYBEAN": 5, "SOYMEAL": 10,
         "SOYOIL": 60, "EUR": 12500, "JPY": 1250000, "GBP": 6250, "AUD": 10000, "CAD": 10000, "CHF": 12500,
         "US2": 2000, "US5": 1000, "US10": 1000}


def nw_t(x: np.ndarray, lags: int = 5) -> float:
    x = np.asarray(x, float)
    n = len(x)
    d = x - x.mean()
    v = (d @ d) / n
    for k in range(1, lags + 1):
        v += 2 * (1 - k / (lags + 1)) * (d[k:] @ d[:-k]) / n
    return float(x.mean() / np.sqrt(v / n))


def stats(x: pd.Series) -> dict:
    """As portfolio_e1.stats: dollars with one day's standard deviation = $1,000."""
    x = x.dropna()
    n, mu, sd = len(x), x.mean(), x.std(ddof=1)
    usd = x / sd * 1000.0
    eq = usd.cumsum()
    return dict(days=int(n), sharpe=round(float(mu / sd * np.sqrt(252)), 3),
                t=round(float(mu / sd * np.sqrt(n)), 2), t_nw=round(nw_t(x.to_numpy()), 2),
                usd_total=round(float(usd.sum())), usd_year=round(float(usd.sum() / (n / 252.0))),
                dd=round(float((eq - eq.cummax().clip(lower=0)).min())),
                ann_ret_pct=round(float(mu * 252 * 100), 2), ann_vol_pct=round(float(sd * np.sqrt(252) * 100), 2))


def sharpe(x: pd.Series) -> float:
    return round(float(x.mean() / x.std(ddof=1) * np.sqrt(252)), 3) if len(x) > 2 and x.std(ddof=1) > 0 else float("nan")


def choose(x):
    return BD.guard(x[BD.in_choose(x.index)])


def row(name: str, x: pd.Series, x2: pd.Series | None = None) -> tuple[dict, pd.Series]:
    x = choose(x.dropna())
    r = dict(name=name, **stats(x))
    r["sharpe_2010_13"], r["sharpe_2019_22"] = sharpe(x[x.index < EARLY_END]), sharpe(x[x.index >= LATE_START])
    if x2 is not None:
        x2 = choose(x2.dropna())
        r["t_2x"] = round(float(x2.mean() / x2.std(ddof=1) * np.sqrt(len(x2))), 2)
        r["sharpe_2x"] = sharpe(x2)
        r["usd_total_2x"] = round(float((x2 / x2.std(ddof=1) * 1000).sum()))
    r["usd_by_year"] = {str(y): round(float(v)) for y, v in (x / x.std(ddof=1) * 1000).groupby(x.index.year).sum().items()}
    return r, x


def alpha_t(y: pd.Series, m: pd.Series) -> dict:
    d = pd.concat([y, m], axis=1).dropna()
    X = np.c_[np.ones(len(d)), d.iloc[:, 1].to_numpy()]
    yy = d.iloc[:, 0].to_numpy()
    b = np.linalg.lstsq(X, yy, rcond=None)[0]
    e = yy - X @ b
    cov = np.linalg.inv(X.T @ X) * (e @ e) / (len(d) - 2)
    return dict(days=int(len(d)), beta=round(float(b[1]), 3), alpha_t=round(float(b[0] / np.sqrt(cov[0, 0])), 2),
                corr=round(float(np.corrcoef(d.iloc[:, 0], d.iloc[:, 1])[0, 1]), 3))


def baskets(s: dict) -> dict:
    net = {k: v["net"] for k, v in s.items()}
    return dict(net, TS=BR.combine([net["C"], net["BM"]]), BF=BR.combine([net["T"], net["C"], net["BM"]]))


def main() -> None:
    res_file = OUT / "bf1_result.json"
    if res_file.exists() and "--again" not in sys.argv:
        sys.exit("bf1_result.json exists: the rows were scored once. Use --again only to reproduce them.")
    p = BD.panel()
    d1 = BR.sleeves(p, 1.0, detail=True)
    s1, s2 = {k: v[0] for k, v in d1.items()}, BR.sleeves(p, 2.0)
    b1, b2 = baskets(s1), baskets(s2)
    dm = BR.sleeves(p, 3.0, BD.SMALL, BD.SMALL_COMMOD, 6, detail=True)
    sm = {3.0: {k: v[0] for k, v in dm.items()}, 6.0: BR.sleeves(p, 6.0, BD.SMALL, BD.SMALL_COMMOD, 6)}
    bs = {m: BR.combine([v["T"]["net"], v["C"]["net"], v["BM"]["net"]]) for m, v in sm.items()}

    names = [("T", "BF1 T trend, 47 futures, after costs"),
             ("C", "BF1 C commodity carry (carry1-12), 22 commodities, rank weights, after costs"),
             ("BM", "BF1 BM commodity basis-momentum, 22 commodities, rank weights, after costs"),
             ("M", "BF1 M commodity cross-sectional momentum, 22 commodities, rank weights, after costs"),
             ("CA", "BF1 CA carry timing, all markets with carry, after costs"),
             ("TS", "BF1 TS = C + BM at equal risk, after costs"),
             ("BF", "BF1 BF = T + C + BM at equal risk, after costs [LEAD ROW]")]
    rows, daily = [], {}
    for k, nm in names:
        r, x = row(nm, b1[k], b2[k])
        rows.append(r)
        daily[k] = x
    r, x = row("BF1 BFs small-account basket (24 markets, 12 commodities), three times the costs", bs[3.0], bs[6.0])
    rows.append(r)
    daily["BFs"] = x

    bf, ts = rows[6], rows[5]
    lead = bool(bf["t"] >= 2 and bf["sharpe_2010_13"] > 0 and bf["sharpe_2019_22"] > 0 and bf["usd_total_2x"] > 0
                and ts["sharpe_2010_13"] > 0 and ts["sharpe_2019_22"] > 0)

    # ---- description (not counted) ----
    desc: dict = {}
    for k, v in s1.items():
        c = v[BD.in_choose(v.index)]
        desc[f"sleeve_{k}"] = dict(days=int(len(c)), markets_mean=round(float(c["n"].mean()), 1),
                                   gross_exposure=round(float(c["lev"].mean()), 2),
                                   turnover_year=round(float(c["turn"].mean() * 252), 2),
                                   cost_pct_year=round(float(c["cost"].mean() * 252 * 100), 3),
                                   gross_pct_year=round(float(c["gross"].mean() * 252 * 100), 2),
                                   vol_pct_year=round(float(c["net"].std() * np.sqrt(252) * 100), 2),
                                   sharpe_gross=sharpe(c["gross"]))
    g = d1["T"][1]
    g = g[BD.in_choose(g.index)]
    k1000 = 1000.0 / daily["T"].std(ddof=1)
    by_sector = (g * k1000).sum().groupby(pd.Series(BD.SECTOR)).sum()
    desc["T_gross_usd_by_sector"] = {a: round(float(b)) for a, b in by_sector.items()}
    desc["sleeve_corr"] = pd.DataFrame(daily).corr().round(2).to_dict()
    p1 = pd.read_csv(OUT / "p1_daily.csv", parse_dates=["date"]).set_index("date")
    for k in ("T", "C", "BM", "TS", "BF", "BFs"):
        desc[f"{k}_vs_S2"] = alpha_t(daily[k], p1["S2"])
        desc[f"{k}_vs_P"] = alpha_t(daily[k], p1["P"])
    plain = pd.concat([daily[k] / daily[k].std(ddof=1) for k in ("T", "C", "BM")], axis=1).mean(axis=1)
    desc["BF_plain_mean"] = dict(sharpe=sharpe(plain), t=round(float(plain.mean() / plain.std(ddof=1) * np.sqrt(len(plain))), 2),
                                 sharpe_2010_13=sharpe(plain[plain.index < EARLY_END]),
                                 sharpe_2019_22=sharpe(plain[plain.index >= LATE_START]))
    # CA against holding its own markets long (same sizing)
    v = BR.vol(p["ret"])
    car = BR.sig_carry(p["carry"])
    long_all = BR.run(BR.sized(car.notna().astype(float).where(car.notna()), v), p, BD.cost_bp(p["price"]), mean=True)
    desc["CA_vs_long"] = alpha_t(daily["CA"], choose(long_all["net"]))
    desc["CA_long_side_share"] = round(float((np.sign(car[BD.in_choose(car.index)]) > 0).sum().sum()
                                             / car[BD.in_choose(car.index)].notna().sum().sum()), 3)
    # the extreme market-days (beyond ten lagged standard deviations) set to zero
    r0 = p["ret"]
    sd = r0.ewm(com=60, min_periods=60).std().shift(1)
    rz = r0.where(~(r0.abs() > 10 * sd), 0.0)
    bz = baskets(BR.sleeves(p, 1.0, ret=rz))
    xz = choose(bz["BF"].dropna())
    desc["BF_extremes_zeroed"] = dict(sharpe=sharpe(xz), t=round(float(xz.mean() / xz.std(ddof=1) * np.sqrt(len(xz))), 2))
    # BFs: micro contracts a market at $1,000 of daily risk on the last CHOOSE day
    last = daily["BFs"].index[-1]
    k = 1000.0 / daily["BFs"].std(ddof=1)
    expo = pd.Series(0.0, index=list(BD.SMALL))
    for name in ("T", "C", "BM"):
        fr = sm[3.0][name]
        w = dm[name][2].loc[last].fillna(0.0)
        if name == "T":
            w = w / fr.loc[last, "n"]
        sdv = fr["net"].rolling(BR.WIN, min_periods=BR.WIN_MIN).std().shift(1).loc[last]
        expo = expo.add(w / sdv / 3.0, fill_value=0.0)
    usd = expo * k
    px = p["price"].loc[last]
    desc["BFs_sizing_last_day"] = {m: dict(usd=round(float(usd[m])), micro_contracts=round(float(usd[m] / (px[m] * MICRO[m])), 2))
                                   for m in BD.SMALL}
    desc["BFs_gross_usd"] = round(float(usd.abs().sum()))

    OUT.mkdir(exist_ok=True)
    pd.DataFrame(daily).rename_axis("date").to_csv(OUT / "bf1_daily.csv")
    pd.DataFrame([{k: v for k, v in r.items() if k != "usd_by_year"} for r in rows]).to_csv(OUT / "bf1_rows.csv", index=False)
    head = subprocess.run(["git", "rev-parse", "--short", "HEAD"], cwd=HERE, capture_output=True, text=True).stdout.strip()
    res = dict(prereg="PREREG_BF1.md", commit=head, window=WINDOW, bar=BAR, lead=lead, rows=rows, description=desc)
    res_file.write_text(json.dumps(res, indent=1))

    if "--again" not in sys.argv:
        with REG.open("a", newline="") as f:
            wr = csv.writer(f)
            for i, r in enumerate(rows, 1):
                wr.writerow([f"BF{i:04d}", "2026-12-03", f"BF1 screen ({head})", r["name"] + " [free data set]", WINDOW,
                             r["days"], r["sharpe"], r["t"], r["t_nw"], r.get("t_2x", ""), r["sharpe_2010_13"],
                             r["sharpe_2019_22"], r["usd_year"], r["usd_total"], r["dd"], "no", "reported"])

    pd.set_option("display.width", 250)
    show = pd.DataFrame(rows)[["name", "days", "sharpe", "t", "t_nw", "t_2x", "sharpe_2010_13", "sharpe_2019_22",
                               "usd_year", "dd"]]
    show["name"] = show["name"].str.slice(0, 60)
    print(show.to_string(index=False))
    print("LEAD" if lead else "NOT A LEAD", "| counted bar", BAR)
    for r in rows:
        print(r["name"][:40], r["usd_by_year"])
    print(json.dumps(desc, indent=1))


if __name__ == "__main__":
    main()
