"""Improvement loop, step 1: the event table (docs/improvement_loop_design_2026-12-02.md, section 4).

One row for every FIRST return of price to a PD array, per market, with a plain fixed trade as the outcome and a
random-level control row for every array. Arrays come from the engine's own detectors (mentorship/levels.py) on
1m / 5m / 15m / 60m / 240m / daily bars built from the fixed-roll 1m file. Nothing here reads or changes the engine.

    python3 runs/loop/events.py ES [--years 2021 2021] [--out DIR]

Definitions (all "our interpretation" where ICT leaves judgment):
- touch: the first 1m bar after the array is known that trades into it (bull: low <= top; bear: high >= bottom).
  Only touches from 02:00 to 15:30 New York count; an array first touched outside those hours is dropped.
- trade A (zone stop): limit at the near edge, stop one tick beyond the far edge, target 2R, flat at 16:00.
- trade B (fixed stop): same entry, stop 0.20% of price away, target 2R, flat at 16:00. Zero-height levels use B only.
- in the entry bar a stop can be hit but not the target; a later bar that holds both counts as the stop.
- costs: $5 a side per contract, as R of that trade's risk (cost_a, cost_b); results are stored before costs.
- control: the same array moved by 1.5 to 4 times its height (at least 0.02% of price) to a price with no array,
  same side, same life, measured the same way (ctrl = 1).
"""
from __future__ import annotations

import argparse
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from mentorship import levels as L  # noqa: E402

DATA = Path("/mnt/project-files/mentorship/data/fixed_roll_2026-11-10")
OUT = Path("/mnt/project-files/mentorship/loop/events")
TICK = {"ES": 0.25, "NQ": 0.25, "YM": 1.0}
PT_USD = {"ES": 50.0, "NQ": 20.0, "YM": 5.0}
SIDE_USD = 5.0
# timeframe label -> (minutes, life of an untouched array in 1m bars)
TFS = {"1m": (1, 120), "5m": (5, 1380), "15m": (15, 3 * 1380), "60m": (60, 10 * 1380), "240m": (240, 20 * 1380),
       "D": (1380, 60 * 1380)}
FIX_PCT = 0.0020
T_OPEN, T_LAST, T_FLAT = 120, 930, 959          # minutes of the New York day: touches 02:00-15:30, flat at the 15:59 bar


def load(sym: str) -> pd.DataFrame:
    return pd.read_parquet(DATA / f"{sym}_1min_db.parquet")[["open", "high", "low", "close"]]


def trade_date(idx: pd.DatetimeIndex) -> np.ndarray:
    """Trading date: bars from 18:00 belong to the next calendar day."""
    return (idx + pd.Timedelta(hours=6)).tz_localize(None).normalize().values.astype("datetime64[D]")


def bars(df1: pd.DataFrame, minutes: int) -> pd.DataFrame:
    """TF bars from the 1m frame. Intraday bars are clock-aligned from 18:00; the daily bar is the 18:00-17:00 session.
    The index is the bar's START; `end` is the time the bar is complete (when its arrays are known)."""
    if minutes == 1:
        b = df1.copy()
        b["end"] = b.index + pd.Timedelta(minutes=1)
        return b
    if minutes == 1380:
        g = pd.Series(trade_date(df1.index), index=df1.index)
        b = df1.groupby(g.values).agg(open=("open", "first"), high=("high", "max"), low=("low", "min"), close=("close", "last"))
        last = pd.Series(df1.index, index=df1.index).groupby(g.values).last()
        b["end"] = last.values + pd.Timedelta(minutes=1)
        b["end"] = pd.DatetimeIndex(b["end"]).tz_localize("UTC").tz_convert(df1.index.tz) if b["end"].dt.tz is None else b["end"]
        return b
    r = df1.resample(f"{minutes}min", origin="start_day", offset="18h", label="left", closed="left")
    b = r.agg({"open": "first", "high": "max", "low": "min", "close": "last"}).dropna()
    b["end"] = b.index + pd.Timedelta(minutes=minutes)
    return b


