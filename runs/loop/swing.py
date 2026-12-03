"""Improvement loop: Mase's two models as SWING trades held across days (cycle 28, D51).

The reviewer's read after 27 cycles: real events show +0.02 to +0.05 R before costs against 0.04 to 0.08 R of costs at
the 0.20% stop. Here the stop is never under 0.5% of the traded price, so $5 a side is about 0.01 R, and the trade is
held across days. New parent-less bases; nothing here layers on an old row.
Written to .../loop/swing/events_{SYM}.parquet; `enrich.py --folder .../loop/swing` adds the context columns.

    python3 runs/loop/swing.py                      # about a minute a market
    python3 runs/loop/swing.py --power BATCH.json   # trades, weeks and standard errors of each row, NO means

The multi-day simulator (`sim_multi`), all stated so a reader can disagree:
- prices: the back-adjusted fixed-roll 1m series. A roll happens at an 18:00 open and the adjusted series is
  continuous in profit and loss across it (the old and new contracts' spread is taken out), so a held position's
  points are right. Each roll crossed while the trade is open is charged one more round trip ($10 a contract):
  `rolls`, inside `cost_a` / `cost_b`. Futures carry no financing charge beyond that spread.
- percentages (the 0.5% floor, `risk_a_pct`, `height_pct`) are taken on the TRADED price (adjusted price minus the
  adjustment), not on the back-adjusted price (D27).
- gaps: a bar after the entry bar that OPENS beyond the stop is filled at that open (worse than -1 R; `gap` = 1).
  A bar that opens beyond the target is filled at the target (no windfall). In the entry bar the stop can be hit but
  not the target; a later bar holding both counts as the stop.
- time exit: the 15:59 close of the last trading day of the hold (240m events: 10 trading days after the entry day;
  daily, weekly and monthly events: 30).
- entries only 02:00 to 15:30 New York; a level first filled outside those hours is dropped, never re-used.
- limit fills (OTE levels, the gap tap, placebo levels too): only by a 1m bar that trades a tick THROUGH the level, at
  the level, or at the bar's open when it opens beyond the level (D46).

Events (bullish side; bearish mirrored; "our interpretation" where ICT leaves judgment), `fam` and `tf`:
- fam 'ote', OTE on a range (Mase 2026-12-02 23:50 UTC; models digest 1.8). A limit at 38.2 / 50 (placebos) / 61.8 /
  70.5 / 78.6% of the range back from its end (`type` f382 ... f786), first touch only, no trade once the range's end
  is exceeded. Target = the range's end ("exit at the opposite end of the range").
  tf '240m', 'D': the leg from ote.py (a 3-bar swing high that exceeds the one before it; the leg runs from the lowest
  low between them), known when the next candle closes; life 10 / 30 trading days.
  tf 'pw': the previous week's range, direction set by which extreme came last; entries this week.
  tf 'pm': the previous calendar month's range, entries this month.
- fam 'irl', internal to external liquidity and back (Mase 23:53 UTC), on 240m and daily candles as in irl.py:
  'i2e' = first tap of a fair value gap, target the extreme made since the gap formed; 'i2e_pl' = the same at a
  made-up gap moved 1.5 to 4 heights away. 'e2i' = a swing high / low traded through and closed back inside (1m close)
  within one candle of that timeframe, entry at the next open, target the nearest untapped opposing gap ahead;
  'e2i_pl' = the same at a made-up level. Gap life 10 / 30 trading days.
- trade A (r_a): stop one tick beyond the range's origin / the gap's far edge / the sweep's extreme, WIDENED to 0.5%
  of the traded price when it is nearer than that (`floor` = 1). Kept only when the target is 0.5 to 6 R away.
- trade B (r_b): same entry, stop 0.5% of the traded price, target 2R, same hold (the loop's controls run on it).
- control (ctrl = 1): the mirrored trade (same entry, opposite side, same stop and target distance).
Swing trades overlap in time and the three markets move together: `date` is the entry's trading date and `week` its
Monday. Trades are held up to 30 trading days, so neighbouring weeks share most of a holding period: the t-stat that
decides has one cluster per entry calendar MONTH (`cluster_stats`, `--power`, batch pass rule); the week-clustered and
the ledger's day-clustered figures are upper bounds.
"""
from __future__ import annotations

