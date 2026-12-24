"""Mase, 2026-12-24: "lets run it for all years available" (the three-leg combo and holding one ES), and "also run it with
entry and exits occuring at 3:00 PM NYT". Method: PREREG_ALLYEARS.md, pushed before any price of 2014-18 or 2023 on was read.

Every ES session from 2010-09-01 to 2026-10-16 (the last bar on file), the sealed years included, on Mase's word. Bars:
2010-09..2015 chained from the Databento files exactly as `fut_hist._chain` and `look_p1.bars_2010_18` do (kept in memory,
never written), then the engine's fixed-roll file from 2016-01-03. Nothing of a bar is written; only trades and totals.

    python3 runs/tuewed/allyears.py check   # rebuild the 2010-13 + 2019-22 combo of combo.py on this path (no new year scored)
    python3 runs/tuewed/allyears.py         # all years, 15:59 and 15:00; writes results/allyears.json and allyears_trades.csv
"""
from __future__ import annotations

import glob
import json
import sys

import numpy as np
import pandas as pd

import tuewed as T                                               # puts runs/loop and runs/profit on the path
import daily_data as DD
import fut_hist as FH

LEGS = {"Fri-Mon": -1, "Tue-Wed": 1, "Thu-Fri": 1}
TIMES = {"15:59": 1559, "15:00": 1500}
PERIODS = {"2010-13": (2010, 2013), "2014-18": (2014, 2018), "2019-22": (2019, 2022), "2023-26": (2023, 2026)}
SEEN, UNSEEN = ("2010-13", "2019-22"), ("2014-18", "2023-26")
LAST = "2026-10-16"


def bars_all() -> pd.DataFrame:
    """Back-adjusted ES 1-minute bars 2010-09-01 .. 2026-10-16 with adj and instrument_id (traded price = price - adj)."""
    v0 = FH._read_dbn(FH.SRC / "fut_2010-15" / "ES_ohlcv1m_2010-09_2015.dbn.zst")
    run = v0.instrument_id.ne(v0.instrument_id.shift()).cumsum()
    last = pd.Series(np.asarray(FH.session_date(v0.index)), index=v0.index).groupby(run.values).max()
    v0["exp"] = run.map({k: next(e for e in FH.EXP if e >= v) for k, v in last.items()}).values
    files = sorted(glob.glob(str(FH.SRC / "roll_next_2010-15" / "ES*.dbn.zst")))
    assert len(files) == 22
    nx = []
    for f in files:
        d = FH._read_dbn(f)
        key = pd.Series(list(zip(d.symbol.astype(str), d.index.year)))
        d["exp"] = key.map({k: FH.sym_exp(*k) for k in set(key)}).values
        nx.append(d)
    pool = pd.concat([v0[FH.COLS], pd.concat(nx)[FH.COLS]])
    pool.index = pd.DatetimeIndex(pool.index).tz_convert(FH.NY)
    pool = pool[~pool.set_index("instrument_id", append=True).index.duplicated(keep="first")].sort_index()
    sd = FH.session_date(pool.index)
    us = sd.unique()
    want = sd.map(dict(zip(us, FH.target(us))))
    out = pool[pool.exp.values == np.asarray(want)]
    assert out.index.is_unique and out.index.is_monotonic_increasing
    df = FH.adjust_last_common(out[["open", "high", "low", "close", "volume", "instrument_id"]], pool)
    e = pd.read_parquet(FH.ENGINE / "ES_1min_db.parquet")
    m = pd.read_parquet(FH.ENGINE / "ES_1min_dbmeta.parquet")
    assert e.index.equals(m.index)
    e = e.join(m)
    assert int(df.instrument_id.iloc[-1]) == int(e["instrument_id"].iloc[0])
    adj0 = float(e["adj"].iloc[0])
    for c in ("open", "high", "low", "close", "adj"):
        df[c] = df[c] + adj0
    keep = ["open", "high", "low", "adj", "instrument_id"]
    full = pd.concat([df.loc[df.index < e.index[0], keep], e[keep]])
    assert full.index.is_unique and full.index.is_monotonic_increasing
    # integrity: the 2010-13 bars equal the stored CHOOSE-year build that every earlier run used
    old = pd.read_parquet(FH._early_path("ES"))
    mine = full.loc[old.index]
    for c in ("open", "adj"):
        assert np.allclose(mine[c].to_numpy(), old[c].to_numpy(), rtol=0, atol=1e-9), c
    assert (mine["instrument_id"].to_numpy() == old["instrument_id"].to_numpy()).all()
    return full