def ifvgs_bounded(h, l, c, zones, life: int):
    """levels.inversion_fvgs with a bounded look-ahead (the engine function scans to the end of the data for every gap):
    a gap a candle body closes through within `life` bars becomes the opposite array, known at that close."""
    out = []
    n = len(c)
    for z in zones:
        a, b = z.i + 1, min(n, z.i + 1 + life)
        if a >= b:
            continue
        seg = c[a:b]
        k = np.flatnonzero(seg > z.top) if z.kind == "bear" else np.flatnonzero(seg < z.bottom)
        if len(k):
            out.append(L.Zone("bull" if z.kind == "bear" else "bear", z.top, z.bottom, a + int(k[0]), z.src))
    return out


def obs_from_fvgs(o, h, l, c, zones, back: int = 5):
    """Order block [our interpretation]: the last opposite-close candle (levels.order_block) in the `back` bars before
    the displacement candle of a fair value gap; known when the gap is. One block per candle."""
    out, seen = [], set()
    for z in zones:
        ob = L.order_block(o, h, l, c, z.src - back, z.src - 1, z.kind)
        if ob is None or (ob.kind, ob.src) in seen:
            continue
        seen.add((ob.kind, ob.src))
        out.append(L.Zone(ob.kind, ob.top, ob.bottom, z.i, ob.src))
    return out


