"""Follow-up to analyze.py: where his entry sits relative to the local low (from his side), which pool was just taken,
and whether the first-pass patterns hold in sub-groups. Controls: same minute, market and side on the 20 neighbouring days.

    python3 runs/ict_entry_minute_2026-12-02/extras.py
"""
from pathlib import Path
import numpy as np, pandas as pd
import analyze as A

HERE = Path(__file__).resolve().parent


def ex(M, d, m, sign):
    p = M.p(d, m)
    if p is None or p < 400:
        return None
    hi, lo, c, o = (M.h, M.l, M.c, M.o) if sign > 0 else (-M.l, -M.h, -M.c, -M.o)
    e, unit = o[p], abs(o[p]) * A.FRAC[M.sym]
    f = {}
    k = p - 60 + int(np.argmin(lo[p - 60:p]))
    f["min_since_low60"] = p - k
    f["low60_within5"] = float(p - k <= 5)
    f["low60_within15"] = float(p - k <= 15)
    f["above_low60_R"] = (e - lo[k]) / unit                       # how far above the 60-min low he buys, in stop units
    f["drop_into_low_R"] = (hi[p - 60:k + 1].max() - lo[k]) / unit  # size of the move down into that low
    i830, i930, i12 = M.p(d, 510), M.p(d, 570), M.first(d, 720)
    if i830 is None or i930 is None or i12 is None:
        return f
    f["am_low_in"] = float(lo[i830:p].min() <= lo[p:i12].min()) if p > i830 else np.nan   # 08:30-12:00 low already made
    f["am_low_within15"] = float(f["am_low_in"] == 1 and p - (i830 + int(np.argmin(lo[i830:p]))) <= 15)
    f["am_low_within5"] = float(f["am_low_in"] == 1 and p - (i830 + int(np.argmin(lo[i830:p]))) <= 5)
    s0 = M.sess_start(p)
    pools = {"pre": (i830, i930), "on": (s0, i930)}
    i2, i5 = M.p(d, 120), M.p(d, 300)
    if i2 is not None and i5 is not None:
        pools["lon"] = (i2, i5)
    di = M.days.index(d)
    if di > 0:
        a, b = M.p(M.days[di - 1], 570), M.first(M.days[di - 1], 955)
        if a is not None and b is not None:
            pools["pd"] = (a, b + 1)
    for nm, (a, b) in pools.items():
        lv, hv = lo[a:b].min(), hi[a:b].max()
        if p > i930:
            f[f"{nm}_adv_15"] = float(lo[max(i930, p - 15):p].min() < lv and (p - 15 <= i930 or lo[i930:p - 15].min() >= lv))
            f[f"{nm}_adv_any"] = float(lo[i930:p].min() < lv)
            f[f"{nm}_fav_any"] = float(hi[i930:p].max() > hv)
        else:
            f[f"{nm}_adv_15"] = f[f"{nm}_adv_any"] = f[f"{nm}_fav_any"] = 0.0
    for off in (-15, -10, -5, 0, 5, 10, 15):
        q = p + off
        f[f"sweep60@{off:+d}"] = float(lo[q - 5:q].min() < lo[q - 65:q - 5].min())
        f[f"brk60@{off:+d}"] = float(hi[q - 5:q].max() > hi[q - 65:q - 5].max())
    return f


def main():
    C = pd.read_csv(HERE / "calls_930.csv")
    C["d"] = pd.to_datetime(C.date).dt.date
    t = pd.to_datetime(C.entry_time.str[:19])
    C["m"] = t.dt.hour * 60 + t.dt.minute
    MK = {s: A.Mkt(s) for s in ("NQ", "ES")}
    H, T = [], []
    for r in C.itertuples():
        M = MK[r.sym]
        i = M.days.index(r.d)
        H.append(dict(id=r.id, **(ex(M, r.d, r.m, r.sign) or {})))
        tc = [ex(M, dd, r.m, r.sign) for dd in M.days[max(0, i - 10):i + 11] if dd != r.d]
        T.append(dict(id=r.id, **pd.DataFrame([x for x in tc if x]).mean().to_dict()))
    H, T = pd.DataFrame(H).set_index("id"), pd.DataFrame(T).set_index("id")
    R = C.set_index("id").R
    L = []
    L.append("feature: his 78 minutes | same minute on neighbouring days (paired t) | his R with / without")
    for k in H.columns:
        dlt = (H[k] - T[k]).dropna()
        tv = dlt.mean() / (dlt.std(ddof=1) / np.sqrt(len(dlt))) if dlt.std() > 0 else np.nan
        b = set(H[k].dropna().unique()) <= {0.0, 1.0}
        med = f" median {H[k].median():.2f}" if not b else ""
        rr = f" | R {R[H[k] == 1].mean():+.2f} (n {int((H[k] == 1).sum())}) / {R[H[k] == 0].mean():+.2f}" if b else ""
        L.append(f"  {k:18s} his {H[k].mean():6.2f}{med} | time {T[k].mean():6.2f} (t {tv:+5.1f}){rr}")
    F = pd.read_csv(HERE / "features.csv").set_index("id")
    F["pinned"] = F.set.isin(["s5_spoken", "s6_silent", "s7_2022_live"])
    F["first15"] = F.m < 585
    L.append("\nSub-groups (share with the feature; R with / without), from features.csv")
    for k in ("sweep60", "reclaim60", "ag_15m+", "ag_mit", "al_ob", "on_fav_taken", "disp_adv", "al_5m+", "al_gap15"):
        for nm, msk in (("all", F.R.notna()), ("times pinned to fills", F.pinned), ("times estimated", ~F.pinned),
                        ("09:30-09:44", F.first15), ("09:45 on", ~F.first15), ("NQ", F.sym == "NQ"), ("ES", F.sym == "ES"),
                        ("long", F.sign == 1), ("short", F.sign == -1)):
            g = F[msk]
            L.append(f"  {k:12s} {nm:22s} n {len(g):2d}  share {g[k].mean():.2f}  R {g.R[g[k] == 1].mean():+.2f} / {g.R[g[k] == 0].mean():+.2f}")
    L.append("\nHis plain R by group")
    for nm, msk in (("times pinned to fills", F.pinned), ("times estimated", ~F.pinned), ("09:30-09:44", F.first15),
                    ("09:45-09:59", (F.m >= 585) & (F.m < 600)), ("10:00-10:29", (F.m >= 600) & (F.m < 630)), ("10:30 on", F.m >= 630)):
        g = F[msk]
        L.append(f"  {nm:22s} n {len(g):2d}  R {g.R.mean():+.2f}  winners {100 * (g.R > 0).mean():.0f}%")
    (HERE / "extras.txt").write_text("\n".join(L) + "\n")
    print("\n".join(L))


if __name__ == "__main__":
    main()