import json
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import events as E  # noqa: E402
import ote as O  # noqa: E402

OUT = E.OUT.parent / "swing"
DAY = 1380
LEVELS = {"f382": 0.382, "f500": 0.5, "f618": 0.618, "f705": 0.705, "f786": 0.786}
FLOOR = 0.005
RR_MIN, RR_MAX = 0.5, 6.0
TF = {"240m": (240, 10), "D": (1380, 30)}                  # candle minutes, life and hold in trading days
HOLD_RANGE = 30
COLS = ["zid", "ctrl", "fam", "type", "tf", "dir", "ts", "date", "week", "mod", "top", "bottom", "entry", "height_pct",
        "age_min", "pre", "risk_a_pct", "floor", "rr_a", "r_a", "exit_a", "bars_a", "cost_a", "rolls", "gap", "hold_days",
        "r_b", "exit_b", "bars_b", "cost_b", "f30", "f60", "f120"]


def sim_multi(o, h, l, c, e: int, end: int, entry: float, stop: float, target: float, d: int):
    """One trade from 1m bar e to bar `end`, held across sessions. Returns (R before costs, exit code 1 target /
    -1 stop / 0 time, bars held, gapped). A later bar that opens beyond the stop is filled at its open."""
    risk = (entry - stop) * d
    if d > 0:
        s_hit, t_hit = l[e:end + 1] <= stop, h[e:end + 1] >= target
    else:
        s_hit, t_hit = h[e:end + 1] >= stop, l[e:end + 1] <= target
    t_hit[0] = False
    si = int(np.argmax(s_hit)) if s_hit.any() else -1
    ti = int(np.argmax(t_hit)) if t_hit.any() else -1
    if si >= 0 and (ti < 0 or si <= ti):
        if si > 0 and (o[e + si] - stop) * d < 0:
            return (o[e + si] - entry) * d / risk, -1, si, 1
        return -1.0, -1, si, 0
    if ti >= 0:
        return (target - entry) * d / risk, 1, ti, 0
    return (c[end] - entry) * d / risk, 0, end - e, 0


def fill_bar(adv: np.ndarray, level: float, d: int, tick: float) -> int:
    """First bar whose adverse extreme (low for a long, minus the high for a short) trades a tick THROUGH the limit; -1
    if none. A touch of the level without a trade through it is no fill (D46)."""
    hit = np.flatnonzero(adv <= d * level - tick)
    return int(hit[0]) if len(hit) else -1


def monday(days: np.ndarray) -> np.ndarray:
    d = days.astype("datetime64[D]")
    return d - ((d.view("int64") - 4) % 7).astype("timedelta64[D]")


