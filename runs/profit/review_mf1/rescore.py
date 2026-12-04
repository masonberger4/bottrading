"""Independent review of lane MF1: my own re-score of the registered rows, written from PREREG_MF1.md's text.

It shares NO code with mf_trend.py / portfolio_mf1.py / look_mf1.py. It reads the raw fund files, the group ETFs and
the bill yield itself, and CUTS EVERY FILE AT 2022-12-31 ON READING, so nothing dated 2023 or later is ever in memory.

    python3 runs/profit/review_mf1/rescore.py          # prints mine beside the registered rows, writes review_result.json
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
LANE = HERE.parent
FUNDS = Path("/mnt/project-files/mentorship/data/bond_funds/")
YAHOO = Path("/mnt/project-files/mentorship/data/yahoo_daily/raw/")
END = "2022-12-31"                                           # nothing after this date is read into memory
J1, J2 = ("2010-01-01", "2013-12-31"), ("2019-01-01", "2022-12-31")
EA, EB = ("2000-01-01", "2004-12-31"), ("2005-01-01", "2009-12-31")
LOOK = ("2014-01-01", "2018-12-31")
GROUPS = ("HY", "LOAN", "MUNI", "EM")
ETF = {"HY": "HYG", "LOAN": "BKLN", "MUNI": "MUB", "EM": "EMB"}
BP = {"HYG": 2.0, "BKLN": 5.0, "MUB": 5.0, "EMB": 5.0}


# ------------------------------------------------------------------ data
def load():
    f = pd.read_csv(FUNDS / "funds.csv").set_index("sym")
    nav, div = {}, {}
    for s in f.index:
        x = pd.read_csv(FUNDS / "raw" / f"{s}.csv", index_col=0, parse_dates=True).loc[:END]
        nav[s], div[s] = x["close"], x["div"]
    cal = pd.DatetimeIndex(sorted(set().union(*[set(v.index) for v in nav.values()])))
    cal = cal[cal >= "1999-01-01"]
    etf = {}
    for t in sorted(set(ETF.values())) + ["_IRX"]:
        etf[t] = pd.read_csv(YAHOO / f"{t}.csv", index_col=0, parse_dates=True)["adjclose"].dropna().loc[:END]
    rf = (etf.pop("_IRX") / 100 / 252).shift(1).reindex(cal).ffill().fillna(0.0)
    er = pd.DataFrame({t: v.pct_change() for t, v in etf.items()}).reindex(cal)
    return f, nav, div, cal, rf, er


def total_return(nav: pd.Series, div: pd.Series, cal, kind_from=None):
    """PREREG 'Definitions': bad prints out, missing day = last NAV, drop / accrual fund, specials."""
    x = nav.dropna()
    up, dn = x / x.shift(1) - 1, x / x.shift(-1) - 1
    bad = ((up > .05) & (dn > .05)) | ((up < -.05) & (dn < -.05))
    x = x[~bad]
    life = cal[(cal >= x.index[0]) & (cal <= x.index[-1])]
    n = x.reindex(life).ffill()
    d = div.reindex(life).fillna(0.0)
    chg = n.diff()
    dates = [t for t in d.index[d > 0] if t != life[0]]
    ratios = [-chg[t] / d[t] for t in dates]
    kind = "drop" if ratios and np.median(ratios) >= 0.5 else "accrual"
    add = pd.Series(0.0, index=life)
    if kind == "drop":
        for t in dates:
            add[t] += d[t]
    else:
        hist, last_reg, last_any = [], None, None
        pos = {t: i for i, t in enumerate(life)}
        for t in dates:
            a = d[t]
            special = (len(hist) >= 3 and a > 2.5 * np.median(hist[-12:])) or (last_any is not None and (t - last_any).days <= 10)
            if special:
                add[t] += a
            else:
                i = pos[t]
                first = last_reg + 1 if last_reg is not None else 0
                back = int(np.searchsorted(life, t - pd.Timedelta(days=31), side="right"))
                first = min(max(first, back, 1), i)
                add.iloc[first:i + 1] += a / (i - first + 1)
                last_reg = i
            hist.append(a)
            last_any = t
    r = (chg + add) / n.shift(1)
    return r.reindex(cal), kind, int(bad.sum())


def hold_rule(want: np.ndarray, live: np.ndarray, days: np.ndarray, H: int, B: int) -> np.ndarray:
    """One fund inside one period. Holding after today's fill. Starts flat with clean clocks, ends flat."""
    pos = np.zeros(len(want), dtype=float)
    long, bought, sold = False, None, None
    for i in range(len(want)):
        if not long:
            if want[i] and live[i] and (sold is None or days[i] - sold > B):
                long, bought = True, days[i]
        elif not want[i] and days[i] - bought > H:
            long, sold = False, days[i]
        pos[i] = 1.0 if long else 0.0
    pos[-1] = 0.0
    return pos


