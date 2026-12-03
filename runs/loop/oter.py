"""Improvement loop: the OTE entry on a CHOSEN dealing range (cycle 23, D43; Mase 2026-12-02 23:50 UTC: "the 61.8% and
78.6% fib retracement is a very important entry model", exit at the opposite end of the range). Cycle 17 took every
3-bar leg; here the range is one ICT names, so there is at most one trade per range and level.
One row per range and level that fills. Same columns as events.py (tf = the range, type = the level), plus `rr_a`, `hold_min`.
Written to .../loop/oter/events_{SYM}.parquet; `enrich.py --folder .../loop/oter` adds the context columns.

    python3 runs/loop/oter.py             # under a minute a market

Definitions (all "our interpretation" where ICT leaves judgment):
- a range = the high and the low of a window. Its direction is set by which came LAST: high after low = a bullish leg
  from the low (origin) up to the high (end); low after high = bearish. Ranges under 0.10% of price are dropped.
- tf 'on': the overnight range, 18:00 to 08:30 New York; entries 08:30 to 12:00 (ICT's New York session OTE).
  tf 'am': the morning range, 09:30 to 11:30; entries 13:00 to 15:30 (afternoon continuation).
  tf 'as': the Asian range, 19:00 to 00:00; entries 02:00 to 05:00 (London session OTE).
  tf 'lo': the London range, 02:00 to 05:00; entries 07:00 to 10:00 (New York open OTE).
  tf 'pd': the previous trading day's range (18:00 to 16:00); entries today 02:00 to 15:30.
  tf 'pw': the previous week's range; entries this week 02:00 to 15:30 on any day. SWING: held to Friday's 15:59 bar.
- levels (type): f382, f500 (placebos: ICT says 62% is the minimum), f618, f705, f786, measured back from the leg's end.
- entry: a limit at the level, filled by the FIRST 1m bar that trades to it after the leg's end was made. No trade if
  that first touch falls outside the entry window (so a level already traded is never re-used), or if the leg's end is
  exceeded before it (or in the same bar).
- trade A (r_a): stop one tick beyond the origin, target the leg's end, so R reward (`rr_a`) is fixed by the level
  (about 0.6 / 1.0 / 1.6 / 2.4 / 3.7). 'on', 'am', 'pd': flat at 16:00 of the entry day. 'pw': held across days to the
  week's last 15:59 bar; a bar that OPENS beyond the stop is filled at that open (gap-through-stop, worse than -1 R);
  one trade per level per week, so overlap is capped by construction. No overnight financing or roll cost is charged.
- trade B (r_b): stop 0.20% away, 2R, flat at 16:00 (kept so the loop's controls run unchanged).
- height_pct = the range's height, % of price. age_min = minutes from the leg's end to the fill. hold_min = minutes in trade A.
- control (ctrl = 1): the mirrored trade (same fill, opposite side, same stop distance and R target).
"""
from __future__ import annotations

import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import events as E  # noqa: E402

OUT = E.OUT.parent / "oter"
LEVELS = {"f382": 0.382, "f500": 0.5, "f618": 0.618, "f705": 0.705, "f786": 0.786}
MIN_LEG = 0.0010
# minutes since 18:00: (range window), (entry window)
INTRA = {"on": ((0, 870), (870, 1080)), "am": ((930, 1050), (1140, 1291)),
         "as": ((60, 360), (480, 660)), "lo": ((480, 660), (780, 960))}
COLS = ["zid", "ctrl", "type", "tf", "dir", "ts", "date", "mod", "top", "bottom", "entry", "height_pct", "age_min", "pre",
        "risk_a_pct", "r_a", "exit_a", "bars_a", "cost_a", "r_b", "exit_b", "bars_b", "cost_b", "f30", "f60", "f120",
        "rr_a", "hold_min"]


def sim_gap(o, h, l, c, e: int, end: int, entry: float, stop: float, d: int, rr: float):
    """Like events.simulate, but a bar after the entry bar that opens beyond the stop is filled at its open."""
    risk = (entry - stop) * d
    tgt = entry + d * rr * risk
    if d > 0:
        s_hit, t_hit = l[e:end + 1] <= stop, h[e:end + 1] >= tgt
    else:
        s_hit, t_hit = h[e:end + 1] >= stop, l[e:end + 1] <= tgt
    t_hit[0] = False
    si = int(np.argmax(s_hit)) if s_hit.any() else -1
    ti = int(np.argmax(t_hit)) if t_hit.any() else -1
    if si >= 0 and (ti < 0 or si <= ti):
        fill = stop
        if si > 0 and (o[e + si] - stop) * d < 0:
            fill = o[e + si]
        return (fill - entry) * d / risk, -1, si
    if ti >= 0:
        return rr, 1, ti
    return (c[end] - entry) * d / risk, 0, end - e


