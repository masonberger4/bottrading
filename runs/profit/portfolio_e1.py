"""Profit lane E1: score the eight pre-registered rows of PREREG_E1.md ONCE and write the registry and result files.

    python3 runs/profit/portfolio_e1.py          # refuses to run again once results/e1_result.json exists
    python3 runs/profit/portfolio_e1.py --again  # reproduces the same rows (never to choose anything)

Every statistic is on daily returns of CHOOSE days (the day is the cluster). Dollars: a row is scaled so one day's
standard deviation is $1,000. An exploratory screen on survivor data: no row here is a judged row.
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
import earn_data as ED  # noqa: E402
import earn_event as EE  # noqa: E402
import earn_prices as EP  # noqa: E402

OUT = HERE / "results"
REG = HERE / "registry.csv"
EARLY_END, LATE_START = pd.Timestamp("2014-01-01"), pd.Timestamp("2019-01-01")
START = pd.Timestamp("2010-01-01")
BAR = 4.14
WINDOW = "2010..2013 + 2019-22"


def nw_t(x: np.ndarray, lags: int = 5) -> float:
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
    if not sd > 0:                                           # a row that was never in (too few names every day)
        return dict(days=int(n), sharpe=float("nan"), t=float("nan"), t_nw=float("nan"), usd_total=0, usd_year=0,
                    dd=0, ann_ret_pct=0.0, ann_vol_pct=0.0)
    usd = x / sd * 1000.0
    eq = usd.cumsum()
    yrs = n / 252.0
    return dict(days=int(n), sharpe=round(float(mu / sd * np.sqrt(252)), 3),
                t=round(float(mu / sd * np.sqrt(n)), 2), t_nw=round(nw_t(x.to_numpy()), 2),
                usd_total=round(float(usd.sum())), usd_year=round(float(usd.sum() / yrs)),
                dd=round(float((eq - eq.cummax().clip(lower=0)).min())),
                ann_ret_pct=round(float(mu * 252 * 100), 2), ann_vol_pct=round(float(sd * np.sqrt(252) * 100), 2))


def sharpe(x: pd.Series) -> float:
    return round(float(x.mean() / x.std(ddof=1) * np.sqrt(252)), 3) if len(x) > 2 and x.std(ddof=1) > 0 else float("nan")


def row(name: str, x: pd.Series, x2: pd.Series | None = None) -> dict:
    x = EP.returns_guard(x[x.index >= START])
    r = dict(name=name, **stats(x))
    r["sharpe_2010_13"], r["sharpe_2019_22"] = sharpe(x[x.index < EARLY_END]), sharpe(x[x.index >= LATE_START])
    r["mean_2010_13_bp"] = round(float(x[x.index < EARLY_END].mean() * 1e4), 3)
    r["mean_2019_22_bp"] = round(float(x[x.index >= LATE_START].mean() * 1e4), 3)
    if x2 is not None:
        x2 = x2[x2.index >= START]
        r["t_2x"] = round(float(x2.mean() / x2.std(ddof=1) * np.sqrt(len(x2))), 2) if x2.std(ddof=1) > 0 else float("nan")
        r["sharpe_2x"] = sharpe(x2)
    sd = x.std(ddof=1)
    r["usd_by_year"] = ({str(y): round(float(v)) for y, v in (x / sd * 1000).groupby(x.index.year).sum().items()}
                        if sd > 0 else {})
    return r, x


def month_t(val: np.ndarray, d0: np.ndarray, days: pd.DatetimeIndex) -> dict:
    """Event-level mean with the month of D0 as the cluster (description)."""
    if len(val) == 0:
        return dict(n=0)
    s = pd.Series(val, index=days[d0].to_period("M"))
    mm = s.groupby(level=0).mean()
    return dict(n=int(len(s)), mean_pct=round(float(s.mean() * 100), 3), months=int(len(mm)),
                t_month=round(float(mm.mean() / mm.std(ddof=1) * np.sqrt(len(mm))), 2))


def main():
    res_file = OUT / "e1_result.json"
    if res_file.exists() and "--again" not in sys.argv:
        sys.exit("e1 has been scored; see results/e1_result.json (PREREG_E1: scored once)")
    cal = ED.calendar()
    m = EE.market()
    ev = EE.events(cal, m)
    d0 = ev["d0"].to_numpy()
    pos = ev[m.days[d0 + 2] >= START]                    # 2009 feeds breakpoints only: no position from a 2009 event
    sm, bg = pos[pos["group"] == "SMALL"], pos[pos["group"] == "BIG"]
    prem = bg[m.days[bg["d0"].to_numpy() - 1] >= START]
    legs = {
        "top": EE.leg(sm[sm["comp"] >= 9], m, 2, 60), "bot": EE.leg(sm[sm["comp"] <= 3], m, 2, 60),
        "top_nf": EE.leg(sm[sm["comp"] >= 9], m, 2, 60, use_filter=False),
        "bot_nf": EE.leg(sm[sm["comp"] <= 3], m, 2, 60, use_filter=False),
        "surp_top": EE.leg(sm[sm["surp5"] == 5], m, 2, 60), "surp_bot": EE.leg(sm[sm["surp5"] == 1], m, 2, 60),
        "ear_top": EE.leg(sm[sm["ear5"] == 5], m, 2, 60), "ear_bot": EE.leg(sm[sm["ear5"] == 1], m, 2, 60),
        "top6": EE.leg(sm[sm["comp"] >= 9], m, 2, 6), "bot6": EE.leg(sm[sm["comp"] <= 3], m, 2, 6),
        "big_top": EE.leg(bg[bg["comp"] >= 9], m, 2, 60), "big_bot": EE.leg(bg[bg["comp"] <= 3], m, 2, 60),
        "prem": EE.leg(prem, m, -1, 1, open_entry=False),
    }
    L = legs
    spec = [
        ("EA0001", "E1 drift, SMALL, composite, days 2-60, TOP minus BOTTOM, no costs  [LEAD ROW]", EE.spread(L["top"], L["bot"], m), None),
        ("EA0002", "E1 drift, SMALL, composite, days 2-60, TOP hedged with IWM, after costs", EE.hedged(L["top"], m, "IWM"), EE.hedged(L["top"], m, "IWM", 2.0)),
        ("EA0003", "E1 drift, SMALL, surprise alone, days 2-60, top minus bottom fifth, no costs", EE.spread(L["surp_top"], L["surp_bot"], m), None),
        ("EA0004", "E1 drift, SMALL, announcement return alone, days 2-60, top minus bottom fifth, no costs", EE.spread(L["ear_top"], L["ear_bot"], m), None),
        ("EA0005", "E1 drift, SMALL, composite, days 2-6, TOP minus BOTTOM, no costs", EE.spread(L["top6"], L["bot6"], m), None),
        ("EA0006", "E1 drift, BIG, composite, days 2-60, TOP minus BOTTOM, no costs (control)", EE.spread(L["big_top"], L["big_bot"], m), None),
        ("EA0007", "E1 announcement premium, BIG, days -1..+1, hedged with SPY, no costs", EE.hedged(L["prem"], m, "SPY", costs=False), None),
        ("EA0008", "E1 announcement premium, BIG, days -1..+1, hedged with SPY, after costs", EE.hedged(L["prem"], m, "SPY"), EE.hedged(L["prem"], m, "SPY", 2.0)),
    ]
    rows, daily = [], {}
    for rid, name, x, x2 in spec:
        r, xs = row(name, x, x2)
        r["id"] = rid
        rows.append(r)
        daily[rid] = xs
    r1, r2, r8 = rows[0], rows[1], rows[7]
    drift_lead = bool(r1["t"] >= 2 and r1["mean_2010_13_bp"] > 0 and r1["mean_2019_22_bp"] > 0
                      and r2["mean_2010_13_bp"] > 0 and r2["mean_2019_22_bp"] > 0)
    prem_lead = bool(r8["t"] >= 2 and r8["mean_2010_13_bp"] > 0 and r8["mean_2019_22_bp"] > 0)
    rows[0]["verdict"] = "LEAD (screen only)" if drift_lead else "not a lead: purchase not recommended for this family"
    rows[7]["verdict"] = "LEAD (screen only)" if prem_lead else "not a lead"
    for r in rows:
        r.setdefault("verdict", "reported")

    # description
    ch = m.choose
    iwm = m.ret[:, m.col("IWM")]

    def leg_desc(lg: EE.Leg) -> dict:
        inn = np.isfinite(lg.ret) & ch & (m.days >= START)
        ex = (lg.ret - iwm)[inn]
        return dict(positions=lg.n_pos, filtered=lg.n_filtered, days_in=int(inn.sum()),
                    avg_names=round(float(lg.count[inn].mean()), 1) if inn.any() else 0,
                    vs_iwm_ann_pct=round(float(ex.mean() * 252 * 100), 2) if inn.any() else None,
                    vs_iwm_t=round(float(ex.mean() / ex.std(ddof=1) * np.sqrt(len(ex))), 2) if inn.sum() > 2 else None,
                    largest_position_day_pct=round(lg.big_day * 100, 1),
                    event_abnormal=month_t(lg.ev_ret - lg.ev_iwm, lg.ev_d0, m.days))

    sc = ev[ev["scored"] & (m.days[ev["d0"].to_numpy()] >= START)]
    by_year = sc.groupby([m.days[sc["d0"].to_numpy()].year, "group"]).size().unstack(fill_value=0)
    cal_ch = cal[EP.in_choose(cal["date"]) & (cal["date"] >= START)]
    r1_nf, _ = row("row 1 without the bad-tick filter", EE.spread(L["top_nf"], L["bot_nf"], m))
    desc = {
        "events_by_year": {str(y): {g: int(v) for g, v in r.items()} for y, r in by_year.iterrows()},
        "calendar_rows_choose": int(len(cal_ch)), "eligible_scored": int(len(sc)),
        "eligible_share": round(len(sc) / max(1, len(cal_ch)), 3),
        "with_composite": {g: int(sc.loc[sc["group"] == g, "comp"].notna().sum()) for g in ("SMALL", "BIG")},
        "legs": {k: leg_desc(v) for k, v in L.items()},
        "row1_without_filter": {k: r1_nf[k] for k in ("sharpe", "t", "t_nw", "sharpe_2010_13", "sharpe_2019_22")},
        "bar": BAR, "drift_lead": drift_lead, "premium_lead": prem_lead,
    }
    OUT.mkdir(exist_ok=True)
    res_file.write_text(json.dumps({"rows": rows, "description": desc}, indent=1))
    pd.DataFrame(daily).to_csv(OUT / "e1_daily.csv", float_format="%.8f")
    cols = ["id", "name", "days", "sharpe", "t", "t_nw", "t_2x", "sharpe_2010_13", "sharpe_2019_22", "usd_year",
            "usd_total", "dd", "ann_ret_pct", "ann_vol_pct", "verdict"]
    pd.DataFrame(rows).reindex(columns=cols).to_csv(OUT / "e1_rows.csv", index=False)
    if "--again" not in sys.argv:
        import subprocess
        sha = subprocess.run(["git", "log", "-1", "--format=%h", "--", str(HERE / "PREREG_E1.md")],
                             capture_output=True, text=True, cwd=HERE).stdout.strip()
        with REG.open("a", newline="") as f:
            w = csv.writer(f)
            for r in rows:
                w.writerow([r["id"], pd.Timestamp.now(tz="UTC").date().isoformat(), f"E1 screen ({sha})", r["name"], WINDOW,
                            r["days"], r["sharpe"], r["t"], r["t_nw"], r.get("t_2x", ""), r["sharpe_2010_13"],
                            r["sharpe_2019_22"], r["usd_year"], r["usd_total"], r["dd"],
                            "screen lead row" if r["id"] == "EA0001" else "no", r["verdict"]])
    pd.set_option("display.width", 250)
    print(pd.DataFrame(rows).reindex(columns=cols).to_string(index=False))
    print(json.dumps(desc, indent=1))


if __name__ == "__main__":
    main()
