"""Improvement loop: SMT divergence as its own event (cycle 16, D33). Cycles 2 to 6 used SMT only as a layer on arrays
and sweeps (flat). Here the divergence itself is the entry, and the placebo is the same new low / high WITHOUT a
divergence. One row per session, side, type and market. Same columns as clock.py (tf = 'smt'), plus `held`.
Written to .../loop/smt/events_{SYM}.parquet; `enrich.py --folder .../loop/smt` adds the context columns.

    python3 runs/loop/smt.py              # about a minute

Definitions on the shared 1m grid of ES / NQ / YM (session from 18:00; all "our interpretation"):
- new5 / new15 / new60 (per market): its session low at the bar before is lower than it was 5 / 15 / 60 bars earlier.
- type 'smt' (bullish; highs mirrored for bearish): at least one market has new5 and at least one other has NOT made a
  new session low in the last 60 minutes. Long every market that has a bar at that minute.
  held = 1 on a market that did not make the new low (the stronger one), 0 on one that did.
- type 'conf' (placebo that should NOT differ if SMT means nothing): at least one market has new5 and all three have
  new15: a new session low that every index confirms. Long as well. held = 0.
- the first minute of each type and side per session, 02:00 to 15:30 New York. Entry = that 1m bar's open.
Trades: r_a stop one tick beyond this market's session extreme, 2R, flat 16:00. r_b stop 0.20% away, 2R, flat 16:00.
r_c stop 0.20%, 1R. r_d stop 0.20%, no target, flat after 60 minutes (r_c / r_d charged cost_b).
- height_pct = distance from the entry to this market's session extreme, % of price. age_min = 0.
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

OUT = E.OUT.parent / "smt"
SYMS = ("ES", "NQ", "YM")
COLS = ["zid", "ctrl", "type", "tf", "dir", "ts", "date", "mod", "top", "bottom", "entry", "height_pct", "age_min", "pre",
        "risk_a_pct", "r_a", "exit_a", "bars_a", "cost_a", "r_b", "exit_b", "bars_b", "cost_b", "f30", "f60", "f120",
        "r_c", "r_d", "held"]


def signals(frames: dict[str, pd.DataFrame]):
    grid = frames[SYMS[0]].index
    for s in SYMS[1:]:
        grid = grid.union(frames[s].index)
    key = E.trade_date(grid)
    new = {}                                   # (sym, side, n) -> bool array; side +1 = lows (bullish), -1 = highs
    ext = {}                                   # (sym, side) -> session extreme at the bar before
    for s in SYMS:
        f = frames[s].reindex(grid)
        for side, run in ((1, f["low"].groupby(key).cummin()), (-1, f["high"].groupby(key).cummax())):
            g = run.groupby(key)
            a = g.shift(1)
            ext[s, side] = a.to_numpy()
            for n in (5, 15, 60):
                b = g.shift(1 + n)
                new[s, side, n] = ((a < b) if side > 0 else (a > b)).to_numpy()
    mod = (grid.hour * 60 + grid.minute).to_numpy()
    ok = (mod >= E.T_OPEN) & (mod <= E.T_LAST)
    # a market "has not made a new extreme in 60 minutes" only where its 60-bar-old value is known
    known60 = {(s, side): ~np.isnan(pd.Series(ext[s, side]).groupby(key).shift(60).to_numpy()) for s in SYMS for side in (1, -1)}
    sig = {}
    for side in (1, -1):
        any5 = np.any([new[s, side, 5] for s in SYMS], axis=0)
        hold = {s: known60[s, side] & ~new[s, side, 60] for s in SYMS}
        # a divergence needs a market with a fresh extreme and a DIFFERENT market that held
        div = np.zeros(len(grid), bool)
        for s in SYMS:
            div |= new[s, side, 5] & np.any([hold[o] for o in SYMS if o != s], axis=0)
        conf = any5 & np.all([new[s, side, 15] for s in SYMS], axis=0)
        sig["smt", side] = div & ok
        sig["conf", side] = conf & ok
    return grid, key, mod, sig, new, ext


def build(seed: int = 7) -> dict[str, pd.DataFrame]:
    t0 = time.time()
    frames = {s: E.load(s) for s in SYMS}
    grid, key, mod, sig, new, ext = signals(frames)
    rng = np.random.default_rng(seed)
    first = {}                                 # (type, side) -> grid positions of the first signal of each session
    for k, v in sig.items():
        pos = np.flatnonzero(v)
        first[k] = pos[np.unique(key[pos], return_index=True)[1]]
    out = {}
    for s in SYMS:
        df1 = frames[s]
        idx = df1.index
        o, h, l, c = (df1[x].to_numpy(float) for x in ("open", "high", "low", "close"))
        n1 = len(idx)
        m1 = (idx.hour * 60 + idx.minute).to_numpy()
        cal = idx.tz_localize(None).normalize().values.astype("datetime64[D]")
        td = E.trade_date(idx)
        flat_of_day = pd.Series(np.where(m1 <= E.T_FLAT, np.arange(n1), -1)).groupby(cal).transform("max").to_numpy()
        tick, rt_cost = E.TICK[s], 2 * E.SIDE_USD / E.PT_USD[s]
        where = idx.get_indexer(grid)          # grid position -> this market's bar (-1 if it has none that minute)
        rows, zid = [], 0
        for (typ, side), pos in sorted(first.items()):
            for p in pos:
                zid += 1
                e = int(where[p])
                coin = int(rng.choice((-1, 1)))
                if e < 0:
                    continue
                fl = int(flat_of_day[e])
                x = ext[s, side][p]
                if fl <= e or np.isnan(x):
                    continue
                entry = o[e]
                risk_a = (entry - (x - side * tick)) * side
                held = int(typ == "smt" and not new[s, side, 5][p] and not new[s, side, 60][p])
                for ctrl, d in ((0, side), (1, coin)):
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
                    rows.append((zid, ctrl, typ, "smt", d, idx[e], td[e], int(m1[e]), entry, entry, entry,
                                 abs(entry - x) / entry * 100, 0, False, risk_a / entry * 100 if risk_a > 0 else np.nan,
                                 r_a, x_a, n_a, cost_a, r_b, x_b, n_b, rt_cost / risk_b, *f, r_c, r_d, held))
        ev = pd.DataFrame(rows, columns=COLS)
        ev.insert(0, "sym", s)
        ev["date"] = pd.to_datetime(ev["date"])
        ev["session"] = pd.cut(ev["mod"], [0, 300, 570, 720, 810, 2000], right=False, labels=["london", "pre", "am", "lunch", "pm"]).astype(str)
        print(f"{s}: {len(ev)} smt rows, {time.time() - t0:.0f}s", flush=True)
        out[s] = ev
    return out


if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    for s, ev in build().items():
        ev.to_parquet(OUT / f"events_{s}.parquet")
