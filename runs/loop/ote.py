"""Improvement loop: the OTE retracement entry (cycle 17, D34; Mase 2026-12-02 23:50 UTC: "entries in the ideal
retracement areas", "the 61.8% and 78.6% fib retracement is a very important entry model", and a swing-trade version).
Limit entries at fixed retracements of an impulse leg, on four timeframes. The 15m and 60m legs are day trades (flat
16:00); the 240m and daily legs are SWING trades held across days. One row per leg and retracement level that fills.
Same columns as events.py (tf = the leg's timeframe, type = the level), plus `rr_a` and `hold_min`.
Written to .../loop/ote/events_{SYM}.parquet; `enrich.py --folder .../loop/ote` adds the context columns.

    python3 runs/loop/ote.py              # a few minutes a market

Definitions (models digest 1.8 OTE [CC]; where ICT leaves judgment it is "our interpretation"):
- swing high: a candle whose high is above the high of the candle on each side (3-bar swing); known when the candle
  after it closes (ICT: the leg is confirmed once a later candle trades lower). Swing low likewise.
- bullish leg: a swing high that is HIGHER than the swing high before it (the impulse broke the old high). The leg runs
  from the lowest low between those two swing highs up to the new high. Bearish legs mirrored. Legs under 0.10% of
  price are dropped.
- levels (type): f382, f500 (placebos: ICT says never at 50%, 62% is the minimum), f618, f705 (sweet spot), f786.
  The level is that fraction of the leg back from its end (a long buys in the leg's discount, a short sells in its
  premium).
- entry: a limit at the level, filled by the first 1m bar that trades to it after the leg is known, 02:00-15:30 New York.
  No trade if price is already through the level when the leg becomes known, if the leg's end is exceeded first (or in
  the same bar), or if the leg is older than its life (15m: 1 trading day, 60m: 3, 240m: 10, daily: 30).
- trade A (r_a), ICT's trade: stop one tick beyond the leg's origin, target the leg's end (the old short-term high /
  low), so the reward in R (`rr_a`) is fixed by the level: about 0.6 / 1.0 / 1.6 / 2.4 / 3.7.
  15m and 60m: flat at 16:00 of the entry day. 240m and daily: held across days, out at the close after 10 / 30
  trading days if neither is hit. Stops are filled at the stop price (a gap through it is not modelled) and no
  overnight financing or roll cost is charged: both flatter the swing rows a little.
- trade B (r_b): stop 0.20% away, 2R, flat at 16:00 (kept so the loop's controls run unchanged).
- height_pct = the leg's height, % of price. age_min = minutes from the leg being known to the fill.
  hold_min = minutes in trade A.
- control (ctrl = 1): the mirrored trade (same fill, opposite side, same stop distance and R target).
Swing rows overlap in time, so clustering by entry day understates their uncertainty: read their t-stats as upper bounds.
"""
from __future__ import annotations

import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import events as E  # noqa: E402

OUT = E.OUT.parent / "ote"
DAY = 1380
TFS = {"15m": (15, DAY, 0), "60m": (60, 3 * DAY, 0), "240m": (240, 10 * DAY, 10 * DAY), "D": (1380, 30 * DAY, 30 * DAY)}  # minutes, life, hold (0 = flat 16:00)
LEVELS = {"f382": 0.382, "f500": 0.5, "f618": 0.618, "f705": 0.705, "f786": 0.786}
MIN_LEG = 0.0010
COLS = ["zid", "ctrl", "type", "tf", "dir", "ts", "date", "mod", "top", "bottom", "entry", "height_pct", "age_min", "pre",
        "risk_a_pct", "r_a", "exit_a", "bars_a", "cost_a", "r_b", "exit_b", "bars_b", "cost_b", "f30", "f60", "f120",
        "rr_a", "hold_min"]