def marks_at(bars: pd.DataFrame, sessions: pd.DatetimeIndex, hhmm: int) -> pd.DataFrame:
    """T.marks at any minute: the open of the hhmm bar, or of the 12:59 bar on an early close (no bar 13:30 to 16:00).
    `hole` = a session with no bar at all from 09:30 to 16:00 (vendor gap), which has no price."""
    hm = bars.index.hour * 100 + bars.index.minute
    day = pd.DatetimeIndex(bars.index.tz_localize(None).normalize())

    def at(t):
        k = hm == t
        return bars.loc[k, ["open", "adj", "instrument_id"]].set_axis(day[k])

    afternoon = pd.Series(1, index=day[(hm >= 1330) & (hm < 1600)]).groupby(level=0).size()
    regular = pd.Series(1, index=day[(hm >= 930) & (hm < 1600)]).groupby(level=0).size()
    out = at(hhmm).reindex(sessions)
    early = sessions[~sessions.isin(afternoon.index)]
    out.loc[early] = at(1259).reindex(early)
    out["early"] = out.index.isin(early)
    out["hole"] = ~out.index.isin(regular.index)
    out["early"] &= ~out["hole"]
    out["traded"] = out["open"] - out["adj"]
    return out


def period(d: pd.Series) -> pd.Series:
    y = d.dt.year
    return pd.Series(np.select([y <= 2013, y <= 2018, y <= 2022], ["2010-13", "2014-18", "2019-22"], "2023-26"), index=d.index)


def drawdown(pnl: pd.Series) -> dict:
    """Largest fall of the running total (from a start at zero), its peak and trough dates and when it was made back."""
    eq = pnl.cumsum()
    run = np.maximum.accumulate(np.concatenate([[0.0], eq.to_numpy()]))[1:]
    dd = eq.to_numpy() - run
    if len(dd) == 0 or dd.min() >= 0:
        return dict(dd=0.0, peak=None, trough=None, back=None)
    j = int(np.argmin(dd))
    top = run[j]
    before = np.flatnonzero(eq.to_numpy()[: j + 1] >= top)
    peak = str(eq.index[before[-1]].date()) if top > 0 and len(before) else "start"
    after = np.flatnonzero(eq.to_numpy()[j:] >= top)
    back = str(eq.index[j + after[0]].date()) if len(after) else None
    return dict(dd=float(dd[j]), peak=peak, trough=str(eq.index[j].date()), back=back)


def stats(usd: pd.Series, when: pd.Series) -> dict:
    """T.summary of $ a trade plus the drawdown's dates; usd and when share an index."""
    o = usd.groupby(when.values).sum()                 # one value a date
    s = T.summary(usd) if len(usd) > 1 else dict(n=len(usd), total=float(usd.sum()))
    return {**s, **{f"dd_{k}": v for k, v in drawdown(o).items()}}


def combo(mk: pd.DataFrame, sessions: pd.DatetimeIndex) -> tuple[pd.DataFrame, list]:
    h = T.holds(sessions)
    h = h[h["hold"].isin(LEGS)].reset_index(drop=True)
    h["side"] = h["hold"].map(LEGS)
    p, q = mk.reindex(h["entry"]).reset_index(drop=True), mk.reindex(h["exit"]).reset_index(drop=True)
    h["buy_traded"], h["sell_traded"] = p["traded"], q["traded"]
    h["points"] = h["side"] * (q["open"] - p["open"])                    # back-adjusted: rolls inside a hold are kept
    h["early"] = p["early"] | q["early"]
    miss = h["points"].isna()
    dropped = [f"{e:%Y-%m-%d} {n}" for e, n in h.loc[miss, ["entry", "hold"]].to_numpy()]
    h = h[~miss].reset_index(drop=True)
    for c in T.COST:
        h[f"usd_{c}"] = h["points"] * T.POINT[c] - T.COST[c]
    h["bp_gross"] = h["points"] / h["buy_traded"] * 1e4
    h["period"] = period(h["exit"])
    return h, dropped


def hold(mk: pd.DataFrame) -> pd.DataFrame:
    """Long one contract at every session's mark: the move of the back-adjusted price from mark to mark, a roll charged a
    round trip when the contract changed between two marks, and the first buy plus the last sell as one more round trip."""
    m = mk.dropna(subset=["open"])
    h = pd.DataFrame({"date": m.index[1:], "points": np.diff(m["open"].to_numpy()),
                      "roll": m["instrument_id"].to_numpy()[1:] != m["instrument_id"].to_numpy()[:-1]})
    for c in T.COST:
        h[f"usd_{c}"] = h["points"] * T.POINT[c] - T.COST[c] * h["roll"]
        h[f"usd_{c}_before_rolls"] = h["points"] * T.POINT[c]
        h.loc[0, f"usd_{c}"] -= T.COST[c]
    h["period"] = period(h["date"])
    return h


