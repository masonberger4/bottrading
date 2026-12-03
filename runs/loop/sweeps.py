"""Improvement loop: the liquidity sweep as its own event (stage 2 note, cycles 2 to 5: "it is the sweep, not the array").

One row for the FIRST sweep-and-reclaim of each old low / high per session, per market, with the same plain trade and
columns as events.py so gates.py and cycle.py work unchanged (tf = 'sweep'). Written to .../loop/sweeps/events_{SYM}.parquet;
`enrich.py --folder .../loop/sweeps` adds the context columns; a batch with "sweep" in load_tf loads them.

    python3 runs/loop/sweeps.py            # all three markets, about a minute each

Definitions (all "our interpretation"):
- levels: previous day's low / high (sw_pd, known at the 18:00 session start), previous week's (sw_pw, first sweep of the
  week only), the overnight 18:00-09:30 range (sw_on, sweeps from 09:30), the 20:00-00:00 Asia range (sw_asia, from 00:00).
- the level must be on the far side of price when it becomes known (a low below price, a high above it).
- sweep: the first 1m bar that trades through the level. reclaim: the first 1m bar from the sweep bar on that CLOSES back
  inside. Entry: the open of the next bar, towards the inside (long after a swept low), 02:00-15:30 only.
- trade A: stop one tick beyond the sweep's extreme, 2R, flat at 16:00. trade B: stop 0.20% away, 2R, flat at 16:00.
- height_pct = how far the sweep went beyond the level (% of price); age_min = minutes from the sweep to the reclaim.
- control (ctrl = 1): the same procedure on a random level, the real one moved by 0.1 to 0.5 of the previous day's range,
  kept on the far side of price. It answers "is it this level, or any level price dips through and comes back from?".
"""
from __future__ import annotations

import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import events as E  # noqa: E402

OUT = E.OUT.parent / "sweeps"
COLS = ["zid", "ctrl", "type", "tf", "dir", "ts", "date", "mod", "top", "bottom", "entry", "height_pct", "age_min", "pre",
        "risk_a_pct", "r_a", "exit_a", "bars_a", "cost_a", "r_b", "exit_b", "bars_b", "cost_b", "f30", "f60", "f120"]


def one(o, h, l, c, mod, flat_of_day, k0: int, end: int, level: float, d: int, tick: float, rt_cost: float):
    """The first sweep-and-reclaim of `level` in bars [k0, end). d = +1 for a low (long after), -1 for a high. None if no trade."""
    if k0 >= end or (o[k0] - level) * d <= 0:
        return None
    thru = (l[k0:end] < level) if d > 0 else (h[k0:end] > level)
    if not thru.any():
        return None
    s = k0 + int(np.argmax(thru))
    back = (c[s:end] > level) if d > 0 else (c[s:end] < level)
    if not back.any():
        return None
    r = s + int(np.argmax(back))
    e = r + 1
    if e >= len(o) or e >= end or not (E.T_OPEN <= mod[e] <= E.T_LAST):
        return None
    fl = int(flat_of_day[e])
    if fl <= e:
        return None
    entry = o[e]
    ext = l[s:e].min() if d > 0 else h[s:e].max()
    stop_a = ext - d * tick
    risk_a = (entry - stop_a) * d
    r_a = x_a = n_a = cost_a = np.nan
    if risk_a > 0:
        r_a, x_a, n_a = E.simulate(h, l, c, e, fl, entry, stop_a, d)
        cost_a = rt_cost / risk_a
    risk_b = E.FIX_PCT * entry
    r_b, x_b, n_b = E.simulate(h, l, c, e, fl, entry, entry - d * risk_b, d)
    f = [(c[min(e + m, fl)] - entry) * d / entry * 100 for m in (30, 60, 120)]
    return (e, entry, abs(level - ext) / entry * 100, r - s, risk_a / entry * 100 if risk_a > 0 else np.nan, r_a, x_a, n_a, cost_a,
            r_b, x_b, n_b, rt_cost / risk_b, *f)


