"""Crypto lane C1: score the pre-registered rows of PREREG_C1.md once; write results/c1_* and append ../registry.csv.

    python3 runs/profit/crypto/score_c1.py counts    # coin counts and window dates only (no return)
    python3 runs/profit/crypto/score_c1.py score     # scored once; do not run again to choose

A year is 365 days. Dollars: the daily series scaled so one standard deviation is $1,000.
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
sys.path.insert(0, str(HERE.parent))
import crypto_data as CD  # noqa: E402
import daily_data as DD  # noqa: E402
import xmom as X  # noqa: E402

OUT = HERE / "results"
PREREG = "C1"
HALF = pd.Timestamp("2021-01-01")
BAR = 4.14
C_SPOT, C_PERP = 0.0015, 0.0008
INDEX_PERPS = {"BTCDOMUSDT", "DEFIUSDT", "FOOTBALLUSDT", "BLUEBIRDUSDT", "DOTECOUSDT"}     # baskets, not coins (by type)


def nw_t(x, lags=7):
    x = np.asarray(x, float)
    n = len(x)
    d = x - x.mean()
    v = (d @ d) / n
    for k in range(1, lags + 1):
        v += 2 * (1 - k / (lags + 1)) * (d[k:] @ d[:-k]) / n
    return float(x.mean() / np.sqrt(v / n))


def stats(x: pd.Series) -> dict:
    x = x.dropna()
    n, mu, sd = len(x), x.mean(), x.std(ddof=1)
    usd = x / sd * 1000.0
    eq = usd.cumsum()
    return dict(days=int(n), years=round(n / 365, 2), sharpe=round(float(mu / sd * np.sqrt(365)), 3),
                t=round(float(mu / sd * np.sqrt(n)), 2), t_nw=round(nw_t(x.to_numpy()), 2),
                usd_total=round(float(usd.sum())), usd_year=round(float(usd.sum() / (n / 365))),
                dd=round(float((eq - eq.cummax().clip(lower=0)).min())),
                ann_ret_pct=round(float(mu * 365 * 100), 2), ann_vol_pct=round(float(sd * np.sqrt(365) * 100), 2))


def row(name: str, x: pd.Series, x2: pd.Series | None = None) -> dict:
    x = x.dropna()
    r = dict(name=name, **stats(x))
    a, z = x[x.index < HALF], x[x.index >= HALF]
    if len(a) > 30 and len(z) > 30:
        r["sharpe_pre2021"], r["sharpe_2021_22"] = stats(a)["sharpe"], stats(z)["sharpe"]
    if x2 is not None:
        r["t_2x"] = stats(x2)["t"]
    return r


def bills(index: pd.DatetimeIndex) -> pd.Series:
    """The 13-week bill yield as a simple rate per calendar day, known the day before (a published interest rate)."""
    y = DD._raw(DD.CASH) / 100.0 / 365.0
    cal = pd.date_range(y.index.min(), max(y.index.max(), index.max()), freq="D")
    return y.reindex(cal).ffill().shift(1).reindex(index)


def alpha_t(y: pd.Series, m: pd.Series) -> dict:
    df = pd.concat([y, m], axis=1).dropna()
    Xm = np.c_[np.ones(len(df)), df.iloc[:, 1]]
    b, *_ = np.linalg.lstsq(Xm, df.iloc[:, 0], rcond=None)
    res = df.iloc[:, 0] - Xm @ b
    se = np.sqrt(res.var(ddof=2) * np.linalg.inv(Xm.T @ Xm)[0, 0])
    return dict(beta=round(float(b[1]), 3), alpha_yr_pct=round(float(b[0] * 365 * 100), 2), alpha_t=round(float(b[0] / se), 2))


def at_cost(ls: pd.DataFrame, mult: float) -> pd.Series:
    return ls["gross"] + ls["fund"] - mult * ls["cost"]


def spot_panels():
    syms = CD.all_symbols("spot")
    return X.panels(CD.spot(), lambda s: CD.excluded(s, syms))


def perp_panels():
    syms = CD.all_symbols("um")
    close, qv = X.panels(CD.um(), lambda s: CD.excluded(s, syms) or s in INDEX_PERPS)
    f = CD.funding().pivot(index="date", columns="symbol", values="funding")
    F = pd.DataFrame({c: f[c.split("#")[0]] if c.split("#")[0] in f.columns else np.nan for c in close.columns}).reindex(close.index)
    return close, qv, F


def counts() -> None:
    close, qv = spot_panels()
    uni = X.universe(close, qv)
    d = X.live_days(uni)
    n = uni.sum(axis=1)
    print("spot: bars", close.index[0].date(), "..", close.index[-1].date(), "| coins (after exclusions, gaps split)", close.shape[1])
    print("spot: first live day", uni.index[int(np.argmax(uni.any(axis=1).to_numpy()))].date(), "| scored days", len(d), d[0].date(), "..", d[-1].date(),
          "| years", round(len(d) / 365, 2))
    print("spot: universe size by year (mean):", n[n > 0].groupby(n[n > 0].index.year).mean().round(1).to_dict())
    print("spot: live days with fewer than 30 coins:", int(((n > 0) & (n < 30)).sum()))
    print("spot: coins made by the gap rule:", sorted(c for c in close.columns if "#" in c))
    pc, pq, F = perp_panels()
    pu = X.universe(pc, pq)
    pdays = X.live_days(pu)
    print("perpetuals: bars", pc.index[0].date(), "..", pc.index[-1].date(), "| coins", pc.shape[1],
          "| first live day", pu.index[int(np.argmax(pu.any(axis=1).to_numpy()))].date(), "| scored days", len(pdays),
          "| years", round(len(pdays) / 365, 2), "| funding columns matched", int(F.notna().any().sum()))
    print("perpetuals: coins made by the gap rule:", sorted(c for c in pc.columns if "#" in c))
    c = CD.carry()
    print("carry file:", c.groupby("symbol")["date"].agg(["min", "max", "size"]).to_dict("index"))


def score() -> None:
    OUT.mkdir(exist_ok=True)
    close, qv = spot_panels()
    uni = X.universe(close, qv)
    days, days_late = X.live_days(uni), X.live_days(uni, 1)
    on = lambda x, d=days: x.reindex(d)                           # noqa: E731
    bil = bills(close.index)
    btc = close["BTCUSDT"].pct_change(fill_method=None)

    ls = {k: X.long_short(close, *X.legs_xs(close, uni, k), C_SPOT) for k in (14, 7, 21, 28)}
    late = X.long_short(close, *X.legs_xs(close, uni, 14), C_SPOT, delay=1)
    m1 = ls[14]
    hi, lo = X.legs_xs(close, uni, 14)
    long_leg = X.leg_pnl(close, hi, C_SPOT)
    r6 = long_leg["gross"] - long_leg["cost"] - btc
    r6x = long_leg["gross"] - 2 * long_leg["cost"] - btc

    pc, pq, F = perp_panels()
    pu = X.universe(pc, pq)
    pdays = X.live_days(pu)
    pls = X.long_short(pc, *X.legs_xs(pc, pu, 14), C_PERP, funding=F)

    n = uni.sum(axis=1)
    up = uni & ((close / close.shift(28) - 1) > 0)
    t1 = X.leg_pnl(close, up, C_SPOT, denom=n.where(n > 0, 1))
    expo = (up.sum(axis=1) / n.where(n > 0)).fillna(0).rolling(X.HOLD).mean().shift(1)
    t1e, t1e2 = t1["gross"] - t1["cost"] - bil * expo, t1["gross"] - 2 * t1["cost"] - bil * expo
    ctl = X.leg_pnl(close, uni, C_SPOT)
    ctle = ctl["gross"] - ctl["cost"] - bil

    car = CD.carry()
    carry = {}
    for sym in ("BTCUSDT", "ETHUSDT"):
        c = car[car["symbol"] == sym].set_index("date").sort_index()
        c = c[c.index <= pd.Timestamp("2026-10-31")]
        c["bill"] = bills(c.index)
        c["net"] = c["spread_ret"] + c["funding"] - c["bill"]
        carry[sym] = c

    rows = [
        row("M1 momentum across coins, 14-day sort, top 30 spot, 15 bp a side  [LEAD ROW]", on(at_cost(m1, 1)), on(at_cost(m1, 2))),
        row("M1 a day late", on(at_cost(late, 1), days_late), on(at_cost(late, 2), days_late)),
        row("M1 with a 7-day sort", on(at_cost(ls[7], 1)), on(at_cost(ls[7], 2))),
        row("M1 with a 21-day sort", on(at_cost(ls[21], 1)), on(at_cost(ls[21], 2))),
        row("M1 with a 28-day sort", on(at_cost(ls[28], 1)), on(at_cost(ls[28], 2))),
        row("M1 long side minus bitcoin", on(r6), on(r6x)),
        row("M1 on perpetuals with funding, 8 bp a side", on(at_cost(pls, 1), pdays), on(at_cost(pls, 2), pdays)),
        row("T1 trend: hold each coin when its 28-day return is above zero (excess of bills)", on(t1e), on(t1e2)),
        row("Control: hold the universe in equal dollars (excess of bills)", on(ctle)),
        row("Carry, bitcoin: long spot, short perpetual (excess of bills), 2020..2026-10", carry["BTCUSDT"]["net"]),
        row("Carry, ether: long spot, short perpetual (excess of bills), 2020..2026-10", carry["ETHUSDT"]["net"]),
    ]
    lead = rows[0]
    a = on(at_cost(m1, 1))
    pre, post = a[a.index < HALF], a[a.index >= HALF]
    is_lead = lead["t"] >= 2 and pre.mean() > 0 and post.mean() > 0 and lead["t_2x"] > 0 and rows[1]["t"] > 0
    lead["verdict"] = "LEAD (to the coordinator; not a confirmed result)" if is_lead else "not a lead: closed"
    lead["counted_bar"] = f"t {lead['t']} against {BAR}"
    t1_alpha = alpha_t(on(t1e), on(ctle))
    rows[7]["verdict"] = "LEAD (alpha t >= 2)" if t1_alpha["alpha_t"] >= 2 else "not a lead (alpha t below 2)"

    last24 = {}
    for sym, c in carry.items():
        z = c["net"][c.index >= pd.Timestamp("2024-12-01")]
        last24[sym] = dict(stats(z), funding_yr_pct=round(float(c["funding"][z.index].mean() * 365 * 100), 2),
                           bill_yr_pct=round(float(c["bill"][z.index].mean() * 365 * 100), 2))
    alive = all(v["t"] >= 2 and v["ann_ret_pct"] > 0 for v in last24.values())
    for k in (9, 10):
        rows[k]["verdict"] = "ALIVE on the last 24 months" if alive else "not alive on the last 24 months: closed"

    g = on(m1)
    usd_year = lambda x: {str(y): round(float(v)) for y, v in (x / x.std(ddof=1) * 1000).groupby(x.index.year).sum().items()}  # noqa: E731
    wk = a.rolling(7).sum()
    by_year_carry = {}
    for sym, c in carry.items():
        by_year_carry[sym] = {str(y): dict(funding_pct=round(float(d["funding"].sum() * 100), 2), spread_pct=round(float(d["spread_ret"].sum() * 100), 2),
                                           bill_pct=round(float(d["bill"].sum() * 100), 2), net_pct=round(float(d["net"].sum() * 100), 2),
                                           days=int(len(d)), share_days_funding_negative=round(float((d["funding"] < 0).mean()), 3))
                              for y, d in c.groupby(c.index.year)}
    extra = {
        "window": [str(days[0].date()), str(days[-1].date())], "perpetual window": [str(pdays[0].date()), str(pdays[-1].date())],
        "M1 gross (no costs)": stats(g["gross"]),
        "M1 cost a year, percent of $1 a side": round(float(g["cost"].mean() * 365 * 100), 2),
        "M1 dollars traded a week per $1 a side (both legs)": round(float(g["cost"].mean() * 7 / C_SPOT), 2),
        "M1 break-even cost, bp a side": round(float(g["gross"].mean() / (g["cost"].mean() / C_SPOT) * 1e4), 1),
        "M1 at 40 bp a side": stats(on(at_cost(m1, 0.0040 / C_SPOT))),
        "M1 long side alone (net, before bills)": stats(g["long"]), "M1 short side alone (net)": stats(g["short"]),
        "M1 long side: mean bp a day; short side: mean bp a day; bitcoin: mean bp a day":
            [round(float(g["long"].mean() * 1e4), 2), round(float(g["short"].mean() * 1e4), 2), round(float(on(btc).mean() * 1e4), 2)],
        "M1 by year ($ at $1k risk a day)": usd_year(a),
        "M1 percent a year on $1 a side, yearly swing, worst week %, worst drawdown %":
            [lead["ann_ret_pct"], lead["ann_vol_pct"], round(float(wk.min() * 100), 1), round(float((a.cumsum() - a.cumsum().cummax()).min() * 100), 1)],
        "M1 correlation with bitcoin, with the control": [round(float(a.corr(on(btc))), 3), round(float(a.corr(on(ctle))), 3)],
        "M1 against bitcoin": alpha_t(a, on(btc)),
        "long side minus bitcoin, against bitcoin": alpha_t(on(r6), on(btc)),
        "perpetual row: gross, funding earned a year %, cost a year %":
            [stats(on(pls["gross"], pdays)), round(float(on(pls["fund"], pdays).mean() * 365 * 100), 2), round(float(on(pls["cost"], pdays).mean() * 365 * 100), 2)],
        "spot M1 on the perpetual window (for comparison)": stats(a.reindex(pdays).dropna()),
        "T1 against the control": t1_alpha, "T1 share of the universe held (mean)": round(float(on(expo).mean()), 3),
        "T1 by year ($ at $1k risk a day)": usd_year(on(t1e)), "control by year ($ at $1k risk a day)": usd_year(on(ctle)),
        "carry, last 23 months (2024-12..2026-10)": last24,
        "carry by year (percent of $1, not annualised)": by_year_carry,
    }
    cols = ["name", "days", "sharpe", "t", "t_nw", "t_2x", "sharpe_pre2021", "sharpe_2021_22", "usd_year", "usd_total", "dd", "ann_ret_pct", "ann_vol_pct", "verdict"]
    tab = pd.DataFrame(rows).reindex(columns=cols)
    pd.set_option("display.width", 300)
    pd.set_option("display.max_colwidth", 90)
    print(tab.to_string(index=False))
    print(json.dumps(extra, indent=1, default=str))
    tab.to_csv(OUT / "c1_rows.csv", index=False)
    (OUT / "c1_result.json").write_text(json.dumps({"rows": rows, "extra": extra}, indent=1, default=str))
    pd.DataFrame({"M1": a, "M1_day_late": on(at_cost(late, 1), days_late), "M1_long_minus_btc": on(r6), "T1": on(t1e),
                  "control": on(ctle), "M1_perp": on(at_cost(pls, 1), pdays)}).to_csv(OUT / "c1_daily.csv")
    pd.DataFrame({"carry_btc": carry["BTCUSDT"]["net"], "carry_eth": carry["ETHUSDT"]["net"]}).to_csv(OUT / "c1_carry_daily.csv")

    win = f"{days[0].date()}..2022-12"
    windows = [win] * 6 + [f"{pdays[0].date()}..2022-12"] + [win] * 2 + ["2020..2026-10"] * 2
    reg = HERE.parent / "registry.csv"
    if "CR0001" not in reg.read_text():
        with reg.open("a", newline="") as f:
            w = csv.writer(f)
            for k, (r, wn) in enumerate(zip(rows, windows)):
                w.writerow([f"CR{1 + k:04d}", "2026-12-03", PREREG, r["name"], wn, r["days"], r["sharpe"], r["t"], r["t_nw"],
                            r.get("t_2x", ""), "", "", r["usd_year"], r["usd_total"], r["dd"],
                            "lead row" if k == 0 else "no", r.get("verdict", "reported")])


if __name__ == "__main__":
    {"counts": counts, "score": score}[sys.argv[1]]()
