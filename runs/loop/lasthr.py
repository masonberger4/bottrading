"""Improvement loop: the 2023 mentorship last-hour model (cycle 47, D67; docs/model_reviews/2023_mentorship.md M5 and
proposal 1). One row per entry, same base columns as events.py (tf = 'lasthr'), plus `win` (window start, minutes of
the New York day) and `mac` (1 = ICT's 15:15-15:45 window, 0 = a placebo window that should NOT work).
Written to .../loop/lasthr/events_{SYM}.parquet; then `enrich.py --folder .../loop/lasthr`. Only 2019-22 is built.

    python3 runs/loop/lasthr.py              # ES NQ YM
    python3 runs/loop/lasthr.py --power      # counts, costs and standard errors only, no mean of any outcome

Definitions ("our interpretation" wherever ICT leaves judgment; fixed before any score):
- windows of 30 minutes; the model is 15:15-15:45 (M5 b). Placebos: the same rule at 10:20, 11:20, 13:40 and 14:20
  (the macro table's placebo starts). `ref` = 15 minutes before the window start (15:00 for the model: "15:00-16:00").
- 1m swing low = a bar from `ref` on whose low is below the bar before and not above the bar after (high: mirrored).
- type 'b' (version B, 030 / 032 ~56:57). Sweep: the first 1m bar inside the window that trades a tick below a swing
  low not yet taken (a bar that takes both a low and a high is skipped). Then the shift "one tick through": the first
  later bar that trades a tick above the most recent swing high that precedes the lowest bar since the sweep. Entry
  (M5 e/f "the gap / order block of the leg"): a buy limit at the top of the leg's fair value gap (middle candle from
  the low bar to the shift bar; FVG_PICK newest or first), else at the open of the last down-close candle in the five
  bars ending at the low bar (the order block). A gap whose middle candle is the shift bar completes one bar later, so
  the order always rests from the second bar after the shift bar to the last bar of the window (no look at the bar
  after the shift before it has closed) and fills when a bar trades a tick THROUGH it, at the limit. A shift with
  neither a gap nor an order block is no trade (and no 'moc' trade either).
  One setup per window. `r_a`: stop one tick below the low, 2R, flat at the 15:59 bar. `r_b`: stop 0.20% away, 2R (in
  the last hour this is close to holding to the close). Shorts mirrored.
- type 'bm' = the same setup entered at the open of the second bar after the shift bar: the entry for a leg that does
  not come back. Same stop.
- type 'moc' (032 ~1:01:00: "no setup by 15:40, expect a 5-8 point run"; M5 h "liquidity not yet engaged that day").
  When no shift has printed by 25 minutes into the window: at the open of that bar, toward the day's high or low
  (09:30 to `ref`) that has not been traded since `ref` and is within MOC_PCT of price; the nearer when both
  qualify. `r_a`: target that level, stop the same distance away (1R), flat at the 15:59 bar. `r_b`: stop 0.20%, 2R.
- in the entry bar a stop can be hit but not the target; a later bar that holds both is the stop (events.simulate).
- costs: $5 a side per contract as R of the trade's own risk (cost_a for r_a, cost_b for r_b).
- control (ctrl = 1): the same entry, stop distance and target distance, side by coin flip.
- `height_pct` = the r_a stop distance as % of price; `age_min` = minutes from the window start to the entry;
  `sweep_mod` = minute of the sweep bar; `wait` = bars from the low bar to the entry; `zone` = 'fvg', 'ob' or ''.
"""
from __future__ import annotations

import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import events as E  # noqa: E402

OUT = E.OUT.parent / "lasthr"
SYMS = ("ES", "NQ", "YM")
YEARS = ("2019-01-01", "2022-12-31")
MODEL, PLACEBO, WLEN, REF = 915, (620, 680, 820, 860), 30, 15
MOC_AT, MOC_PCT = 25, 0.25
FVG_PICK = "newest"
ENTRIES_ONLY = False                                  # True: no trade is simulated, outcome columns are NaN (fidelity counts on 2023-26)
PER_SIDE = False                                      # True: one setup for each side in a window instead of the first sweep only
COLS = ["zid", "ctrl", "type", "tf", "dir", "ts", "date", "mod", "top", "bottom", "entry", "height_pct", "age_min", "pre",
        "risk_a_pct", "r_a", "exit_a", "bars_a", "cost_a", "r_b", "exit_b", "bars_b", "cost_b", "f30", "f60", "f120",
        "win", "mac", "sweep_mod", "wait", "zone"]