def build(sym: str, seed: int = 7) -> pd.DataFrame:
    t0 = time.time()
    df1 = E.load(sym)
    idx = df1.index
    o, h, l, c = (df1[k].to_numpy(float) for k in ("open", "high", "low", "close"))
    mod = (idx.hour * 60 + idx.minute).to_numpy()
    cal = idx.tz_localize(None).normalize().values.astype("datetime64[D]")
    td = E.trade_date(idx)
    pos = np.arange(len(idx))
    flat_of_day = pd.Series(np.where(mod <= E.T_FLAT, pos, -1)).groupby(cal).transform("max").to_numpy()
    tick, rt_cost = E.TICK[sym], 2 * E.SIDE_USD / E.PT_USD[sym]
    rng = np.random.default_rng(seed)
    days, starts = np.unique(td, return_index=True)
    ends = np.append(starts[1:], len(idx))
    wk = pd.DatetimeIndex(days).to_period("W-FRI")
    rows, zid, week_done = [], 0, set()
    for j in range(1, len(days)):
        a, b = int(starts[j]), int(ends[j])
        pa, pb = int(starts[j - 1]), int(ends[j - 1])
        pdh, pdl = h[pa:pb].max(), l[pa:pb].min()
        span = max(pdh - pdl, 10 * tick)
        m = mod[a:b]
        levels = [("sw_pd", a, pdl, 1), ("sw_pd", a, pdh, -1)]
        k930 = a + int(np.argmax((m >= 570) & (m < 1080))) if ((m >= 570) & (m < 1080)).any() else None
        if k930 is not None and k930 > a:
            levels += [("sw_on", k930, l[a:k930].min(), 1), ("sw_on", k930, h[a:k930].max(), -1)]
        k0000 = a + int(np.argmax(m < 1080)) if (m < 1080).any() else None
        asia = np.flatnonzero(m >= 1200)
        if k0000 is not None and len(asia):
            levels += [("sw_asia", k0000, l[a + asia[0]:a + asia[-1] + 1].min(), 1), ("sw_asia", k0000, h[a + asia[0]:a + asia[-1] + 1].max(), -1)]
        prev = np.flatnonzero(wk[:j] == wk[j] - 1)
        if len(prev):
            wa, wb = int(starts[prev[0]]), int(ends[prev[-1]])
            levels += [("sw_pw", a, l[wa:wb].min(), 1), ("sw_pw", a, h[wa:wb].max(), -1)]
        for typ, k0, level, d in levels:
            zid += 1
            shift = span * rng.uniform(0.1, 0.5) * rng.choice((-1.0, 1.0))
            for ctrl in (0, 1):
                lv = level
                if ctrl:
                    lv = level + shift
                    if (o[k0] - lv) * d <= 0:
                        lv = level - shift
                key = (typ, d, ctrl, str(wk[j]))
                if typ == "sw_pw" and key in week_done:
                    continue
                res = one(o, h, l, c, mod, flat_of_day, k0, b, lv, d, tick, rt_cost)
                if res is None:
                    continue
                if typ == "sw_pw":
                    week_done.add(key)
                e, entry, depth, age, *rest = res
                rows.append((zid, ctrl, typ, "sweep", d, idx[e], td[e], int(mod[e]), lv, lv, entry, depth, age, False, *rest))
    ev = pd.DataFrame(rows, columns=COLS)
    ev.insert(0, "sym", sym)
    ev["date"] = pd.to_datetime(ev["date"])
    ev["session"] = pd.cut(ev["mod"], [0, 300, 570, 720, 810, 2000], right=False, labels=["london", "pre", "am", "lunch", "pm"]).astype(str)
    print(f"{sym}: {len(ev)} sweep rows in {time.time() - t0:.0f}s", flush=True)
    return ev


if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    for s in (sys.argv[1:] or ["ES", "NQ", "YM"]):
        build(s).to_parquet(OUT / f"events_{s}.parquet")
