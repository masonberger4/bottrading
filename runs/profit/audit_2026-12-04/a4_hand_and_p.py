"""Audit part 4: two S1 days rebuilt by hand from the vendor's raw bars; P at real costs; Yahoo's 2010 distributions.
Nothing dated 2023 or later is read. Description only."""
import sys, json
from pathlib import Path
import numpy as np, pandas as pd
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import a1_futures as A
from a1_futures import FH, S1, PF, LK
sys.path.insert(0, str(HERE.parent))
import daily_data as DD, s2_tsmom as S2, mf_data as MD

out = {}
NY = FH.NY

def raw_days(sym, day):
    """The vendor's own prices (no adjustment) for `day` and the 30 calendar days before it, regular session."""
    d1 = pd.Timestamp(day, tz=NY) + pd.Timedelta(days=1); d0 = d1 - pd.Timedelta(days=31)
    if d1.year >= 2019:
        flt = [("ts_event", ">=", d0), ("ts_event", "<", d1)]
        df = pd.read_parquet(FH.ENGINE / f"{sym}_1min_dbraw.parquet", filters=flt)
        iid = pd.read_parquet(FH.ENGINE / f"{sym}_1min_dbmeta.parquet", filters=flt)["instrument_id"]
    else:
        v0 = FH._read_dbn(FH.SRC / "fut_2010-15" / f"{sym}_ohlcv1m_2010-09_2015.dbn.zst")
        v0.index = v0.index.tz_convert(NY)
        df = v0[(v0.index >= d0) & (v0.index < d1)]; iid = df["instrument_id"]
    assert iid.nunique() == 1, "a roll inside the window: pick another day"
    m = df.index.hour * 60 + df.index.minute
    return df[(m >= 570) & (m < 960)][["open", "high", "low", "close", "volume"]]

def by_hand(sym, day):
    df = raw_days(sym, day)
    g = {d: x for d, x in df.groupby(df.index.tz_localize(None).normalize())}
    days = [d for d in sorted(g) if len(g[d]) >= 380]
    today = pd.Timestamp(day); prior = [d for d in days if d < today][-14:]
    assert len(prior) == 14
    grid = pd.date_range(f"{day} 09:30", f"{day} 15:59", freq="1min", tz=NY)
    def on_grid(x, d):
        gr = pd.date_range(f"{d.date()} 09:30", f"{d.date()} 15:59", freq="1min", tz=NY)
        x = x.reindex(gr); c = x["close"].ffill()
        for k in ("open", "high", "low"):
            x[k] = x[k].fillna(c)
        x["close"] = c; x["volume"] = x["volume"].fillna(0)
        return x
    sig = np.mean([np.abs(on_grid(g[d], d)["close"].to_numpy() / on_grid(g[d], d)["open"].iloc[0] - 1) for d in prior], axis=0)
    t = on_grid(g[today], today)
    prev_close = float(g[prior[-1]]["close"].iloc[-1]); op = float(t["open"].iloc[0])
    ub = max(op, prev_close) * (1 + sig); lb = min(op, prev_close) * (1 - sig)
    tp = (t["high"] + t["low"] + t["close"]) / 3; vwap = ((tp * t["volume"]).cumsum() / t["volume"].cumsum()).to_numpy()
    c, o = t["close"].to_numpy(), t["open"].to_numpy()
    pos, entry, gross, fills, log = 0, None, 0.0, 0, []
    for k in range(29, 360, 30):
        up, dn = max(ub[k], vwap[k]), min(lb[k], vwap[k]); p = c[k]; want = pos
        if pos == 0: want = 1 if p > up else (-1 if p < dn else 0)
        elif pos == 1 and p < up: want = -1 if p < dn else 0
        elif pos == -1 and p > dn: want = 1 if p > up else 0
        row = {"decision at": str(grid[k + 1].time())[:5], "price": p, "upper": round(float(up), 2), "lower": round(float(dn), 2), "before": pos, "after": want}
        if want != pos:
            px = o[k + 1]; row["fill (next minute's open)"] = px
            if pos != 0: gross += pos * (px / entry - 1); fills += 1
            if want != 0: entry = px; fills += 1
            pos = want
        log.append(row)
    if pos != 0:
        gross += pos * (c[-1] / entry - 1); fills += 1
        log.append({"decision at": "16:00", "price": c[-1], "before": pos, "after": 0, "fill (the 15:59 close)": c[-1]})
    return {"09:30 open": op, "previous close": prev_close, "gross % by hand": round(gross * 100, 4), "fills by hand": fills, "log": log}

