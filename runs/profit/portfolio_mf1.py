"""Profit lane MF1: score the 24 pre-registered rows of PREREG_MF1.md ONCE.

    python3 runs/profit/portfolio_mf1.py --dry     # plumbing check on random returns; prints, writes nothing
    python3 runs/profit/portfolio_mf1.py           # THE RUN: prints the table, writes results/mf1_* and the registry

Do not run again to choose. Every result is on SURVIVORS (funds that exist today).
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
import mf_data as MD  # noqa: E402
import mf_trend as MT  # noqa: E402
import portfolio as PF  # noqa: E402
import s2_tsmom as S2  # noqa: E402

OUT = HERE / "results"
PREREG = "MF1 (effc0b6)"
J1, J2 = ("2010-01-01", "2014-01-01"), ("2019-01-01", "2023-01-01")
EA, EB = ("2000-01-01", "2005-01-01"), ("2005-01-01", "2010-01-01")
SPANS = (EA, EB, J1, J2)
JUDGED = (J1, J2)
NW = 20
GROUPS = ("HY", "LOAN", "MUNI", "EM")


def cut(x, spans):
    return x[MD.in_spans(x.index, spans)]


def monthly(x: pd.Series) -> pd.Series:
    return x.groupby(x.index.to_period("M")).sum()


def msharpe(x: pd.Series) -> float:
    m = monthly(x.dropna())
    return round(float(m.mean() / m.std(ddof=1) * np.sqrt(12)), 3) if len(m) > 12 and m.std(ddof=1) > 0 else float("nan")


def alpha_nw(y: pd.Series, X: pd.DataFrame, lags: int = NW) -> dict:
    df = pd.concat([y.rename("y"), X], axis=1).dropna()
    A = np.c_[np.ones(len(df)), df.drop(columns="y").to_numpy()]
    b, *_ = np.linalg.lstsq(A, df["y"].to_numpy(), rcond=None)
    u = df["y"].to_numpy() - A @ b
    xu = A * u[:, None]
    S = xu.T @ xu
    for k in range(1, lags + 1):
        g = xu[k:].T @ xu[:-k]
        S += (1 - k / (lags + 1)) * (g + g.T)
    Ai = np.linalg.inv(A.T @ A)
    V = Ai @ S @ Ai
    return dict(alpha_yr_pct=round(float(b[0] * 252 * 100), 2), alpha_t_nw=round(float(b[0] / np.sqrt(V[0, 0])), 2),
                beta_same_day=round(float(b[1]), 3), days=int(len(df)))


def lagged(x: pd.Series, k: int) -> pd.DataFrame:
    """x of the same day and of each of the k trading days before (inside the series' own dates)."""
    return pd.concat({f"l{i}": x.shift(i) for i in range(k + 1)}, axis=1)


def srow(name: str, x: pd.Series, spans=JUDGED) -> dict:
    x = cut(x.dropna(), spans)
    st = PF.stats(x)
    r = dict(name=name, **st)
    r["t_nw20"] = round(PF.nw_t(x.to_numpy(), NW), 2)
    r["sharpe_monthly"] = msharpe(x)
    for label, sp in (("2010-13", J1), ("2019-22", J2)):
        seg = cut(x, (sp,))
        r[f"sharpe {label}"] = PF.stats(seg)["sharpe"] if len(seg) > 60 else ""
        r[f"sharpe_monthly {label}"] = msharpe(seg) if len(seg) > 60 else ""
        r[f"mean_bp {label}"] = round(float(seg.mean() * 1e4), 3) if len(seg) else ""
    sd_m = float(monthly(x).std(ddof=1) / np.sqrt(21))
    usd = x / sd_m * 1000.0
    eq = usd.cumsum()
    r["usd_year_honest"] = round(float(usd.sum() / st["years"]))
    r["dd_honest"] = round(float((eq - eq.cummax().clip(lower=0)).min()))
    r["capital_for_1k_honest"] = round(1000.0 / sd_m)
    r["by_year_pct"] = {int(y): round(float(v.sum() * 100), 2) for y, v in x.groupby(x.index.year)}
    return r


def build(ret: pd.DataFrame, rf: pd.Series, etf_ret: pd.DataFrame, funds: pd.DataFrame) -> dict:
    """Every row's daily series (all open dates) from fund returns, bills and ETF returns."""
    cal = ret.index
    rfc = rf.reindex(cal).ffill().fillna(0.0)
    exc = ret.sub(rfc, axis=0)
    lv = MT.live(ret)
    groups = {g: [s for s in ret.columns if funds.loc[s, "group"] == g] for g in GROUPS}
    nl = {g: [s for s in c if bool(funds.loc[s, "no_load"])] for g, c in groups.items()}
    nl = {g: c for g, c in nl.items() if c}
    out, desc = {}, {}

    def run(key, want, H, B, grp=groups, always=False, fee=None):
        pos, trips = MT.positions(want, lv, SPANS, H, B, always)
        charge = MT.fee_frame(trips, cal, ret.columns, *fee) if fee else None
        bk = MT.book(pos, lv, exc, grp, charge)
        out[key] = bk["ALL"]
        desc[key] = {lab: MT.trip_stats(trips, pos, lv, sp) for lab, sp in (("judged", JUDGED), ("2000-04", (EA,)), ("2005-09", (EB,)))}
        return bk

    w21, w5, w63 = MT.wants(ret, rfc, 21), MT.wants(ret, rfc, 5), MT.wants(ret, rfc, 63)
    run("held", w21, 0, 0, always=True)
    run("R21_norule", w21, 0, 0)
    bk3 = run("R21_H30", w21, 30, 30)
    for g in GROUPS:
        out[f"R21_H30_{g}"] = bk3[g]
    run("R21_H60", w21, 60, 30)
    run("R21_H90", w21, 90, 30)
    run("R21_H30_noblock", w21, 30, 0)
    run("R5_H30", w5, 30, 30)
    run("R63_H30", w63, 30, 30)
    run("R21_H30_fee", w21, 30, 30, fee=(0.01, 90))
    run("R21_H30_noload", w21, 30, 30, grp=nl)

    # ETF signals: the group's ETF (HYG stands in for BKLN until BKLN has LIVE_DAYS returns)
    er = etf_ret.reindex(cal)
    elv = MT.live(er)
    for key, lag in (("E21_H30", 1), ("E21same_H30", 0)):
        m = MT.momentum(er, rfc, 21).shift(lag) > 0
        want = pd.DataFrame(False, index=cal, columns=ret.columns)
        for g, cols in groups.items():
            sig = m[MD.ETF[g]]
            if g in MD.ETF_BEFORE:
                sig = sig.where(elv[MD.ETF[g]], m[MD.ETF_BEFORE[g]])
            for s in cols:
                want[s] = sig
        run(key, want, 30, 30)
    # the same rule on the ETFs themselves, at traded prices, after costs
    ecols = [MD.ETF[g] for g in GROUPS]
    ew = MT.momentum(er[ecols], rfc, 21).shift(1) > 0
    epos, etrips = MT.positions(ew, elv[ecols], SPANS, 30, 30)
    eb = MT.book(epos, elv[ecols], er[ecols].sub(rfc, axis=0), {g: [MD.ETF[g]] for g in GROUPS}, MT.cost_frame(epos, MD.ETF_SIDE_BP))
    out["ETF_traded"] = eb["ALL"]
    desc["ETF_traded"] = {"judged": MT.trip_stats(etrips, epos, elv[ecols], JUDGED)}
    return dict(series=pd.DataFrame(out), desc=desc, exc=exc, lv=lv, groups=groups, er=er, rfc=rfc)


def staleness(b: dict, nav: pd.DataFrame) -> dict:
    exc, lv, er = b["exc"], b["lv"], b["er"].sub(b["rfc"], axis=0)
    res = {}
    for lab, sp in (("2000-04", EA), ("2005-09", EB), ("2010-13", J1), ("2019-22", J2)):
        ok = MD.in_spans(exc.index, (sp,))
        res[lab] = {}
        for g, cols in b["groups"].items():
            ac, zero, lead = [], [], []
            for s in cols:
                x = exc.loc[ok, s].where(lv.loc[ok, s]).dropna()
                if len(x) < 250:
                    continue
                ac.append(float(x.autocorr(1)))
                n = nav[s].reindex(x.index)
                zero.append(float((n.diff() == 0).mean()))
                e = er[MD.ETF[g]].shift(1).reindex(x.index)
                both = pd.concat([x, e], axis=1).dropna()
                if len(both) > 250:
                    lead.append(float(np.polyfit(both.iloc[:, 1], both.iloc[:, 0], 1)[0]))
            res[lab][g] = dict(funds=len(ac), autocorr_lag1_median=round(float(np.median(ac)), 3) if ac else None,
                               unchanged_nav_days_median=round(float(np.median(zero)), 3) if zero else None,
                               slope_on_etf_day_before_median=round(float(np.median(lead)), 3) if lead else None)
    return res


def main(dry: bool = False) -> None:
    p = MD.panel()
    funds = p["funds"]
    rf_all = (DD.closes((DD.CASH,))[DD.CASH] / 100.0 / 252.0).shift(1)
    etfs = sorted(set(MD.ETF.values()))
    if dry:
        rng = np.random.default_rng(11)
        cal = p["nav"].index[p["nav"].index >= MT.START]
        mask = p["nav"].reindex(cal).ffill().notna().to_numpy()
        ret_all = pd.DataFrame(np.where(mask, rng.normal(0.0002, 0.003, mask.shape), np.nan), index=cal, columns=p["nav"].columns)
        info = pd.DataFrame(dict(kind="dry", specials=0, bad_prints=0), index=ret_all.columns)
        etf_all = pd.DataFrame(rng.normal(0.0002, 0.004, (len(cal), len(etfs))), index=cal, columns=etfs)
        etf_all.loc[cal < "2011-03-03", "BKLN"] = np.nan
        s2 = pd.Series(rng.normal(0.0003, 0.008, len(cal)), index=cal)
        s2 = s2[MD.in_spans(cal, SPANS)]
    else:
        ret_all, info = MT.returns_frame(p["nav"], p["div"])
        etf_all = DD.closes(tuple(etfs)).pct_change(fill_method=None)
        s2 = S2.sleeve_s2()["net"]
    b = build(ret_all, rf_all, etf_all, funds)
    S = MD.open_only(b["series"])                                           # nothing dated in a sealed year leaves here
    S = S[MD.in_spans(S.index, SPANS)]
    names = [("held", "Held: the basket of funds, always in (benchmark)", JUDGED),
             ("R21_norule", "R21, no hold rule (the effect itself; not allowed to a retail account)", JUDGED),
             ("R21_H30", "R21, hold 30 / re-buy block 30 (JUDGED)", JUDGED),
             ("R21_H60", "R21, hold 60 / block 30", JUDGED),
             ("R21_H90", "R21, hold 90 / block 30", JUDGED),
             ("R21_H30_noblock", "R21, hold 30, no re-buy block", JUDGED),
             ("R5_H30", "R5, hold 30 / block 30", JUDGED),
             ("R63_H30", "R63, hold 30 / block 30", JUDGED),
             ("R21_H30_fee", "R21, hold 30 / block 30, 1% fee on sales inside 90 days", JUDGED),
             ("E21_H30", "E21 (ETF signal, close of t-1), hold 30 / block 30", JUDGED),
             ("E21same_H30", "E21 same-day ETF close (upper bound), hold 30 / block 30", JUDGED),
             ("ETF_traded", "The E21 rule on the four ETFs at traded prices, after costs", JUDGED),
             ("R21_H30_noload", "R21, hold 30 / block 30, the 27 no-load funds only", JUDGED),
             ("R21_H30_HY", "R21 H30/B30: high-yield corporate funds alone", JUDGED),
             ("R21_H30_LOAN", "R21 H30/B30: bank-loan funds alone", JUDGED),
             ("R21_H30_MUNI", "R21 H30/B30: municipal funds alone", JUDGED),
             ("R21_H30_EM", "R21 H30/B30: emerging-market debt funds alone", JUDGED),
             ("held", "EARLY 2000-04: held", (EA,)), ("R21_norule", "EARLY 2000-04: R21, no hold rule", (EA,)),
             ("R21_H30", "EARLY 2000-04: R21, hold 30 / block 30", (EA,)),
             ("held", "EARLY 2005-09: held", (EB,)), ("R21_norule", "EARLY 2005-09: R21, no hold rule", (EB,)),
             ("R21_H30", "EARLY 2005-09: R21, hold 30 / block 30", (EB,))]
    rows = [srow(n, S[k], sp) for k, n, sp in names]
    jx = cut(S["R21_H30"].dropna(), JUDGED)
    s2j = cut(s2.dropna(), JUDGED)
    both = pd.concat([s2j.rename("S2"), jx.rename("MF")], axis=1).dropna()
    combo = PF.combine([both["S2"], both["MF"]])
    rows.append(srow("S2 + R21 H30/B30 at equal risk (holds a seen sleeve)", combo))
    s2_same = srow("S2 on the same days", both["S2"].reindex(combo.index))

    held = S["held"]
    al = {k: alpha_nw(cut(S[k], JUDGED), cut(held, JUDGED).rename("held").to_frame()) for k in
          ("R21_norule", "R21_H30", "R21_H60", "R21_H90", "R21_H30_noblock", "R5_H30", "R63_H30", "R21_H30_fee", "E21_H30",
           "E21same_H30")}
    al_early = {f"{k} {lab}": alpha_nw(cut(S[k], (sp,)), cut(held, (sp,)).rename("held").to_frame())
                for k in ("R21_norule", "R21_H30") for lab, sp in (("2000-04", EA), ("2005-09", EB))}
    nl_held_al = None
    a_s2 = alpha_nw(jx, lagged(s2j, 5))
    a_held_s2 = alpha_nw(cut(held.dropna(), JUDGED), lagged(s2j, 5))
    diff = (cut(S["R21_H30"], JUDGED) - cut(S["ETF_traded"], JUDGED)).dropna()
    vs_etf = dict(mean_diff_yr_pct=round(float(diff.mean() * 252 * 100), 2), t_nw=round(PF.nw_t(diff.to_numpy(), NW), 2), days=int(len(diff)))
    R = {r["name"]: r for r in rows}
    j = rows[2]
    checks = dict(a_nw_t_at_least_2=bool(j["t_nw20"] >= 2),
                  b_each_period_positive=bool(j["mean_bp 2010-13"] > 0 and j["mean_bp 2019-22"] > 0),
                  c_alpha_vs_holding_t_at_least_2=bool(al["R21_H30"]["alpha_t_nw"] >= 2),
                  d_alpha_vs_s2_t_at_least_2_and_basket_beats_s2=bool(a_s2["alpha_t_nw"] >= 2 and rows[-1]["sharpe_monthly"] > s2_same["sharpe_monthly"]),
                  e_h60_h90_positive_with_positive_alpha=bool(all(rows[i]["ann_ret_pct"] > 0 for i in (3, 4)) and al["R21_H60"]["alpha_yr_pct"] > 0
                                                              and al["R21_H90"]["alpha_yr_pct"] > 0),
                  f_no_load_positive=bool(rows[12]["ann_ret_pct"] > 0))
    verdict = dict(checks=checks, effect_is_there=bool(al["R21_norule"]["alpha_t_nw"] >= 2 and al["R21_norule"]["alpha_yr_pct"] > 0),
                   judged="PASS (ask for the lane's own 2014-18 look, the broker question and a paper test)" if all(checks.values()) else "not confirmed",
                   counted_bar=f"NW t {j['t_nw20']} against {PF.BAR}")
    lvj = b["lv"][MD.in_spans(b["lv"].index, SPANS)]
    desc = dict(funds_live_by_year={int(y): int(v.sum(axis=1).median()) for y, v in lvj.groupby(lvj.index.year)},
                kinds=info["kind"].value_counts().to_dict(), specials=int(info["specials"].sum()), bad_prints=int(info["bad_prints"].sum()),
                trading=b["desc"], staleness=None if dry else staleness(b, p["nav"]),
                alpha_vs_holding=al, alpha_vs_holding_early=al_early, alpha_vs_s2_same_day_and_5_lags=a_s2,
                held_alpha_vs_s2=a_held_s2, rule_minus_etf_traded=vs_etf, s2_same_days=s2_same,
                corr_with_s2_daily=round(float(both.corr().iloc[0, 1]), 3),
                corr_with_s2_monthly=round(float(pd.concat([monthly(both["S2"]), monthly(both["MF"])], axis=1).corr().iloc[0, 1]), 3))
    sd = float(jx.std(ddof=1))
    money = dict(capital_for_1k_a_day_lane_rule=round(1000.0 / sd), capital_for_1k_a_day_honest=j["capital_for_1k_honest"],
                 pct_a_year_over_bills_on_capital=j["ann_ret_pct"], vol_pct_daily=j["ann_vol_pct"],
                 vol_pct_monthly=round(float(monthly(jx).std(ddof=1) * np.sqrt(12) * 100), 2),
                 usd_a_year_on_25k_over_bills=round(j["ann_ret_pct"] / 100 * 25000))
    cols = ["name", "days", "sharpe", "sharpe_monthly", "t", "t_nw20", "sharpe_monthly 2010-13", "sharpe_monthly 2019-22", "ann_ret_pct",
            "ann_vol_pct", "usd_year", "dd", "usd_year_honest", "dd_honest"]
    df = pd.DataFrame(rows)
    if dry:
        print("DRY RUN ON RANDOM RETURNS (nothing written)")
        print(df[cols].to_string())
        print(json.dumps(dict(verdict=verdict, describe=desc, money=money), indent=1, default=str)[:6000])
        return
    try:
        P = pd.read_csv(OUT / "p1_daily.csv", index_col=0, parse_dates=True)["P"].dropna()
        bp = pd.concat([jx, P], axis=1).dropna()
        desc["corr_with_P_daily"], desc["days_with_P"] = round(float(bp.corr().iloc[0, 1]), 3), int(len(bp))
    except Exception as e:                                                   # description only
        desc["corr_with_P_daily"] = f"n/a ({e})"
    df.drop(columns=["by_year_pct"]).to_csv(OUT / "mf1_rows.csv", index=False)
    (OUT / "mf1_result.json").write_text(json.dumps(dict(prereg=PREREG, label="SURVIVORS ONLY (funds that exist today)",
                                                        window="2010-13 + 2019-22 (judged); 2000-04 and 2005-09 (early rows)",
                                                        rows=rows, verdict=verdict, describe=desc, money=money), indent=1, default=str))
    MD.open_only(S.assign(S2_plus_R21_H30=combo)).to_csv(OUT / "mf1_daily.csv")
    pd.set_option("display.width", 250)
    print(df[cols].to_string())
    print(json.dumps(dict(verdict=verdict, describe=desc, money=money), indent=1, default=str))
    reg = HERE / "registry.csv"
    if "MF0001" not in reg.read_text():
        with reg.open("a", newline="") as f:
            w = csv.writer(f)
            for k, r in enumerate(rows):
                window = "2000-04" if "EARLY 2000-04" in r["name"] else "2005-09" if "EARLY 2005-09" in r["name"] else "2010-13 + 2019-22"
                w.writerow([f"MF{k + 1:04d}", "2026-12-03", PREREG,
                            f"MF1 {r['name']} [survivors only; stale NAVs: t_nw has 20 lags, monthly Sharpe {r['sharpe_monthly']}]", window,
                            r["days"], r["sharpe"], r["t"], r["t_nw20"], "", r["sharpe 2010-13"], r["sharpe 2019-22"], r["usd_year"],
                            r["usd_total"], r["dd"], "yes" if k == 2 else "no", verdict["judged"] if k == 2 else "reported"])


if __name__ == "__main__":
    main(dry="--dry" in sys.argv)
