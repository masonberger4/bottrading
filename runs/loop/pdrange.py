"""Improvement loop: "the previous day's low / high was taken, trade back to the other side" as its own event
(cycle 13, design log D28). H0188 showed the array is not what earns it, so no array is used here.

    python3 runs/loop/pdrange.py          # about a minute a market

Situation (long; short mirrored): since the 18:00 session start price has traded below the previous day's low, and the
previous day's high is 0.5 to 6 R above the entry (R = 0.20% of price). Entries 02:00-15:30 New York.
- chk: the open of every half-hour bar (02:00, 02:30, ... 15:30) at which the situation holds. `first` = 1 for the first
  one of the day and side (the version that can be traded once a day).
- pb:  a pullback. After the sweep, once price has come at least 0.20% off the sweep's extreme, a limit at the halfway
  point between that extreme and the high since it; the first fill of the day and side that fits the situation.
- chk_pl / pb_pl: the placebo. The same rules with the low / high of the day BEFORE the previous day as the level taken
  and as the target. It asks whether the previous day's extremes matter or any old far level does.
Trades: r_l stop 0.20%, target the other side of that day's range, flat 16:00. r_b stop 0.20%, 2R, flat 16:00.
rr_l = the target in R. height_pct = how far the sweep went beyond the level; age_min = minutes since the sweep began.
- control (ctrl = 1): the mirrored trade. Same entry, opposite direction, same stop distance, target the same R away.
"""
from __future__ import annotations

import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import events as E  # noqa: E402

OUT = E.OUT.parent / "pdrange"
RR_MIN, RR_MAX, LEG = 0.5, 6.0, 0.0020
COLS = ["zid", "ctrl", "type", "tf", "dir", "ts", "date", "mod", "top", "bottom", "entry", "height_pct", "age_min", "pre",
        "risk_a_pct", "r_a", "exit_a", "bars_a", "cost_a", "r_b", "exit_b", "bars_b", "cost_b", "f30", "f60", "f120",
        "r_l", "rr_l", "first"]


def build(sym: str) -> pd.DataFrame:
    t0 = time.time()
    df1 = E.load(sym)
    idx = df1.index
    o, h, l, c = (df1[k].to_numpy(float) for k in ("open", "high", "low", "close"))
    mod = (idx.hour * 60 + idx.minute).to_numpy()
    cal = idx.tz_localize(None).normalize().values.astype("datetime64[D]")
    td = E.trade_date(idx)
    n1 = len(idx)
    flat_of_day = pd.Series(np.where(mod <= E.T_FLAT, np.arange(n1), -1)).groupby(cal).transform("max").to_numpy()
    rt_cost = 2 * E.SIDE_USD / E.PT_USD[sym]
    days, starts = np.unique(td, return_index=True)
    ends = np.append(starts[1:], n1)
    rows, zid = [], 0

    def emit(typ, e, d, entry, level, target, s, first):
        nonlocal zid
        risk = E.FIX_PCT * entry
        rr = (target - entry) * d / risk
        fl = int(flat_of_day[e])
        if not (RR_MIN <= rr <= RR_MAX) or fl <= e or not (E.T_OPEN <= mod[e] <= E.T_LAST):
            return False
        zid += 1
        ext = l[s:e].min() if d > 0 else h[s:e].max()
        for ctrl, dd in ((0, d), (1, -d)):
            stop = entry - dd * risk
            r_l = E.simulate(h, l, c, e, fl, entry, stop, dd, rr=rr)[0]
            r_b, x_b, n_b = E.simulate(h, l, c, e, fl, entry, stop, dd)
            f = [(c[min(e + m, fl)] - entry) * dd / entry * 100 for m in (30, 60, 120)]
            rows.append((zid, ctrl, typ, "pdr", dd, idx[e], td[e], int(mod[e]), level, level, entry, abs(level - ext) / entry * 100,
                         e - s, False, np.nan, np.nan, np.nan, np.nan, np.nan, r_b, x_b, n_b, rt_cost / risk, *f, r_l, rr, first))
        return True

    for j in range(2, len(days)):
        a, b = int(starts[j]), int(ends[j])
        for tag, p in (("", j - 1), ("_pl", j - 2)):
            pa, pb_ = int(starts[p]), int(ends[p])
            hi_lv, lo_lv = h[pa:pb_].max(), l[pa:pb_].min()
            for d, level, target in ((1, lo_lv, hi_lv), (-1, hi_lv, lo_lv)):
                thru = (l[a:b] < level) if d > 0 else (h[a:b] > level)
                if not thru.any() or (o[a] - level) * d <= 0:
                    continue
                s = a + int(np.argmax(thru))
                first = 1
                for e in range(s + 1, b):                       # half-hour checkpoints after the sweep
                    if mod[e] % 30 == 0 and E.T_OPEN <= mod[e] <= E.T_LAST:
                        if emit("chk" + tag, e, d, o[e], level, target, s, first):
                            first = 0
                ext, ext_k, run = (l[s], s, h[s]) if d > 0 else (h[s], s, l[s])
                for k in range(s + 1, b):                       # pullback to halfway of the leg off the sweep's extreme
                    mid = (ext + run) / 2
                    if abs(run - ext) >= LEG * ext and ((l[k] <= mid) if d > 0 else (h[k] >= mid)):
                        entry = min(mid, o[k]) if d > 0 else max(mid, o[k])
                        if emit("pb" + tag, k, d, entry, level, target, s, 1):
                            break
                    if (l[k] < ext) if d > 0 else (h[k] > ext):
                        ext, ext_k, run = (l[k], k, h[k]) if d > 0 else (h[k], k, l[k])
                    else:
                        run = max(run, h[k]) if d > 0 else min(run, l[k])
    ev = pd.DataFrame(rows, columns=COLS)
    ev.insert(0, "sym", sym)
    ev["date"] = pd.to_datetime(ev["date"])
    ev["session"] = pd.cut(ev["mod"], [0, 300, 570, 720, 810, 2000], right=False, labels=["london", "pre", "am", "lunch", "pm"]).astype(str)
    d4 = ev[(ev["date"] >= "2019-01-01") & (ev["date"] <= "2022-12-31") & (ev["ctrl"] == 0)]
    print(f"{sym}: {len(ev)} rows in {time.time() - t0:.0f}s; 2019-22 real:", d4.groupby("type").size().to_dict(),
          "first chk:", int((d4["first"].eq(1) & d4["type"].eq("chk")).sum()), flush=True)
    return ev


if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    for s in (sys.argv[1:] or ["ES", "NQ", "YM"]):
        build(s).to_parquet(OUT / f"events_{s}.parquet")
