"""Audit part 2: the Yahoo daily ETF files behind S2 and S4, the dividend adjustment, S2's financing, S4 by hand.

Every file is cut at 2022-12-31 on read. S4 is scored on 2010-13 + 2019-22 only (its 2014-18 has never been read).
Description only.
"""
import sys, json
from pathlib import Path
import numpy as np, pandas as pd
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent)); sys.path.insert(0, str(HERE.parent.parent / "loop"))
import daily_data as DD, s2_tsmom as S2, s4_s6 as S4, portfolio as PF

END = pd.Timestamp("2023-01-01")
def raw(t):
    d = pd.read_csv(DD.RAW / f"{t.replace('^','_')}.csv", index_col=0, parse_dates=True)
    return d[d.index < END]

out = {}
cal = raw("SPY").index
q = {}
for t in DD.UNIVERSE + ("^IRX",):
    d = raw(t).dropna(subset=["close"])
    d = d[d.index >= "2003-01-01"]
    c, a = d["close"], d["adjclose"]
    r, ra = c.pct_change(), a.pct_change()
    f = a / c
    step = f.pct_change().fillna(0)                       # a step in adjclose / close = a distribution (or a split error)
    yld = step[step > 1e-6].groupby(lambda x: x.year).sum() * 100
    mine = cal[(cal >= d.index[0])].difference(d.index)
    q[t] = {"first": str(d.index[0].date()), "rows": len(d), "nyse days missing": len(mine), "missing dates (first 6)": [str(x.date()) for x in mine[:6]],
            "days not on the NYSE calendar": int(len(d.index.difference(cal))),
            "zero-volume days": int((d["volume"] == 0).sum()) if t != "^IRX" else None,
            "unchanged close, share": round(float((r == 0).mean()), 3),
            "|price return| over 10%": {str(k.date()): round(float(v) * 100, 1) for k, v in r[r.abs() > 0.10].items()},
            "|adjusted return| over 10%": {str(k.date()): round(float(v) * 100, 1) for k, v in ra[ra.abs() > 0.10].items()},
            "adjusted minus price return, largest one-day % (a distribution)": round(float((ra - r).max() * 100), 2),
            "adjusted below price return on any day by over 1 bp": int(((ra - r) < -1e-4).sum()),
            "distribution yield % by year, min / median / max": [round(float(yld.min()), 2), round(float(yld.median()), 2), round(float(yld.max()), 2)] if len(yld) else [0, 0, 0],
            "adjclose above close anywhere": bool((a > c * 1.0001).any())}
out["files"] = q

# S2: exposure and what financing it at a retail broker would cost
cash = S2._cash_all()
cl = DD.closes(DD.UNIVERSE); cl = cl[cl.index < END]
r = cl.pct_change(fill_method=None)
e = r.sub(cash.reindex(r.index).ffill().fillna(0.0), axis=0).where(cl.notna())
mom = e.rolling(252, min_periods=252).sum(); vol = e.ewm(com=60, min_periods=60).std() * np.sqrt(252)
w = S2._held((np.sign(mom) * 0.40 / vol).where(mom.notna() & vol.notna()))
n = w.notna().sum(axis=1)
L = (w.clip(lower=0).sum(axis=1) / n.where(n > 0)); Sh = ((-w.clip(upper=0)).sum(axis=1) / n.where(n > 0))
base = S2.tsmom(cl, cash, DD.SIDE_BP, DD.BORROW_YR)
def win(x, a, z): return x[(x.index >= a) & (x.index < z)].dropna()
WIN = {"2010-13": ("2010-09-23", "2014-01-01"), "2014-18": ("2014-01-01", "2019-01-01"), "2019-22": ("2019-01-24", "2023-01-01")}
fin = {}
cs = cash.reindex(base.index).ffill().fillna(0)
for name, lend_spread, short_keep in (("as scored (borrow and lend at the bill rate)", 0.0, 1.0),
                                       ("retail margin: bills + 1.5% on borrowed money, no interest on short proceeds", 0.015, 0.0),
                                       ("better broker: bills + 0.75%, short proceeds earn bills - 0.5%", 0.0075, None)):
    borrowed = (L.reindex(base.index) - 1).clip(lower=0)            # longs above the account's own money
    drag = borrowed * lend_spread / 252
    s = Sh.reindex(base.index)
    if short_keep == 0.0:
        drag = drag + s * cs                                        # the bill rate the score credits on shorts is not paid
    elif short_keep is None:
        drag = drag + s * np.minimum(cs, 0.005 / 252)
    x = base["net"] - drag
    fin[name] = {p: PF.stats(win(x, *WIN[p]))["sharpe"] for p in WIN}
    fin[name]["all three"] = PF.stats(pd.concat([win(x, *WIN[p]) for p in WIN]))["sharpe"]
    fin[name]["drag % a year"] = round(float(pd.concat([win(drag, *WIN[p]) for p in WIN]).mean() * 252 * 100), 2)