OUTCOMES = ["risk_a_pct", "r_a", "exit_a", "bars_a", "cost_a", "r_b", "exit_b", "bars_b", "cost_b", "f30", "f60", "f120"]


def setup_b(o, h, l, c, r0: int, b0: int, b1: int, tick: float, pick: str = "newest", side: int = 0):
    """Version B inside [b0, b1) with swings from r0. Returns None or a dict: d, sweep bar s, low bar lb, shift bar m,
    limit level, zone, first bar the limit rests (live), market entry bar (mk), stop."""
    for j in range(b0, b1):
        took = {}
        for d, x in ((1, l), (-1, h)):
            if side and d != side:
                continue
            y = -d * x                                                # long: y = -low, a swing low is a peak of y
            for k in range(r0 + 1, j - 1):
                if y[k] > y[k - 1] and y[k] >= y[k + 1] and y[k + 1:j].max() < y[k] + tick and y[j] >= y[k] + tick:
                    took[d] = True
                    break
        if len(took) != 1:
            continue
        d = next(iter(took))
        lo_s, hi_s = (l, h) if d > 0 else (-h, -l)                    # in the long frame: lo_s lows, hi_s highs
        s = j
        for m in range(s + 1, b1):
            lb = s + int(np.argmin(lo_s[s:m + 1]))
            if m <= lb:
                continue
            ks = [k for k in range(r0 + 1, lb) if hi_s[k] > hi_s[k - 1] and hi_s[k] >= hi_s[k + 1]]
            if not ks:
                continue
            if hi_s[m] >= hi_s[ks[-1]] + tick:
                gaps = [q for q in range(max(lb, r0 + 1), m + 1) if q + 1 < len(o) and lo_s[q + 1] - hi_s[q - 1] >= tick]
                # the gap whose middle candle is the shift bar needs bar m + 1, so every order rests and every market
                # entry is taken from bar m + 2: nothing about bar m + 1 is used before it has closed (reviewer part 6)
                lvl, zone = None, ""
                if gaps:
                    q = gaps[-1] if pick == "newest" else gaps[0]
                    lvl, zone = float(d * lo_s[q + 1]), "fvg"
                else:
                    cc, oo = (c, o) if d > 0 else (-c, -o)
                    obs = [k for k in range(max(lb - 4, r0), lb + 1) if cc[k] < oo[k]]
                    if obs:
                        lvl, zone = float(d * oo[obs[-1]]), "ob"
                return dict(d=d, s=s, lb=lb, m=m, lvl=lvl, zone=zone, live=m + 2, mk=m + 2, stop=float(d * (lo_s[lb] - tick)))
        return dict(d=d, s=s, lb=None, m=None)                        # swept, no shift inside the window
    return None


