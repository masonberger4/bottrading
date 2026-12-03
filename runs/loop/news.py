"""Improvement loop: the reaction to a scheduled release as the event (cycle 27, design log D49).

A new kind of input: the calendar of known release times (data/mentorship/macro_risk_dates.csv, official pages), not a
price pattern or a clock time that is the same every day. Same columns as events.py so gates.py and cycle.py work
unchanged (tf = 'news'). Then `enrich.py --folder .../loop/news`.

    python3 runs/loop/news.py            # all three markets, under a minute each

Release times T (New York): 08:30 (CPI, employment, PPI, retail sales, PCE, GDP), 10:00 (JOLTS, and PCE on the dates it
moved), 14:00 (FOMC decision). `rel` = 1 when a release in the file falls on that date and time; `rel` = 0 is the
PLACEBO: the same rule at the same clock time on a date with no release in the file at that time. `big` = 1 for CPI,
the employment report and the FOMC decision. `rtime` = T in minutes. The 10:00 placebo is weak: other 10:00 releases
(ISM and more) are not in the file.
Types (all "our interpretation"; ICT: the release is the liquidity injection, the first run is on stops, then the real
move shows as displacement and a fair value gap):
- sw:  the 60-minute range before T. The first side of it traded through from T to T+30, then the first 1m close back
       inside: enter at the next open AGAINST the sweep. Trade A stop one tick beyond the sweep's extreme.
- brk: enter at the open of T+5 WITH the move of the first five minutes (close of T+4 against the open of T).
       Trade A stop one tick beyond the other end of those five bars. height_pct = that move, % of price.
- fvg: the first 1m fair value gap formed from T to T+15 (bar i's low above bar i-2's high, or the mirror). Limit at
       the gap's near edge, filled on the first return within 60 minutes, WITH the gap. Trade A stop one tick beyond
       the three bars' far extreme.
Trades as in macro.py: r_a zone stop 2R, r_b stop 0.20% 2R, r_c stop 0.20% 1R, r_d stop 0.20% no target flat after 60
minutes; all flat at 16:00. control (ctrl = 1): the same entry and trade, direction by coin flip.
"""
from __future__ import annotations

import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import events as E  # noqa: E402

OUT = E.OUT.parent / "news"
CAL = E.ROOT / "data" / "mentorship" / "macro_risk_dates.csv"
COLS = ["zid", "ctrl", "type", "tf", "dir", "ts", "date", "mod", "top", "bottom", "entry", "height_pct", "age_min", "pre",
        "risk_a_pct", "r_a", "exit_a", "bars_a", "cost_a", "r_b", "exit_b", "bars_b", "cost_b", "f30", "f60", "f120",
        "r_c", "r_d", "rtime", "rel", "big"]
TIMES = {"08:30": 510, "10:00": 600, "14:00": 840}
BIG = ("nfp", "cpi", "fomc")
PRE, SW_WIN, FVG_WIN, FILL = 60, 30, 15, 60


def calendar() -> dict:
    """(calendar day as int64 days, T) -> 1 if a big release, else 0."""
    m = pd.read_csv(CAL, comment="#")
    m = m[m["time_et"].isin(TIMES)]
    out = {}
    for d, t, tag in zip(pd.to_datetime(m["date"]).values.astype("datetime64[D]").astype("int64"), m["time_et"], m["tag"]):
        out[(int(d), TIMES[t])] = max(out.get((int(d), TIMES[t]), 0), int(tag in BIG))
    return out