def intraday_dd(bars: pd.DataFrame, a: pd.Timestamp, z: pd.Timestamp) -> dict:
    """Largest fall of one long ES from any 1-minute high to a later 1-minute low between a and z (back-adjusted, $)."""
    b = bars[(bars.index >= a) & (bars.index <= z)]
    hi = np.maximum.accumulate(b["high"].to_numpy())
    dd = (b["low"].to_numpy() - hi) * T.POINT["ES"]
    j = int(np.argmin(dd))
    i = int(np.flatnonzero(b["high"].to_numpy()[: j + 1] >= hi[j])[0])
    return dict(dd=float(dd[j]), peak=str(b.index[i]), trough=str(b.index[j]))


def table(name: str, s: dict) -> str:
    return (f"{name:34s} n {s['n']:5d} total {s['total']:10,.0f} a trade {s.get('mean', np.nan):7.1f} t {s.get('t', np.nan):5.2f} "
            f"win {s.get('win', np.nan):.2f} worst {s.get('worst', np.nan):8,.0f} dd {s['dd_dd']:9,.0f} {s['dd_peak']} -> {s['dd_trough']} back {s['dd_back']}")


def groups(h: pd.DataFrame, col: str, when: str) -> dict:
    out = {"all": stats(h[col], h[when])}
    for p in PERIODS:
        g = h[h["period"] == p]
        out[p] = stats(g[col], g[when])
    for name, ps in (("seen 2010-13 + 2019-22", SEEN), ("unseen 2014-18 + 2023-26", UNSEEN)):
        g = h[h["period"].isin(ps)]
        out[name] = stats(g[col], g[when])
    return out