def build(span, f, ret, rf, er, fill_delay: int = 0, signal_lag: int = 1):
    """Daily excess return of every row inside `span` (one period).
    fill_delay 0 = the registered timing (order on t from NAVs to t-1, fill NAV(t), earns from t+1)."""
    cal = ret.index
    exc = ret.sub(rf, axis=0)
    m = (cal >= span[0]) & (cal <= span[1])
    idx = np.flatnonzero(m)
    days = cal.to_numpy().astype("datetime64[D]").astype(np.int64)[idx]
    live_all = (ret.notna().cumsum().shift(1) >= 64)
    lexc = np.log1p(ret).sub(np.log1p(rf), axis=0)

    def sig(L, lag=signal_lag):
        return (lexc.rolling(L, min_periods=L).sum().shift(lag) > 0)

    grp = {g: [s for s in ret.columns if f.loc[s, "group"] == g] for g in GROUPS}
    nl = {g: [s for s in c if bool(f.loc[s, "no_load"])] for g, c in grp.items()}
    out = {}

    def run(key, want, H, B, groups=grp, fee=None, always=False):
        cols = [s for c in groups.values() for s in c]
        pos = pd.DataFrame(0.0, index=cal[idx], columns=cols)
        charge = pd.DataFrame(0.0, index=cal[idx], columns=cols)
        for s in cols:
            w, lv = want[s].to_numpy()[idx], live_all[s].to_numpy()[idx]
            if always:
                p = lv.astype(float)
                p[-1] = 0.0
            else:
                p = hold_rule(w, lv, days, H, B)
            pos[s] = p
            if fee:
                buy = None
                for i in range(len(p)):
                    if p[i] == 1 and (i == 0 or p[i - 1] == 0):
                        buy = days[i]
                    if i > 0 and p[i] == 0 and p[i - 1] == 1 and i < len(p) - 1 and days[i] - buy <= fee[1]:
                        charge.iloc[i, charge.columns.get_loc(s)] = fee[0]
        e = exc[cols].iloc[idx].fillna(0.0)
        lv = live_all[cols].iloc[idx].shift(1).fillna(False).astype(bool)
        pnl = pos.shift(1 + fill_delay).fillna(0.0) * e - charge
        g_ret = {}
        for g, c in groups.items():
            if not c:
                continue
            k = lv[c].sum(axis=1)
            g_ret[g] = pnl[c].sum(axis=1) / k.where(k > 0)
        g_ret = pd.DataFrame(g_ret)
        out[key] = g_ret.mean(axis=1)
        return g_ret

    w21 = sig(21)
    run("held", w21, 0, 0, always=True)
    run("R21_norule", w21, 0, 0)
    g3 = run("R21_H30", w21, 30, 30)
    for g in GROUPS:
        out[f"R21_H30_{g}"] = g3[g]
    run("R21_H60", w21, 60, 30)
    run("R21_H90", w21, 90, 30)
    run("R21_H30_noblock", w21, 30, 0)
    run("R5_H30", sig(5), 30, 30)
    run("R63_H30", sig(63), 30, 30)
    run("R21_H30_fee", w21, 30, 30, fee=(0.01, 90))
    run("R21_H30_noload", w21, 30, 30, groups=nl)
    # ETF signal rows
    elog = np.log1p(er).sub(np.log1p(rf), axis=0)
    emom = elog.rolling(21, min_periods=21).sum()
    elive = (er.notna().cumsum().shift(1) >= 64)
    for key, lag in (("E21_H30", 1), ("E21same_H30", 0)):
        s_ = emom.shift(lag) > 0
        want = pd.DataFrame(False, index=cal, columns=ret.columns)
        for g, c in grp.items():
            x = s_[ETF[g]]
            if g == "LOAN":
                x = x.where(elive["BKLN"], s_["HYG"])
            for s in c:
                want[s] = x
        run(key, want, 30, 30)
    # the rule on the ETFs themselves
    ecols = [ETF[g] for g in GROUPS]
    ew = emom.shift(1) > 0
    eexc = er.sub(rf, axis=0)
    g_ret = {}
    for g in GROUPS:
        t = ETF[g]
        p = pd.Series(hold_rule(ew[t].to_numpy()[idx], elive[t].to_numpy()[idx], days, 30, 30), index=cal[idx])
        cost = p.diff().abs().fillna(0.0) * BP[t] / 1e4
        lv = elive[t].iloc[idx].shift(1).fillna(False).astype(bool)
        x = p.shift(1).fillna(0.0) * eexc[t].iloc[idx].fillna(0.0) - cost
        g_ret[g] = x.where(lv)
    out["ETF_traded"] = pd.DataFrame(g_ret).mean(axis=1)
    return pd.DataFrame(out)


