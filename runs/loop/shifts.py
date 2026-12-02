"""Improvement loop: the market structure shift as its own event (cycle 9; reviewer D17: the array table cannot prove
edges of the size it shows, so a different event type and different exits).

One row for every 5m / 15m candle that is the FIRST to CLOSE beyond an old swing high (long) or swing low (short), with
an entry in the direction of the break at the open of the next 1m bar. This is a continuation entry: the array and sweep
tables both fade a move, this one follows it. Same columns as events.py so gates.py and cycle.py work unchanged, plus
two more exits. Written to .../loop/shifts/events_{SYM}.parquet; `enrich.py --folder .../loop/shifts` adds the context.

    python3 runs/loop/shifts.py            # all three markets, a few minutes each

Definitions (all "our interpretation"):
- swing high: a candle whose high is above the high of the candle on each side; known when the candle after it closes.
  It lives for one trading day (1,380 minutes). Swing low likewise.
- shift (type 'mss'): the first candle after that to close above the swing high (below the swing low). When one candle
  closes through several swings only the oldest is kept, so there is one event per candle and side.
- entry: the open of the 1m bar after the breaking candle closes, 02:00-15:30 only.
- trade A (r_a): stop one tick beyond the extreme of the leg (lowest low since the swing high formed, for a long), 2R, flat 16:00.
- trade B (r_b): stop 0.20% away, 2R, flat at 16:00.
- trade C (r_c): stop 0.20% away, target 1R, flat at 16:00.        trade D (r_d): stop 0.20% away, no target, flat after 60 minutes.
  C and D have the same risk as B, so they are charged cost_b (gates.evaluate uses cost_b for every outcome but r_a).
- height_pct = the breaking candle's range, % of price. disp = that range over the mean range of the 50 candles before it.
  age_min = minutes from the swing being known to the entry. leg_pct = entry to the leg extreme, % of price.
- control (ctrl = 1): the same procedure on a random level, the swing moved by 0.5 to 2 mean candle ranges, kept on the
  far side of price. It answers "is it the swing, or any price a candle closes through?".
"""
from __future__ import annotations

import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import events as E  # noqa: E402

OUT = E.OUT.parent / "shifts"
TFS = {"5m": 5, "15m": 15}
LIFE_MIN = 1380
COLS = ["zid", "ctrl", "type", "tf", "dir", "ts", "date", "mod", "top", "bottom", "entry", "height_pct", "age_min", "pre",
        "risk_a_pct", "r_a", "exit_a", "bars_a", "cost_a", "r_b", "exit_b", "bars_b", "cost_b", "f30", "f60", "f120",
        "r_c", "r_d", "disp", "leg_pct"]


def build(sym: str, seed: int = 7) -> pd.DataFrame:
    t0 = time.time()
    df1 = E.load(sym)
    idx = df1.index
    ts_ns = idx.values.astype("datetime64[ns]").astype("int64")
    o, h, l, c = (df1[k].to_numpy(float) for k in ("open", "high", "low", "close"))
    n1 = len(idx)
    mod = (idx.hour * 60 + idx.minute).to_numpy()
    cal = idx.tz_localize(None).normalize().values.astype("datetime64[D]")
    td = E.trade_date(idx)
    flat_of_day = pd.Series(np.where(mod <= E.T_FLAT, np.arange(n1), -1)).groupby(cal).transform("max").to_numpy()
    tick, rt_cost = E.TICK[sym], 2 * E.SIDE_USD / E.PT_USD[sym]
    rng = np.random.default_rng(seed)
    rows, zid = [], 0
    for tf, mins in TFS.items():
        b = E.bars(df1, mins)
        H, Lo, C = (b[k].to_numpy(float) for k in ("high", "low", "close"))
        n = len(b)
        k_end = np.searchsorted(ts_ns, b["end"].values.astype("datetime64[ns]").astype("int64"))   # first 1m bar after the candle
        k_start = np.searchsorted(ts_ns, b.index.values.astype("datetime64[ns]").astype("int64"))
        rngm = pd.Series(H - Lo).rolling(50, min_periods=10).mean().shift(1).to_numpy()
        life = LIFE_MIN // mins
        sh = np.flatnonzero((H[1:-1] > H[:-2]) & (H[1:-1] > H[2:])) + 1
        sl = np.flatnonzero((Lo[1:-1] < Lo[:-2]) & (Lo[1:-1] < Lo[2:])) + 1
        swings = sorted([(int(j), 1, H[j]) for j in sh] + [(int(j), -1, Lo[j]) for j in sl])
        done = set()
        for j, d, level in swings:
            zid += 1
            a = j + 2
            if a >= n or not rngm[j] > 0:
                continue
            shift = rngm[j] * rng.uniform(0.5, 2.0) * rng.choice((-1.0, 1.0))
            for ctrl in (0, 1):
                lv = level
                if ctrl:
                    lv = level + shift
                    if (lv - C[j + 1]) * d <= 0:
                        lv = level - shift
                if (lv - C[j + 1]) * d <= 0:                    # price already closed beyond it when it became known
                    continue
                seg = C[a:min(n, a + life)]
                thru = (seg > lv) if d > 0 else (seg < lv)
                if not thru.any():
                    continue
                k = a + int(np.argmax(thru))
                e = int(k_end[k])
                if e >= n1 or (e, d, ctrl) in done or not (E.T_OPEN <= mod[e] <= E.T_LAST):
                    continue
                if ts_ns[e] - ts_ns[k_start[k]] > (mins + 5) * 60e9:   # the next bar is after a break in the data or the close
                    continue
                fl = int(flat_of_day[e])
                if fl <= e:
                    continue
                done.add((e, d, ctrl))
                entry = o[e]
                s0 = int(k_start[j])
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
                f = [(c[min(e + m, fl)] - entry) * d / entry * 100 for m in (30, 60, 120)]
                rows.append((zid, ctrl, "mss", tf, d, idx[e], td[e], int(mod[e]), lv, lv, entry, (H[k] - Lo[k]) / entry * 100,
                             e - int(k_end[j + 1]), False, risk_a / entry * 100 if risk_a > 0 else np.nan, r_a, x_a, n_a, cost_a,
                             r_b, x_b, n_b, rt_cost / risk_b, *f, r_c, r_d, (H[k] - Lo[k]) / rngm[k] if rngm[k] > 0 else np.nan,
                             abs(entry - ext) / entry * 100))
        print(f"{sym} {tf}: {len(rows)} rows so far, {time.time() - t0:.0f}s", flush=True)
    ev = pd.DataFrame(rows, columns=COLS)
    ev.insert(0, "sym", sym)
    ev["date"] = pd.to_datetime(ev["date"])
    ev["session"] = pd.cut(ev["mod"], [0, 300, 570, 720, 810, 2000], right=False, labels=["london", "pre", "am", "lunch", "pm"]).astype(str)
    print(f"{sym}: {len(ev)} shift rows in {time.time() - t0:.0f}s", flush=True)
    return ev


if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    for s in (sys.argv[1:] or ["ES", "NQ", "YM"]):
        build(s).to_parquet(OUT / f"events_{s}.parquet")
