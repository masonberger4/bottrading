"""Improvement loop: the stack-grid table (D45). Mase 2026-12-03 00:25 UTC: layers may only work stacked together
(PD array + entry + exit + day + bias), so every full stack is scored in one pass instead of one layer at a time.
Plan: /mnt/project-files/mentorship/plan_stack_grid_2026-12-03.md. This file only BUILDS the slot columns; it scores
nothing. Written to .../loop/stack/events_{SYM}.parquet; `enrich.py --folder .../loop/stack` adds the context columns
(time and bias slots are read from those: session, dow, b_draw, pd20_disc, swept).

    python3 runs/loop/stack.py            # about 5 minutes a market

Base events = the first touch of a 5m or 15m fair value gap, order block, inversion gap or breaker from the array table
(real rows only). One row per base event x entry choice x exit choice (when that trade exists), plus its mirrored row.

Definitions (bullish side; bearish mirrored; all "our interpretation"):
- the leg: its low is the lowest 1m low in the 20 candles (of the array's timeframe) before the array was known; its
  high is the highest 1m high from that low to the minute before the first touch. Both are known at the touch.
- entry `tap`: a limit at the array's near edge, placed at the first touch and filled like the other two (a tick
  through). The array table's own tap fills on a touch; a touch-only limit fill is the optimistic kind, so it is not
  used here and all three entries share one fill rule (reviewer, 2026-12-03).
- entry `ce` (consequent encroachment): a limit at the array's midpoint, placed at the first touch. Filled by the first
  1m bar, from the touch bar to 15:30 the same day, whose low is at least one tick BELOW the midpoint (price has to
  trade through the level, not just print it). Fill price = the midpoint, or the bar's open when it opens below it.
- entry `ote`: the array has to overlap the 61.8% to 78.6% retracement of the leg. A limit at the highest price that
  is inside both the array and that zone, placed at the first touch, filled the same way as `ce`.
- stop: 0.20% of the fill price for every choice (the loop's trade B; the zone stop lost 0.15 to 0.64 R to costs in
  cycle 8, and one stop rule keeps the cost in R the same in every cell).
- exit `2r`: target 2R. exit `pd`: target the previous day's high (trading day of the fill; low for shorts).
  exit `sw`: target the leg's high, the opposite end of the range the retracement came from. `pd` and `sw` exist only
  when the target is 0.5 to 6 R from the fill (`rr_a`). All exits are flat at 16:00; in the fill bar the stop can be hit
  but not the target (events.simulate).
- `tgt_before` = 1 when the `pd` / `sw` target was already traded between the touch and the fill (the move the entry
  was waiting for is over). The grid leaves those rows out, a rule fixed before any score.
- `age_min` on the array table is counted in 1m bars (events.py: e - k0), so touch index minus age_min is the bar
  at which the array became known.
- columns: type / tf = the array; `ent`, `ex` = the entry and exit choice; ts / mod / date = the FILL bar, so the
  context columns are taken at the fill; `wait` = 1m bars from the touch to the fill; r_a = this row's trade and
  cost_a its cost; r_b = the same fill with the 2R exit (so the loop's planted control runs unchanged), cost_b = cost_a.
- control (ctrl = 1): the mirrored trade (same fill, opposite side, same stop distance and R target). Second line only.
"""
from __future__ import annotations

import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import events as E  # noqa: E402

OUT = E.OUT.parent / "stack"
BASE_TF = {"5m": 5, "15m": 15}
BASE_TYPES = ["fvg", "ob", "ifvg", "breaker"]
LEG_BARS = 20
OTE_LO, OTE_HI = 0.618, 0.786
RR_MIN, RR_MAX = 0.5, 6.0
COLS = ["zid", "ctrl", "type", "tf", "ent", "ex", "dir", "ts", "date", "mod", "top", "bottom", "entry", "height_pct",
        "age_min", "wait", "tgt_before", "risk_a_pct", "rr_a", "r_a", "exit_a", "bars_a", "cost_a", "r_b", "exit_b", "bars_b", "cost_b"]


def leg(h, l, k0: int, e: int, d: int, tf_min: int) -> tuple[float, float]:
    """(origin, extreme) of the leg an array came from, from bars before the touch bar e only."""
    a = max(0, k0 - LEG_BARS * tf_min)
    if k0 <= a or e <= a:
        return np.nan, np.nan
    if d > 0:
        j = a + int(np.argmin(l[a:k0]))
        return float(l[j]), float(h[j:max(e, j + 1)].max())
    j = a + int(np.argmax(h[a:k0]))
    return float(h[j]), float(l[j:max(e, j + 1)].min())


def limit_fill(o, h, l, e: int, last: int, level: float, d: int, tick: float) -> tuple[int, float]:
    """First 1m bar in [e, last] that trades THROUGH `level` by a tick. Returns (bar, fill price) or (-1, nan)."""
    if last < e:
        return -1, np.nan
    hit = (l[e:last + 1] <= level - tick) if d > 0 else (h[e:last + 1] >= level + tick)
    if not hit.any():
        return -1, np.nan
    j = e + int(np.argmax(hit))
    return j, (min(level, o[j]) if d > 0 else max(level, o[j]))