out["S2 financing"] = fin
out["S2 exposure (times equity), 2010-22"] = {"long": round(float(win(L, "2010-09-23", "2023-01-01").mean()), 2), "short": round(float(win(Sh, "2010-09-23", "2023-01-01").mean()), 2),
                                             "ann vol %": PF.stats(pd.concat([win(base["net"], *WIN[p]) for p in WIN]))["ann_vol_pct"]}
# S2 by hand: one ETF, one month, from the raw file
t, dec = "GLD", pd.Timestamp("2012-08-31")
a = raw(t)["adjclose"].dropna(); irx = raw("^IRX")["adjclose"].dropna()
ex = a.pct_change() - (irx / 100 / 252).shift(1).reindex(a.index).ffill()
i = a.index.get_loc(dec)
m = float(ex.iloc[i - 251:i + 1].sum()); v = float(ex.iloc[:i + 1].ewm(com=60).std().iloc[-1] * np.sqrt(252))
out["S2 by hand"] = {"etf": t, "decided": str(dec.date()), "12-month excess sum": round(m, 4), "vol": round(v, 4), "weight by hand": round(np.sign(m) * 0.4 / v, 4),
                     "weight in the code on 2012-09-05": round(float(w[t].loc["2012-09-05"]), 4), "first day it earns in the code": str(w[t].loc["2012-09-01":].dropna().index[0].date()),
                     "weight on 2012-09-04 (the day it is put on at the close; still last month's)": round(float(w[t].loc["2012-09-04"]), 4)}

# S4: by hand and with the price return only
ief = raw("IEF")
idx = ief.index
hold = S4.last_days(idx)
ch = DD.in_choose(idx) & (idx >= pd.Timestamp("2010-09-23"))
s4 = S4.month_end(ief["adjclose"], cash); s4p = S4.month_end(ief["close"], cash)
keep = lambda x: x[DD.in_choose(x.index) & (x.index >= "2010-09-23") & (x.index != pd.Timestamp("2019-01-23"))]
reg_days = pd.read_csv(HERE.parent / "results" / "p1_daily.csv", index_col=0, parse_dates=True).index
on = lambda x: x.reindex(reg_days).dropna()
out["S4"] = {"registered (adjusted close)": PF.stats(on(s4["net"])), "price return only (no dividends at all)": PF.stats(on(s4p["net"])),
             "at twice the cost": PF.stats(on(S4.month_end(ief["adjclose"], cash, cost_mult=2.0)["net"]))["sharpe"],
             "gross": PF.stats(on(s4["gross"]))["sharpe"]}
# distributions inside a hold window (adjusted - price return on a hold day), CHOOSE years
d = (ief["adjclose"].pct_change() - ief["close"].pct_change())
inwin = d[hold & ch & (d > 1e-5)]
out["S4"]["IEF distributions that fall inside a hold window (choosing years)"] = {str(k.date()): round(float(v) * 1e4, 1) for k, v in inwin.items()}
# hand table: six months
hand = []
for ym in ("2011-03", "2012-10", "2013-06", "2019-12", "2020-03", "2022-09"):
    days = idx[(idx.to_period("M") == pd.Period(ym))]
    buy, sell = days[-4], days[-1]
    c0, c1 = float(ief["close"].loc[buy]), float(ief["close"].loc[sell]); a0, a1 = float(ief["adjclose"].loc[buy]), float(ief["adjclose"].loc[sell])
    code = float(s4["gross"].loc[days[-3]:sell].sum() + s4["e"].loc[days[-3]:sell].sub(s4["gross"].loc[days[-3]:sell]).sum())
    hand.append({"month": ym, "buy at close of": str(buy.date()), "close": round(c0, 2), "sell at close of": str(sell.date()), "close ": round(c1, 2),
                 "price return bp": round((c1 / c0 - 1) * 1e4, 1), "total return bp": round((a1 / a0 - 1) * 1e4, 1),
                 "code: sum of the three daily excess returns bp": round(float(s4["gross"].loc[days[-3]:sell].sum()) * 1e4, 1),
                 "code: weight on the buy day / the three hold days / next day": [float(s4["w"].loc[buy]), [float(x) for x in s4["w"].loc[days[-3]:sell]], float(s4["w"].iloc[s4.index.get_loc(sell) + 1])]})
out["S4 by hand"] = hand
(HERE / "a2_result.json").write_text(json.dumps(out, indent=1, default=str))
print(json.dumps(out, indent=1, default=str))