def build(sym: str, df1: pd.DataFrame | None = None, meta: pd.DataFrame | None = None, seed: int = 7) -> pd.DataFrame:
    t0 = time.time()
    if df1 is None:
        df1 = E.load(sym)
        meta = pd.read_parquet(E.DATA / f"{sym}_1min_dbmeta.parquet")
    idx = df1.index
    o, h, l, c = (df1[k].to_numpy(float) for k in ("open", "high", "low", "close"))
    adj = meta["adj"].to_numpy(float)
    rollc = np.cumsum(meta["roll"].to_numpy(bool))
    n1 = len(idx)
    mod = (idx.hour * 60 + idx.minute).to_numpy()
    td = E.trade_date(idx)
    days, d_start, di = np.unique(td, return_index=True, return_inverse=True)
    d_end = np.r_[d_start[1:], n1]
    flat = np.array([a + int(np.flatnonzero(mod[a:b] <= E.T_FLAT)[-1]) if (mod[a:b] <= E.T_FLAT).any() else b - 1
                     for a, b in zip(d_start, d_end)])
    wk = monday(days)
    tick, rt_cost = E.TICK[sym], 2 * E.SIDE_USD / E.PT_USD[sym]
    rng = np.random.default_rng(seed)
    rows, zid = [], 0

    def trade(fam, typ, tf, e, d, entry, stop0, target, top, bottom, height, age, hold):
        """Append the real and the mirrored row; False if the trade is not allowed."""
        if not (E.T_OPEN <= mod[e] <= E.T_LAST):
            return False
        end = int(flat[min(di[e] + hold, len(days) - 1)])
        raw = entry - adj[e]
        risk0 = (entry - stop0) * d
        if end <= e or risk0 <= 0 or raw <= 0:
            return False
        risk_a = max(risk0, FLOOR * raw)
        rr = (target - entry) * d / risk_a
        if not (RR_MIN <= rr <= RR_MAX):
            return False
        risk_b = FLOOR * raw
        for ctrl, dd in ((0, d), (1, -d)):
            r_a, x_a, n_a, g_a = sim_multi(o, h, l, c, e, end, entry, entry - dd * risk_a, entry + dd * rr * risk_a, dd)
            r_b, x_b, n_b, _ = sim_multi(o, h, l, c, e, end, entry, entry - dd * risk_b, entry + dd * 2 * risk_b, dd)
            ro_a, ro_b = int(rollc[e + n_a] - rollc[e]), int(rollc[e + n_b] - rollc[e])
            f = [(c[min(e + m, end)] - entry) * dd / raw * 100 for m in (30, 60, 120)]
            rows.append((zid, ctrl, fam, typ, tf, dd, idx[e], days[di[e]], wk[di[e]], int(mod[e]), top, bottom, entry,
                         height / raw * 100, age, False, risk_a / raw * 100, int(risk_a > risk0), rr, r_a, x_a, n_a,
                         rt_cost * (1 + ro_a) / risk_a, ro_a, g_a, int(di[e + n_a] - di[e]),
                         r_b, x_b, n_b, rt_cost * (1 + ro_b) / risk_b, *f))
        return True

    def ote(tf, d, org, ext, a0, s, k1, hold, open_check):
        """Limits on the range org -> ext. Scan for the first touch from bar a0; entries allowed from bar s to k1."""
        nonlocal zid
        height = (ext - org) * d
        if a0 >= k1 or height <= 0:
            zid += len(LEVELS)
            return
        adv = l[a0:k1] if d > 0 else -h[a0:k1]
        fav = h[a0:k1] if d > 0 else -l[a0:k1]
        beyond = np.flatnonzero(fav > d * ext)
        c0 = int(beyond[0]) if len(beyond) else len(fav)
        for typ, frac in LEVELS.items():
            zid += 1
            level = ext - d * frac * height
            if open_check and d * o[a0] <= d * level:
                continue
            hit = fill_bar(adv[:c0 + 1], level, d, tick)
            if hit < 0 or hit >= c0 or a0 + hit < s:
                continue
            e = a0 + hit
            trade("ote", typ, tf, e, d, level if d * o[e] >= d * level else o[e], org - d * tick, ext, max(org, ext), min(org, ext), height, e - s, hold)

    # --- OTE on 240m / daily legs
    cand = {}
    for tf, (minutes, life_d) in TF.items():
        b = E.bars(df1, minutes)
        hb, lb = b["high"].to_numpy(float), b["low"].to_numpy(float)
        known = idx.searchsorted(pd.DatetimeIndex(b["end"]))
        cand[tf] = (hb, lb, known)
        for q1, d, org, ext in O.legs(hb, lb):
            k0 = int(known[q1])
            if k0 >= n1 - 2:
                zid += len(LEVELS)
                continue
            ote(tf, d, org, ext, k0, k0, min(k0 + life_d * DAY, n1), life_d, True)
        print(f"{sym} ote {tf}: {len(rows)} rows so far, {time.time() - t0:.0f}s", flush=True)

    # --- OTE on the previous week's / month's range
    def window_range(tf, a, b, s, s_end):
        nonlocal zid
        if b - a < 30 or s >= s_end:
            zid += len(LEVELS)
            return
        ih, il = a + int(np.argmax(h[a:b])), a + int(np.argmin(l[a:b]))
        if ih == il:
            zid += len(LEVELS)
            return
        d = 1 if ih > il else -1
        org, ext, ix = (l[il], h[ih], ih) if d > 0 else (h[ih], l[il], il)
        ote(tf, d, org, ext, ix + 1, s, s_end, HOLD_RANGE, False)

    for tf, key in (("pw", wk), ("pm", days.astype("datetime64[M]"))):
        _, first = np.unique(key, return_index=True)
        last = np.r_[first[1:], len(days)] - 1
        for i in range(1, len(first)):
            window_range(tf, d_start[first[i - 1]], d_end[last[i - 1]], d_start[first[i]], d_end[last[i]])
    print(f"{sym} ote ranges: {len(rows)} rows so far, {time.time() - t0:.0f}s", flush=True)

    # --- internal <-> external liquidity on 240m / daily candles
    for tf, (minutes, life_d) in TF.items():
        hb, lb, known = cand[tf]
        nb, life = len(hb), life_d * DAY
        mean_rng = pd.Series(hb - lb).rolling(50, min_periods=10).mean().shift(1).to_numpy()
        gaps = {1: [], -1: []}
        for d in (1, -1):
            ks = np.flatnonzero(lb[2:] > hb[:-2]) + 2 if d > 0 else np.flatnonzero(hb[2:] < lb[:-2]) + 2
            for k in ks:
                near, far = (lb[k], hb[k - 2]) if d > 0 else (hb[k], lb[k - 2])
                k0 = int(known[k])
                if k0 >= n1 - 2:
                    continue
                k1 = min(k0 + life, n1)
                height = (near - far) * d
                shift = rng.uniform(1.5, 4.0) * max(height, 0.0002 * near)
                tap_real = n1
                for typ, nr, fr in (("i2e", near, far), ("i2e_pl", near - d * shift, far - d * shift)):
                    zid += 1
                    adv = l[k0:k1] if d > 0 else -h[k0:k1]
                    hit = fill_bar(adv, nr, d, tick)
                    if d * o[k0] <= d * nr or hit < 0:
                        if typ == "i2e" and d * o[k0] <= d * nr:
                            tap_real = k0
                        continue
                    e = k0 + hit
                    if typ == "i2e":
                        tap_real = e
                    seen = (h[k0:e].max() if d > 0 else l[k0:e].min()) if e > k0 else (hb[k] if d > 0 else lb[k])
                    ext = max(seen, hb[k]) if d > 0 else min(seen, lb[k])
                    trade("irl", typ, tf, e, d, nr if d * o[e] >= d * nr else o[e], fr - d * tick, ext, max(nr, fr), min(nr, fr), height, e - k0, life_d)
                gaps[d].append((k0, tap_real, near))
        g = {d: tuple(np.array([x[j] for x in v]) for j in range(3)) for d, v in gaps.items()}
        for d in (-1, 1):                                        # the trade's side: -1 = short after a swept high
            q = np.arange(1, nb - 1)
            sw = q[(hb[1:-1] > hb[:-2]) & (hb[1:-1] > hb[2:])] if d < 0 else q[(lb[1:-1] < lb[:-2]) & (lb[1:-1] < lb[2:])]
            gk0, gtap, gnear = g[-d]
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
                    s = np.flatnonzero((h[k0:k1] > lvl) if d < 0 else (l[k0:k1] < lvl))
                    if not len(s):
                        continue
                    s = k0 + int(s[0])
                    back = np.flatnonzero((c[s:s + minutes] < lvl) if d < 0 else (c[s:s + minutes] > lvl))
                    if not len(back) or s + int(back[0]) + 1 >= n1:
                        continue
                    r = s + int(back[0])
                    e = r + 1
                    entry = o[e]
                    extreme = h[s:r + 1].max() if d < 0 else l[s:r + 1].min()
                    a, z = np.searchsorted(gk0, s - life), np.searchsorted(gk0, s)
                    ok = (gtap[a:z] > e) & ((gnear[a:z] < entry) if d < 0 else (gnear[a:z] > entry))
                    if not ok.any():
                        continue
                    tgt = gnear[a:z][ok].max() if d < 0 else gnear[a:z][ok].min()
                    trade("irl", typ, tf, e, d, entry, extreme - d * tick, tgt, max(entry, extreme), min(entry, extreme),
                          abs(extreme - lvl), r - s, life_d)
        print(f"{sym} irl {tf}: {len(rows)} rows so far, {time.time() - t0:.0f}s", flush=True)

    ev = pd.DataFrame(rows, columns=COLS)
    ev.insert(0, "sym", sym)
    ev["date"] = pd.to_datetime(ev["date"])
    ev["week"] = pd.to_datetime(ev["week"])
    ev["session"] = pd.cut(ev["mod"], [0, 300, 570, 720, 810, 2000], right=False, labels=["london", "pre", "am", "lunch", "pm"]).astype(str)
    return ev


