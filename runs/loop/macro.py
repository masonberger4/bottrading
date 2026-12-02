"""Improvement loop: ICT's macro windows (cycle 15, D30). ICT names short windows of the New York day in which price is
said to run for liquidity or reprice. This table asks one thing: does the same plain rule do better inside those windows
than inside windows of the same length half an hour away? One row per day, market, window and type.
Same columns as clock.py so gates.py and cycle.py work unchanged (tf = 'macro'), plus `win` (window start, minutes of
the New York day) and `mac` (1 = a macro window, 0 = a placebo window that should NOT work).
Written to .../loop/macro/events_{SYM}.parquet; `enrich.py --folder .../loop/macro` adds the context columns.

    python3 runs/loop/macro.py            # all three markets, about a minute each

Windows (New York time, [our interpretation] of the lists ICT gives):
- macro:   09:50-10:10, 10:50-11:10, 11:50-12:10, 13:10-13:40, 14:50-15:10, 15:15-15:45 (entries to 15:30 only).
- placebo: 10:20-10:40, 11:20-11:40, 12:20-12:40, 13:40-14:10, 14:20-14:40 (same lengths, between the macros).
The range = the high and low of the 20 minutes before the window starts.
Types (entry = the open of the next 1m bar, which must still be inside the window; the first of each type per window):
- sw:  price trades beyond one side of the range in the window, then a 1m bar (the same or a later one) CLOSES back
       inside. Trade back into the range (a run on stops, then the reversal).
- brk: the first 1m bar in the window that CLOSES outside the range. Trade with the break (the repricing leg).
Trades: r_a stop one tick beyond the sweep's extreme (sw) / at the other side of the range (brk), 2R, flat 16:00.
r_b stop 0.20% away, 2R, flat 16:00. r_c stop 0.20%, 1R. r_d stop 0.20%, no target, flat after 60 minutes.
r_c / r_d have r_b's risk and are charged cost_b.
- height_pct = the range's height, % of price. age_min = minutes from the window start to the entry.
- control (ctrl = 1): the same entry minute and stop distance, direction by coin flip.
"""
from __future__ import annotations

import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import events as E  # noqa: E402

OUT = E.OUT.parent / "macro"
COLS = ["zid", "ctrl", "type", "tf", "dir", "ts", "date", "mod", "top", "bottom", "entry", "height_pct", "age_min", "pre",
        "risk_a_pct", "r_a", "exit_a", "bars_a", "cost_a", "r_b", "exit_b", "bars_b", "cost_b", "f30", "f60", "f120",
        "r_c", "r_d", "win", "mac"]
MACRO = [(590, 20), (650, 20), (710, 20), (790, 30), (890, 20), (915, 30)]
PLACEBO = [(620, 20), (680, 20), (740, 20), (820, 30), (860, 20)]
PRE = 20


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

    def first_at(day: int, m: int) -> int:
        """Index of the first bar of `day` at or after minute m (n1 if none)."""
        return int(np.searchsorted(key, day * 1440 + m))

    rows, zid = [], 0
    for day in np.unique(day_i):
        for mac, wins in ((1, MACRO), (0, PLACEBO)):
            for w0, wlen in wins:
                a, b0, b1 = first_at(day, w0 - PRE), first_at(day, w0), first_at(day, min(w0 + wlen, E.T_LAST + 1))
                # b1 = first bar after the last allowed entry minute; the range needs most of its 20 bars
                if b0 - a < PRE - 2 or b1 - b0 < 5 or b1 >= n1 or day_i[b1 - 1] != day:
                    continue
                hi, lo = h[a:b0].max(), l[a:b0].min()
                if hi - lo <= 0:
                    continue
                ev = []                                           # (type, entry bar, direction, stop for trade A)
                # sw: the first side traded through, then the first close back inside
                up = np.flatnonzero(h[b0:b1] > hi)
                dn = np.flatnonzero(l[b0:b1] < lo)
                s_up, s_dn = (int(up[0]) if len(up) else 10 ** 9), (int(dn[0]) if len(dn) else 10 ** 9)
                if min(s_up, s_dn) < 10 ** 9 and s_up != s_dn:
                    d = -1 if s_up < s_dn else 1                  # high swept: short; low swept: long
                    s = b0 + min(s_up, s_dn)
                    back = np.flatnonzero(c[s:b1] < hi) if d < 0 else np.flatnonzero(c[s:b1] > lo)
                    if len(back) and s + int(back[0]) + 1 < b1:
                        r = s + int(back[0])
                        ext = h[s:r + 1].max() if d < 0 else l[s:r + 1].min()
                        ev.append(("sw", r + 1, d, ext - d * tick))
                out = np.flatnonzero((c[b0:b1] > hi) | (c[b0:b1] < lo))
                if len(out) and b0 + int(out[0]) + 1 < b1:
                    k = b0 + int(out[0])
                    d = 1 if c[k] > hi else -1
                    ev.append(("brk", k + 1, d, lo if d > 0 else hi))
                for typ, e, d0, stop_a0 in ev:
                    zid += 1
                    fl = int(flat_of_day[e])
                    entry = o[e]
                    risk_a = (entry - stop_a0) * d0
                    if fl <= e:
                        continue
                    coin = int(rng.choice((-1, 1)))
                    for ctrl, d in ((0, int(d0)), (1, coin)):
                        r_a = x_a = n_a = cost_a = np.nan
                        if risk_a > 0:
                            r_a, x_a, n_a = E.simulate(h, l, c, e, fl, entry, entry - d * risk_a, d)
                            cost_a = rt_cost / risk_a
                        risk_b = E.FIX_PCT * entry
                        stop_b = entry - d * risk_b
                        r_b, x_b, n_b = E.simulate(h, l, c, e, fl, entry, stop_b, d)
                        r_c = E.simulate(h, l, c, e, fl, entry, stop_b, d, rr=1.0)[0]
                        r_d = E.simulate(h, l, c, e, min(e + 60, fl), entry, stop_b, d, rr=1e6)[0]
                        f = [(c[min(e + m, fl)] - entry) * d / entry * 100 for m in (30, 60, 120)]
                        rows.append((zid, ctrl, typ, "macro", d, idx[e], td[e], int(mod[e]), hi, lo, entry, (hi - lo) / entry * 100,
                                     int(mod[e]) - w0, False, risk_a / entry * 100 if risk_a > 0 else np.nan, r_a, x_a, n_a, cost_a,
                                     r_b, x_b, n_b, rt_cost / risk_b, *f, r_c, r_d, w0, mac))
    ev = pd.DataFrame(rows, columns=COLS)
    ev.insert(0, "sym", sym)
    ev["date"] = pd.to_datetime(ev["date"])
    ev["session"] = pd.cut(ev["mod"], [0, 300, 570, 720, 810, 2000], right=False, labels=["london", "pre", "am", "lunch", "pm"]).astype(str)
    print(f"{sym}: {len(ev)} macro rows in {time.time() - t0:.0f}s", flush=True)
    return ev


if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    for s in (sys.argv[1:] or ["ES", "NQ", "YM"]):
        build(s).to_parquet(OUT / f"events_{s}.parquet")
