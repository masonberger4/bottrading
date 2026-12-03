"""Look-ahead check for ote_ny.py (after the reviewer's lookahead_chain_single_day.py): for each sampled day, mirror only
THAT day's bars from minute T around the last close before T; the rows of that day filled before T must not change in
any column that is fixed at the fill (everything except the outcomes).

    python3 runs/loop/lookahead_ote_ny.py ES 2021 600 [dates...]     # 12 random days with a fill if none are given
"""
import contextlib
import io
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import ote_ny as O  # noqa: E402
import xmkt as X  # noqa: E402

FIXED = ["ctrl", "type", "tf", "dir", "ts", "mod", "top", "bottom", "entry", "height_pct", "age_min", "risk_a_pct", "cost_a", "cost_b",
         "rr_a", "form", "leg_bars", "body_share", "lvl_dist"]

if __name__ == "__main__":
    sym, y, T = sys.argv[1], int(sys.argv[2]), int(sys.argv[3])
    dates = sys.argv[4:]
    raw = X.load(sym)
    raw = raw[(raw.index >= f"{y - 1}-12-20") & (raw.index < f"{y + 1}-01-01")][["open", "high", "low", "close"]]
    mod = (raw.index.hour * 60 + raw.index.minute).to_numpy()
    day = raw.index.tz_localize(None).normalize()

    def build(df):
        with contextlib.redirect_stdout(io.StringIO()):
            return O.build(sym, df)

    base = build(raw)
    base = base[base["date"].dt.year == y]
    if not dates:
        ud = sorted(base[base["mod"] < T]["ts"].dt.tz_localize(None).dt.normalize().unique())
        dates = [str(pd.Timestamp(d).date()) for d in np.random.default_rng(1).choice(ud, min(12, len(ud)), replace=False)]
    o, h, l, c = (raw[k].to_numpy() for k in ("open", "high", "low", "close"))
    ref = pd.Series(np.where(mod < T, c, np.nan), index=raw.index).groupby(day).ffill().to_numpy()
    bad = 0
    for D in dates:
        m = (mod >= T) & (mod < 1020) & ~np.isnan(ref) & (day == pd.Timestamp(D))
        df = raw.copy()
        df.loc[m, "open"], df.loc[m, "close"] = (2 * ref - o)[m], (2 * ref - c)[m]
        df.loc[m, "high"], df.loc[m, "low"] = (2 * ref - l)[m], (2 * ref - h)[m]
        alt = build(df)
        pick = lambda x: x[(x["ts"].dt.tz_localize(None).dt.normalize() == pd.Timestamp(D)) & (x["mod"] < T)][FIXED].reset_index(drop=True)   # noqa: E731
        a, b = pick(base), pick(alt)
        ok = len(a) == len(b) and a.equals(b)
        bad += not ok
        print(D, "T", T, "rows", len(a), "changed bars", int(m.sum()), "OK" if ok else f"DIFF rows {len(a)} vs {len(b)}", flush=True)
    print("bad", bad)