def entries(o, h, l, e: int, last: int, d: int, top: float, bot: float, origin: float, extreme: float,
            tick: float) -> dict[str, tuple[int, float]]:
    """The fills of the three entry choices for one base event: {choice: (1m bar, price)}; a choice with no fill is absent."""
    out = {}
    for name, level in (("tap", top if d > 0 else bot), ("ce", (top + bot) / 2.0)):
        j, px = limit_fill(o, h, l, e, last, level, d, tick)
        if j >= 0:
            out[name] = (j, px)
    size = (extreme - origin) * d
    if size == size and size > 0:
        z_near, z_far = extreme - d * OTE_LO * size, extreme - d * OTE_HI * size
        lvl = min(top, z_near) if d > 0 else max(bot, z_near)
        inside = (lvl >= max(bot, z_far)) if d > 0 else (lvl <= min(top, z_far))
        if inside:
            j, px = limit_fill(o, h, l, e, last, lvl, d, tick)
            if j >= 0:
                out["ote"] = (j, px)
    return out


def build(sym: str) -> pd.DataFrame:
    t0 = time.time()
    df1 = E.load(sym)
    idx = df1.index
    o, h, l, c = (df1[k].to_numpy(float) for k in ("open", "high", "low", "close"))
    n1 = len(idx)
    mod = (idx.hour * 60 + idx.minute).to_numpy()
    cal = idx.tz_localize(None).normalize().values.astype("datetime64[D]")
    td = E.trade_date(idx)
    pos = np.arange(n1)
    flat_of_day = pd.Series(np.where(mod <= E.T_FLAT, pos, -1)).groupby(cal).transform("max").to_numpy()
    last_of_day = pd.Series(np.where(mod <= E.T_LAST, pos, -1)).groupby(cal).transform("max").to_numpy()
    daily = E.bars(df1, 1380)
    dkey = pd.to_datetime(daily.index).values.astype("datetime64[D]")
    di = np.searchsorted(dkey, td)
    pdh = np.concatenate([[np.nan], daily["high"].to_numpy(float)[:-1]])[di]
    pdl = np.concatenate([[np.nan], daily["low"].to_numpy(float)[:-1]])[di]
    tick, rt_cost = E.TICK[sym], 2 * E.SIDE_USD / E.PT_USD[sym]
    base = pd.read_parquet(E.OUT / f"events_{sym}.parquet")
    base = base[(base["ctrl"] == 0) & base["tf"].isin(list(BASE_TF)) & base["type"].isin(BASE_TYPES)].reset_index(drop=True)
    e_all = idx.get_indexer(pd.DatetimeIndex(base["ts"]))
    rows = []
    for i, (e, d, top, bot, tf, typ, zid, age, hp) in enumerate(zip(
            e_all, base["dir"].to_numpy(), base["top"].to_numpy(float), base["bottom"].to_numpy(float), base["tf"].to_numpy(), base["type"].to_numpy(), base["zid"].to_numpy(),
            base["age_min"].to_numpy(), base["height_pct"].to_numpy(float))):
        e, d = int(e), int(d)
        fl = int(flat_of_day[e])
        if e < 0 or fl <= e:
            continue
        origin, extreme = leg(h, l, e - int(age), e, d, BASE_TF[tf])
        for ent, (j, px) in entries(o, h, l, e, int(last_of_day[e]), d, top, bot, origin, extreme, tick).items():
            if fl <= j:
                continue
            risk = E.FIX_PCT * px
            lvl = {"2r": px + d * 2.0 * risk, "pd": pdh[j] if d > 0 else pdl[j], "sw": extreme}
            base_b = {}
            for ex, tgt in lvl.items():
                rr = (tgt - px) * d / risk if tgt == tgt else np.nan
                if ex != "2r" and not (RR_MIN <= rr <= RR_MAX):
                    continue
                rr = 2.0 if ex == "2r" else rr
                gone = int(ex != "2r" and j > e and ((h[e:j].max() >= tgt) if d > 0 else (l[e:j].min() <= tgt)))
                for ctrl, dd in ((0, d), (1, -d)):
                    r_a, x_a, n_a = E.simulate(h, l, c, j, fl, px, px - dd * risk, dd, rr=rr)
                    if ex == "2r":
                        base_b[ctrl] = (r_a, x_a, n_a)
                    r_b, x_b, n_b = base_b[ctrl]
                    rows.append((zid, ctrl, typ, tf, ent, ex, dd, idx[j], td[j], int(mod[j]), top, bot, px, hp, age, j - e, gone,
                                 E.FIX_PCT * 100, rr, r_a, x_a, n_a, rt_cost / risk, r_b, x_b, n_b, rt_cost / risk))
        if i % 100000 == 0:
            print(f"{sym}: base event {i}/{len(base)}, {len(rows)} rows, {time.time() - t0:.0f}s", flush=True)
    ev = pd.DataFrame(rows, columns=COLS)
    ev.insert(0, "sym", sym)
    ev["date"] = pd.to_datetime(ev["date"])
    ev["pre"] = False                                           # gates.evaluate drops rows with pre = True; none here
    ev["session"] = pd.cut(ev["mod"], [0, 300, 570, 720, 810, 2000], right=False,
                           labels=["london", "pre", "am", "lunch", "pm"]).astype(str)
    print(f"{sym}: {len(ev)} rows in {time.time() - t0:.0f}s; real rows by entry / exit:",
          ev[ev["ctrl"] == 0].groupby(["ent", "ex"]).size().to_dict(), flush=True)
    return ev


if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    for s in (sys.argv[1:] or ["ES", "NQ", "YM"]):
        build(s).to_parquet(OUT / f"events_{s}.parquet")
