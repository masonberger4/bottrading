"""Improvement loop: higher-timeframe gaps as the TARGET (cycle 23, D44). ICT: the draw on liquidity is the nearest
untapped higher-timeframe imbalance; `missing_concepts.md` item 2 (untouched 1-hour / 4-hour gaps are not targets yet).
Base events = the first touch of a 5m or 15m fair value gap, inversion gap or breaker from the array table (real rows
only). Each is re-traded with the same entry and the 0.20% stop, aimed at the nearest untapped 60m or 240m gap ahead.
Written to .../loop/htft/events_{SYM}.parquet; `enrich.py --folder .../loop/htft` adds the context columns.

    python3 runs/loop/htft.py             # about a minute a market

Definitions ("our interpretation"):
- a gap ahead of a long: a BEARISH fair value gap (candle k's high below candle k-2's low) on 60m or 240m candles whose
  lower edge is above the entry, known before the entry, not yet traded into, and younger than its life (60m: 3 trading
  days, 240m: 5). The nearest one is the target, at its lower edge. Shorts mirrored (a bullish gap below, its top).
- type 'g60' / 'g240': the trade with that target. Kept only when the target is 0.5 to 6 R away (`rr_a`); flat 16:00.
- type 'g60_pl' / 'g240_pl' (placebo): the SAME entries with the target distances shuffled between them (same market
  and array timeframe), so the target is as far away on average but is not where the gap is. A target is only a
  distance, so this is the test of whether the gap's location matters.
- tf = the array's timeframe (5m / 15m). height_pct, age_min, mod, session come from the base event.
- r_a = the target trade; r_b = the base event's own trade B (0.20% stop, 2R), kept so the loop's controls run unchanged.
- control (ctrl = 1): the mirrored trade (same entry, opposite side, same stop distance and R target).
"""
from __future__ import annotations

import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import events as E  # noqa: E402

OUT = E.OUT.parent / "htft"
DAY = 1380
GAPS = {"g60": (60, 3 * DAY), "g240": (240, 5 * DAY)}
BASE_TF, BASE_TYPES = ["5m", "15m"], ["fvg", "ifvg", "breaker"]
RR_MIN, RR_MAX = 0.5, 6.0
COLS = ["zid", "ctrl", "type", "tf", "dir", "ts", "date", "mod", "top", "bottom", "entry", "height_pct", "age_min", "pre",
        "risk_a_pct", "r_a", "exit_a", "bars_a", "cost_a", "r_b", "exit_b", "bars_b", "cost_b", "f30", "f60", "f120", "rr_a"]


def gap_table(df1, idx, h, l, minutes: int, life: int):
    """For d = +1 (targets of longs: bearish gaps) and -1: arrays (known index, tap index, near edge), sorted by known."""
    b = E.bars(df1, minutes)
    hb, lb = b["high"].to_numpy(float), b["low"].to_numpy(float)
    known = idx.searchsorted(pd.DatetimeIndex(b["end"]))
    n1, out = len(idx), {}
    for d in (1, -1):
        ks = np.flatnonzero(hb[2:] < lb[:-2]) + 2 if d > 0 else np.flatnonzero(lb[2:] > hb[:-2]) + 2
        rec = []
        for k in ks:
            k0 = int(known[k])
            if k0 >= n1 - 2:
                continue
            near = hb[k] if d > 0 else lb[k]
            k1 = min(k0 + life, n1)
            hit = np.flatnonzero((h[k0:k1] >= near) if d > 0 else (l[k0:k1] <= near))
            rec.append((k0, k0 + int(hit[0]) if len(hit) else k1, near))
        rec.sort()
        out[d] = tuple(np.array([r[i] for r in rec]) for i in range(3))
    return out