# ------------------------------------------------------------------ statistics (my own)
def nw_t(x, lags=20):
    x = np.asarray(x, float)
    n = len(x)
    d = x - x.mean()
    v = d @ d / n
    for k in range(1, lags + 1):
        v += 2 * (1 - k / (lags + 1)) * (d[k:] @ d[:-k]) / n
    return float(x.mean() / np.sqrt(v / n))


def msharpe(x):
    m = x.groupby(x.index.to_period("M")).sum()
    return float(m.mean() / m.std(ddof=1) * np.sqrt(12))


def alpha(y, X, lags=20):
    df = pd.concat([y.rename("y"), X], axis=1).dropna()
    A = np.c_[np.ones(len(df)), df.drop(columns="y").to_numpy()]
    b = np.linalg.solve(A.T @ A, A.T @ df["y"].to_numpy())
    u = df["y"].to_numpy() - A @ b
    xu = A * u[:, None]
    S = xu.T @ xu
    for k in range(1, lags + 1):
        g = xu[k:].T @ xu[:-k]
        S += (1 - k / (lags + 1)) * (g + g.T)
    Ai = np.linalg.inv(A.T @ A)
    V = Ai @ S @ Ai
    return round(float(b[0] * 252 * 100), 2), round(float(b[0] / np.sqrt(V[0, 0])), 2)


def line(x):
    x = x.dropna()
    return dict(days=len(x), sharpe=round(float(x.mean() / x.std(ddof=1) * np.sqrt(252)), 3), sharpe_monthly=round(msharpe(x), 3),
                t_nw20=round(nw_t(x.to_numpy()), 2), ann_ret_pct=round(float(x.mean() * 252 * 100), 2))


def returns(f, nav, div, cal):
    ret, kinds, bad = {}, {}, 0
    for s in f.index:
        ret[s], kinds[s], b = total_return(nav[s], div[s], cal)
        bad += b
    return pd.DataFrame(ret), kinds, bad


