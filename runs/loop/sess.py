"""Improvement loop: ICT's session windows as plain time-of-day drift (cycle 53, D74, under the coordinator's D72).

ICT-concept rule, NOT an ICT model, no fidelity count. No level and no pattern: is being LONG through one of his session
windows worth more than being long through a window of the same length at a random time of the same session? One row
per market-day and window. Same columns as clock.py so gates.py and cycle.py work unchanged (tf = 'sess').
Written to .../loop/sess/events_{SYM}.parquet; `enrich.py --folder .../loop/sess` adds the context columns.

    python3 runs/loop/sess.py            # under a minute a market

Windows (New York time; entry = the open of the first bar, exit = the close of the bar before the end):
  eve 18:00-20:00, asia 20:00-00:00, dead 00:00-02:00, ldn 02:00-05:00, pre 05:00-08:30, open 08:30-09:30,
  am 09:30-12:00, lunch 12:00-13:30, pm 13:30-16:00.
A window is traded only when both its first and its last minute have a bar.
Trades: r_a LONG, stop 0.5% of price, no target, flat at the window's last bar. r_b long, stop 0.20%, no target, same
exit. r_c / r_d / r_n = r_b (unused). `dir` is always 1.
- control (ctrl = 1): the same long trade over a window of the same number of minutes starting at a random bar of the
  same 18:00-16:00 session (start drawn uniformly so that the window ends by 16:00; both end bars must exist).
- height_pct = the window's length in minutes / 100.
"""
from __future__ import annotations

import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import events as E  # noqa: E402
import clock as CK  # noqa: E402

OUT = E.OUT.parent / "sess"
WIDE = 0.005
WINDOWS = {"eve": (1080, 120), "asia": (1200, 240), "dead": (0, 120), "ldn": (120, 180), "pre": (300, 210), "open": (510, 60),
           "am": (570, 150), "lunch": (720, 90), "pm": (810, 150)}      # start minute of the day, length in minutes


def build(sym: str, df1: pd.DataFrame | None = None, seed: int = 74) -> pd.DataFrame:
    t0 = time.time()
    df1 = E.load(sym) if df1 is None else df1
    idx = df1.index
    o, h, l, c = (df1[k].to_numpy(float) for k in ("open", "high", "low", "close"))
    mod = (idx.hour * 60 + idx.minute).to_numpy()
    td = E.trade_date(idx)
    days, starts = np.unique(td, return_index=True)
    ends = np.r_[starts[1:], len(idx)]
    rt_cost = 2 * E.SIDE_USD / E.PT_USD[sym]
    rng = np.random.default_rng(seed)
    rows, zid = [], 0
    for j, (a, b) in enumerate(zip(starts, ends)):
        since = (mod[a:b] - 1080) % 1440                         # minutes since 18:00
        pos = {int(m): a + k for k, m in enumerate(since)}

        def trade(s0, n):
            e, x = pos.get(s0, -1), pos.get(s0 + n - 1, -1)
            if e < 0 or x <= e:
                return None
            ra = E.simulate(h, l, c, e, x, o[e], o[e] * (1 - WIDE), 1, rr=1e6)
            rb = E.simulate(h, l, c, e, x, o[e], o[e] * (1 - E.FIX_PCT), 1, rr=1e6)
            f = [(c[min(e + m, x)] - o[e]) / o[e] * 100 for m in (30, 60, 120)]
            return (1, idx[e], days[j], int(mod[e]), o[e], o[e], o[e], n / 100, 0, False, WIDE * 100, *ra, rt_cost / (WIDE * o[e]),
                    *rb, rt_cost / (E.FIX_PCT * o[e]), *f, rb[0], rb[0], rb[0])

        for typ, (m0, n) in WINDOWS.items():
            real = trade((m0 - 1080) % 1440, n)
            if real is None:
                continue
            zid += 1
            rows.append((zid, 0, typ, "sess", *real))
            for _ in range(20):
                ctl = trade(int(rng.integers(0, 1320 - n + 1)), n)
                if ctl is not None:
                    rows.append((zid, 1, typ, "sess", *ctl))
                    break
    ev = pd.DataFrame(rows, columns=CK.COLS)
    ev.insert(0, "sym", sym)
    ev["date"] = pd.to_datetime(ev["date"])
    ev["session"] = ev["type"]
    print(f"{sym}: {len(ev)} rows in {time.time() - t0:.0f}s; real rows by type:", ev[ev['ctrl'] == 0].groupby('type').size().to_dict(), flush=True)
    return ev


if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    for s in (sys.argv[1:] or ["ES", "NQ", "YM"]):
        build(s).to_parquet(OUT / f"events_{s}.parquet")