def build(sym: str) -> pd.DataFrame:
    t0 = time.time()
    df1 = E.load(sym)
    idx = df1.index
    o, h, l, c = (df1[k].to_numpy(float) for k in ("open", "high", "low", "close"))
    n1 = len(idx)
    mod = (idx.hour * 60 + idx.minute).to_numpy()
    sm = (mod - 1080) % 1440                                   # minutes since 18:00
    cal = idx.tz_localize(None).normalize().values.astype("datetime64[D]")
    td = E.trade_date(idx)
    flat_of_day = pd.Series(np.where(mod <= E.T_FLAT, np.arange(n1), -1)).groupby(cal).transform("max").to_numpy()
    elig = (mod >= E.T_OPEN) & (mod <= E.T_LAST)
    tick, rt_cost = E.TICK[sym], 2 * E.SIDE_USD / E.PT_USD[sym]
    days, d_start = np.unique(td, return_index=True)
    d_end = np.r_[d_start[1:], n1]
    wk = (days - ((days.astype("datetime64[D]").view("int64") - 4) % 7).astype("timedelta64[D]"))     # Monday of each trading date
    weeks, w_first = np.unique(wk, return_index=True)
    w_last = np.r_[w_first[1:], len(days)] - 1
    rows, zid = [], 0

    def at(di: int, minute: int) -> int:
        """First 1m bar of trading date di at or after `minute` (minutes since 18:00)."""
        a, b = d_start[di], d_end[di]
        return int(a + np.searchsorted(sm[a:b], minute))

    def one(tf, a, b, s, s_end, mask, end_fn, swing):
        """Range from bars [a, b); entries from bar s up to s_end (exclusive), on bars where mask holds."""
        nonlocal zid
        if b - a < 30 or s >= s_end:
            zid += len(LEVELS)
            return
        ih, il = a + int(np.argmax(h[a:b])), a + int(np.argmin(l[a:b]))
        hi, lo = h[ih], l[il]
        if ih == il or (hi - lo) < MIN_LEG * hi:
            zid += len(LEVELS)
            return
        d = 1 if ih > il else -1
        org, ext, ix = (lo, hi, ih) if d > 0 else (hi, lo, il)
        height = hi - lo
        adv = l[ix + 1:s_end] if d > 0 else -h[ix + 1:s_end]
        fav = h[ix + 1:s_end] if d > 0 else -l[ix + 1:s_end]
        beyond = np.flatnonzero(fav > d * ext)
        c0 = int(beyond[0]) if len(beyond) else len(fav)
        stop = org - d * tick
        for typ, frac in LEVELS.items():
            zid += 1
            level = ext - d * frac * height
            hit = np.flatnonzero(adv[:c0 + 1] <= d * level)
            if not len(hit) or hit[0] >= c0:
                continue
            e = ix + 1 + int(hit[0])
            fl = int(flat_of_day[e])
            if e < s or not mask[e] or not elig[e] or fl <= e:
                continue
            risk_a = (level - stop) * d
            rr = (ext - level) * d / risk_a
            end_a = max(end_fn(e), fl) if swing else fl
            risk_b = E.FIX_PCT * level
            for ctrl, dd in ((0, d), (1, -d)):
                if swing:
                    r_a, x_a, n_a = sim_gap(o, h, l, c, e, end_a, level, level - dd * risk_a, dd, rr)
                else:
                    r_a, x_a, n_a = E.simulate(h, l, c, e, end_a, level, level - dd * risk_a, dd, rr=rr)
                r_b, x_b, n_b = E.simulate(h, l, c, e, fl, level, level - dd * risk_b, dd)
                f = [(c[min(e + m, fl)] - level) * dd / level * 100 for m in (30, 60, 120)]
                rows.append((zid, ctrl, typ, tf, dd, idx[e], td[e], int(mod[e]), hi, lo, level, height / level * 100, e - ix,
                             False, risk_a / level * 100, r_a, x_a, n_a, rt_cost / risk_a, r_b, x_b, n_b, rt_cost / risk_b,
                             *f, rr, n_a))

    everywhere = np.ones(n1, bool)
    for di in range(1, len(days)):
        for tf, ((r0, r1), (e0, e1)) in INTRA.items():
            one(tf, at(di, r0), at(di, r1), at(di, e0), at(di, e1), everywhere, None, False)
        one("pd", d_start[di - 1], at(di - 1, 1320), at(di, 480), at(di, 1291), everywhere, None, False)
    for wi in range(1, len(weeks)):
        a, b = d_start[w_first[wi - 1]], d_end[w_last[wi - 1]]
        s, s_end = d_start[w_first[wi]], d_end[w_last[wi]]
        last_flat = int(flat_of_day[min(at(w_last[wi], 1319), n1 - 1)])
        one("pw", a, b, s, s_end, everywhere, lambda e, lf=last_flat: lf, True)
    ev = pd.DataFrame(rows, columns=COLS)
    ev.insert(0, "sym", sym)
    ev["date"] = pd.to_datetime(ev["date"])
    ev["session"] = pd.cut(ev["mod"], [0, 300, 570, 720, 810, 2000], right=False, labels=["london", "pre", "am", "lunch", "pm"]).astype(str)
    print(f"{sym}: {len(ev)} rows, {time.time() - t0:.0f}s", flush=True)
    return ev


if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    for s in (sys.argv[1:] or ["ES", "NQ", "YM"]):
        build(s).to_parquet(OUT / f"events_{s}.parquet")