def legs(hb: np.ndarray, lb: np.ndarray):
    """(index of the candle after the leg's end, direction, origin, end) for every leg, in time order."""
    out = []
    n = len(hb)
    j = np.arange(1, n - 1)
    sh = j[(hb[1:-1] > hb[:-2]) & (hb[1:-1] > hb[2:])]
    sl = j[(lb[1:-1] < lb[:-2]) & (lb[1:-1] < lb[2:])]
    for p, q in zip(sh[:-1], sh[1:]):
        if hb[q] > hb[p]:
            out.append((q + 1, 1, lb[p + 1:q + 1].min(), hb[q]))
    for p, q in zip(sl[:-1], sl[1:]):
        if lb[q] < lb[p]:
            out.append((q + 1, -1, hb[p + 1:q + 1].max(), lb[q]))
    return sorted(out)


def build(sym: str) -> pd.DataFrame:
    t0 = time.time()
    df1 = E.load(sym)
    idx = df1.index
    o, h, l, c = (df1[k].to_numpy(float) for k in ("open", "high", "low", "close"))
    n1 = len(idx)
    mod = (idx.hour * 60 + idx.minute).to_numpy()
    cal = idx.tz_localize(None).normalize().values.astype("datetime64[D]")
    td = E.trade_date(idx)
    flat_of_day = pd.Series(np.where(mod <= E.T_FLAT, np.arange(n1), -1)).groupby(cal).transform("max").to_numpy()
    tick, rt_cost = E.TICK[sym], 2 * E.SIDE_USD / E.PT_USD[sym]
    rows, zid = [], 0
    for tf, (minutes, life, hold) in TFS.items():
        b = E.bars(df1, minutes)
        hb, lb = b["high"].to_numpy(float), b["low"].to_numpy(float)
        known = idx.searchsorted(pd.DatetimeIndex(b["end"]))          # first 1m bar at or after each candle's close
        for q1, d, org, ext in legs(hb, lb):
            k0 = int(known[q1])
            height = (ext - org) * d
            if k0 >= n1 - 2 or height < MIN_LEG * ext:
                continue
            k1 = min(k0 + life, n1)
            adv = l[k0:k1] if d > 0 else -h[k0:k1]                    # fills when adv <= d * level
            fav = h[k0:k1] if d > 0 else -l[k0:k1]
            beyond = np.flatnonzero(fav > d * ext)
            c0 = int(beyond[0]) if len(beyond) else len(fav)
            stop = org - d * tick
            for typ, frac in LEVELS.items():
                zid += 1
                level = ext - d * frac * height
                if d * o[k0] <= d * level:
                    continue
                hit = np.flatnonzero(adv[:c0 + 1] <= d * level)
                if not len(hit) or hit[0] >= c0:
                    continue
                e = k0 + int(hit[0])
                fl = int(flat_of_day[e])
                if not (E.T_OPEN <= mod[e] <= E.T_LAST) or fl <= e:
                    continue
                risk_a = (level - stop) * d
                rr = (ext - level) * d / risk_a
                end_a = fl if hold == 0 else min(e + hold, n1 - 1)
                risk_b = E.FIX_PCT * level
                for ctrl, dd in ((0, d), (1, -d)):
                    r_a, x_a, n_a = E.simulate(h, l, c, e, end_a, level, level - dd * risk_a, dd, rr=rr)
                    r_b, x_b, n_b = E.simulate(h, l, c, e, fl, level, level - dd * risk_b, dd)
                    f = [(c[min(e + m, fl)] - level) * dd / level * 100 for m in (30, 60, 120)]
                    rows.append((zid, ctrl, typ, tf, dd, idx[e], td[e], int(mod[e]), max(org, ext), min(org, ext), level,
                                 height / level * 100, e - k0, False, risk_a / level * 100, r_a, x_a, n_a, rt_cost / risk_a,
                                 r_b, x_b, n_b, rt_cost / risk_b, *f, rr, n_a))
        print(f"{sym} {tf}: {len(rows)} rows so far, {time.time() - t0:.0f}s", flush=True)
    ev = pd.DataFrame(rows, columns=COLS)
    ev.insert(0, "sym", sym)
    ev["date"] = pd.to_datetime(ev["date"])
    ev["session"] = pd.cut(ev["mod"], [0, 300, 570, 720, 810, 2000], right=False, labels=["london", "pre", "am", "lunch", "pm"]).astype(str)
    return ev


if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    for s in (sys.argv[1:] or ["ES", "NQ", "YM"]):
        build(s).to_parquet(OUT / f"events_{s}.parquet")
