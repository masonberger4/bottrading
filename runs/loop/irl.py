"""Improvement loop: internal to external liquidity and back (cycle 20, D37; Mase 2026-12-02 23:53 UTC: "price moves
from internal liquidity to external liquidity or external liquidity to internal liquidity").
Internal = a fair value gap inside the range; external = a swing high / low. Two events on 15m and 60m candles, each with
a placebo. One row per event. Same columns as events.py (tf = the candle timeframe), plus `rr_a`.
Written to .../loop/irl/events_{SYM}.parquet; `enrich.py --folder .../loop/irl` adds the context columns.

    python3 runs/loop/irl.py              # under a minute a market
    python3 runs/loop/irl.py --tf2        # the 5m and 240m neighbours (gap life 1 / 5 trading days), folder irl2

Definitions (bullish side; bearish mirrored; all "our interpretation"):
- fair value gap: candle k's low is above candle k-2's high; the gap is (high[k-2], low[k]), known when candle k closes.
  Untapped until a 1m bar trades down to its top. Life: 1 trading day (15m), 3 (60m).
- swing high: a candle whose high is above the high of the candle on each side, known when the next candle closes.
- type 'i2e' (internal to external): the first tap of a bullish gap. Limit at the gap's top, stop one tick below the
  gap's bottom, target = the highest high made since the gap formed (the external high above). 02:00-15:30.
- type 'i2e_pl' (placebo): the same trade at a made-up gap, the real one moved down by 1.5 to 4 times its height
  (at least 0.02% of price), same target.
- type 'e2i' (external to internal), short: a swing high is traded through, then within 30 minutes a 1m bar closes
  back below it. Short at the next open, stop one tick above the sweep's extreme, target = the top of the nearest
  untapped bullish gap below the entry (same timeframe, formed before the sweep, still alive).
- type 'e2i_pl' (placebo): the same with a made-up high, the real swing high moved up by 0.5 to 2 mean candle ranges.
- trade A (r_a): as above, flat 16:00. Kept only when the target is 0.5 to 6 R away (`rr_a`).
  trade B (r_b): same entry, stop 0.20% away, 2R, flat 16:00 (so the loop's controls run unchanged).
- height_pct = the gap's height (i2e) / how far the sweep went beyond the high (e2i), % of price.
  age_min = minutes from the gap being known to the tap (i2e) / from the sweep to the close back (e2i).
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

OUT = E.OUT.parent / "irl"
DAY = 1380
TFS = {"15m": (15, DAY), "60m": (60, 3 * DAY)}
TFS2 = {"5m": (5, DAY), "240m": (240, 5 * DAY)}             # cycle 21 (D42): H0272's neighbours, written to .../loop/irl2
OUT2 = E.OUT.parent / "irl2"
RR_MIN, RR_MAX = 0.5, 6.0
RECLAIM = 30
COLS = ["zid", "ctrl", "type", "tf", "dir", "ts", "date", "mod", "top", "bottom", "entry", "height_pct", "age_min", "pre",
        "risk_a_pct", "r_a", "exit_a", "bars_a", "cost_a", "r_b", "exit_b", "bars_b", "cost_b", "f30", "f60", "f120", "rr_a"]


def build(sym: str, seed: int = 7, tfs: dict = TFS) -> pd.DataFrame:
    t0 = time.time()
    df1 = E.load(sym)
    idx = df1.index
    o, h, l, c = (df1[k].to_numpy(float) for k in ("open", "high", "low", "close"))
    n1 = len(idx)
    mod = (idx.hour * 60 + idx.minute).to_numpy()
    cal = idx.tz_localize(None).normalize().values.astype("datetime64[D]")
    td = E.trade_date(idx)
    flat_of_day = pd.Series(np.where(mod <= E.T_FLAT, np.arange(n1), -1)).groupby(cal).transform("max").to_numpy()
    tick, rt_cost = E.TICK[sym], 2 * E.SIDE_USD / E.PT_USD[sym]
    rng = np.random.default_rng(seed)
    rows, zid = [], 0

    def trade(typ, tf, e, d, entry, stop, target, height, age):
        """Append the real and the mirrored row; False if the trade is not allowed."""
        fl = int(flat_of_day[e])
        risk_a = (entry - stop) * d
        if not (E.T_OPEN <= mod[e] <= E.T_LAST) or fl <= e or risk_a <= 0:
            return False
        rr = (target - entry) * d / risk_a
        if not (RR_MIN <= rr <= RR_MAX):
            return False
        risk_b = E.FIX_PCT * entry
        for ctrl, dd in ((0, d), (1, -d)):
            r_a, x_a, n_a = E.simulate(h, l, c, e, fl, entry, entry - dd * risk_a, dd, rr=rr)
            r_b, x_b, n_b = E.simulate(h, l, c, e, fl, entry, entry - dd * risk_b, dd)
            f = [(c[min(e + m, fl)] - entry) * dd / entry * 100 for m in (30, 60, 120)]
            rows.append((zid, ctrl, typ, tf, dd, idx[e], td[e], int(mod[e]), max(entry, stop), min(entry, stop), entry,
                         height / entry * 100, age, False, risk_a / entry * 100, r_a, x_a, n_a, rt_cost / risk_a,
                         r_b, x_b, n_b, rt_cost / risk_b, *f, rr))
        return True

    for tf, (minutes, life) in tfs.items():
        b = E.bars(df1, minutes)
        hb, lb = b["high"].to_numpy(float), b["low"].to_numpy(float)
        nb = len(hb)
        known = idx.searchsorted(pd.DatetimeIndex(b["end"]))
        mean_rng = pd.Series(hb - lb).rolling(50, min_periods=10).mean().shift(1).to_numpy()
        gaps = {1: [], -1: []}                                   # d -> (k0, tap bar or n1, near edge) of every real gap
        for d in (1, -1):
            ks = np.flatnonzero(lb[2:] > hb[:-2]) + 2 if d > 0 else np.flatnonzero(hb[2:] < lb[:-2]) + 2
            for k in ks:
                near, far = (lb[k], hb[k - 2]) if d > 0 else (hb[k], lb[k - 2])
                k0 = int(known[k])
                if k0 >= n1 - 2:
                    continue
                k1 = min(k0 + life, n1)
                height = (near - far) * d
                u = rng.uniform(1.5, 4.0)
                shift = u * max(height, 0.0002 * near)
                tap_real = n1
                for typ, nr, fr in (("i2e", near, far), ("i2e_pl", near - d * shift, far - d * shift)):
                    zid += 1
                    adv = l[k0:k1] if d > 0 else -h[k0:k1]
                    hit = np.flatnonzero(adv <= d * nr)
                    if d * o[k0] <= d * nr or not len(hit):
                        if typ == "i2e" and d * o[k0] <= d * nr:
                            tap_real = k0
                        continue
                    e = k0 + int(hit[0])
                    if typ == "i2e":
                        tap_real = e
                    seen = (h[k0:e].max() if d > 0 else l[k0:e].min()) if e > k0 else (hb[k] if d > 0 else lb[k])
                    ext = max(seen, hb[k]) if d > 0 else min(seen, lb[k])
                    trade(typ, tf, e, d, nr, fr - d * tick, ext, height, e - k0)
                gaps[d].append((k0, tap_real, near))
        g = {d: (np.array([x[0] for x in v]), np.array([x[1] for x in v]), np.array([x[2] for x in v])) for d, v in gaps.items()}
        for d in (-1, 1):                                        # d = the trade's side: -1 = short after a swept high
            q = np.arange(1, nb - 1)
            sw = q[(hb[1:-1] > hb[:-2]) & (hb[1:-1] > hb[2:])] if d < 0 else q[(lb[1:-1] < lb[:-2]) & (lb[1:-1] < lb[2:])]
            gk0, gtap, gnear = g[-d]                             # a short targets a BULLISH gap below, and the reverse
            order = np.argsort(gk0, kind="stable")
            gk0, gtap, gnear = gk0[order], gtap[order], gnear[order]
            for qq in sw:
                k0 = int(known[qq + 1]) if qq + 1 < nb else n1
                if k0 >= n1 - 2 or np.isnan(mean_rng[qq]):
                    continue
                k1 = min(k0 + life, n1)
                real = hb[qq] if d < 0 else lb[qq]
                fake = real - d * rng.uniform(0.5, 2.0) * mean_rng[qq]
                for typ, lvl in (("e2i", real), ("e2i_pl", fake)):
                    zid += 1
                    beyond = (h[k0:k1] > lvl) if d < 0 else (l[k0:k1] < lvl)
                    s = np.flatnonzero(beyond)
                    if not len(s):
                        continue
                    s = k0 + int(s[0])
                    back = np.flatnonzero((c[s:s + RECLAIM] < lvl) if d < 0 else (c[s:s + RECLAIM] > lvl))
                    if not len(back) or s + int(back[0]) + 1 >= n1:
                        continue
                    r = s + int(back[0])
                    e = r + 1
                    entry = o[e]
                    extreme = h[s:r + 1].max() if d < 0 else l[s:r + 1].min()
                    a, z = np.searchsorted(gk0, s - life), np.searchsorted(gk0, s)        # gaps known before the sweep, still alive
                    ok = (gtap[a:z] > e) & ((gnear[a:z] < entry) if d < 0 else (gnear[a:z] > entry))
                    if not ok.any():
                        continue
                    cand = gnear[a:z][ok]
                    tgt = cand.max() if d < 0 else cand.min()
                    trade(typ, tf, e, d, entry, extreme - d * tick, tgt, abs(extreme - lvl), r - s)
        print(f"{sym} {tf}: {len(rows)} rows so far, {time.time() - t0:.0f}s", flush=True)
    ev = pd.DataFrame(rows, columns=COLS)
    ev.insert(0, "sym", sym)
    ev["date"] = pd.to_datetime(ev["date"])
    ev["session"] = pd.cut(ev["mod"], [0, 300, 570, 720, 810, 2000], right=False, labels=["london", "pre", "am", "lunch", "pm"]).astype(str)
    return ev


if __name__ == "__main__":
    args = [a for a in sys.argv[1:] if a != "--tf2"]
    out, tfs = (OUT2, TFS2) if "--tf2" in sys.argv else (OUT, TFS)
    out.mkdir(parents=True, exist_ok=True)
    for s in (args or ["ES", "NQ", "YM"]):
        build(s, tfs=tfs).to_parquet(out / f"events_{s}.parquet")
