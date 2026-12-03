"""Improvement loop, cycle 58 (design log D79, under the coordinator's D72): INTRADAY MOMENTUM INTO THE LAST HALF HOUR
on ES / NQ / YM, in the published form (the first half hour's return, measured from yesterday's close, predicts the
last half hour).

ICT-concept rule, NOT an ICT model, no fidelity count. Concept: the opening move from yesterday's close sets the day's
order flow and the last half hour (ICT's "last hour" / market-on-close run) trades with it.
NOT the retired H0175 (clock.py `last_hour`: 15:00 entry with the 09:30-15:00 move, 2R target): the signal here ends
at 10:00 and includes the overnight gap, and the trade is 15:30-15:59 with no target.

    python3 runs/loop/imom.py                # ES NQ YM, then `enrich.py --folder .../loop/imom`

Clock: New York. Trading date as events.py (bars from 18:00 belong to the next day).
- yesterday's close = the close of the previous trading date's 15:59 bar (it must exist).
- signal = sign(close of today's 09:59 bar / yesterday's close - 1); zero -> no trade. Fixed 5.5 hours before the entry.
Types (one trade a market-day and type):
- im_last: entry at the open of the 15:30 bar WITH the signal, flat at the close of the 15:59 bar.
- im_mid:  PLACEBO of the same frequency: the same side, entry at the open of the 13:30 bar, flat at the 13:59 bar
           (the published effect is in the last half hour, not mid-afternoon).
r_a: stop 0.20% of price (events.FIX_PCT), no target, flat at the window's last bar; costs $5 a side (cost_a).
The other outcome columns of clock.COLS are filled with the same trade (r_b = r_c = r_d = r_n = r_a's trade with a 2R
/ 1R target for r_b / r_c) so gates.py and cycle.py work unchanged; only r_a is pre-registered.
Control (ctrl = 1, same zid): the same entry and trade with the side by coin flip (seeded in the builder).
height_pct = the size of the signal move, % of price. Bars before 2018-12-01 and from 2023 on are cut on load: the
table holds 2018-12-04 to 2022-12-30. Its December 2018 rows are outside the scored period (2019-22) and are never read;
any later 2016-18 look uses a separately built table.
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

OUT = E.OUT.parent / "imom"
WINDOWS = {"im_last": (930, 959), "im_mid": (810, 839)}


def load(sym: str) -> pd.DataFrame:
    df = E.load(sym)
    return df[(df.index >= pd.Timestamp("2018-12-01", tz=df.index.tz)) & (df.index < pd.Timestamp("2023-01-01", tz=df.index.tz))]


def build(sym: str, df1: pd.DataFrame | None = None, seed: int = 79) -> pd.DataFrame:
    t0 = time.time()
    df1 = load(sym) if df1 is None else df1
    idx = df1.index
    o, h, l, c = (df1[k].to_numpy(float) for k in ("open", "high", "low", "close"))
    mod = (idx.hour * 60 + idx.minute).to_numpy()
    td = E.trade_date(idx)
    days, starts = np.unique(td, return_index=True)
    ends = np.r_[starts[1:], len(idx)]
    rt_cost = 2 * E.SIDE_USD / E.PT_USD[sym]
    rng = np.random.default_rng(seed)
    rows, zid, prev_close = [], 0, np.nan

    def bar(a, b, minute):
        w = np.flatnonzero(mod[a:b] == minute)
        return a + int(w[0]) if len(w) else -1

    for j, (a, b) in enumerate(zip(starts, ends)):
        k10 = bar(a, b, 599)
        if prev_close == prev_close and k10 >= 0 and c[k10] != prev_close:
            d0 = 1 if c[k10] > prev_close else -1
            move = abs(c[k10] / prev_close - 1) * 100
            for typ, (m0, m1) in WINDOWS.items():
                e, flat = bar(a, b, m0), bar(a, b, m1)
                if e < 0 or flat <= e:
                    continue
                zid += 1
                entry = o[e]
                stop_d = E.FIX_PCT * entry
                coin = int(rng.choice((-1, 1)))
                for ctrl, d in ((0, d0), (1, coin)):
                    ra, xa, na = E.simulate(h, l, c, e, flat, entry, entry - d * stop_d, d, rr=1e6)
                    rb, xb, nb = E.simulate(h, l, c, e, flat, entry, entry - d * stop_d, d)
                    rc = E.simulate(h, l, c, e, flat, entry, entry - d * stop_d, d, rr=1.0)[0]
                    f = [(c[min(e + m, flat)] - entry) * d / entry * 100 for m in (30, 60, 120)]
                    cost = rt_cost / stop_d
                    rows.append((zid, ctrl, typ, "imom", d, idx[e], days[j], m0, entry, entry, entry, move, 0, False,
                                 E.FIX_PCT * 100, ra, xa, na, cost, rb, xb, nb, cost, *f, rc, ra, ra))
        k16 = bar(a, b, 959)
        prev_close = c[k16] if k16 >= 0 else np.nan
    ev = pd.DataFrame(rows, columns=CK.COLS)
    ev.insert(0, "sym", sym)
    ev["date"] = pd.to_datetime(ev["date"])
    ev["session"] = "pm"
    print(f"{sym}: {len(ev)} rows in {time.time() - t0:.0f}s; real rows by type:", ev[ev["ctrl"] == 0].groupby("type").size().to_dict(), flush=True)
    return ev


if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    for s in (sys.argv[1:] or ["ES", "NQ", "YM"]):
        build(s).to_parquet(OUT / f"events_{s}.parquet")