def build(sym: str, seed: int = 7) -> pd.DataFrame:
    t0 = time.time()
    df1 = E.load(sym)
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
    rel_days = calendar()
    wd = pd.DatetimeIndex(np.unique(cal)).dayofweek.to_numpy()

    def first_at(day: int, m: int) -> int:
        return int(np.searchsorted(key, day * 1440 + m))

    rows, zid = [], 0
    for day, dow in zip(np.unique(day_i), wd):
        if dow > 4:
            continue
        for T in TIMES.values():
            a, b0, b1 = first_at(day, T - PRE), first_at(day, T), first_at(day, T + SW_WIN)
            if b0 - a < PRE - 5 or b1 - b0 < SW_WIN - 3 or b1 + FILL + 1 >= n1 or mod[b0] != T or day_i[b1] != day:
                continue
            rel = int((int(day), T) in rel_days)
            big = rel_days.get((int(day), T), 0)
            hi, lo = h[a:b0].max(), l[a:b0].min()
            ev = []                                               # (type, entry bar, direction, entry price, stop A, top, bottom, size %)
            up, dn = np.flatnonzero(h[b0:b1] > hi), np.flatnonzero(l[b0:b1] < lo)
            s_up, s_dn = (int(up[0]) if len(up) else 10 ** 9), (int(dn[0]) if len(dn) else 10 ** 9)
            if min(s_up, s_dn) < 10 ** 9 and s_up != s_dn:
                d = -1 if s_up < s_dn else 1
                s = b0 + min(s_up, s_dn)
                back = np.flatnonzero(c[s:b1] < hi) if d < 0 else np.flatnonzero(c[s:b1] > lo)
                if len(back) and s + int(back[0]) + 1 < b1:
                    r = s + int(back[0])
                    ext = h[s:r + 1].max() if d < 0 else l[s:r + 1].min()
                    ev.append(("sw", r + 1, d, o[r + 1], ext - d * tick, hi, lo, (hi - lo) / o[r + 1] * 100))
            e5 = b0 + 5
            if mod[e5] == T + 5 and c[e5 - 1] != o[b0]:
                d = 1 if c[e5 - 1] > o[b0] else -1
                far = l[b0:e5].min() if d > 0 else h[b0:e5].max()
                ev.append(("brk", e5, d, o[e5], far - d * tick, h[b0:e5].max(), l[b0:e5].min(), abs(c[e5 - 1] - o[b0]) / o[e5] * 100))
            for i in range(b0 + 2, first_at(day, T + FVG_WIN)):   # the first 1m gap of the reaction
                d = 1 if l[i] > h[i - 2] else (-1 if h[i] < l[i - 2] else 0)
                if not d:
                    continue
                edge = l[i] if d > 0 else h[i]
                far = l[i - 2:i + 1].min() if d > 0 else h[i - 2:i + 1].max()
                hit = np.flatnonzero((l[i + 1:i + 1 + FILL] <= edge) if d > 0 else (h[i + 1:i + 1 + FILL] >= edge))
                if len(hit):
                    e = i + 1 + int(hit[0])
                    entry = min(edge, o[e]) if d > 0 else max(edge, o[e])
                    ev.append(("fvg", e, d, entry, far - d * tick, max(l[i], h[i - 2]), min(l[i], h[i - 2]) if d > 0 else h[i],
                               abs(l[i] - h[i - 2] if d > 0 else l[i - 2] - h[i]) / entry * 100))
                break
            for typ, e, d0, entry, stop_a0, top, bot, size in ev:
                zid += 1
                fl = int(flat_of_day[e])
                if fl <= e or day_i[e] != day:
                    continue
                risk_a = (entry - stop_a0) * d0
                coin = int(rng.choice((-1, 1)))
                for ctrl, d in ((0, int(d0)), (1, coin)):
                    r_a = x_a = n_a = cost_a = np.nan
                    if risk_a > 0 and ctrl == 0:
                        r_a, x_a, n_a = E.simulate(h, l, c, e, fl, entry, entry - d * risk_a, d)
                        cost_a = rt_cost / risk_a
                    elif risk_a > 0:
                        r_a, x_a, n_a = E.simulate(h, l, c, e, fl, entry, entry - d * risk_a, d)
                        cost_a = rt_cost / risk_a
                    risk_b = E.FIX_PCT * entry
                    stop_b = entry - d * risk_b
                    r_b, x_b, n_b = E.simulate(h, l, c, e, fl, entry, stop_b, d)
                    r_c = E.simulate(h, l, c, e, fl, entry, stop_b, d, rr=1.0)[0]
                    r_d = E.simulate(h, l, c, e, min(e + 60, fl), entry, stop_b, d, rr=1e6)[0]
                    f = [(c[min(e + m, fl)] - entry) * d / entry * 100 for m in (30, 60, 120)]
                    rows.append((zid, ctrl, typ, "news", d, idx[e], td[e], int(mod[e]), top, bot, entry, size, int(mod[e]) - T, False,
                                 risk_a / entry * 100 if risk_a > 0 else np.nan, r_a, x_a, n_a, cost_a,
                                 r_b, x_b, n_b, rt_cost / risk_b, *f, r_c, r_d, T, rel, big))
    ev = pd.DataFrame(rows, columns=COLS)
    ev.insert(0, "sym", sym)
    ev["date"] = pd.to_datetime(ev["date"])
    ev["session"] = pd.cut(ev["mod"], [0, 300, 570, 720, 810, 2000], right=False, labels=["london", "pre", "am", "lunch", "pm"]).astype(str)
    d4 = ev[(ev["date"] >= "2019-01-01") & (ev["date"] <= "2022-12-31") & (ev["ctrl"] == 0)]
    print(f"{sym}: {len(ev)} rows in {time.time() - t0:.0f}s; 2019-22 real rows by type and rel:", d4.groupby(["type", "rel"]).size().to_dict(),
          "release days:", int(d4[d4["rel"] == 1]["date"].nunique()), "big:", int(d4[d4["big"] == 1]["date"].nunique()), flush=True)
    return ev


if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    for s in (sys.argv[1:] or ["ES", "NQ", "YM"]):
        build(s).to_parquet(OUT / f"events_{s}.parquet")
