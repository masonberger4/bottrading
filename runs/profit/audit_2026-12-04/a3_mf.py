"""Audit part 3: the Yahoo bond-fund NAV files behind MF1. Data quality, calendar-year total returns of six well-known
funds (to set against the fund companies' published figures), and one fund's trades rebuilt by hand from its raw file.

Every file is cut at 2022-12-31 on read. Description only.
"""
import sys, json
from pathlib import Path
import numpy as np, pandas as pd
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
import daily_data as DD, mf_data as MD, mf_trend as MT

END = pd.Timestamp("2023-01-01")
def raw(s):
    d = pd.read_csv(MD.RAW / f"{s}.csv", index_col=0, parse_dates=True)
    return d[d.index < END]

f = MD.funds(); f = f[f["keep"]]
cal = pd.read_csv(DD.RAW / "SPY.csv", index_col=0, parse_dates=True).index
cal = cal[(cal >= "2000-01-01") & (cal < END)]
out = {}
q = []
for s, r in f.iterrows():
    d = raw(s); d = d[d.index >= "2000-01-01"]
    n = d["close"].dropna()
    ret = n.pct_change()
    miss = cal[cal >= n.index[0]].difference(n.index)
    div = d["div"][d["div"] > 0]
    yld = (div.groupby(div.index.year).sum() / n.groupby(n.index.year).mean() * 100)
    q.append(dict(sym=s, group=r["group"], no_load=bool(r["no_load"]), nyse_days_missing=len(miss), off_calendar=len(n.index.difference(cal)),
                  unchanged=round(float((ret == 0).mean()), 3), max_abs_move=round(float(ret.abs().max() * 100), 1),
                  moves_over_5pct=int((ret.abs() > 0.05).sum()), yld_min=round(float(yld.min()), 2), yld_med=round(float(yld.median()), 2), yld_max=round(float(yld.max()), 2),
                  years_no_dist=int((yld.reindex(range(max(2000, n.index[0].year + 1), 2023)).fillna(0) == 0).sum())))
q = pd.DataFrame(q).set_index("sym")
out["quality by group (medians)"] = q.groupby("group")[["nyse_days_missing", "off_calendar", "unchanged", "max_abs_move", "yld_med"]].median().round(3).to_dict("index")
out["funds with NYSE days missing > 5"] = q[q.nyse_days_missing > 5]["nyse_days_missing"].to_dict()
out["funds with a year of no distribution"] = q[q.years_no_dist > 0]["years_no_dist"].to_dict()
out["funds with yield outside 1%..12% in some year"] = q[(q.yld_min < 1) | (q.yld_max > 12)][["yld_min", "yld_max", "no_load"]].to_dict("index")
out["funds with a one-day move over 5%"] = q[q.moves_over_5pct > 0][["moves_over_5pct", "max_abs_move"]].to_dict("index")

# calendar-year total returns from Yahoo's adjusted close, to compare with published figures
yr = {}
for s in ("VWEHX", "PRHYX", "FAGIX", "FFRHX", "VWAHX", "PREMX"):
    a = raw(s)["adjclose"].dropna()
    y = a.groupby(a.index.year).last()
    yr[s] = {int(k): round(float(v) * 100, 2) for k, v in y.pct_change().dropna().items() if 2010 <= k <= 2022}
out["calendar-year total return %, Yahoo adjusted close"] = yr

# one fund by hand: VWEHX, the judged rule, 2010-13, straight from the raw file
s = "VWEHX"
d = raw(s); nav = d["close"].dropna(); div = d["div"]
days = cal[(cal >= "2009-06-01") & (cal < "2014-01-01")]
n = nav.reindex(days).ffill(); dv = div.reindex(days).fillna(0.0)
# accrual fund: spread each monthly distribution evenly over the trading days since the one before
acc = pd.Series(0.0, index=days); prev = None
for i in np.flatnonzero(dv.to_numpy() > 0):
    a0 = 0 if prev is None else prev + 1
    acc.iloc[a0:i + 1] += dv.iloc[i] / (i - a0 + 1); prev = i
tr = (n.diff() + acc) / n.shift(1)
irx = pd.read_csv(DD.RAW / "_IRX.csv", index_col=0, parse_dates=True)["adjclose"].dropna()
rf = (irx / 100 / 252).shift(1).reindex(days).ffill().fillna(0)
sig = (np.log1p(tr) - np.log1p(rf)).rolling(21).sum()
want = sig.shift(1) > 0                                           # known before 16:00 on day t: NAVs up to t-1
trades, long, lb, ls = [], False, None, None
for t in days[days >= "2010-01-01"]:
    if not long and want[t] and (ls is None or (t - ls).days > 30):
        long, lb = True, t
    elif long and (not want[t]) and (t - lb).days > 30:
        trades.append((lb, t)); long, ls = False, t
if long:
    trades.append((lb, days[-1]))
hand = []
for b, sll in trades:
    held = tr[(days > b) & (days <= sll)]
    hand.append({"buy (fills at this day's NAV)": str(b.date()), "NAV": round(float(n[b]), 2), "signal used (21 days to the day before), %": round(float(sig.shift(1)[b]) * 100, 2),
                 "sell": str(sll.date()), "NAV ": round(float(n[sll]), 2), "calendar days": int((sll - b).days), "total return while held %": round(float((1 + held).prod() - 1) * 100, 2)})
out["VWEHX by hand, 2010-13"] = hand
# the lane's own positions for the same fund
p = MD.panel()
ret, info = MT.returns_frame(p["nav"][[s]], p["div"][[s]])
ret = ret[ret.index < END]
rfl = (irx / 100 / 252).shift(1).reindex(ret.index).ffill().fillna(0)
pos, trips = MT.positions(MT.wants(ret, rfl, 21), MT.live(ret), (("2010-01-01", "2014-01-01"),), 30, 30)
code = [(str(ret.index[bi].date()), str(ret.index[si].date())) for j, bi, si, sg in trips]
out["VWEHX trades in the lane's code, 2010-13"] = code
out["VWEHX hand equals code"] = code == [(h["buy (fills at this day's NAV)"], h["sell"]) for h in hand]
out["VWEHX kind in the code"] = info.loc[s, "kind"]
(HERE / "a3_result.json").write_text(json.dumps(out, indent=1, default=str))
print(json.dumps(out, indent=1, default=str))
