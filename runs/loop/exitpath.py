"""Improvement loop: the path of H0188's trades and early-exit switches (Mase 2026-12-03 04:30 UTC).

H0188 = table `liq`, `tf == '15m' and swept == 1`, outcome `r_l`: entry at a 15m array after the previous day's low / high
was taken, stop 0.20% away, target the previous day's other side, flat at the 15:59 bar (targets.py).

    python3 runs/loop/exitpath.py --study       # path description on 2019-22, no switch is scored
    python3 runs/loop/exitpath.py --build       # writes the switch outcomes next to a copy of the liq table (table `exitsw`)
    python3 runs/loop/exitpath.py --score       # each switch against the plain trade on the same 2019-22 trades (after the batch is pushed)
    python3 runs/loop/exitpath.py --diagnose    # the same on 2016-18 (already seen for H0188: diagnosis only)

Only 2016-22 paths are ever built. Nothing here reads a 2023-26 outcome.

Every trade is walked on 1m bars in R (1 R = the 0.20% stop, $1k), direction-adjusted: `fav` the bar's best price for the
trade, `adv` its worst, `cl` its close, `op` its open. Bar 0 is the entry bar. The plain trade is reproduced exactly
(stop checked first in a bar; no target on the entry bar; flat at the last bar's close).

Switches (all exits are one round trip, so the cost in R is the plain trade's `cost_b`; size is the plain trade's size):
- t_min, t_below: at the close of minute t_min, flat if the close is under t_below R ("no follow-through by X minutes").
- m_min, m_below: at the close of minute m_min, flat if the best price so far is under m_below R.
- arr, arr_tf: flat at the first 1m (arr_tf 1) or 5m (arr_tf 5, clock-aligned) close beyond the array's far edge.
- The "best price so far" of m_below and be_at counts from bar 1: the entry minute's high / low includes prices from
  before the fill (reviewer part 5). Sections 5 and 7 of --study still count bar 0.
- be_at, be_to: once the best price reaches be_at R, the stop moves to be_to R from the NEXT bar (a gap fills at the open).
- stop: the first stop, in R of the plain stop (0.5 = stop 0.10% away, same position size, so it loses 0.5 R).
- cut_min, cut_at: stop tightened to cut_at R from minute cut_min on (a time-based tighter stop).
"""
from __future__ import annotations

import shutil
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import events as E  # noqa: E402
import gates as G  # noqa: E402

LIQ = E.OUT.parent / "liq"
OUT = E.OUT.parent / "exitsw"
BASE = "tf == '15m' and swept == 1"
FIRST, LAST = "2016-01-01", "2022-12-31"          # paths are built for these dates only (no 2023-26 outcome is read)
W = 840                                            # 02:00 to 15:59


def load_paths(syms=("ES", "NQ", "YM")) -> tuple[pd.DataFrame, dict[str, np.ndarray]]:
    """H0188's rows (real and random-level control) with their 1m path in R. Arrays are (rows, W), NaN after the flat bar."""
    metas, arrs = [], {k: [] for k in ("fav", "adv", "cl", "op", "thit", "shit")}
    for sym in syms:
        df1 = E.load(sym)
        idx = df1.index
        o, h, l, c = (df1[k].to_numpy(float) for k in ("open", "high", "low", "close"))
        mod = (idx.hour * 60 + idx.minute).to_numpy()
        cal = idx.tz_localize(None).normalize().values.astype("datetime64[D]")
        flat_of_day = pd.Series(np.where(mod <= E.T_FLAT, np.arange(len(idx)), -1)).groupby(cal).transform("max").to_numpy()
        ev = pd.concat([pd.read_parquet(LIQ / f"events_{sym}.parquet"), pd.read_parquet(LIQ / f"ctx_{sym}.parquet")[["swept"]]], axis=1)
        ev["row"] = np.arange(len(ev))
        ev = ev[(ev["date"] >= FIRST) & (ev["date"] <= LAST)].query(BASE)
        ev = ev[ev["r_l"].notna() & ~ev["pre"]].reset_index(drop=True)
        e_ = idx.get_indexer(pd.DatetimeIndex(ev["ts"]))
        n = len(ev)
        A = {k: np.full((n, W), np.nan) for k in arrs}
        nb, far = np.zeros(n, int), np.zeros(n)
        for i, (e, d, entry, top, bot, rr) in enumerate(zip(e_, ev["dir"].to_numpy(), ev["entry"].to_numpy(float),
                                                         ev["top"].to_numpy(float), ev["bottom"].to_numpy(float), ev["rr_l"].to_numpy(float))):
            fl = int(flat_of_day[e])
            risk = E.FIX_PCT * entry
            k = fl - e + 1
            hi, lo = (h[e:fl + 1], l[e:fl + 1]) if d > 0 else (l[e:fl + 1], h[e:fl + 1])
            A["fav"][i, :k] = (hi - entry) * d / risk
            A["adv"][i, :k] = (lo - entry) * d / risk
            A["cl"][i, :k] = (c[e:fl + 1] - entry) * d / risk
            A["op"][i, :k] = (o[e:fl + 1] - entry) * d / risk
            stop_px = entry - d * risk                                     # the plain trade's own price tests (E.simulate), so an
            risk_ = (entry - stop_px) * d                                  # exact touch of the target or stop is decided as it was there
            A["thit"][i, :k] = (hi - (entry + d * rr * risk_)) * d >= 0
            A["shit"][i, :k] = (lo - stop_px) * d <= 0
            nb[i] = k
            far[i] = (entry - (bot if d > 0 else top)) * d / risk          # the array's far edge, in R behind the entry
        ev["nb"], ev["far"] = nb, far
        metas.append(ev)
        for k in arrs:
            arrs[k].append(A[k])
    return pd.concat(metas, ignore_index=True), {k: np.concatenate(v) for k, v in arrs.items()}


