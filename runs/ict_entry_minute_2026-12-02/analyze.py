"""What ICT's entry minute has in common (2026-12-02). Description only: no engine code, default or data is changed.

    python3 runs/ict_entry_minute_2026-12-02/analyze.py

Input: calls_930.csv = the 78 morning calls made at or after 09:30 (the `his` rows of
runs/ict_calls_oos_2026-12-02/trades.csv on master: +0.74 R, +$57.5k at $1k risk with the plain entry).
For every call the market state at his entry minute m is measured with (a) the loop's event table (first touches of PD
arrays from the engine's detectors, runs/loop/events.py) and (b) plain 1-minute features, all written from his side
(a long's "adverse" extreme is the low). The same is measured at two kinds of control minute:
  day  = every other minute 09:30-11:29 of the SAME day and market, same side, at least 10 minutes from his minute
  time = the SAME minute and market, same side, on the 10 trading days before and the 10 after
A feature is "his" if it is more frequent at his minute than at both. t is a paired t over the 78 calls.
Outputs: features.csv (one row per call), compare.csv, timing.csv, summary.txt.
"""
import sys
from pathlib import Path
import numpy as np, pandas as pd

HERE = Path(__file__).resolve().parent
DATA = Path("/mnt/project-files/mentorship/data/fixed_roll_2026-11-10")
EV = Path("/mnt/project-files/mentorship/loop/events")
COST = {"ES": 0.10, "NQ": 0.25}
FRAC = {"NQ": 0.0025, "ES": 0.0021}
TFS = ["1m", "5m", "15m", "60m", "240m", "D", "lvl"]
GAPS = ("fvg", "ifvg", "breaker")
BIAS = ["b_draw", "b_combo", "b_bc_D", "b_react", "b_pd", "b_flip", "b_wk_bias"]
W0, W1 = 3, 1            # an array counts as "hit at his minute" when first touched from m-3 to m+1


class Mkt:
    def __init__(s, sym):
        df = pd.read_parquet(DATA / f"{sym}_1min_db.parquet")[["open", "high", "low", "close"]]
        df = df[df.index >= "2021-12-01"]
        s.sym, s.idx = sym, df.index
        s.o, s.h, s.l, s.c = (df[x].to_numpy(float) for x in ("open", "high", "low", "close"))
        s.mod = (df.index.hour * 60 + df.index.minute).to_numpy()
        s.date = np.array(df.index.date)
        s.pos = {}
        for i, (d, m) in enumerate(zip(s.date, s.mod)):
            s.pos[(d, m)] = i
        s.days = sorted({d for d, m in s.pos if m == 570})
        s.ns = df.index.asi8

    def p(s, d, m):
        return s.pos.get((d, m))

    def first(s, d, m):                                 # first bar of day d at or after minute m
        for k in range(m, m + 30):
            if (d, k) in s.pos:
                return s.pos[(d, k)]

    def sess_start(s, i):                               # index of the 18:00 bar that opened this session
        t = s.idx[i]
        t0 = (t - pd.Timedelta(days=1 if t.hour < 18 else 0)).normalize() + pd.Timedelta(hours=18)
        return int(np.searchsorted(s.ns, t0.value))


def plain(M, d, sign, start, tgt_r=2.0):
    i0, i1 = M.first(d, start), M.first(d, 720)
    if i0 is None or i1 is None or i0 >= i1:
        return np.nan
    j = i1
    while j + 1 < len(M.c) and M.date[j + 1] == d and M.mod[j + 1] < 975:
        j += 1
    dist = round(M.c[j] * FRAC[M.sym] / 0.25) * 0.25
    e = M.o[i0]
    for i in range(i0, i1):
        lo, hi, op = (M.l[i], M.h[i], M.o[i]) if sign > 0 else (-M.h[i], -M.l[i], -M.o[i])
        es = e * sign
        if lo <= es - dist:
            return (min(es - dist, op) - es - COST[M.sym]) / dist
        if hi >= es + tgt_r * dist:
            return (max(es + tgt_r * dist, op) - es - COST[M.sym]) / dist
    return ((M.o[i1] - e) * sign - COST[M.sym]) / dist


