"""Improvement loop: "an old daily low / high was taken, trade back to the other side of that day's range" (cycle 14, D29).
Cycle 13 showed the previous day is not special (its placebo, the day before, did as well), so this is the general event.

    python3 runs/loop/drange.py           # under a minute a market

Situation (long; short mirrored): since the 18:00 session start price has traded below the low of the day k sessions
back (k = 1 to 5, type 'd1' to 'd5'), the session opened above that low, and that day's high is 0.5 to 6 R above the entry
(R = 0.20% of price). Entry: the open of the first half-hour bar (02:00 to 15:30 New York) at which this holds, once a
day per type and side. `first_any` = 1 on the earliest of the d1..d5 entries of that day and side (lowest k on a tie):
the once-a-day version of the pooled event.
- type 'rnd' (placebo that should NOT work): the same rule with a made-up level. The low / high are placed at the
  distances from today's session open that the previous day's low / high had from the open on another, randomly drawn
  day. Same spread of distances and ranges, but no real daily level.
Trades: r_l stop 0.20%, target the other side of that range, flat 16:00. r_b stop 0.20%, 2R. rr_l = the target in R.
- control (ctrl = 1): the mirrored trade (same entry, opposite direction, same stop distance and R target).
"""
from __future__ import annotations

import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import events as E  # noqa: E402
from pdrange import COLS, RR_MAX, RR_MIN  # noqa: E402

OUT = E.OUT.parent / "drange"


def build(sym: str, seed: int = 7) -> pd.DataFrame:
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
    nd = len(days)
    dh = np.array([h[starts[j]:ends[j]].max() for j in range(nd)])
    dl = np.array([l[starts[j]:ends[j]].min() for j in range(nd)])
    dop = o[starts]
    rng = np.random.default_rng(seed)
    rows, zid = [], 0
    for j in range(6, nd):
        a, b = int(starts[j]), int(ends[j])
        q = int(rng.integers(6, nd))
        sets = [(f"d{k}", dl[j - k], dh[j - k]) for k in range(1, 6)]
        sets.append(("rnd", dop[j] * dl[q - 1] / dop[q], dop[j] * dh[q - 1] / dop[q]))
        chk = [e for e in range(a, b) if mod[e] % 30 == 0 and E.T_OPEN <= mod[e] <= E.T_LAST]
        for typ, lo_lv, hi_lv in sets:
            for d, level, target in ((1, lo_lv, hi_lv), (-1, hi_lv, lo_lv)):
                thru = (l[a:b] < level) if d > 0 else (h[a:b] > level)
                if not thru.any() or (o[a] - level) * d <= 0:
                    continue
                s = a + int(np.argmax(thru))
                for e in chk:
                    if e <= s:
                        continue
                    entry = o[e]
                    risk = E.FIX_PCT * entry
                    rr = (target - entry) * d / risk
                    fl = int(flat_of_day[e])
                    if not (RR_MIN <= rr <= RR_MAX) or fl <= e:
                        continue
                    zid += 1
                    ext = l[s:e].min() if d > 0 else h[s:e].max()
                    for ctrl, dd in ((0, d), (1, -d)):
                        stop = entry - dd * risk
                        r_l = E.simulate(h, l, c, e, fl, entry, stop, dd, rr=rr)[0]
                        r_b, x_b, n_b = E.simulate(h, l, c, e, fl, entry, stop, dd)
                        f = [(c[min(e + m, fl)] - entry) * dd / entry * 100 for m in (30, 60, 120)]
                        rows.append((zid, ctrl, typ, "dr", dd, idx[e], td[e], int(mod[e]), level, level, entry,
                                     abs(level - ext) / entry * 100, e - s, False, np.nan, np.nan, np.nan, np.nan, np.nan,
                                     r_b, x_b, n_b, rt_cost / risk, *f, r_l, rr, 1))
                    break
    ev = pd.DataFrame(rows, columns=COLS)
    ev.insert(0, "sym", sym)
    ev["date"] = pd.to_datetime(ev["date"])
    ev["session"] = pd.cut(ev["mod"], [0, 300, 570, 720, 810, 2000], right=False, labels=["london", "pre", "am", "lunch", "pm"]).astype(str)
    real = ev[ev["type"] != "rnd"]
    side = np.where(real["ctrl"] == 0, real["dir"], -real["dir"])                     # the real trade's side, for both rows
    order = real.assign(side=side).sort_values(["date", "side", "ctrl", "ts", "type"])
    ev["first_any"] = 0
    ev.loc[order.groupby(["date", "side", "ctrl"]).head(1).index, "first_any"] = 1
    d4 = ev[(ev["date"] >= "2019-01-01") & (ev["date"] <= "2022-12-31") & (ev["ctrl"] == 0)]
    print(f"{sym}: {len(ev)} rows in {time.time() - t0:.0f}s; 2019-22 real:", d4.groupby("type").size().to_dict(),
          "first_any:", int(d4["first_any"].sum()), flush=True)
    return ev


if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    for s in (sys.argv[1:] or ["ES", "NQ", "YM"]):
        build(s).to_parquet(OUT / f"events_{s}.parquet")