def simulate(meta: pd.DataFrame, P: dict[str, np.ndarray], t_min=None, t_below=None, m_min=None, m_below=None, arr=False,
             arr_tf=1, be_at=None, be_to=0.0, stop=1.0, cut_min=None, cut_at=None):
    """Gross R, exit code (1 target, -1 first stop, -2 moved stop, 2 early exit, 0 time) and bars held, per row."""
    n = len(meta)
    rr, nb, far, mod = meta["rr_l"].to_numpy(float), meta["nb"].to_numpy(), meta["far"].to_numpy(float), meta["mod"].to_numpy()
    r, code, held = np.full(n, np.nan), np.zeros(n, int), np.zeros(n, int)
    alive = np.ones(n, bool)
    s = np.full(n, -float(stop))
    moved = np.zeros(n, bool)
    mfe = np.full(n, -np.inf)
    pend = np.zeros(n, bool)                                   # break-even armed, live from the next bar
    for i in range(int(nb.max())):
        fav, adv, cl, op = P["fav"][:, i], P["adv"][:, i], P["cl"][:, i], P["op"][:, i]
        if cut_min is not None and i == cut_min:
            tight = alive & (s < cut_at)
            s[tight], moved[tight] = cut_at, True
        s[pend & alive] = np.maximum(s[pend & alive], be_to)
        moved |= pend
        pend[:] = False

        def out(m, val, cd):
            r[m], code[m], held[m] = val[m] if isinstance(val, np.ndarray) else val, cd, i
            alive[m] = False

        hit = alive & np.where(s == -1.0, P["shit"][:, i] == 1, adv <= s)
        if hit.any():
            fill = np.where(moved & (i > 0), np.minimum(s, op), s)      # a moved stop gapped through fills at the open
            out(hit & ~moved, fill, -1)
            out(hit & moved, fill, -2)
        if i > 0:
            out(alive & (P["thit"][:, i] == 1), rr, 1)
        if i > 0:                                              # bar 0's best price includes prices from before the fill
            mfe = np.where(alive, np.fmax(mfe, fav), mfe)
        last = alive & (i == nb - 1)
        out(last, cl, 0)
        if t_min is not None and i == t_min:
            out(alive & (cl < t_below), cl, 2)
        if m_min is not None and i == m_min:
            out(alive & (mfe < m_below), cl, 2)
        if arr:
            end5 = ((mod + i) % arr_tf) == arr_tf - 1
            out(alive & end5 & (cl < -far), cl, 2)
        if be_at is not None:
            pend = alive & ~moved & (mfe >= be_at)
        if not alive.any():
            break
    return r, code, held


