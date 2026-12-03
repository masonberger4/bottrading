"""What sits at ICT's entry price?  For each dated trade with a time and a price (ict_trades.csv), on 1-minute contract
bars: (1) did our data trade at his price in his minutes (+/- 2 min, within TOL)?  (2) which 1m arrays on his side, formed
in the 60 minutes before his fill and not yet closed through, have a level within TOL of his price: an FVG's near edge,
middle (CE) or far edge, or an order block's (last opposite-close candle before a 3-bar displacement) open / body middle /
extreme.  It reads no bar after his last entry minute + 2, so no outcome is seen (2023-26 is the holdout).
    python3 runs/fidelity/entry_arrays.py [TOL=1.0]  ->  runs/fidelity/entry_arrays.csv"""
import sys, re, pandas as pd
TOL = float(sys.argv[1]) if len(sys.argv) > 1 else 1.0
SHIFT = float(sys.argv[2]) if len(sys.argv) > 2 else 0.0      # placebo: look for arrays at his price moved by SHIFT points
ict = pd.read_csv("runs/fidelity/ict_trades.csv", sep="|", dtype=str).fillna("")
data, rows = {}, []
for x in ict.itertuples():
    ts = re.findall(r"\d\d:\d\d", x.t_entry)
    if not ts or not x.entry:
        rows.append(dict(id=x.id, traded="", note="no time or no price")); continue
    if x.sym not in data:
        data[x.sym] = pd.read_parquet(f"data/mentorship/{x.sym}_1min_dbraw.parquet")
    d = data[x.sym]
    px, sg = float(x.entry), 1 if x.side == "long" else -1
    t0 = pd.Timestamp(f"{x.date} {ts[0]}", tz="America/New_York"); t1 = pd.Timestamp(f"{x.date} {ts[-1]}", tz="America/New_York")
    w = d[(d.index >= t0 - pd.Timedelta(minutes=60)) & (d.index <= t1 + pd.Timedelta(minutes=2))]
    f = w[w.index >= t0 - pd.Timedelta(minutes=2)]
    hit = f[(f.low - TOL <= px) & (px <= f.high + TOL)]
    if not len(hit):
        rows.append(dict(id=x.id, traded="no", note=f"his price {px} is outside our bars {f.low.min()}-{f.high.max()} in his minutes (other contract or price heard wrong)")); continue
    fill_t = hit.index[0]
    b = w[w.index < max(t0, fill_t)]                    # arrays complete before his stated minute
    o, h, l, c = (b[k].values * sg for k in ("open", "high", "low", "close"))
    if sg < 0:
        h, l = l, h                       # mirrored so the trade is always a long
    P = (px + SHIFT) * sg
    n, found = len(b), []
    for i in range(2, n):                 # bullish FVG: low[i] > high[i-2]
        if l[i] > h[i - 2] and min(l[i + 1:], default=1e18) > h[i - 2]:      # not closed through since
            top, bot = l[i], h[i - 2]
            first = min(l[i + 1:], default=1e18) > top                         # untouched until his fill
            for nm, v in (("edge", top), ("ce", (top + bot) / 2), ("far", bot)):
                if abs(v - P) <= TOL:
                    found.append(f"fvg_{nm}{'_first' if first else ''}@{b.index[i].strftime('%H:%M')}")
    for i in range(1, n - 3):             # order block: down-close candle, then three bars that close above its high
        if c[i] < o[i] and c[i + 1] > o[i + 1] and max(c[i + 1:i + 4]) > h[i] and min(l[i + 1:], default=1e18) > l[i]:
            for nm, v in (("open", o[i]), ("mid", (o[i] + c[i]) / 2), ("high", h[i]), ("low", l[i])):
                if abs(v - P) <= TOL:
                    found.append(f"ob_{nm}@{b.index[i].strftime('%H:%M')}")
    ngap = sum(1 for i in range(2, n) if l[i] > h[i - 2] and min(l[i + 1:], default=1e18) > h[i - 2])
    swept = bool(n > 20 and min(l[-15:]) < min(l[:-15]))           # a low of the last 15 minutes under the 45 before
    rows.append(dict(id=x.id, traded=fill_t.strftime("%H:%M"), open_gaps=ngap, sweep_15m=swept, arrays="; ".join(found), note=""))
r = pd.DataFrame(rows).fillna("")
n_ok = int((r.traded.str.contains(":")).sum())
n_arr = int((r.get("arrays", "") != "").sum())
if SHIFT == 0 and TOL == 1.0:
    r.to_csv("runs/fidelity/entry_arrays.csv", index=False)
    print(r.to_string(index=False))
print(f"TOL {TOL} shift {SHIFT}: his price trades in our bars on {n_ok}; a 1m gap or order-block level within TOL on {n_arr}; fvg {int(r.arrays.str.contains('fvg').sum())}, ob {int(r.arrays.str.contains('ob_').sum())}")
