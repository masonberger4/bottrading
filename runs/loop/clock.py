"""Improvement loop: clock events (cycle 10). The array, sweep and shift tables all start from a price pattern; these
start from the TIME OF DAY, with the direction set by a plain rule on what price did before it. One row per day, market
and type. Same columns as events.py so gates.py and cycle.py work unchanged (tf = 'clock'), plus more exits.
Written to .../loop/clock/events_{SYM}.parquet; `enrich.py --folder .../loop/clock` adds the context columns.

    python3 runs/loop/clock.py            # all three markets, under a minute each

Types (New York time; all "our interpretation" of what ICT describes; entry = the open of the 1m bar at the time given):
- judas_ny:  10:00, AGAINST the 09:30-10:00 move (the opening move is the false one). Stop window 09:30-10:00.
- judas_ldn: 03:00, against the 02:00-03:00 move (London open Judas). Stop window 02:00-03:00.
- amd:       09:30, long below the midnight open, short above it (accumulation, manipulation, distribution). Stop window 00:00-09:30.
- ldn_fade:  09:30, against the 02:00-09:30 move (New York reversal of London). Stop window 02:00-09:30.
- orb:       the first 1m close outside the 09:30-10:00 range, from 10:00 to 12:00, entered WITH the break at the next
             open. Stop window = the opening range (stop at its other side).
- pm_cont:   13:30, WITH the 09:30-12:00 move (afternoon continuation after lunch). Stop window 12:00-13:30.
- last_hour: 15:00, with the move since 09:30. Stop window 14:00-15:00.
Trades: r_a stop one tick beyond the stop window's low (long) / high (short), 2R, flat 16:00. r_b stop 0.20% away, 2R,
flat 16:00. r_c stop 0.20%, 1R. r_d stop 0.20%, no target, flat after 60 minutes. r_n stop 0.20%, 2R, flat at 12:00
(entries from 12:00 on: same as r_b). r_c / r_d / r_n have r_b's risk and are charged cost_b.
- height_pct = the size of the move (or opening range) that set the direction, % of price. age_min = 0.
- control (ctrl = 1): the same entry minute and trade, direction by coin flip. It answers "is it the rule's direction,
  or just being in the market at that time of day?".
"""
from __future__ import annotations

import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import events as E  # noqa: E402

OUT = E.OUT.parent / "clock"
COLS = ["zid", "ctrl", "type", "tf", "dir", "ts", "date", "mod", "top", "bottom", "entry", "height_pct", "age_min", "pre",
        "risk_a_pct", "r_a", "exit_a", "bars_a", "cost_a", "r_b", "exit_b", "bars_b", "cost_b", "f30", "f60", "f120",
        "r_c", "r_d", "r_n"]