def stats(meta: pd.DataFrame, r: np.ndarray, m: np.ndarray) -> dict:
    """Mean net R, day-clustered t, $ at $1k and drawdown of the daily sums, at 1x and 2x costs, for the rows in mask m."""
    net = pd.Series(r[m] - meta["cost_b"].to_numpy()[m])
    mean, n, s, k = G._cl(net, meta["date"].values[m])
    day = (s * 1000).sort_index()
    cum = day.cumsum()
    c2 = (pd.Series(-meta["cost_b"].to_numpy()[m]).groupby(meta["date"].values[m]).sum() * 1000).sort_index()
    cum2 = (day + c2).cumsum()
    dd = lambda x: float((x - x.cummax().clip(lower=0)).min())        # noqa: E731
    return dict(n=int(n), r=mean, t=G._t(mean, G._infl(mean, n, s, k)), usd=float(day.sum()), dd=dd(cum),
                r2=float(mean - meta["cost_b"].to_numpy()[m].mean()), usd2=float(cum2.iloc[-1]), dd2=dd(cum2),
                win=float((net > 0).mean()))


def paired_t(meta: pd.DataFrame, diff: np.ndarray, m: np.ndarray) -> float:
    """Day-clustered t of the mean per-trade difference (switch minus plain) on the same trades."""
    d = pd.Series(diff[m])
    mean, n, s, k = G._cl(d, meta["date"].values[m])
    return G._t(mean, G._infl(mean, n, s, k))