raw = {s: A.bars(s) for s in ("ES", "NQ")}
mats = {s: S1.day_matrix(raw[s]) for s in raw}
for sym, day in (("ES", "2012-05-02"), ("ES", "2011-08-05"), ("NQ", "2021-02-25"), ("NQ", "2020-09-03")):
    h = by_hand(sym, day)
    code = S1.simulate(mats[sym], FH.cost_bp(sym, mats[sym]["open"][:, 0]), sized=False).loc[day]
    h["gross % in the code"] = round(float(code["gross"]) * 100, 4); h["fills in the code"] = int(code["fills"])
    h["match"] = bool(abs(h["gross % by hand"] - h["gross % in the code"]) < 1e-3 and h["fills by hand"] == h["fills in the code"])
    out[f"S1 {sym} {day}"] = h

# P at real costs (S1) and with retail financing (S2)
allm = {s: S1.day_matrix(A.bars(s)) for s in FH.SYMS}
def s1(side): return pd.concat({s: A.sim(allm[s], s, side[s])["net"] for s in FH.SYMS}, axis=1).mean(axis=1)
cash = S2._cash_all(); cl = DD.closes(DD.UNIVERSE); cl = cl[cl.index < "2023-01-01"]
s2 = S2.tsmom(cl, cash, DD.SIDE_BP, DD.BORROW_YR)
e = cl.pct_change(fill_method=None).sub(cash.reindex(cl.index).ffill().fillna(0.0), axis=0).where(cl.notna())
mom = e.rolling(252, min_periods=252).sum(); vol = e.ewm(com=60, min_periods=60).std() * np.sqrt(252)
w = S2._held((np.sign(mom) * 0.40 / vol).where(mom.notna() & vol.notna())); n = w.notna().sum(axis=1)
L = w.clip(lower=0).sum(axis=1) / n.where(n > 0); Sh = (-w.clip(upper=0)).sum(axis=1) / n.where(n > 0)
cs = cash.reindex(s2.index).ffill().fillna(0)
drag = ((L.reindex(s2.index) - 1).clip(lower=0) * 0.015 / 252 + Sh.reindex(s2.index) * cs)
s2v = {"as scored": s2["net"], "retail financing": s2["net"] - drag}
res = {}
for n1, side in (("$5 a side", {s: 5.0 for s in FH.SYMS}), ("E-mini real", A.REAL["emini"]), ("micro real", A.REAL["micro"])):
    a = s1(side)
    reg = a[(a.index >= "2010-09-23") & ((a.index < "2014-01-01") | (a.index >= "2019-01-24"))]          # the registered window
    for n2, b in s2v.items():
        ch = PF.combine([reg, b.reindex(reg.index).dropna()])
        one = pd.concat([LK.scaled_one_stretch(a[(a.index >= "2010-09-23") & (a.index < "2019-01-01")]),
                         LK.scaled_one_stretch(b[(b.index >= "2010-09-01") & (b.index < "2019-01-01")].reindex(a.index).dropna())], axis=1).dropna().mean(axis=1)
        lk = one[(one.index >= "2014-01-01")]
        st, sl = PF.stats(ch), PF.stats(lk)
        res[f"S1 {n1}, S2 {n2}"] = {"choosing years Sharpe": st["sharpe"], "t": st["t"], "$ a year": st["usd_year"],
                                    "2014-18 Sharpe": sl["sharpe"], "t ": sl["t"], "$ a year ": sl["usd_year"]}
out["P by assumption"] = res

# Yahoo's distribution count in 2010 against the fund's own usual count
f = MD.funds(); f = f[f["keep"]]
short = {}
for s in f.index:
    d = pd.read_csv(MD.RAW / f"{s}.csv", index_col=0, parse_dates=True); d = d[d.index < "2023-01-01"]
    c = d["div"][d["div"] > 0]; c = c.groupby(c.index.year).size().reindex(range(2009, 2014)).fillna(0)
    short[s] = int(c[2010] - np.median(c[[2009, 2011, 2012, 2013]]))
sv = pd.Series(short)
out["funds whose 2010 has fewer distributions than their usual year"] = {"funds": int((sv < 0).sum()), "of": len(sv), "among the 27 no-load": int((sv[f.index[f["no_load"].astype(bool)]] < 0).sum())}
(HERE / "a4_result.json").write_text(json.dumps(out, indent=1, default=str))
for k, v in out.items():
    if k.startswith("S1 "):
        print(k, {x: v[x] for x in v if x != "log"}); [print("   ", r) for r in v["log"] if r["before"] != r["after"]]
    else:
        print(k, json.dumps(v, indent=1))