def bar_feats(M, O, d, m, sign):
    """Plain 1m features at the open of bar (d, m), from his side. O = the other index (for SMT)."""
    p = M.p(d, m)
    if p is None or p < 400:
        return None
    # work in "his" coordinates: fav = up
    if sign > 0:
        hi, lo, c, o = M.h, M.l, M.c, M.o
    else:
        hi, lo, c, o = -M.l, -M.h, -M.c, -M.o
    e = o[p]
    unit = abs(e) * FRAC[M.sym]
    f = {}
    for n in (5, 15, 30, 60):
        f[f"mom{n}"] = (c[p - 1] - c[p - 1 - n]) / unit
    f["up5"], f["up15"], f["up30"] = float(f["mom5"] > 0), float(f["mom15"] > 0), float(f["mom30"] > 0)
    last5 = lo[p - 5:p].min()
    for n in (30, 60, 120):
        f[f"sweep{n}"] = float(last5 < lo[p - 5 - n:p - 5].min())          # adverse local extreme taken in the last 5 min
    f["reclaim60"] = float(f["sweep60"] and c[p - 1] > lo[p - 65:p - 5].min())
    f["brk30"] = float(hi[p - 5:p].max() > hi[p - 35:p - 5].max())         # favourable 30-min extreme broken in last 5 min
    f["brk60"] = float(hi[p - 5:p].max() > hi[p - 65:p - 5].max())
    # deeper: the 60-min adverse extreme was made in the last 15 minutes and price has since closed above the high of the
    # 5 bars before that extreme (a sweep, then a 1m market structure shift)
    k = p - 15 + int(np.argmin(lo[p - 15:p]))
    swept = lo[k] < lo[p - 75:p - 15].min()
    f["sweep60_15"] = float(swept)
    f["mss"] = float(swept and k + 1 < p and c[k + 1:p].max() > hi[k - 5:k].max())
    body = c[p - 60:p] - o[p - 60:p]
    med = np.median(np.abs(body)) + 1e-9
    f["disp_fav"] = float(body[-3:].max() >= 3 * med)
    f["disp_adv"] = float(body[-3:].min() <= -3 * med)
    r30h, r30l = hi[p - 30:p].max(), lo[p - 30:p].min()
    f["pos30"] = (e - r30l) / max(r30h - r30l, 1e-9)                       # 0 = at the adverse end of the last 30 min
    i930 = M.p(d, 570)
    s0 = M.sess_start(p)
    if i930 is not None and p > i930:
        sh, sl = hi[i930:p].max(), lo[i930:p].min()
        f["pos_rth"] = (e - sl) / max(sh - sl, 1e-9)
        f["disc_930"] = float(e < o[i930])
        f["sweep_rth"] = float(p - 5 > i930 and last5 < lo[i930:p - 5].min())
    else:
        f["pos_rth"], f["disc_930"], f["sweep_rth"] = np.nan, np.nan, 0.0
    dh, dl = hi[s0:p].max(), lo[s0:p].min()
    f["pos_day"] = (e - dl) / max(dh - dl, 1e-9)
    f["disc_day"] = float(f["pos_day"] < 0.5)
    i0 = M.p(d, 0)
    f["disc_mid"] = float(e < o[i0]) if i0 is not None else np.nan
    i830 = M.p(d, 510)
    f["disc_830"] = float(e < o[i830]) if i830 is not None else np.nan
    if i930 is not None and i930 > s0 + 5:
        onl, onh = lo[s0:i930].min(), hi[s0:i930].max()
        f["on_adv_taken"] = float(p > i930 and lo[i930:p].min() < onl)     # overnight low taken already (long)
        f["on_fav_taken"] = float(p > i930 and hi[i930:p].max() > onh)
        f["on_adv_5"] = float(last5 < onl and (p - 5 <= i930 or lo[i930:p - 5].min() >= onl))   # ... first in last 5 min
    else:
        f["on_adv_taken"] = f["on_fav_taken"] = f["on_adv_5"] = np.nan
    # previous regular session (09:30-16:00) extremes
    di = M.days.index(d) if d in M.days else -1
    if di > 0:
        a, b = M.p(M.days[di - 1], 570), M.first(M.days[di - 1], 955)
        if a is not None and b is not None:
            pl, ph = lo[a:b + 1].min(), hi[a:b + 1].max()
            f["pd_adv_taken"] = float(lo[s0:p].min() < pl)
            f["pd_fav_taken"] = float(hi[s0:p].max() > ph)
            f["pd_pos"] = (e - pl) / max(ph - pl, 1e-9)
    # SMT against the other index: over the last 15 minutes exactly one of the two made a new 60-min adverse extreme
    q = O.p(d, m)
    if q is not None and q > 100:
        olo = O.l if sign > 0 else -O.h
        a_new = lo[p - 15:p].min() < lo[p - 75:p - 15].min()
        b_new = olo[q - 15:q].min() < olo[q - 75:q - 15].min()
        f["smt"] = float(a_new != b_new)
        f["smt_self_held"] = float(b_new and not a_new)
        ohi = O.h if sign > 0 else -O.l
        a_f = hi[p - 15:p].max() > hi[p - 75:p - 15].max()
        b_f = ohi[q - 15:q].max() > ohi[q - 75:q - 15].max()
        f["smt_fav_side"] = float(a_f != b_f)                              # divergence at the favourable extreme (against him)
    f["t_first15"] = float(m < 585)
    f["t_0950_1010"] = float(590 <= m <= 610)
    f["t_1050_1110"] = float(650 <= m <= 670)
    f["t_min5"] = float(m % 5 == 0)
    return f