def main():
    f, nav, div, cal, rf, er = load()
    ret, kinds, bad = returns(f, nav, div, cal)
    print("kinds", pd.Series(kinds).value_counts().to_dict(), "bad prints", bad, "last date in memory", cal[-1].date())
    parts = {k: build(sp, f, ret, rf, er) for k, sp in (("EA", EA), ("EB", EB), ("J1", J1), ("J2", J2), ("LOOK", LOOK))}
    judged = pd.concat([parts["J1"], parts["J2"]])
    reg = json.load(open(LANE / "results" / "mf1_result.json"))
    look = json.load(open(LANE / "results" / "look_mf1_result.json"))
    keys = ["held", "R21_norule", "R21_H30", "R21_H60", "R21_H90", "R21_H30_noblock", "R5_H30", "R63_H30", "R21_H30_fee", "E21_H30",
            "E21same_H30", "ETF_traded", "R21_H30_noload", "R21_H30_HY", "R21_H30_LOAN", "R21_H30_MUNI", "R21_H30_EM"]
    table = []
    for i, k in enumerate(keys):
        table.append((f"MF{i + 1:04d}", k, "2010-13 + 2019-22", reg["rows"][i], line(judged[k])))
    for j, (lab, part) in enumerate((("2000-04", "EA"), ("2005-09", "EB"))):
        for i, k in enumerate(("held", "R21_norule", "R21_H30")):
            n = 17 + 3 * j + i
            table.append((f"MF{n + 1:04d}", k, lab, reg["rows"][n], line(parts[part][k])))
    for i, r in enumerate(look["rows"]):
        table.append((f"ML{i + 1:04d}", r["key"], "2014-18", r, line(parts["LOOK"][r["key"]])))
    res = []
    print(f"{'id':7s} {'row':16s} {'window':18s} days  Sharpe(d) reg/mine  Sharpe(m) reg/mine   NW t reg/mine   %/yr reg/mine")
    for rid, k, w, a, b in table:
        ok = abs(a["sharpe_monthly"] - b["sharpe_monthly"]) <= 0.03 and abs(a["t_nw20"] - b["t_nw20"]) <= 0.1 and abs(a["ann_ret_pct"] - b["ann_ret_pct"]) <= 0.1
        print(f"{rid:7s} {k:16s} {w:18s} {a['days']}/{b['days']}  {a['sharpe']:.3f}/{b['sharpe']:.3f}  {a['sharpe_monthly']:.3f}/{b['sharpe_monthly']:.3f}  "
              f"{a['t_nw20']:.2f}/{b['t_nw20']:.2f}  {a['ann_ret_pct']:.2f}/{b['ann_ret_pct']:.2f}  {'match' if ok else 'MISMATCH'}")
        res.append(dict(id=rid, key=k, window=w, registered={x: a[x] for x in b}, mine=b, match=bool(ok)))
    # day by day against the registered daily file (open years)
    d = pd.read_csv(LANE / "results" / "mf1_daily.csv", index_col=0, parse_dates=True)
    mine = pd.concat([parts["EA"], parts["EB"], parts["J1"], parts["J2"]]).reindex(d.index)
    diff = (mine[keys] - d[keys]).abs()
    print("\nday by day against results/mf1_daily.csv: largest absolute difference per row (in return units)")
    print(diff.max().round(8).to_string())
    al = {}
    for lab, s in (("judged", judged), ("2014-18", parts["LOOK"]), ("2010-13", parts["J1"]), ("2019-22", parts["J2"])):
        al[lab] = {k: alpha(s[k], s["held"].rename("h").to_frame()) for k in ("R21_norule", "R21_H30", "R21_H90", "R21_H30_noload", "R21_H30_fee")}
        dd = (s["R21_H30"] - s["ETF_traded"]).dropna()
        al[lab]["rule_minus_etf"] = (round(float(dd.mean() * 252 * 100), 2), round(nw_t(dd.to_numpy()), 2))
    print("\nalpha over holding (% a year, NW t): mine")
    print(json.dumps(al, indent=1))
    print("registered judged:", {k: (v["alpha_yr_pct"], v["alpha_t_nw"]) for k, v in reg["describe"]["alpha_vs_holding"].items() if k in al["judged"]},
          reg["describe"]["rule_minus_etf_traded"])
    print("registered look:", {k: (v["alpha_yr_pct"], v["alpha_t_nw"]) for k, v in look["alpha_over_holding"].items()}, look["rule_minus_etf_traded"])
    (HERE / "review_result.json").write_text(json.dumps(dict(rows=res, alpha_mine=al, kinds=pd.Series(kinds).value_counts().to_dict(),
                                                            daily_max_abs_diff=diff.max().to_dict()), indent=1, default=str))
    return f, ret, rf, er, parts


if __name__ == "__main__":
    main()