def build(sym: str, seed: int = 7) -> pd.DataFrame:
    t0 = time.time()
    df1 = E.load(sym)
    idx = df1.index
    o, h, l, c = (df1[k].to_numpy(float) for k in ("open", "high", "low", "close"))
    n1 = len(idx)
    mod = (idx.hour * 60 + idx.minute).to_numpy()
    cal = idx.tz_localize(None).normalize().values.astype("datetime64[D]")
    day_i = cal.astype("int64")
    key = day_i * 1440 + mod
    assert (np.diff(key) > 0).all(), "1m bars are not in time order"
    td = E.trade_date(idx)
    flat_of_day = pd.Series(np.where(mod <= E.T_FLAT, np.arange(n1), -1)).groupby(cal).transform("max").to_numpy()
    tick, rt_cost = E.TICK[sym], 2 * E.SIDE_USD / E.PT_USD[sym]
    rng = np.random.default_rng(seed)

    def at(day: int, m: int) -> int:
        k = int(np.searchsorted(key, day * 1440 + m))
        return k if k < n1 and key[k] == day * 1440 + m else -1

    rows, zid = [], 0
    for day in np.unique(day_i):
        k = {m: at(day, m) for m in (0, 120, 180, 570, 600, 720, 810, 840, 900)}
        ev = []                                                   # (type, entry bar, direction, stop window start, move)
        if min(k[570], k[600]) >= 0:
            ev.append(("judas_ny", k[600], -np.sign(c[k[600] - 1] - o[k[570]]), k[570], abs(c[k[600] - 1] - o[k[570]])))
            hi, lo = h[k[570]:k[600]].max(), l[k[570]:k[600]].min()
            if k[720] > k[600]:
                out = np.flatnonzero((c[k[600]:k[720]] > hi) | (c[k[600]:k[720]] < lo))
                if len(out) and k[600] + out[0] + 1 < k[720]:
                    b = k[600] + int(out[0])
                    ev.append(("orb", b + 1, 1.0 if c[b] > hi else -1.0, k[570], hi - lo))
        if min(k[120], k[180]) >= 0:
            ev.append(("judas_ldn", k[180], -np.sign(c[k[180] - 1] - o[k[120]]), k[120], abs(c[k[180] - 1] - o[k[120]])))
        if min(k[0], k[570]) >= 0:
            ev.append(("amd", k[570], -np.sign(o[k[570]] - o[k[0]]), k[0], abs(o[k[570]] - o[k[0]])))
        if min(k[120], k[570]) >= 0:
            ev.append(("ldn_fade", k[570], -np.sign(o[k[570]] - o[k[120]]), k[120], abs(o[k[570]] - o[k[120]])))
        if min(k[570], k[720], k[810]) >= 0:
            ev.append(("pm_cont", k[810], np.sign(o[k[720]] - o[k[570]]), k[720], abs(o[k[720]] - o[k[570]])))
        if min(k[570], k[840], k[900]) >= 0:
            ev.append(("last_hour", k[900], np.sign(o[k[900]] - o[k[570]]), k[840], abs(o[k[900]] - o[k[570]])))
        for typ, e, d0, s0, move in ev:
            zid += 1
            fl = int(flat_of_day[e])
            if d0 == 0 or fl <= e or s0 >= e:
                continue
            coin = float(rng.choice((-1.0, 1.0)))
            entry = o[e]
            noon = k[720] - 1 if k[720] - 1 > e else fl
            for ctrl, d in ((0, int(d0)), (1, int(coin))):
                ext = l[s0:e].min() if d > 0 else h[s0:e].max()
                stop_a = ext - d * tick
                risk_a = (entry - stop_a) * d
                r_a = x_a = n_a = cost_a = np.nan
                if risk_a > 0:
                    r_a, x_a, n_a = E.simulate(h, l, c, e, fl, entry, stop_a, d)
                    cost_a = rt_cost / risk_a
                risk_b = E.FIX_PCT * entry
                stop_b = entry - d * risk_b
                r_b, x_b, n_b = E.simulate(h, l, c, e, fl, entry, stop_b, d)
                r_c = E.simulate(h, l, c, e, fl, entry, stop_b, d, rr=1.0)[0]
                r_d = E.simulate(h, l, c, e, min(e + 60, fl), entry, stop_b, d, rr=1e6)[0]
                r_n = E.simulate(h, l, c, e, noon, entry, stop_b, d)[0]
                f = [(c[min(e + m, fl)] - entry) * d / entry * 100 for m in (30, 60, 120)]
                rows.append((zid, ctrl, typ, "clock", d, idx[e], td[e], int(mod[e]), entry, entry, entry, move / entry * 100, 0, False,
                             risk_a / entry * 100 if risk_a > 0 else np.nan, r_a, x_a, n_a, cost_a, r_b, x_b, n_b, rt_cost / risk_b,
                             *f, r_c, r_d, r_n))
    ev = pd.DataFrame(rows, columns=COLS)
    ev.insert(0, "sym", sym)
    ev["date"] = pd.to_datetime(ev["date"])
    ev["session"] = pd.cut(ev["mod"], [0, 300, 570, 720, 810, 2000], right=False, labels=["london", "pre", "am", "lunch", "pm"]).astype(str)
    print(f"{sym}: {len(ev)} clock rows in {time.time() - t0:.0f}s", flush=True)
    return ev


if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    for s in (sys.argv[1:] or ["ES", "NQ", "YM"]):
        build(s).to_parquet(OUT / f"events_{s}.parquet")