def main(check_only: bool) -> None:
    bars = bars_all()
    spy = DD._raw("SPY")
    sessions = spy.index[(spy.index >= "2010-09-01") & (spy.index <= LAST)]
    if check_only:
        sessions = sessions[FH.in_choose(sessions)]
    out: dict = {"sessions": [str(sessions[0].date()), str(sessions[-1].date()), len(sessions)]}
    trades = []
    for tname, hhmm in TIMES.items():
        if check_only and tname != "15:59":
            continue
        mk = marks_at(bars, sessions, hhmm)
        h, dropped = combo(mk, sessions)
        if check_only:
            s = stats(h["usd_ES"], h["exit"])
            print(f"{tname}: {s['n']} trades, ${s['total']:,.0f}, drawdown ${s['dd_dd']:,.0f}; dropped {dropped}")
            if tname == "15:59":
                assert s["n"] == 1068 and round(s["total"]) == 55966 and round(s["dd_dd"]) == -38507, s
                old = pd.read_csv(T.HERE / "results/combo_trades.csv", parse_dates=["entry", "exit"])
                assert np.allclose(h["points"].to_numpy(), old["points"].to_numpy()), "points differ from combo.py"
                print("check passed: combo.py's 1,068 trades, $55,966 and -$38,507 rebuilt on this path")
            continue
        o: dict = {"dropped (no price)": dropped, "holes": [str(d.date()) for d in mk.index[mk["hole"]]],
                   "early closes": int(mk["early"].sum()), "legs": h["hold"].value_counts().to_dict()}
        for c in T.COST:
            o[c] = {"combo": groups(h, f"usd_{c}", "exit"),
                    "by leg": {n: groups(g, f"usd_{c}", "exit") for n, g in h.groupby("hold")},
                    "by year": h.groupby(h["exit"].dt.year)[f"usd_{c}"].sum().round(0).to_dict(),
                    "worst": [[str(h.entry[i].date()), h.hold[i], round(float(h[f"usd_{c}"][i]))] for i in h[f"usd_{c}"].nsmallest(3).index],
                    "best": [[str(h.entry[i].date()), h.hold[i], round(float(h[f"usd_{c}"][i]))] for i in h[f"usd_{c}"].nlargest(3).index]}
        o["bp before costs"] = groups(h, "bp_gross", "exit")
        o["bp after MES costs"] = groups(h.assign(x=h["usd_MES"] / (T.POINT["MES"] * h["buy_traded"]) * 1e4), "x", "exit")
        o["bp after ES costs"] = groups(h.assign(x=h["usd_ES"] / (T.POINT["ES"] * h["buy_traded"]) * 1e4), "x", "exit")
        hd = hold(mk)
        o["hold"] = {c: groups(hd, f"usd_{c}", "date") for c in T.COST}
        o["hold before rolls"] = {c: groups(hd, f"usd_{c}_before_rolls", "date") for c in T.COST}
        o["hold rolls"] = int(hd["roll"].sum())
        o["hold by year ES"] = hd.groupby(hd["date"].dt.year)["usd_ES"].sum().round(0).to_dict()
        out[tname] = o
        trades.append(h.assign(time=tname))
    if check_only:
        return

    # intraday drawdown of holding (all 1-minute bars between the first and last 15:59 marks, and within each period)
    mk = marks_at(bars, sessions, 1559).dropna(subset=["open"])
    at = lambda d: pd.Timestamp(d).tz_localize(FH.NY) + pd.Timedelta(hours=15, minutes=59)  # noqa: E731
    out["hold intraday ES"] = {"all": intraday_dd(bars, at(mk.index[0]), at(mk.index[-1]))}
    for p, (a, z) in PERIODS.items():
        d = mk.index[(mk.index.year >= a) & (mk.index.year <= z)]
        prev = mk.index[mk.index < d[0]]
        out["hold intraday ES"][p] = intraday_dd(bars, at(prev[-1] if len(prev) else d[0]), at(d[-1]))

    # registry: the 15:59 combo on the unseen years is a look (not counted); every 15:00 row is new (counted)
    rows = []
    for c in T.COST:
        s = out["15:59"][f"bp after {c} costs"]["unseen 2014-18 + 2023-26"]
        rows.append((f"15:59 combo ES, Schwab {'E-mini' if c == 'ES' else 'micro'} all in, unseen years 2014-18 + 2023-26 (look, not counted)",
                     s, "yes" if c == "MES" else "no"))
    for c in T.COST:
        s = out["15:00"][f"bp after {c} costs"]["all"]
        rows.append((f"15:00 combo ES, Schwab {'E-mini' if c == 'ES' else 'micro'} all in, 2010-09..2026-10", s, "yes" if c == "MES" else "no"))
    for n in LEGS:
        g = pd.concat(trades)
        g = g[(g["time"] == "15:00") & (g["hold"] == n)]
        rows.append((f"15:00 {'SHORT ' if LEGS[n] < 0 else ''}{n} ES, Schwab E-mini all in, 2010-09..2026-10", T.summary(g["usd_ES"] / (50 * g["buy_traded"]) * 1e4), "no"))
    judged = {"15:59 look": out["15:59"]["bp after MES costs"]["unseen 2014-18 + 2023-26"],
              "15:00 all years": out["15:00"]["bp after MES costs"]["all"],
              "15:00 unseen years": out["15:00"]["bp after MES costs"]["unseen 2014-18 + 2023-26"]}
    out["verdict 15:59"] = "PASS" if judged["15:59 look"]["mean"] > 0 and judged["15:59 look"]["t"] >= 2 else "not shown"
    out["verdict 15:00"] = ("PASS" if judged["15:00 all years"]["t"] >= 2 and judged["15:00 unseen years"]["mean"] > 0
                            and judged["15:00 all years"]["mean"] > 0 else "not shown")
    reg = pd.read_csv(T.HERE / "registry.csv")
    reg = reg[~reg["id"].isin([f"TW{i:04d}" for i in range(13, 20)])]
    new = [dict(id=f"TW{13 + i:04d}", date="2026-12-24", name=n, trades=v["n"], mean_bp=round(v["mean"], 2), t=round(v["t"], 2),
                judged=j, verdict=(out["verdict 15:59"] if i < 2 else out["verdict 15:00"]) if j == "yes" else "reported")
           for i, (n, v, j) in enumerate(rows)]
    pd.concat([reg, pd.DataFrame(new)]).to_csv(T.HERE / "registry.csv", index=False)
    (T.HERE / "results/allyears.json").write_text(json.dumps(out, indent=1, default=float) + "\n")
    pd.concat(trades).drop(columns="early").to_csv(T.HERE / "results/allyears_trades.csv", index=False, float_format="%.6g")

    for tname in TIMES:
        o = out[tname]
        print(f"\n===== {tname} =====  dropped {o['dropped (no price)']}; holes {o['holes']}; early closes {o['early closes']}")
        for c in T.COST:
            print(f"--- one {c}")
            for k, s in o[c]["combo"].items():
                print(table(f"combo {k}", s))
            for n, gg in o[c]["by leg"].items():
                for k, s in gg.items():
                    print(table(f"{n} {k}", s))
            print("by year", o[c]["by year"], "worst", o[c]["worst"], "best", o[c]["best"])
            for k, s in o["hold"][c].items():
                print(table(f"HOLD {k}", s))
            for k, s in o["hold before rolls"][c].items():
                print(table(f"HOLD before rolls {k}", s))
        for k in ("bp before costs", "bp after MES costs"):
            for p, s in o[k].items():
                print(f"{k} {p}: mean {s['mean']:.2f} t {s['t']:.2f} n {s['n']}")
        print("hold rolls", o["hold rolls"], "hold by year", o["hold by year ES"])
    print("\nintraday hold", json.dumps(out["hold intraday ES"], indent=1))
    print("verdicts", out["verdict 15:59"], out["verdict 15:00"])


if __name__ == "__main__":
    main(len(sys.argv) > 1 and sys.argv[1] == "check")