def chunked(fn, o, h, l, c, size: int = 4000, overlap: int = 400):
    """Run a detector whose cost grows with the square of the bars on overlapping windows (levels.mitigation_blocks).
    A block whose whole pattern is longer than `overlap` bars is missed at a window edge [our interpretation: speed only]."""
    out, seen, n, a = [], set(), len(c), 0
    while a < n:
        b = min(n, a + size)
        for z in fn(o[a:b], h[a:b], l[a:b], c[a:b]):
            key = (z.kind, z.i + a, z.src + a)
            if key not in seen and (a == 0 or z.i >= overlap // 2):
                seen.add(key)
                out.append(L.Zone(z.kind, z.top, z.bottom, z.i + a, z.src + a))
        if b == n:
            break
        a = b - overlap
    return sorted(out, key=lambda z: z.i)


def detect(b: pd.DataFrame, tf: str) -> list[tuple[str, L.Zone]]:
    """(array type, Zone) on one timeframe. The 1m chart gets gaps, inversions and order blocks only (speed)."""
    o, h, l, c = (b[k].to_numpy(float) for k in ("open", "high", "low", "close"))
    life_bars = max(3, TFS[tf][1] // TFS[tf][0])
    f = L.fvgs(h, l)
    out = [("fvg", z) for z in f]
    out += [("ifvg", z) for z in ifvgs_bounded(h, l, c, f, life_bars)]
    out += [("ob", z) for z in obs_from_fvgs(o, h, l, c, f)]
    if tf != "1m":
        out += [("breaker", z) for z in L.breakers(o, h, l, c)]
        out += [("vi", z) for z in L.volume_imbalances(o, h, l, c)]
        out += [("rb", z) for z in L.rejection_blocks(o, h, l, c)]
        out += [("mit", z) for z in chunked(L.mitigation_blocks, o, h, l, c)]
    return out


def level_zones(df1: pd.DataFrame, daily: pd.DataFrame, ts_ns: np.ndarray):
    """Old highs / lows and opening gaps as arrays: (type, top, bottom, known 1m index, life in 1m bars).
    Their side is set at touch time by the side price comes from (support from above, resistance from below)."""
    out = []
    d_end = daily["end"].values.astype("datetime64[ns]").astype("int64")
    k_end = np.searchsorted(ts_ns, d_end)                     # first 1m bar of the next session
    hi, lo, op, cl = (daily[k].to_numpy(float) for k in ("high", "low", "open", "close"))
    dates = pd.DatetimeIndex(daily.index)
    wk = dates.to_period("W-FRI")
    for j in range(len(daily) - 1):
        k = int(k_end[j])
        if k >= len(ts_ns):
            break
        out.append(("pdh", hi[j], hi[j], k, 1380))
        out.append(("pdl", lo[j], lo[j], k, 1380))
        gap_hi, gap_lo = max(cl[j], op[j + 1]), min(cl[j], op[j + 1])
        if gap_hi > gap_lo:
            new_week = wk[j + 1] != wk[j]
            out.append(("nwog" if new_week else "ndog", gap_hi, gap_lo, k + 1, (60 if new_week else 5) * 1380))
        if wk[j + 1] != wk[j]:
            m = wk == wk[j]
            out.append(("pwh", hi[m].max(), hi[m].max(), k, 5 * 1380))
            out.append(("pwl", lo[m].min(), lo[m].min(), k, 5 * 1380))
    return out


def simulate(h, l, c, e: int, end: int, entry: float, stop: float, d: int, rr: float = 2.0):
    """Plain trade from 1m bar e to the flat bar `end`. Returns (R before costs, exit code 1 target / -1 stop / 0 time, bars held)."""
    risk = (entry - stop) * d
    tgt = entry + d * rr * risk
    if d > 0:
        s_hit, t_hit = l[e:end + 1] <= stop, h[e:end + 1] >= tgt
    else:
        s_hit, t_hit = h[e:end + 1] >= stop, l[e:end + 1] <= tgt
    t_hit[0] = False
    si = int(np.argmax(s_hit)) if s_hit.any() else -1
    ti = int(np.argmax(t_hit)) if t_hit.any() else -1
    if si >= 0 and (ti < 0 or si <= ti):
        return -1.0, -1, si
    if ti >= 0:
        return rr, 1, ti
    return (c[end] - entry) * d / risk, 0, end - e


def build(sym: str, years=None, seed: int = 7) -> pd.DataFrame:
    t0 = time.time()
    df1 = load(sym)
    idx = df1.index
    ts_ns = idx.values.astype("datetime64[ns]").astype("int64")
    o, h, l, c = (df1[k].to_numpy(float) for k in ("open", "high", "low", "close"))
    # D89: when the frame carries `adj` (back-adjusted price minus traded price), every PERCENT quantity is taken of the
    # traded price (price - adj): the fixed stop, the control's minimum shift, height_pct, risk_a_pct, f30 / f60 / f120.
    # Levels, fills and point differences stay on the back-adjusted series. Without the column nothing changes.
    adj = df1["adj"].to_numpy(float) if "adj" in df1.columns else np.zeros(len(df1))
    mod = (idx.hour * 60 + idx.minute).to_numpy()
    cal = idx.tz_localize(None).normalize().values.astype("datetime64[D]")
    tdate = trade_date(idx)
    # the flat bar of each calendar day: its last bar at or before 15:59
    ok = mod <= T_FLAT
    pos = np.arange(len(idx))
    flat_of_day = pd.Series(np.where(ok, pos, -1)).groupby(cal).transform("max").to_numpy()
    tick, rt_cost = TICK[sym], 2 * SIDE_USD / PT_USD[sym]
    rng = np.random.default_rng(seed)
    daily = bars(df1, 1380)

    zones = []          # (type, tf, kind or 0, top, bottom, known 1m index, life)
    for tf, (mins, life) in TFS.items():
        b = daily if tf == "D" else bars(df1, mins)
        ends = b["end"].values.astype("datetime64[ns]").astype("int64")
        for typ, z in detect(b, tf):
            k = int(np.searchsorted(ts_ns, ends[z.i]))
            zones.append((typ, tf, 1 if z.kind == "bull" else -1, float(z.top), float(z.bottom), k, life))
        print(f"{sym} {tf}: {len(zones)} arrays so far, {time.time() - t0:.0f}s", flush=True)
    for typ, top, bot, k, life in level_zones(df1, daily, ts_ns):
        zones.append((typ, "lvl", 0, float(top), float(bot), int(k), life))

    y0, y1 = years or (0, 9999)
    rows = []
    n = len(idx)
    for zid, (typ, tf, kind, top, bot, k0, life) in enumerate(zones):
        if k0 >= n - 2:
            continue
        yr = int(str(tdate[k0])[:4])
        if yr < y0 - 1 or yr > y1:
            continue
        height = top - bot
        px0 = o[k0]
        if kind == 0:                                           # a level: support from above, resistance from below
            kind_ = 1 if px0 > top else (-1 if px0 < bot else 0)
            if kind_ == 0:
                continue
        else:
            kind_ = kind
        shift = max(height, 0.0002 * (px0 - adj[k0])) * rng.uniform(1.5, 4.0) * rng.choice((-1.0, 1.0))
        for ctrl in (0, 1):
            t_, b_ = top, bot
            if ctrl:
                t_, b_ = top + shift, bot + shift
                if (kind_ > 0 and px0 < b_) or (kind_ < 0 and px0 > t_):      # moved to the wrong side of price: move it the other way
                    t_, b_ = top - shift, bot - shift
            near, far = (t_, b_) if kind_ > 0 else (b_, t_)
            pre = (px0 <= near) if kind_ > 0 else (px0 >= near)             # price is already at or inside it when it is known
            end_k = min(n, k0 + life)
            hit = (l[k0:end_k] <= near) if kind_ > 0 else (h[k0:end_k] >= near)
            if not hit.any():
                continue
            e = k0 + int(np.argmax(hit))
            if not (T_OPEN <= mod[e] <= T_LAST):
                continue
            fl = int(flat_of_day[e])
            if fl <= e:
                continue
            if not (y0 <= int(str(tdate[e])[:4]) <= y1):
                continue
            entry = min(near, o[e]) if kind_ > 0 else max(near, o[e])
            stop_a = far - kind_ * tick
            risk_a = (entry - stop_a) * kind_
            r_a = x_a = n_a = np.nan
            if height > 0 and risk_a > 0:
                r_a, x_a, n_a = simulate(h, l, c, e, fl, entry, stop_a, kind_)
            tpe = entry - adj[e]                                            # the traded entry price
            risk_b = FIX_PCT * tpe
            r_b, x_b, n_b = simulate(h, l, c, e, fl, entry, entry - kind_ * risk_b, kind_)
            f = [(c[min(e + m, fl)] - entry) * kind_ / tpe * 100 for m in (30, 60, 120)]
            rows.append((zid, ctrl, typ, tf, kind_, idx[e], tdate[e], int(mod[e]), t_, b_, entry, height / tpe * 100,
                         e - k0, bool(pre), risk_a / tpe * 100 if height > 0 else np.nan, r_a, x_a, n_a,
                         rt_cost / risk_a if (height > 0 and risk_a > 0) else np.nan, r_b, x_b, n_b, rt_cost / risk_b, *f))
        if zid % 200000 == 0:
            print(f"{sym} events: array {zid}/{len(zones)}, {len(rows)} rows, {time.time() - t0:.0f}s", flush=True)
    cols = ["zid", "ctrl", "type", "tf", "dir", "ts", "date", "mod", "top", "bottom", "entry", "height_pct", "age_min", "pre",
            "risk_a_pct", "r_a", "exit_a", "bars_a", "cost_a", "r_b", "exit_b", "bars_b", "cost_b", "f30", "f60", "f120"]
    ev = pd.DataFrame(rows, columns=cols)
    ev.insert(0, "sym", sym)
    ev["date"] = pd.to_datetime(ev["date"])
    ev["session"] = pd.cut(ev["mod"], [0, 300, 570, 720, 810, 2000], right=False,
                           labels=["london", "pre", "am", "lunch", "pm"]).astype(str)
    print(f"{sym}: {len(ev)} rows in {time.time() - t0:.0f}s", flush=True)
    return ev


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("sym")
    ap.add_argument("--years", nargs=2, type=int)
    ap.add_argument("--out", default=str(OUT))
    a = ap.parse_args()
    ev = build(a.sym, a.years)
    Path(a.out).mkdir(parents=True, exist_ok=True)
    tag = f"_{a.years[0]}-{a.years[1]}" if a.years else ""
    ev.to_parquet(Path(a.out) / f"events_{a.sym}{tag}.parquet")