def build(sym: str, seed: int = 7) -> pd.DataFrame:
    t0 = time.time()
    df1 = E.load(sym)
    df1 = df1[(df1.index >= pd.Timestamp(YEARS[0], tz=df1.index.tz)) & (df1.index < pd.Timestamp(YEARS[1], tz=df1.index.tz) + pd.Timedelta(days=1))]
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
        return int(np.searchsorted(key, day * 1440 + m))

    rows, zid = [], 0
    for day in np.unique(day_i):
        if pd.Timestamp(int(day), unit="D").weekday() > 4:
            continue
        for w0 in (MODEL,) + PLACEBO:
            r0, b0, b1 = at(day, w0 - REF), at(day, w0), at(day, w0 + WLEN + 1)
            if b1 >= n1 or b1 - r0 < REF + WLEN - 3 or mod[r0] != w0 - REF or day_i[b1 - 1] != day:
                continue
            fl = int(flat_of_day[b0])
            if fl <= b1:
                continue
            ev = []          # (type, entry bar, dir, entry, stop A, rr A, sweep_mod, wait, zone)
            sbs = [setup_b(o, h, l, c, r0, b0, b1, tick, FVG_PICK, sd) for sd in ((1, -1) if PER_SIDE else (0,))]
            sbs = [sb for sb in sbs if sb and sb["m"] is not None]
            for sb in sbs:
                d, lvl = sb["d"], sb["lvl"]
                if lvl is None:                                       # a shift with no gap and no order block: no order, and no moc either
                    continue
                thru = np.flatnonzero((l[sb["live"]:b1] <= lvl - tick) if d > 0 else (h[sb["live"]:b1] >= lvl + tick))
                if len(thru) and (lvl - sb["stop"]) * d > 0:
                    e = sb["live"] + int(thru[0])
                    ev.append(("b", e, d, lvl, sb["stop"], 2.0, int(mod[sb["s"]]), e - sb["lb"], sb["zone"]))
                if sb["mk"] < b1 and (o[sb["mk"]] - sb["stop"]) * d > 0:
                    ev.append(("bm", sb["mk"], d, o[sb["mk"]], sb["stop"], 2.0, int(mod[sb["s"]]), sb["mk"] - sb["lb"], sb["zone"]))
            e = b0 + MOC_AT
            if e < b1 and mod[e] == w0 + MOC_AT and not any(sb["m"] < e for sb in sbs):
                a = at(day, 570)
                if r0 - a >= 20:
                    px = o[e]
                    cand = []
                    for d, lev, ok in ((1, h[a:r0].max(), h[r0:e].max() < h[a:r0].max()), (-1, l[a:r0].min(), l[r0:e].min() > l[a:r0].min())):
                        dist = (lev - px) * d
                        if ok and tick <= dist <= MOC_PCT / 100 * px:
                            cand.append((dist, d, lev))
                    if cand:
                        dist, d, lev = min(cand)
                        ev.append(("moc", e, d, px, px - d * dist, 1.0, -1, 0, ""))
            for typ, e, d0, entry, stop_a0, rr, smod, wait, zone in ev:
                zid += 1
                risk_a, risk_b = (entry - stop_a0) * d0, E.FIX_PCT * entry
                coin = int(rng.choice((-1, 1)))
                for ctrl, d in ((0, int(d0)), (1, coin)):
                    if ENTRIES_ONLY:
                        r_a = x_a = n_a = r_b = x_b = n_b = np.nan
                        f = [np.nan] * 3
                    else:
                        r_a, x_a, n_a = E.simulate(h, l, c, e, fl, entry, entry - d * risk_a, d, rr=rr)
                        r_b, x_b, n_b = E.simulate(h, l, c, e, fl, entry, entry - d * risk_b, d)
                        f = [(c[min(e + m, fl)] - entry) * d / entry * 100 for m in (30, 60, 120)]
                    rows.append((zid, ctrl, typ, "lasthr", d, idx[e], td[e], int(mod[e]), max(entry, stop_a0), min(entry, stop_a0), entry,
                                 risk_a / entry * 100, int(mod[e]) - w0, False, risk_a / entry * 100, r_a, x_a, n_a, rt_cost / risk_a,
                                 r_b, x_b, n_b, rt_cost / risk_b, *f, w0, int(w0 == MODEL), smod, wait, zone))
    ev = pd.DataFrame(rows, columns=COLS)
    ev.insert(0, "sym", sym)
    ev["date"] = pd.to_datetime(ev["date"])
    ev["session"] = pd.cut(ev["mod"], [0, 300, 570, 720, 810, 2000], right=False, labels=["london", "pre", "am", "lunch", "pm"]).astype(str)
    real = ev[ev["ctrl"] == 0]
    print(f"{sym}: {len(ev)} rows in {time.time() - t0:.0f}s; real rows by type, mac:", real.groupby(["type", "mac"]).size().to_dict(), flush=True)
    return ev


def power() -> None:
    def se(x: pd.DataFrame, col: str) -> float:
        net = x[col] - x["cost_a" if col == "r_a" else "cost_b"]
        g = net.groupby(x["date"].values)
        return float(np.sqrt((((g.sum() - net.mean() * g.count()) / len(x)) ** 2).sum()))
    ev = pd.concat([pd.read_parquet(OUT / f"events_{s}.parquet") for s in SYMS], ignore_index=True)
    ev = ev[ev["ctrl"] == 0]
    for typ in ("b", "bm", "moc"):
        for mac in (1, 0):
            x = ev[(ev["type"] == typ) & (ev["mac"] == mac)]
            if len(x):
                print(f"{typ:<3} {'model' if mac else 'placebo'}: entries {len(x):>5}, dates {x['date'].nunique():>4}, by market {x.groupby('sym').size().to_dict()}, "
                      f"median cost_a {x['cost_a'].median():.3f} R, cost_b {x['cost_b'].median():.3f} R, standard error (R): r_a {se(x, 'r_a'):.3f}, r_b {se(x, 'r_b'):.3f}")


if __name__ == "__main__":
    if "--power" in sys.argv:
        power()
    else:
        OUT.mkdir(parents=True, exist_ok=True)
        for s in SYMS:
            build(s).to_parquet(OUT / f"events_{s}.parquet")
