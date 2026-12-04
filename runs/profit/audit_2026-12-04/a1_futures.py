"""Audit 2026-12-04, part 1: the futures bars behind S1 and how much S1 depends on its cost and fill assumptions.

Reads 2010-09..2018 (Databento chain, the look's own path) and 2019-22 (engine files, parquet filter). Nothing dated
2023 or later is read. Description only: no registered row, no rule change, nothing tuned.

    python3 runs/profit/audit_2026-12-04/a1_futures.py
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
sys.path.insert(0, str(HERE.parent.parent / "loop"))
import fut_hist as FH  # noqa: E402
import look_p1 as LK  # noqa: E402
import portfolio as PF  # noqa: E402
import s1_noise as S1  # noqa: E402

YH = Path("/mnt/project-files/mentorship/data/yahoo_daily/raw")
END = pd.Timestamp("2023-01-01")
ETF = {"ES": "SPY", "NQ": "QQQ"}
# all-in dollars a side: E-mini (commission and fees about $2.25 + half of the usual spread) and micro in E-mini terms
REAL = {"emini": {"ES": 8.50, "NQ": 6.00, "YM": 6.00}, "micro": {"ES": 12.50, "NQ": 8.70, "YM": 8.70}}


def yahoo(t: str) -> pd.DataFrame:
    d = pd.read_csv(YH / f"{t}.csv", index_col=0, parse_dates=True)
    return d[d.index < END]


def bars(sym: str) -> pd.DataFrame:
    a = LK.bars_2010_18(sym)
    z = FH.load_full(sym, "late")[LK.KEEP]
    out = pd.concat([a, z])
    assert out.index.max() < pd.Timestamp("2023-01-01", tz=FH.NY)
    return out


def sim(m: dict, sym: str, side_usd: float = 5.0, delay: int = 0, sized: bool = True) -> pd.DataFrame:
    """S1.simulate with a different cost a side, or with every fill `delay` minutes later (own copy of the loop)."""
    cb = 2 * side_usd / (FH.PT_USD[sym] * m["open"][:, 0]) * 1e4
    if delay == 0:
        return S1.simulate(m, cb, sized)
    o, h, l, c, v = m["open"], m["high"], m["low"], m["close"], m["vol"]
    op = o[:, 0]
    move = np.abs(c / op[:, None] - 1.0)
    la = m["last_adj"]
    dret = np.r_[np.nan, np.diff(la)] / np.r_[np.nan, (la - m["adj"])[:-1]]
    idx_ok = np.flatnonzero(m["ok"])
    rows = []
    for j, i in enumerate(idx_ok):
        if j < S1.LOOK:
            continue
        sig = move[idx_ok[j - S1.LOOK:j]].mean(axis=0)
        r14 = dret[i - S1.LOOK:i]
        if not np.isfinite(r14).all():
            continue
        lev = min(S1.MAX_LEV, S1.TARGET / r14.std(ddof=1)) if sized else 1.0
        ub, lb = max(op[i], m["prev"][i]) * (1 + sig), min(op[i], m["prev"][i]) * (1 - sig)
        cv = np.cumsum(v[i])
        vwap = np.where(cv > 0, np.cumsum((h[i] + l[i] + c[i]) / 3.0 * v[i]) / np.where(cv > 0, cv, 1), c[i])
        pos, entry, gross, fills = 0, np.nan, 0.0, 0
        for k in S1.CHECKS:
            p = c[i, k]
            up, dn = max(ub[k], vwap[k]), min(lb[k], vwap[k])
            want = pos
            if pos == 0:
                want = 1 if p > up else (-1 if p < dn else 0)
            elif pos == 1 and p < up:
                want = -1 if p < dn else 0
            elif pos == -1 and p > dn:
                want = 1 if p > up else 0
            if want != pos:
                px = o[i, k + 1 + delay]
                if pos != 0:
                    gross += pos * (px / entry - 1.0)
                    fills += 1
                if want != 0:
                    entry = px
                    fills += 1
                pos = want
        if pos != 0:
            gross += pos * (c[i, S1.N_MIN - 1] / entry - 1.0)
            fills += 1
        cost = fills * 0.5 * cb[i] / 1e4
        rows.append((m["days"][i], lev * (gross - cost)))
    out = pd.DataFrame(rows, columns=["date", "net"]).set_index("date")
    out.index = pd.DatetimeIndex(out.index)
    return out


def windows(x: pd.Series) -> dict:
    """The registered windows: 2010-13 and 2019-22 start after their own 14-day warm-up; 2014-18 runs on from 2013."""
    y = x.dropna()
    e = y[(y.index >= "2010-09-23") & (y.index < "2014-01-01")]
    k = y[(y.index >= "2014-01-01") & (y.index < "2019-01-01")]
    l = y[(y.index >= "2019-01-24") & (y.index < "2023-01-01")]
    return {"choose": PF.stats(pd.concat([e, l]))["sharpe"], "2014-18": PF.stats(k)["sharpe"],
            "all": PF.stats(pd.concat([e, k, l]))["sharpe"], "all_t": PF.stats(pd.concat([e, k, l]))["t"]}


def main() -> None:
    res: dict = {}
    raw = {s: bars(s) for s in FH.SYMS}
    mats = {s: S1.day_matrix(raw[s]) for s in FH.SYMS}
    cal = yahoo("SPY").index                                           # NYSE days, an independent calendar
    cal = cal[(cal >= "2010-09-01")]

    # 1. clock and calendar
    for s in FH.SYMS:
        df = raw[s]
        mod = np.asarray(df.index.hour * 60 + df.index.minute)
        vol = df["volume"].to_numpy(float)
        yr = np.asarray(df.index.year)
        summer = np.isin(np.asarray(df.index.month), (4, 5, 6, 7, 8, 9, 10))
        clock = {}
        for y in sorted(set(yr)):
            row = {}
            for name, k in (("winter", (yr == y) & ~summer), ("summer", (yr == y) & summer)):
                med = pd.Series(vol[k], index=mod[k]).groupby(level=0).median()
                row[name] = {"09:30 over 09:29": round(float(med.get(570, np.nan) / med.get(569, np.nan)), 1),
                             "16:00 over 15:59": round(float(med.get(960, np.nan) / med.get(959, np.nan)), 2)}
            clock[int(y)] = row
        m = mats[s]
        days = pd.DatetimeIndex(m["days"])
        ok = pd.Series(m["ok"], index=days)
        nb = pd.Series(np.isfinite(pd.DataFrame(raw[s]["close"]).iloc[:0]).sum().sum(), index=days)  # placeholder, replaced below
        t = raw[s].index
        md = np.asarray(t.hour * 60 + t.minute) - 570
        reg = (md >= 0) & (md < 390)
        nb = pd.Series(1, index=t[reg].tz_localize(None).normalize()).groupby(level=0).sum()
        missing = cal.difference(days)
        not_ok = [d for d in cal if d in ok.index and not ok[d]]
        res[s] = {"clock": clock, "nyse days with no regular bar": [str(d.date()) for d in missing],
                  "nyse days not tradable (bars)": {str(d.date()): int(nb.get(d, 0)) for d in not_ok},
                  "bar days that are not NYSE days": [str(d.date()) for d in days.difference(yahoo("SPY").index) if d >= pd.Timestamp("2010-09-01")][:20],
                  "filled minutes a tradable day, by year": (390 - nb[ok[ok].index]).groupby(ok[ok].index.year).mean().round(2).to_dict(),
                  "share of regular bars with zero range, by year": (pd.Series((raw[s]["high"] == raw[s]["low"]).to_numpy()[reg], index=t[reg].year).groupby(level=0).mean().round(3).to_dict())}

    # 2. the futures against the ETF, day by day (15:59 close to 15:59 close against Yahoo's unadjusted close)
    for s, e in ETF.items():
        m = mats[s]
        days = pd.DatetimeIndex(m["days"])
        la, adj = m["last_adj"], m["adj"]
        fr = pd.Series(np.r_[np.nan, np.diff(la)] / np.r_[np.nan, (la - adj)[:-1]], index=days)
        full = pd.Series(m["ok"], index=days)
        y = yahoo(e)["close"].pct_change()
        df = pd.concat([fr, y], axis=1, keys=["fut", "etf"]).dropna()
        df = df[full.reindex(df.index).fillna(False) & full.shift(1).reindex(df.index).fillna(False)]
        d = df["fut"] - df["etf"]
        by = {}
        for yv, g in df.groupby(df.index.year):
            dd = g["fut"] - g["etf"]
            by[int(yv)] = {"corr": round(float(g.corr().iloc[0, 1]), 4), "sd of difference bp": round(float(dd.std() * 1e4), 1),
                           "sum of difference %": round(float(dd.sum() * 100), 2), "largest |difference| bp": round(float(dd.abs().max() * 1e4), 0)}
        worst = d.abs().nlargest(8)
        res[f"{s} against {e}"] = {"days": len(df), "by year": by,
                                   "worst days (bp, ex-dividend days expected)": {str(k.date()): round(float(d[k] * 1e4), 0) for k in worst.index}}

    # 3. S1 against its cost and its fill
    def sleeve(side: dict, delay: int = 0, sized: bool = True) -> pd.Series:
        return pd.concat({s: sim(mats[s], s, side[s], delay, sized)["net"] for s in FH.SYMS}, axis=1).mean(axis=1)

    five = {s: 5.0 for s in FH.SYMS}
    base = sleeve(five)
    reg = pd.read_csv(HERE.parent / "results" / "p1_daily.csv", index_col=0, parse_dates=True)["S1"].dropna()
    assert np.allclose(base.reindex(reg.index).to_numpy(), reg.to_numpy(), atol=1e-10), "the audit path differs from the registered S1"
    grid = {"registered, $5 a side": base, "no cost": sleeve({s: 0.0 for s in FH.SYMS}),
            "E-mini at real cost (ES 8.50, NQ 6, YM 6)": sleeve(REAL["emini"]),
            "micros at real cost (ES 12.50, NQ 8.70, YM 8.70 in E-mini terms)": sleeve(REAL["micro"]),
            "$10 a side": sleeve({s: 10.0 for s in FH.SYMS}),
            "$5, every fill 1 minute later": sleeve(five, 1), "$5, every fill 5 minutes later": sleeve(five, 5),
            "E-mini real cost, fill 1 minute later": sleeve(REAL["emini"], 1)}
    res["S1 Sharpe by assumption"] = {k: windows(v) for k, v in grid.items()}
    for s in FH.SYMS:
        res["S1 Sharpe by assumption"][f"{s} alone at E-mini real cost"] = windows(sim(mats[s], s, REAL["emini"][s])["net"])
    # cost in bp and fills
    b = {s: S1.simulate(mats[s], FH.cost_bp(s, mats[s]["open"][:, 0])) for s in FH.SYMS}
    res["fills a market-day"] = {s: round(float(b[s]["fills"].mean()), 2) for s in FH.SYMS}
    res["round-trip cost bp at $5 a side, by year"] = {s: pd.Series(FH.cost_bp(s, mats[s]["open"][:, 0]), index=pd.DatetimeIndex(mats[s]["days"])).groupby(lambda d: d.year).median().round(2).to_dict() for s in FH.SYMS}
    res["share of days with a trade"] = {s: round(float((b[s]["fills"] > 0).mean()), 2) for s in FH.SYMS}
    # how concentrated: the best days' share of the 12-year total at $5
    x = base.dropna()
    x = x[(x.index >= "2010-09-23")]
    top = x.sort_values(ascending=False)
    res["S1 concentration"] = {"days": len(x), "total (sum of daily returns)": round(float(x.sum()), 3),
                               "best 10 days sum": round(float(top.iloc[:10].sum()), 3), "best 30 days sum": round(float(top.iloc[:30].sum()), 3),
                               "total without the best 10 days": round(float(top.iloc[10:].sum()), 3)}
    (HERE / "a1_result.json").write_text(json.dumps(res, indent=1, default=str))
    print(json.dumps(res, indent=1, default=str))


if __name__ == "__main__":
    main()