def load(folder: Path = OUT) -> pd.DataFrame:
    return pd.concat([pd.read_parquet(folder / f"events_{s}.parquet") for s in ("ES", "NQ", "YM")], ignore_index=True)


def cluster_stats(ev: pd.DataFrame, query: str, outcome: str = "r_a") -> dict:
    """Mean net R on 2019-22 and its standard error with one cluster per entry calendar month over all three markets
    (the figure that decides) and per entry week (an upper bound on t)."""
    cost = "cost_a" if outcome == "r_a" else "cost_b"
    s = ev[(ev["date"] >= "2019-01-01") & (ev["date"] <= "2022-12-31") & (ev["ctrl"] == 0)].query(query)
    net = (s[outcome] - s[cost]).to_numpy()
    n = len(net)
    out = dict(trades=n, days=int(s["date"].nunique()), r_net=float(net.mean()) if n else 0.0, floor=float(s["floor"].mean()) if n else 0.0)
    for name, key in (("month", s["date"].values.astype("datetime64[M]")), ("week", s["week"].values)):
        infl = pd.Series(net - out["r_net"]).groupby(key).sum() / max(n, 1)
        se = float(np.sqrt((infl ** 2).sum()))
        out.update({f"{name}s": int(len(infl)), f"se_{name}": se, f"t_{name}": out["r_net"] / se if se else 0.0})
    return out


def power(batch_path: str):
    """The power line: what each row could find, from counts and standard errors only. No mean is printed."""
    import gates as G
    batch = json.loads(Path(batch_path).read_text())
    ev = load()
    need = G.bar(G.Ledger().n + len(batch["hypotheses"]))
    for hyp in batch["hypotheses"]:
        w = cluster_stats(ev, hyp["query"], hyp.get("outcome", "r_a"))
        print(f"{hyp['name'][:44]:<44} trades {w['trades']:>5} days {w['days']:>4} months {w['months']:>2} weeks {w['weeks']:>3} "
              f"floor {w['floor']:.2f} se month {w['se_month']:.3f} (week {w['se_week']:.3f})  R for t=2: {2 * w['se_month']:.2f}  "
              f"R for the bar ({need:.2f}): {need * w['se_month']:.2f}")


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "--power":
        power(sys.argv[2])
    else:
        OUT.mkdir(parents=True, exist_ok=True)
        for sym in (sys.argv[1:] or ["ES", "NQ", "YM"]):
            build(sym).to_parquet(OUT / f"events_{sym}.parquet")
