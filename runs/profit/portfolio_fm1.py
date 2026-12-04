"""Profit lane FM1: score the pre-registered rows of PREREG_FM1.md once; write results/fm1_* and append registry.csv.

    python3 runs/profit/portfolio_fm1.py --dry     # plumbing check: ETF returns replaced by random numbers, gap events
                                                   # drawn at random; prints only, writes nothing
    python3 runs/profit/portfolio_fm1.py           # the one real run; do not run again to choose

Five forum strategies (FM-A QQQ dip-buy, FM-B In & Out, FM-C TQQQ For The Long Term, FM-D RSI(2), FM-E gap-up short).
Statistics are P1's (daily returns, the day is the cluster; dollars at $1,000 a day of standard deviation).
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
import fm_rules as R  # noqa: E402
import forum_data as FD  # noqa: E402
import portfolio as PF  # noqa: E402

OUT = HERE / "results"
PREREG = "FM1 (d07683a)"
ALPACA_DAILY = Path("/mnt/project-files/mentorship/data/alpaca_sip/daily_raw_2016_2021.parquet")
E_SPLIT = pd.Timestamp("2019-01-01")


def ols_alpha(y: pd.Series, X: pd.DataFrame) -> dict:
    df = pd.concat([y, X], axis=1, join="inner").dropna()
    A = np.c_[np.ones(len(df)), df.iloc[:, 1:].to_numpy()]
    b, *_ = np.linalg.lstsq(A, df.iloc[:, 0].to_numpy(), rcond=None)
    res = df.iloc[:, 0].to_numpy() - A @ b
    se = np.sqrt(res.var(ddof=A.shape[1]) * np.linalg.inv(A.T @ A)[0, 0])
    return dict(betas=[round(float(v), 3) for v in b[1:]], alpha_yr_pct=round(float(b[0] * 252 * 100), 2),
                alpha_t=round(float(b[0] / se), 2))


def etf_rule(w: pd.DataFrame, ret: pd.DataFrame, cash: pd.Series, start: str | None = None, keep=None) -> dict:
    """Net daily series (CHOOSE days) at 1x and 2x costs and a day late, plus the gross series and exposure.
    `keep` (default: the CHOOSE guard) is replaced only by look_fm1.py for its approved window."""
    out = {}
    for key, kw in (("x1", {}), ("x2", {"cost_mult": 2.0}), ("late", {"late": 1})):
        s = R.score(w, ret, cash, FD.SIDE_BP, **kw)
        if start:
            s = s[s.index >= pd.Timestamp(start)]
        out[key] = (keep or FD.choose)(s)
    return out


def base_row(name: str, x: pd.Series, x2: pd.Series, cut=PF.EARLY_END, cut2=PF.LATE_START) -> dict:
    """PF.row without its verdict, and safe when one of the two periods is empty (a sub-window row)."""
    r = dict(name=name, **PF.stats(x))
    a, z = x[x.index < cut], x[x.index >= cut2]
    r["sharpe_2010_13"] = PF.stats(a)["sharpe"] if len(a) > 30 else ""        # the first period of the row's window
    r["sharpe_2019_22"] = PF.stats(z)["sharpe"] if len(z) > 30 else ""        # the second period
    r["t_2x"] = PF.stats(x2)["t"]
    return r


def etf_row(name: str, sc: dict, bench: pd.DataFrame, lead: bool = False, postpub: pd.Series | None = None) -> dict:
    x = sc["x1"]["net"]
    r = base_row(name, x, sc["x2"]["net"])
    r["t_day_late"] = PF.stats(sc["late"]["net"])["t"]
    al = ols_alpha(x, bench)
    r.update(alpha_t=al["alpha_t"], alpha_yr_pct=al["alpha_yr_pct"], betas=al["betas"])
    r["share_of_days_held"] = round(float((sc["x1"]["exposure"] > 0).mean()), 3)
    if lead:
        a, z = PF.split(x)
        ok = r["t"] >= 2 and a.mean() > 0 and z.mean() > 0 and r["t_2x"] > 0 and r["alpha_t"] >= 2
        if postpub is not None:
            ok = ok and postpub.mean() > 0
        r["verdict"] = "LEAD (to the coordinator; not a confirmed result)" if ok else "not a lead: closed as posted"
        r["counted_bar"] = f"t {r['t']} against {PF.BAR}"
    return r


def e_row(name: str, x: pd.Series, x2: pd.Series, lead: bool = False) -> dict:
    r = base_row(name, x, x2, E_SPLIT, E_SPLIT)                              # periods here: 2016-18, 2019-21
    a, z = x[x.index < E_SPLIT], x[x.index >= E_SPLIT]
    if lead:
        ok = r["t"] >= 2 and a.mean() > 0 and z.mean() > 0 and r["t_2x"] > 0
        r["verdict"] = ("LEAD (borrow and halts untested; to the coordinator)" if ok else "not a lead: closed as posted")
        r["counted_bar"] = f"t {r['t']} against {PF.BAR}"
    return r


def usd_year(x: pd.Series) -> dict:
    return {str(y): round(float(v)) for y, v in (x / x.std(ddof=1) * 1000).groupby(x.index.year).sum().items()}


def main(dry: bool = False) -> None:
    rng = np.random.default_rng(7)
    cash = FD.cash_all()

    def rets(tickers):
        r = FD.total_returns(tickers)
        if dry:
            r = pd.DataFrame(rng.normal(0.0, 0.01, r.shape), index=r.index, columns=r.columns).where(r.notna())
        return r

    excess = lambda r: r.sub(cash.reindex(r.index).ffill().fillna(0.0), axis=0)   # noqa: E731

    # FM-A
    qb, qr = FD.bars("QQQ"), rets(("QQQ",))
    a1 = etf_rule(pd.DataFrame({"QQQ": R.pos_a(qb)}), qr, cash)
    a2 = etf_rule(pd.DataFrame({"QQQ": R.pos_a(qb, 300)}), qr, cash)
    bq = excess(qr)
    # FM-D
    sc_, sr = FD.bars("SPY")["close"], rets(("SPY",))
    dd = etf_rule(pd.DataFrame({"SPY": R.pos_d(sc_)}), sr, cash, start="1994-01-01")
    bs = excess(sr)
    # FM-B
    wb = R.inout(FD.closes(FD.FM_B))
    br = rets(("SPY", "TLT", "IEF"))
    bb = etf_rule(wb, br, cash)
    ebr = excess(br)
    bench_b = pd.DataFrame({"SPY": ebr["SPY"], "BOND": 0.5 * ebr["TLT"] + 0.5 * ebr["IEF"]})
    # FM-C
    choice = R.ftlt(FD.closes(FD.FM_C))
    wc = R.weights_from_choice(choice)
    cr = rets(tuple(wc.columns) + (("TQQQ",) if "TQQQ" not in wc.columns else ()))
    cc = etf_rule(wc, cr, cash)
    bt = excess(cr[["TQQQ"]])

    pp_b = bb["x1"]["net"][bb["x1"].index >= pd.Timestamp("2020-11-01")]
    pp_d = dd["x1"]["net"][dd["x1"].index >= pd.Timestamp("2009-01-01")]

    def sub(sc, start):
        return {k: v[v.index >= pd.Timestamp(start)] for k, v in sc.items()}

    rows = [
        etf_row("FM-A1 QQQ dip-buy as posted (posted Sharpe 1.83)", a1, bq),
        etf_row("FM-A2 QQQ dip-buy with the 300-day exit (posted Sharpe 2.11)  [LEAD ROW]", a2, bq, lead=True),
        etf_row("FM-B In & Out, SPY or TLT+IEF (posted Sharpe 1.62)  [LEAD ROW]", bb, bench_b, lead=True, postpub=pp_b),
        etf_row("FM-B after it was posted (2020-11..2022-12)", sub(bb, "2020-11-01"), bench_b),
        etf_row("FM-C TQQQ For The Long Term (posted Sharpe 1.78)  [LEAD ROW]", cc, bt, lead=True),
        etf_row("FM-D Connors RSI(2) on SPY  [LEAD ROW]", dd, bs, lead=True, postpub=pp_d),
        etf_row("FM-D after the book (2009..2013 + 2019-22)", sub(dd, "2009-01-01"), bs),
    ]
    windows = ["1999-03..2013 + 2019-22"] * 2 + ["2008-03..2013 + 2019-22", "2020-11..2022-12", "2011-10..2013 + 2019-22",
                                                 "1994..2013 + 2019-22", "2009..2013 + 2019-22"]

    # FM-E
    d = pd.read_parquet(ALPACA_DAILY)
    days = pd.DatetimeIndex(sorted(d["date"].unique()))
    g = R.gap_table(d)
    del d
    if dry:
        g["gap"] = rng.permutation(g["gap"].to_numpy())
    e = {}
    for key, liq in (("E1", "day"), ("E2", "prior")):
        tr, tr2 = R.gap_trades(g, liq), R.gap_trades(g, liq, 2.0)
        e[key] = dict(tr=tr, x=R.gap_daily(tr, days), x2=R.gap_daily(tr2, days), gross=R.gap_daily(tr, days, "ret_gross"))
    rows += [
        e_row("FM-E1 short gap-ups of 50%+ at the open, day volume $2M+ (periods: 2016-18, 2019-21)  [LEAD ROW]",
              e["E1"]["x"], e["E1"]["x2"], lead=True),
        e_row("FM-E2 the same, prior 20-day volume $200k+ a day (periods: 2016-18, 2019-21)", e["E2"]["x"], e["E2"]["x2"]),
    ]
    windows += ["2016-01..2021-12"] * 2

    def e_extra(key):
        tr = e[key]["tr"]
        return {
            "trades": int(len(tr)), "days with a trade": int((tr.groupby("date").size() > 0).sum()),
            "most trades in a day": int(tr.groupby("date").size().max()) if len(tr) else 0,
            "trades by year": {str(k): int(v) for k, v in tr.groupby(tr["date"].dt.year).size().items()},
            "mean trade return % before costs, after costs": [round(float(tr["ret_gross"].mean() * 100), 2), round(float(tr["ret"].mean() * 100), 2)],
            "median trade return % after costs": round(float(tr["ret"].median() * 100), 2),
            "share of trades in profit after costs": round(float((tr["ret"] > 0).mean()), 3),
            "share stopped out": round(float(tr["stopped"].mean()), 3),
            "worst and best trade % after costs": [round(float(tr["ret"].min() * 100), 1), round(float(tr["ret"].max() * 100), 1)],
            "before costs": PF.stats(e[key]["gross"]),
            "by year ($ at $1k risk a day)": usd_year(e[key]["x"]),
            "median open price, median day dollar volume": [round(float(tr["open"].median()), 2), round(float(tr["usd_day"].median()))],
        }

    held_a2 = a2["x1"]["net"][a2["x1"]["exposure"] > 0]
    extra = {
        "FM-A2 before costs": PF.stats(a2["x1"]["gross"]),
        "FM-A2 Sharpe counting only the days it holds QQQ (how the posted 2.11 may have been computed)":
            round(float(held_a2.mean() / held_a2.std(ddof=1) * np.sqrt(252)), 2),
        "FM-A2 by year ($ at $1k risk a day)": usd_year(a2["x1"]["net"]),
        "holding QQQ on FM-A's days": PF.stats(bq["QQQ"].reindex(a2["x1"].index)),
        "FM-B share of days out of stocks, switches": [round(float((wb["SPY"] == 0).mean()), 3), int((wb["SPY"].diff().abs() > 0).sum())],
        "FM-B before costs": PF.stats(bb["x1"]["gross"]),
        "FM-B by year ($ at $1k risk a day)": usd_year(bb["x1"]["net"]),
        "holding SPY on FM-B's days": PF.stats(bench_b["SPY"].reindex(bb["x1"].index)),
        "FM-C share of days in each fund": choice.value_counts(normalize=True).round(3).to_dict(),
        "FM-C before costs": PF.stats(cc["x1"]["gross"]),
        "FM-C by year ($ at $1k risk a day)": usd_year(cc["x1"]["net"]),
        "FM-C annual return % and volatility % (not scaled)": [PF.stats(cc["x1"]["net"])["ann_ret_pct"], PF.stats(cc["x1"]["net"])["ann_vol_pct"]],
        "holding TQQQ on FM-C's days": PF.stats(bt["TQQQ"].reindex(cc["x1"].index)),
        "FM-D before costs": PF.stats(dd["x1"]["gross"]),
        "FM-D by year ($ at $1k risk a day)": usd_year(dd["x1"]["net"]),
        "holding SPY on FM-D's days": PF.stats(bs["SPY"].reindex(dd["x1"].index)),
        "FM-E1": e_extra("E1"), "FM-E2": e_extra("E2"),
    }
    cols = ["name", "days", "sharpe", "t", "t_nw", "t_2x", "t_day_late", "alpha_t", "alpha_yr_pct", "sharpe_2010_13",
            "sharpe_2019_22", "usd_year", "usd_total", "dd", "share_of_days_held", "verdict"]
    tab = pd.DataFrame(rows).reindex(columns=cols)
    pd.set_option("display.width", 320)
    pd.set_option("display.max_colwidth", 90)
    print(("DRY RUN (random returns, random gap events)\n" if dry else "") + tab.to_string(index=False))
    print(json.dumps(extra, indent=1, default=str))
    if dry:
        return
    OUT.mkdir(exist_ok=True)
    tab.to_csv(OUT / "fm1_rows.csv", index=False)
    (OUT / "fm1_result.json").write_text(json.dumps({"rows": rows, "extra": extra}, indent=1, default=str))
    pd.DataFrame({"FM-A1": a1["x1"]["net"], "FM-A2": a2["x1"]["net"], "FM-B": bb["x1"]["net"], "FM-C": cc["x1"]["net"],
                  "FM-D": dd["x1"]["net"]}).to_csv(OUT / "fm1_daily_etf.csv")
    pd.DataFrame({"FM-E1": e["E1"]["x"], "FM-E2": e["E2"]["x"]}).to_csv(OUT / "fm1_daily_gap.csv")
    keep = ["symbol", "date", "open", "high", "close", "gap", "usd_day", "stopped", "ret_gross", "ret"]
    e["E1"]["tr"][keep].to_csv(OUT / "fm1_trades_e1.csv", index=False)

    reg = HERE / "registry.csv"
    if "FM0001" not in reg.read_text():
        with reg.open("a", newline="") as f:
            w = csv.writer(f)
            for k, (r, wn) in enumerate(zip(rows, windows)):
                w.writerow([f"FM{1 + k:04d}", "2026-12-04", PREREG, r["name"], wn, r["days"], r["sharpe"], r["t"], r["t_nw"],
                            r.get("t_2x", ""), r["sharpe_2010_13"], r["sharpe_2019_22"], r["usd_year"], r["usd_total"], r["dd"],
                            "screen lead row" if "LEAD ROW" in r["name"] else "no", r.get("verdict", "reported")])


if __name__ == "__main__":
    main(dry="--dry" in sys.argv)
