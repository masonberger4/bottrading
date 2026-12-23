"""Mase's rule: long ES from Tuesday 15:59 to Wednesday 15:59 New York, no stop. The rule is PREREG.md, word for word.

    python3 runs/tuewed/tuewed.py      # needs pyarrow; writes results/ and registry.csv

`marks`, `holds` and `summary` are pure and tested on synthetic bars (tests/test_tuewed.py).
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path[:0] = [str(ROOT / "runs/loop"), str(ROOT / "runs/profit")]

COST = {"ES": 4.50 + 2.80 + 12.50, "MES": 4.50 + 0.74 + 1.25}    # $ a round trip at Schwab
POINT = {"ES": 50.0, "MES": 5.0}
STAKE = 1000.0
HOLDS = {(0, 1): "Mon-Tue", (1, 2): "Tue-Wed", (2, 3): "Wed-Thu", (3, 4): "Thu-Fri", (4, 0): "Fri-Mon"}
PERIODS = {"2010-13": ("2010", "2013"), "2019-22": ("2019", "2022")}


def marks(bars: pd.DataFrame, sessions: pd.DatetimeIndex) -> pd.DataFrame:
    """One row a NYSE session: the open of the 15:59 bar, or of the 12:59 bar on an early close (no bar 13:30 to 16:00)."""
    hm = bars.index.hour * 100 + bars.index.minute
    day = pd.DatetimeIndex(bars.index.tz_localize(None).normalize())

    def at(t):
        m = hm == t
        return bars.loc[m, ["open", "instrument_id"]].set_axis(day[m])

    afternoon = pd.Series(1, index=day[(hm >= 1330) & (hm < 1600)]).groupby(level=0).size()
    out = at(1559).reindex(sessions)
    early = sessions[~sessions.isin(afternoon.index)]
    out.loc[early] = at(1259).reindex(early)
    out["early"] = out.index.isin(early)
    return out


def holds(sessions: pd.DatetimeIndex) -> pd.DataFrame:
    """Every hold between adjacent weekdays that are both sessions: entry, exit and its name."""
    s, rows = set(sessions), []
    for d in sessions:
        x = d + pd.Timedelta(days=3 if d.weekday() == 4 else 1)
        if x in s and (d.weekday(), x.weekday()) in HOLDS:
            rows.append((d, x, HOLDS[d.weekday(), x.weekday()]))
    return pd.DataFrame(rows, columns=["entry", "exit", "hold"])


def summary(x: pd.Series) -> dict:
    """Mean, t, win rate, extremes and the drawdown of the running sum (from a start at zero)."""
    x = x.dropna()
    eq = np.concatenate([[0.0], x.cumsum().to_numpy()])
    return dict(n=len(x), mean=float(x.mean()), t=float(x.mean() / x.std(ddof=1) * np.sqrt(len(x))), win=float((x > 0).mean()),
                total=float(x.sum()), worst=float(x.min()), best=float(x.max()), sd=float(x.std(ddof=1)),
                drawdown=float((eq - np.maximum.accumulate(eq)).min()))


def welch(a: pd.Series, b: pd.Series) -> float:
    return float((a.mean() - b.mean()) / np.sqrt(a.var(ddof=1) / len(a) + b.var(ddof=1) / len(b)))


def es_trades(sessions: pd.DatetimeIndex) -> tuple[pd.DataFrame, dict]:
    import fut_hist as FH
    full = FH.load_full("ES")
    bars = FH.traded(full).join(full["instrument_id"])
    mk = marks(bars, sessions)
    h = holds(sessions)
    p, q = mk.loc[h["entry"]].reset_index(drop=True), mk.loc[h["exit"]].reset_index(drop=True)
    h["buy"], h["sell"], h["early"] = p["open"], q["open"], p["early"] | q["early"]
    h["rolled"] = p["instrument_id"] != q["instrument_id"]
    ok = h["buy"].notna() & h["sell"].notna()
    note = dict(no_price=[f"{e:%Y-%m-%d} {n}" for e, n in h.loc[~ok, ["entry", "hold"]].to_numpy()],
                early_sessions=[f"{d:%Y-%m-%d}" for d in mk.index[mk["early"]]],
                rolled_dropped=h.loc[ok & h["rolled"], "hold"].value_counts().to_dict())
    h = h[ok & ~h["rolled"]].drop(columns="rolled").reset_index(drop=True)
    h["points"] = h["sell"] - h["buy"]
    h["ret"] = h["points"] / h["buy"]
    for c in COST:
        h[f"usd_{c}"] = h["points"] * POINT[c] - COST[c]
        h[f"net_{c}"] = h["ret"] - COST[c] / (POINT[c] * h["buy"])
    return h, note


def fomc_days() -> set:
    a = pd.read_csv(ROOT / "data/mentorship/fomc_dates_2010_2015.csv", comment="#")["date"]
    b = pd.read_csv(ROOT / "data/mentorship/macro_risk_dates.csv", comment="#")
    return set(pd.to_datetime(pd.concat([a, b.loc[b["tag"] == "fomc", "date"]])))


def per(x: pd.Series, when: pd.Series, period: str) -> pd.Series:
    a, z = PERIODS[period]
    return x[(when.dt.year >= int(a)) & (when.dt.year <= int(z))]


def main() -> None:
    import daily_data as DD
    spy = DD.returns(("SPY",))["SPY"].dropna()
    first = spy.index.min()
    sessions = spy.index[(spy.index >= "2010-09-01")]
    h, note = es_trades(sessions)
    is_tw = h["hold"] == "Tue-Wed"
    tw, rest = h[is_tw], h[~is_tw]
    out = {"note": note, "years": f"{tw['entry'].min():%Y-%m-%d} to {tw['exit'].max():%Y-%m-%d}, 2014-18 left out"}

    bp = lambda x: summary(x * 1e4)
    out["bp"] = {c: {"all": bp(tw[c]), **{p: bp(per(tw[c], tw["exit"], p)) for p in PERIODS}} for c in ("ret", "net_ES", "net_MES")}
    out["usd"] = {"$1,000 a trade, before costs": summary(tw["ret"] * STAKE), "$1,000 a trade, at MES cost rate": summary(tw["net_MES"] * STAKE),
                  "one MES": summary(tw["usd_MES"]), "one ES": summary(tw["usd_ES"])}
    out["usd_by_period"] = {p: {c: summary(per(tw[f"usd_{c}"], tw["exit"], p)) for c in COST} for p in PERIODS}
    out["holds_bp"] = {n: {"all": bp(g["ret"]), **{p: bp(per(g["ret"], g["exit"], p)) for p in PERIODS}} for n, g in h.groupby("hold")}
    out["against_other_days"] = {"other mean bp": float(rest["ret"].mean() * 1e4), "t of difference": welch(tw["ret"], rest["ret"])}

    y = tw.groupby(tw["exit"].dt.year)
    out["by_year"] = {int(k): dict(n=len(g), mean_bp=float(g["ret"].mean() * 1e4), usd_1000=float(g["ret"].sum() * STAKE),
                                   usd_MES=float(g["usd_MES"].sum()), usd_ES=float(g["usd_ES"].sum())) for k, g in y}
    fed = tw["exit"].isin(fomc_days())
    out["fed_wednesdays_bp"] = {"fed": bp(tw.loc[fed, "ret"]), "not fed": bp(tw.loc[~fed, "ret"]),
                                **{f"{k} {p}": bp(per(tw.loc[m, "ret"], tw.loc[m, "exit"], p)) for k, m in (("fed", fed), ("not fed", ~fed)) for p in PERIODS}}
    out["worst_five"] = [dict(entry=f"{r.entry:%Y-%m-%d}", pct=r.ret * 100, usd_1000=r.ret * STAKE, usd_MES=r.usd_MES, usd_ES=r.usd_ES)
                         for r in tw.nsmallest(5, "ret").itertuples()]
    out["early_close_trades"] = int(tw["early"].sum())

    old = spy[spy.index < "2010-09-01"]
    ex = (old - DD.cash_daily().reindex(old.index)).dropna()
    hs = holds(pd.DatetimeIndex([first - pd.offsets.BDay(1)]).append(old.index))
    hs["ret"] = hs["exit"].map(ex)
    hs = hs.dropna()
    out["spy_1993_2010_bp"] = {n: bp(g["ret"]) for n, g in hs.groupby("hold")}
    s_tw, s_rest = hs.loc[hs["hold"] == "Tue-Wed", "ret"], hs.loc[hs["hold"] != "Tue-Wed", "ret"]
    out["spy_1993_2010_against_other_days"] = {"other mean bp": float(s_rest.mean() * 1e4), "t of difference": welch(s_tw, s_rest)}

    m = out["bp"]["net_MES"]
    checks = {"a: t >= 2 after MES costs": m["all"]["t"] >= 2, "b: positive in both periods": min(m[p]["mean"] for p in PERIODS) > 0,
              "c: beats the other days": out["bp"]["ret"]["all"]["mean"] > out["against_other_days"]["other mean bp"]}
    out["checks"], out["passes"] = checks, all(checks.values())

    rows = [("TW0001", "Tue-Wed ES, Schwab E-mini all in", out["bp"]["net_ES"], "no"),
            ("TW0002", "Tue-Wed ES, Schwab micro all in", m, "yes"),
            ("TW0003", "Tue-Wed SPY less bills, 1993-02..2010-08, no costs", {"all": out["spy_1993_2010_bp"]["Tue-Wed"]}, "no")]
    rows += [(f"TW{4 + i:04d}", f"control {n} ES, no costs", out["holds_bp"][n], "no")
             for i, n in enumerate(("Mon-Tue", "Wed-Thu", "Thu-Fri", "Fri-Mon"))]
    reg = [dict(id=i, date="2026-12-23", name=n, trades=v["all"]["n"], mean_bp=round(v["all"]["mean"], 2), t=round(v["all"]["t"], 2),
                **{f"mean_bp_{p}": round(v[p]["mean"], 2) if p in v else "" for p in PERIODS}, judged=j,
                verdict=("PASS" if out["passes"] else "not shown") if j == "yes" else "reported") for i, n, v, j in rows]
    (HERE / "results").mkdir(exist_ok=True)
    pd.DataFrame(reg).to_csv(HERE / "registry.csv", index=False)
    tw.drop(columns="hold").round(6).to_csv(HERE / "results/trades.csv", index=False)
    (HERE / "results/result.json").write_text(json.dumps(out, indent=1, default=float) + "\n")
    print(json.dumps(out, indent=1, default=float))


if __name__ == "__main__":
    main()