def load_events(sym, dates):
    e = pd.read_parquet(EV / f"events_{sym}.parquet", columns=["ctrl", "type", "tf", "dir", "date", "mod", "age_min", "pre"])
    x = pd.read_parquet(EV / f"ctx_{sym}.parquet", columns=BIAS + ["nest_any"])
    e = pd.concat([e, x], axis=1)
    e = e[(e.ctrl == 0) & (e["mod"] >= 540) & (e["mod"] <= 700)]
    e["d"] = pd.to_datetime(e.date).dt.date
    e = e[e.d.isin(dates)]
    return {d: g for d, g in e.groupby("d")}


def ev_feats(E, d, m, sign):
    g = E.get(d)
    f = {}
    if g is None:
        w = None
    else:
        w = g[(g["mod"] >= m - W0) & (g["mod"] <= m + W1)]
    for side, nm in ((1, "al"), (-1, "ag")):            # al = an array on his side (bull array for a long), ag = against
        s = w[w.dir == sign * side] if w is not None else None
        for tf in TFS:
            f[f"{nm}_{tf}"] = float(s is not None and (s.tf == tf).any())
        f[f"{nm}_any"] = float(s is not None and len(s) > 0)
        f[f"{nm}_5m+"] = float(s is not None and s.tf.isin(["5m", "15m", "60m", "240m", "D"]).any())
        f[f"{nm}_15m+"] = float(s is not None and s.tf.isin(["15m", "60m", "240m", "D"]).any())
        f[f"{nm}_60m+"] = float(s is not None and s.tf.isin(["60m", "240m", "D"]).any())
        for ty in ("fvg", "ifvg", "ob", "breaker", "rb", "mit", "vi"):
            f[f"{nm}_{ty}"] = float(s is not None and (s.type == ty).any())
            f[f"{nm}_{ty}_5m+"] = float(s is not None and ((s.type == ty) & s.tf.isin(["5m", "15m", "60m", "240m", "D"])).any())
        f[f"{nm}_gap15"] = float(s is not None and (s.type.isin(GAPS) & (s.tf == "15m")).any())
        f[f"{nm}_n"] = float(len(s)) if s is not None else 0.0
        f[f"{nm}_n_5m+"] = float(s.tf.isin(["5m", "15m", "60m", "240m", "D"]).sum()) if s is not None else 0.0
        f[f"{nm}_fresh"] = float(s is not None and ((s.age_min <= 30) & (s.tf != "1m")).any())   # array under 30 min old
    f["al_only"] = float(f["al_5m+"] and not f["ag_5m+"])
    f["ag_only"] = float(f["ag_5m+"] and not f["al_5m+"])
    f["both"] = float(f["al_5m+"] and f["ag_5m+"])
    return f


def day_bias(E, d, sign):
    g = E.get(d)
    out = {}
    if g is None:
        return out
    g = g[g["mod"] >= 570]
    if len(g) == 0:
        return out
    r = g.iloc[0]
    for b in BIAS:
        v = r[b] * r["dir"] * sign                      # the day's bias from his side: 1 agrees, -1 disagrees, 0 none
        out[b + "_agree"] = float(v == 1)
        out[b + "_disagree"] = float(v == -1)
    return out


def feats(M, O, E, d, m, sign, bias=False):
    f = bar_feats(M, O, d, m, sign)
    if f is None:
        return None
    f.update(ev_feats(E, d, m, sign))
    if bias:
        f.update(day_bias(E, d, sign))
    return f