def study():
    meta, P = load_paths()
    disc = ((meta["date"] >= "2019-01-01") & (meta["ctrl"] == 0)).to_numpy()
    r0, c0, h0 = simulate(meta, P)
    print(f"rows {len(meta)}; plain trade reproduced: max |r - r_l| = {np.abs(r0 - meta['r_l'].to_numpy()).max():.2e}")
    cost = meta["cost_b"].to_numpy()
    b = stats(meta, r0, disc)
    print(f"2019-22 H0188: {b['n']} trades, net {b['r']:+.4f} R, t {b['t']:.2f}, ${b['usd']:,.0f}, dd ${b['dd']:,.0f}, cost {cost[disc].mean():.3f} R, median target {np.median(meta['rr_l'][disc]):.2f} R")
    fav, adv, cl = P["fav"][disc], P["adv"][disc], P["cl"][disc]
    r, code, held, rr, far = r0[disc], c0[disc], h0[disc], meta["rr_l"].to_numpy()[disc], meta["far"].to_numpy()[disc]
    net = r - cost[disc]
    col = np.arange(W)[None, :]
    live = col <= held[:, None]
    mfe_run = np.fmax.accumulate(np.where(live, fav, -np.inf), axis=1)
    mae_run = np.fmin.accumulate(np.where(live, adv, np.inf), axis=1)
    mfe, mae = mfe_run[np.arange(len(r)), held], mae_run[np.arange(len(r)), held]
    print("\n1. how the trades end")
    for nm, cd in (("target", 1), ("stop", -1), ("flat 15:59", 0)):
        m = code == cd
        print(f"  {nm:<11} {m.mean():6.1%}  n {m.sum():>5}  mean gross {r[m].mean():+.2f} R  minutes held: median {np.median(held[m]):.0f}, quartiles {np.percentile(held[m], 25):.0f}-{np.percentile(held[m], 75):.0f}")
    m = code == -1
    print("\n2. the stopped trades: how fast, and how far they went the right way first")
    print("  stopped within minutes:", {t: f"{(held[m] <= t).mean():.0%}" for t in (0, 1, 5, 15, 30, 60, 120)})
    print("  best price before the stop:", {f">={x}R": f"{(mfe[m] >= x).mean():.0%}" for x in (0.25, 0.5, 1.0, 1.5)})
    m = code == 1
    print("\n3. the winners (target hit): how far they went against the trade first")
    print("  worst price before the target:", {f"<=-{x}R": f"{(mae[m] <= -x).mean():.0%}" for x in (0.25, 0.5, 0.75, 0.9)})
    print("  minutes to target:", {q: f"{np.percentile(held[m], q):.0f}" for q in (10, 25, 50, 75, 90)})
    print("  winners still under water (close < 0) at minute:", {t: f"{(cl[m & (held > t), t] < 0).mean():.0%}" for t in (5, 15, 30, 60, 120)})
    print("\n4. value of holding against value of getting out, by where the trade is at minute N (still open; net R)")
    print("   out now = the close then, less costs; hold = what the plain trade went on to make. An exit helps only where hold < out now.")
    edges = [-np.inf, -0.75, -0.5, -0.25, 0, 0.25, 0.5, 1.0, np.inf]
    for t in (5, 15, 30, 60, 120, 240):
        op_ = held > t
        print(f"  minute {t}: {op_.mean():.0%} still open")
        bucket = np.digitize(cl[:, t], edges[1:-1])
        for k in range(len(edges) - 1):
            mm = op_ & (bucket == k)
            if mm.sum() < 30:
                continue
            d = pd.Series(net[mm] - (cl[mm, t] - cost[disc][mm]))
            mean, n_, s_, k_ = G._cl(d, meta["date"].values[disc][mm])
            print(f"    close {edges[k]:+.2f} to {edges[k + 1]:+.2f} R: n {mm.sum():>5}  out now {np.mean(cl[mm, t] - cost[disc][mm]):+.3f}  hold {net[mm].mean():+.3f}  "
                  f"hold - out {mean:+.3f} (t {G._t(mean, G._infl(mean, n_, s_, k_)):+.1f})  later target {np.mean(code[mm] == 1):.0%} stop {np.mean(code[mm] == -1):.0%}")
    print("\n5. no follow-through: best price so far by minute N (still open)")
    for t in (15, 30, 60):
        op_ = held > t
        for lo_, hi_ in ((-np.inf, 0.1), (0.1, 0.25), (0.25, 0.5), (0.5, np.inf)):
            mm = op_ & (mfe_run[:, t] >= lo_) & (mfe_run[:, t] < hi_)
            if mm.sum() >= 30:
                print(f"  minute {t}, best so far {lo_:+.2f} to {hi_:+.2f} R: n {mm.sum():>5}  out now {np.mean(cl[mm, t] - cost[disc][mm]):+.3f}  hold {net[mm].mean():+.3f}  later target {np.mean(code[mm] == 1):.0%}")
    print("\n6. a close back through the array (beyond its far edge) before the trade ends")
    print(f"  far edge behind the entry, in R: median {np.median(far):.2f}, share inside the stop (< 1 R): {(far < 1).mean():.0%}")
    for tf in (1, 5):
        end = ((meta["mod"].to_numpy()[disc][:, None] + col) % tf) == tf - 1
        thr = live & end & (cl < -far[:, None]) & (col < held[:, None])
        has = thr.any(axis=1)
        first = thr.argmax(axis=1)
        x = cl[np.arange(len(r)), first]
        print(f"  first {tf}m close through: {has.mean():.0%} of trades (n {has.sum()}); close then {x[has].mean():+.3f} R gross; they went on to {r[has].mean():+.3f} R gross; "
              f"later target {np.mean(code[has] == 1):.0%}, stop {np.mean(code[has] == -1):.0%}; share of all winners that had one: {has[code == 1].mean():.0%}")
    print("\n7. break-even: trades that reach +X R and then come back to the entry before they end")
    for x in (0.5, 1.0, 1.5):
        reach = live & (fav >= x)
        has = reach.any(axis=1) & (rr > x)
        first = reach.argmax(axis=1)
        back = (live & (col > first[:, None]) & (adv <= 0)).any(axis=1) & has
        print(f"  reach +{x} R (target further): {has.mean():.0%} (n {has.sum()}); of those {back.sum() / max(1, has.sum()):.0%} come back to the entry; "
              f"those end at {r[back].mean():+.3f} R gross (later target {np.mean(code[back] == 1):.0%}, stop {np.mean(code[back] == -1):.0%}); the rest end {r[has & ~back].mean():+.3f}")
    print("\n8. the same value-of-holding table for the random-level control rows (is any of this special to real arrays?)")
    dc = ((meta["date"] >= "2019-01-01") & (meta["ctrl"] == 1)).to_numpy()
    bc = stats(meta, r0, dc)
    print(f"  control: {bc['n']} trades, net {bc['r']:+.4f} R")
    for t in (15, 60):
        op_ = h0[dc] > t
        clc = P["cl"][dc][:, t]
        for lo_, hi_ in ((-np.inf, -0.5), (-0.5, 0), (0, 0.5), (0.5, np.inf)):
            mm = op_ & (clc >= lo_) & (clc < hi_)
            print(f"    minute {t}, close {lo_:+.2f} to {hi_:+.2f}: n {mm.sum():>5}  hold - out {np.mean(r0[dc][mm] - clc[mm]):+.3f}")