def build(sym: str, seed: int = 7) -> pd.DataFrame:
    t0 = time.time()
    df1 = E.load(sym)
    idx = df1.index
    h, l, c = (df1[k].to_numpy(float) for k in ("high", "low", "close"))
    n1 = len(idx)
    mod = (idx.hour * 60 + idx.minute).to_numpy()
    cal = idx.tz_localize(None).normalize().values.astype("datetime64[D]")
    flat_of_day = pd.Series(np.where(mod <= E.T_FLAT, np.arange(n1), -1)).groupby(cal).transform("max").to_numpy()
    rt_cost = 2 * E.SIDE_USD / E.PT_USD[sym]
    base = pd.read_parquet(E.OUT / f"events_{sym}.parquet")
    base = base[(base["ctrl"] == 0) & base["tf"].isin(BASE_TF) & base["type"].isin(BASE_TYPES)].reset_index(drop=True)
    e_all = idx.searchsorted(pd.DatetimeIndex(base["ts"]))
    rng = np.random.default_rng(seed)
    rows = []
    for typ, (minutes, life) in GAPS.items():
        g = gap_table(df1, idx, h, l, minutes, life)
        found = []                                              # (base row, rr) for every event with a gap ahead in range
        for i, (e, d, entry) in enumerate(zip(e_all, base["dir"].to_numpy(), base["entry"].to_numpy(float))):
            gk0, gtap, gnear = g[int(d)]
            a, z = np.searchsorted(gk0, e - life), np.searchsorted(gk0, e)
            ok = (gtap[a:z] > e) & ((gnear[a:z] - entry) * d > 0)
            if not ok.any():
                continue
            cand = gnear[a:z][ok]
            tgt = cand.min() if d > 0 else cand.max()
            rr = (tgt - entry) * d / (E.FIX_PCT * entry)
            if RR_MIN <= rr <= RR_MAX and flat_of_day[e] > e:
                found.append((i, rr))
        fi = np.array([f[0] for f in found])
        rr_real = np.array([f[1] for f in found])
        rr_fake = rr_real.copy()
        for tf in BASE_TF:                                      # shuffle the distances within an array timeframe
            m = np.flatnonzero((base["tf"].to_numpy()[fi] == tf))
            rr_fake[m] = rr_real[rng.permutation(m)]
        for name, rrs in ((typ, rr_real), (typ + "_pl", rr_fake)):
            for i, rr in zip(fi, rrs):
                s = base.iloc[i]
                e, d, entry = int(e_all[i]), int(s["dir"]), float(s["entry"])
                fl, risk = int(flat_of_day[e]), E.FIX_PCT * entry
                for ctrl, dd in ((0, d), (1, -d)):
                    r_a, x_a, n_a = E.simulate(h, l, c, e, fl, entry, entry - dd * risk, dd, rr=rr)
                    if ctrl == 0:
                        r_b, x_b, n_b, f = s["r_b"], s["exit_b"], s["bars_b"], [s["f30"], s["f60"], s["f120"]]
                    else:
                        r_b, x_b, n_b = E.simulate(h, l, c, e, fl, entry, entry - dd * risk, dd)
                        f = [-s["f30"], -s["f60"], -s["f120"]]
                    rows.append((int(s["zid"]), ctrl, name, s["tf"], dd, s["ts"], s["date"], int(s["mod"]), s["top"], s["bottom"],
                                 entry, s["height_pct"], s["age_min"], False, E.FIX_PCT * 100, r_a, x_a, n_a, rt_cost / risk,
                                 r_b, x_b, n_b, rt_cost / risk, *f, rr))
        print(f"{sym} {typ}: {len(found)} of {len(base)} base events have a gap ahead, {time.time() - t0:.0f}s", flush=True)
    ev = pd.DataFrame(rows, columns=COLS)
    ev.insert(0, "sym", sym)
    ev["date"] = pd.to_datetime(ev["date"])
    ev["session"] = pd.cut(ev["mod"], [0, 300, 570, 720, 810, 2000], right=False, labels=["london", "pre", "am", "lunch", "pm"]).astype(str)
    return ev


if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    for s in (sys.argv[1:] or ["ES", "NQ", "YM"]):
        build(s).to_parquet(OUT / f"events_{s}.parquet")