def main():
    C = pd.read_csv(HERE / "calls_930.csv")
    C["d"] = pd.to_datetime(C.date).dt.date
    C["m"] = pd.to_datetime(C.entry_time.str[:19]).dt.hour * 60 + pd.to_datetime(C.entry_time.str[:19]).dt.minute
    MK = {s: Mkt(s) for s in ("NQ", "ES")}
    need = {}
    for r in C.itertuples():
        M = MK[r.sym]
        i = M.days.index(r.d)
        need.setdefault(r.sym, set()).update(M.days[max(0, i - 10):i + 11])
    EVT = {s: load_events(s, need[s]) for s in need}
    rows, comp, timing = [], [], []
    for r in C.itertuples():
        M, O, E = MK[r.sym], MK["ES" if r.sym == "NQ" else "NQ"], EVT[r.sym]
        f = feats(M, O, E, r.d, r.m, r.sign, bias=True)
        dayc = [feats(M, O, E, r.d, k, r.sign) for k in range(570, 690) if abs(k - r.m) >= 10]
        i = M.days.index(r.d)
        timc = [feats(M, O, E, dd, r.m, r.sign, bias=True) for dd in M.days[max(0, i - 10):i + 11] if dd != r.d]
        dayc = pd.DataFrame([x for x in dayc if x]).mean()
        timc = pd.DataFrame([x for x in timc if x]).mean()
        rows.append(dict(id=r.id, date=r.date, sym=r.sym, set=r.group, m=r.m, sign=r.sign, R=r.R, **f))
        for k, v in f.items():
            comp.append(dict(id=r.id, feat=k, his=v, day=dayc.get(k, np.nan), time=timc.get(k, np.nan)))
        for off in (-30, -20, -15, -10, -5, -3, -2, -1, 0, 1, 2, 3, 5, 10, 15, 20, 30):
            if r.m + off >= 570:
                timing.append(dict(id=r.id, off=off, R=plain(M, r.d, r.sign, r.m + off), Ropp=plain(M, r.d, -r.sign, r.m + off)))
        for k in range(570, 690, 5):
            if abs(k - r.m) >= 10:
                timing.append(dict(id=r.id, off=999, R=plain(M, r.d, r.sign, k), Ropp=np.nan))
        for dd in M.days[max(0, i - 10):i + 11]:
            if dd != r.d:
                timing.append(dict(id=r.id, off=-999, R=plain(M, dd, r.sign, r.m), Ropp=np.nan))
    F = pd.DataFrame(rows)
    F.to_csv(HERE / "features.csv", index=False)
    K = pd.DataFrame(comp)
    T = pd.DataFrame(timing)
    T.to_csv(HERE / "timing.csv", index=False)

    def tt(x):
        x = x.dropna()
        return x.mean() / (x.std(ddof=1) / np.sqrt(len(x))) if len(x) > 2 and x.std() > 0 else np.nan

    out = []
    win = F.set_index("id").R
    for k, g in K.groupby("feat", sort=False):
        g = g.set_index("id")
        hv = g.his
        on = hv[hv > 0].index if set(hv.dropna().unique()) <= {0.0, 1.0} else []
        out.append(dict(feat=k, n=int(hv.notna().sum()), his=hv.mean(), day=g.day.mean(), t_day=tt(g.his - g.day),
                        time=g.time.mean(), t_time=tt(g.his - g.time),
                        n_on=len(on), R_on=win[on].mean() if len(on) else np.nan,
                        R_off=win[hv[hv == 0].index].mean() if len(on) else np.nan))
    S = pd.DataFrame(out)
    S.to_csv(HERE / "compare.csv", index=False)
    L = []
    P = L.append
    P(f"calls {len(F)}  plain R {F.R.mean():+.3f}  total ${F.R.sum():.1f}k  check with this file's own plain(): "
      f"{T[T.off == 0].R.mean():+.3f}")
    P("\nENTRY TIMING: plain entry on his side at his minute + offset (minutes); R a trade, n")
    for off, g in T[T.off.abs() < 900].groupby("off"):
        P(f"  {off:+4d}  his side {g.R.mean():+.3f} (t {tt(g.R):+.1f}, n {g.R.notna().sum()})   other side {g.Ropp.mean():+.3f}")
    a = T[T.off == 999].groupby("id").R.mean()
    b = T[T.off == -999].groupby("id").R.mean()
    P(f"  same day, his side, any other minute (every 5th, 09:30-11:25): {a.mean():+.3f} (t {tt(a):+.1f})")
    P(f"  his minute and side on the 20 neighbouring days: {b.mean():+.3f} (t {tt(b):+.1f})")
    P("\nFEATURES: share of his 78 minutes with it | same-day control minutes (t) | same-minute other days (t) | "
      "n with it, his R with / without")
    pd.set_option("display.width", 250)
    S2 = S.copy()
    S2["score"] = S2[["t_day", "t_time"]].abs().min(axis=1) * np.sign(S2.t_day) * (np.sign(S2.t_day) == np.sign(S2.t_time))
    for r in S2.sort_values("score", ascending=False).itertuples():
        P(f"  {r.feat:16s} his {r.his:6.2f} | day {r.day:6.2f} (t {r.t_day:+5.1f}) | time {r.time:6.2f} (t {r.t_time:+5.1f}) | "
          f"n {r.n_on:2d}  R {r.R_on:+.2f} / {r.R_off:+.2f}")
    (HERE / "summary.txt").write_text("\n".join(L) + "\n")
    print("\n".join(L))


if __name__ == "__main__":
    main()