# The ten switches of batch c42 (fixed 2026-12-03 after the --study print, before any of them was scored).
SWITCHES = {
    "r_e01": ("out at minute 30 if the close is under -0.75 R", dict(t_min=30, t_below=-0.75)),
    "r_e02": ("out at minute 30 if the close is under -0.50 R", dict(t_min=30, t_below=-0.50)),
    "r_e03": ("out at minute 30 if the best price so far is under +0.10 R", dict(m_min=30, m_below=0.10)),
    "r_e04": ("out at minute 60 if the best price so far is under +0.25 R", dict(m_min=60, m_below=0.25)),
    "r_e05": ("out at the first 1m close beyond the array's far edge", dict(arr=True, arr_tf=1)),
    "r_e06": ("out at the first 5m close beyond the array's far edge", dict(arr=True, arr_tf=5)),
    "r_e07": ("stop to the entry once the trade has been +1.0 R", dict(be_at=1.0, be_to=0.0)),
    "r_e08": ("stop to the entry once the trade has been +1.5 R", dict(be_at=1.5, be_to=0.0)),
    "r_e09": ("stop half as far (0.10%), same position size", dict(stop=0.5)),
    "r_e10": ("stop tightened to -0.5 R from minute 120", dict(cut_min=120, cut_at=-0.5)),
}


def build():
    """Table `exitsw`: the liq table row for row, with `exits_{SYM}.parquet` holding one outcome column per switch
    (blank outside H0188's 2016-22 rows). cycle.load_events joins the exits file (D57). Prints counts only."""
    meta, P = load_paths()
    outs = {k: simulate(meta, P, **kw)[0] for k, (_, kw) in SWITCHES.items()}
    OUT.mkdir(parents=True, exist_ok=True)
    for sym in ("ES", "NQ", "YM"):
        for f in ("events", "ctx"):
            shutil.copyfile(LIQ / f"{f}_{sym}.parquet", OUT / f"{f}_{sym}.parquet")
        n = len(pd.read_parquet(OUT / f"events_{sym}.parquet", columns=["zid"]))
        m = (meta["sym"] == sym).to_numpy()
        ex = pd.DataFrame({k: np.full(n, np.nan) for k in SWITCHES})
        for k in SWITCHES:
            ex.loc[meta["row"].to_numpy()[m], k] = outs[k][m]
        ex.to_parquet(OUT / f"exits_{sym}.parquet")
        print(f"{sym}: {n} rows, {int(ex['r_e01'].notna().sum())} with switch outcomes (2016-22 only)", flush=True)


def score(period: str):
    """Each switch against the plain trade on the SAME trades: the paired difference is the evidence (H0188 itself is
    positive on 2019-22, so a switch that is merely positive there shows nothing)."""
    a, b = G.PERIODS[period]
    meta, P = load_paths()
    m = ((meta["date"] >= a) & (meta["date"] <= b) & (meta["ctrl"] == 0)).to_numpy()
    r0, c0, h0 = simulate(meta, P)
    base = stats(meta, r0, m)
    line = lambda nm, s, extra="": print(f"{nm:<62} n {s['n']:>6} net {s['r']:+.4f} R t {s['t']:+.2f} ${s['usd']:>11,.0f} dd ${s['dd']:>9,.0f} | 2x costs {s['r2']:+.4f} R ${s['usd2']:>11,.0f} dd ${s['dd2']:>9,.0f} | win {s['win']:.0%}{extra}")  # noqa: E731
    print(f"period {a} to {b}")
    line("plain H0188", base)
    win, lose = m & (c0 == 1), m & (c0 == -1)
    for k, (nm, kw) in SWITCHES.items():
        r, c, h = simulate(meta, P, **kw)
        early = h < h0                                                  # the switch ended the trade before the plain trade did
        d = r - r0
        extra = (f" | vs plain {d[m].mean():+.4f} R (paired t {paired_t(meta, d, m):+.2f}) | plain losers ended early {early[lose].mean():.0%}, "
                 f"saving {d[lose & early].mean() if (lose & early).any() else 0:+.2f} R each | plain target-winners lost {(early[win]).mean():.0%}, "
                 f"costing {d[win & early].mean() if (win & early).any() else 0:+.2f} R each | 15:59 trades changed {early[m & (c0 == 0)].mean():.0%}")
        line(f"{k} {nm}", stats(meta, r, m), extra)


if __name__ == "__main__":
    if "--study" in sys.argv:
        study()
    if "--build" in sys.argv:
        build()
    if "--score" in sys.argv:
        score("discovery")
    if "--diagnose" in sys.argv:
        score("extra")
