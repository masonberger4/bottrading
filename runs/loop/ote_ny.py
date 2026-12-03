"""Improvement loop: ICT's New York session OTE as ONE ordered event (cycle 35, D58; OTE Pattern Recognition review,
docs/model_reviews/ote_pattern_recognition.md, section 4 proposal P1, and P5 = the same on other markets).
Level first, then the displacement leg, then a 62% limit that must fill 08:30-11:00, then his scale-out exit.
One row per fill. Columns as ote.py plus `form`, `leg_bars`, `body_share`, `lvl_dist`, `r_i`, `x_i`, `r_j`, `x_j`, `group`.
Written to .../loop/ote_ny/events_{SYM}.parquet; `enrich.py --folder .../loop/ote_ny` adds the context columns (futures).
Only 2019-22 is built, for every market.

    python3 runs/loop/ote_ny.py                 # ES NQ YM and the six HistData markets, under a minute each
    python3 runs/loop/ote_ny.py --power         # counts and standard errors only, no mean of any outcome

Definitions (bullish side; bearish mirrored; "our interpretation" wherever ICT leaves judgment; fixed before any score):
- day: Monday to Friday, the calendar day from 00:00 New York. Trading date: from 18:00 the evening before (futures) or
  17:00 (HistData markets).
- level: the previous trading date's high (and low), from its bars that are not on a Sunday. For a Monday that is
  Friday. HistData markets: a previous date with under half the usual bars (holiday) gives no level and no trade.
- 5m candles from 00:00, clock aligned. A swing low is a candle whose low is under the low of the candle on each side,
  known when the candle after it closes.
- the leg, re-read at the close of every 5m candle: its END is the highest 5m high of the day so far (the first candle
  that made it); its ORIGIN is the low of the latest swing low before that candle, and no candle from there to the end
  may trade under it. Legs under 0.10% of price are dropped (as ote.py).
- form A: the leg's end is above the previous day's high (the level was run first).
  form B: the previous day's high has not been traded above since the trading date began, and it lies within 2 leg
  heights above the leg's end (the level is still the draw). Any other leg gives no trade.
- entry: a limit at 61.8% of the leg back from its end (`type` f618; placebos f382 and f500, which ICT says are not
  the entry). Filled by the first 1m bar after the leg is known that trades a tick THROUGH the level, at the level, or
  at that bar's open if it opens beyond it (D46). No order if the first 1m bar after the leg is known opens at or
  through the level (as ote.py). First fill of a leg only: a leg whose level traded before 08:30 is
  used up. No fill once a 1m bar has traded above the leg's end (also not in that same bar); a new end makes a new leg.
- window (`tf`): 'ny' = the fill bar is 08:30-10:59. 'late' = 11:00-13:29, the placebo (ICT: after 11:00 it "is
  something other than what I'm teaching here"). At most 2 fills a day per `type` and `tf`, both sides together, in
  time order.
- stop: one tick beyond the leg's origin. R is always on that first risk.
- exits, flat at the 15:59 bar: `r_i` = ICT's: equal parts off at the -0.5 / -1 / -1.5 / -2 projections of the leg,
  stop to the leg's 50% after the first partial (scaleout.sim_scale; the stop live at a bar's open is checked first, no
  target on the entry bar). `r_j` = the other reading of his stop step (half risk after the first partial, entry after
  the second). `r_a` = all out at the leg's end (the loop's old exit, the comparison). `r_b` = stop 0.20% away, 2R
  (kept so the loop's controls run unchanged).
  FX only: his 15-pip minimum for the first partial: a projection under 15 pips from the entry is left out and the
  position is split equally over the rest.
- costs: futures $5 a side as everywhere in the loop; HistData markets xmkt.COST_PCT of price a round trip.
- control (ctrl = 1): the mirrored trade (same fill, opposite side, same distances).
- `leg_bars` = 5m candles from the origin to the end; `body_share` = sum of the candle bodies in the leg's direction
  over those candles, as a share of the leg's height (for the displacement switch P4, not scored here);
  `lvl_dist` = (level - leg's end) in leg heights (negative in form A).
"""
from __future__ import annotations

import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import events as E  # noqa: E402
import scaleout as S  # noqa: E402
import xmkt as X  # noqa: E402

OUT = E.OUT.parent / "ote_ny"
XMK = ("AUDUSD", "EURUSD", "GBPUSD", "USDCAD", "USDJPY", "WTIUSD")
LEVELS = {"f382": 0.382, "f500": 0.5, "f618": 0.618}
MIN_LEG = 0.0010
T_SCAN, T_NY, T_LATE = 810, (510, 660), (660, 810)
CAP = 2
FORM_B_MAX = 2.0
YEARS = ("2018-12-20", "2022-12-31")              # a few sessions before 2019 so the first day has its level
TICK = {**E.TICK, "AUDUSD": 1e-5, "EURUSD": 1e-5, "GBPUSD": 1e-5, "USDCAD": 1e-5, "USDJPY": 1e-3, "WTIUSD": 1e-2}
PIP = {"AUDUSD": 1e-4, "EURUSD": 1e-4, "GBPUSD": 1e-4, "USDCAD": 1e-4, "USDJPY": 1e-2}
MIN_FIRST_PIPS = 15
COLS = ["zid", "ctrl", "type", "tf", "dir", "ts", "date", "mod", "top", "bottom", "entry", "height_pct", "age_min", "pre",
        "risk_a_pct", "r_a", "exit_a", "bars_a", "cost_a", "r_b", "exit_b", "bars_b", "cost_b", "f30", "f60", "f120",
        "rr_a", "hold_min", "form", "leg_bars", "body_share", "lvl_dist", "r_i", "x_i", "r_j", "x_j"]


def scan_day(hu, lu, ou, mod, o5, h5, l5, c5, comp, ph, pre_hi, tick):
    """One day, one side, in 'up' coordinates (a short is scanned with prices negated). `comp[k]` = position in the 1m
    slice of the first bar after 5m candle k. Returns fills as (1m position, type, tf, form, fill, origin, end, p, q,
    known position). Nothing here reads a bar later than the one being tested."""
    out, n5, n1 = [], len(h5), len(hu)
    mx, q, swings, dead, born = -np.inf, -1, [], set(), {}
    for k in range(n5):
        if h5[k] > mx:
            mx, q = h5[k], k
        if k >= 2 and l5[k - 1] < l5[k - 2] and l5[k - 1] < l5[k]:
            swings.append(k - 1)
        a, b = int(comp[k]), (int(comp[k + 1]) if k + 1 < n5 else n1)
        if a >= b:
            continue
        p = next((s for s in reversed(swings) if s < q), -1)
        if p < 0:
            continue
        org, ext = l5[p], mx
        height = ext - org
        if l5[p:q + 1].min() < org or height < MIN_LEG * abs(ext):
            continue
        if (p, q) not in born:
            born[(p, q)] = a
            for typ, frac in LEVELS.items():           # already at or through the level when the leg becomes known: no order
                if ou[a] <= ext - frac * height:
                    dead.add((p, q, typ))
        form = "A" if ext > ph else ("B" if max(pre_hi, ext) <= ph and ph - ext <= FORM_B_MAX * height else "")
        for e in range(a, b):
            if hu[e] > ext:
                break
            for typ, frac in LEVELS.items():
                key = (p, q, typ)
                if key in dead:
                    continue
                lvl = ext - frac * height
                if lu[e] <= lvl - tick:
                    dead.add(key)
                    fill = min(lvl, ou[e])
                    m = mod[e]
                    tf = "ny" if T_NY[0] <= m < T_NY[1] else ("late" if T_LATE[0] <= m < T_LATE[1] else "")
                    if form and tf and fill - (org - tick) > 0:
                        out.append((e, typ, tf, form, fill, org, ext, p, q, born[(p, q)]))
    return out


def build(sym: str, df1: pd.DataFrame | None = None, scan=None, cap: int = CAP, stop_k: float = 0.0) -> pd.DataFrame:
    """`scan`, `cap`, `stop_k` are the switches of ote_ny2.py (cycle 39, D61); the defaults are the cycle 35 table."""
    t0 = time.time()
    scan = scan or scan_day
    fut = sym in X.FUT
    if df1 is None:
        df1 = X.load(sym)
        df1 = df1[(df1.index >= pd.Timestamp(YEARS[0], tz=df1.index.tz)) & (df1.index < pd.Timestamp(YEARS[1], tz=df1.index.tz) + pd.Timedelta(days=1))]
    idx = df1.index
    o, h, l, c = (df1[k].to_numpy(float) for k in ("open", "high", "low", "close"))
    n1 = len(idx)
    mod = (idx.hour * 60 + idx.minute).to_numpy()
    cal = idx.tz_localize(None).normalize().values.astype("datetime64[D]")
    td = X.sessions(idx, 18 if fut else 17)
    sunday = idx.dayofweek.to_numpy() == 6
    flat_of_day = pd.Series(np.where(mod <= E.T_FLAT, np.arange(n1), -1)).groupby(cal).transform("max").to_numpy()
    tick = TICK[sym]
    rt_pts = 2 * E.SIDE_USD / E.PT_USD[sym] if fut else None
    min_first = MIN_FIRST_PIPS * PIP[sym] if sym in PIP else 0.0
    days, starts = np.unique(td, return_index=True)
    ends = np.append(starts[1:], n1)
    nbar = ends - starts
    ok_day = np.ones(len(days), bool) if fut else nbar >= 0.5 * np.median(nbar)
    rows, zid = [], 0
    for j in range(1, len(days)):
        a, b = int(starts[j]), int(ends[j])
        dow = pd.Timestamp(days[j]).dayofweek
        if dow > 4 or not ok_day[j - 1] or str(days[j]) < "2019-01-01":
            continue
        pa, pb = int(starts[j - 1]), int(ends[j - 1])
        keep = ~sunday[pa:pb]
        if not keep.any():
            continue
        pdh, pdl = h[pa:pb][keep].max(), l[pa:pb][keep].min()
        day = np.flatnonzero((cal[a:b] == days[j]) & (mod[a:b] < T_SCAN)) + a       # 00:00 to 13:29 of the calendar day
        if len(day) < 200:
            continue
        s0, s1 = int(day[0]), int(day[-1]) + 1
        k5 = mod[s0:s1] // 5
        cut = np.flatnonzero(np.diff(k5)) + 1
        first = np.r_[0, cut]
        o5, c5 = o[s0:s1][first], c[s0:s1][np.r_[cut - 1, s1 - s0 - 1]]
        h5, l5 = np.maximum.reduceat(h[s0:s1], first), np.minimum.reduceat(l[s0:s1], first)
        comp = np.r_[cut, s1 - s0]
        m_day = mod[s0:s1]
        fills = []
        for d in (1, -1):
            if d > 0:
                got = scan(h[s0:s1], l[s0:s1], o[s0:s1], m_day, o5, h5, l5, c5, comp, pdh,
                               h[a:s0].max() if s0 > a else -np.inf, tick)
            else:
                got = scan(-l[s0:s1], -h[s0:s1], -o[s0:s1], m_day, -o5, -l5, -h5, -c5, comp, -pdl,
                               (-l[a:s0]).max() if s0 > a else -np.inf, tick)
            fills += [(g[0], d, *g[1:]) for g in got]
        fills.sort(key=lambda g: g[0])
        used: dict = {}
        for e_rel, d, typ, tf, form, fill_u, org_u, ext_u, p, q, known in fills:
            zid += 1
            if used.get((typ, tf), 0) >= cap:
                continue
            e = s0 + e_rel
            fl = int(flat_of_day[e])
            if fl <= e:
                continue
            used[(typ, tf)] = used.get((typ, tf), 0) + 1
            entry, org, ext = d * fill_u, d * org_u, d * ext_u
            height = ext_u - org_u
            risk = fill_u - (org_u - tick)
            if stop_k:                                         # 0.5 = the origin plus half the entry-to-origin distance
                risk = (1 + stop_k) * (fill_u - org_u) + tick
            to_end = ext_u - fill_u
            rr = to_end / risk
            tg = [to_end + k * height for k in S.PROJ]
            tg = [t for t in tg if t >= min_first] or tg[-1:]
            mid = (org_u + ext_u) / 2 - fill_u
            risk_b = E.FIX_PCT * entry
            ph_u = pdh if d > 0 else -pdl
            if d > 0:
                body = np.clip(c5[p:q + 1] - o5[p:q + 1], 0, None).sum()
            else:
                body = np.clip(o5[p:q + 1] - c5[p:q + 1], 0, None).sum()
            cost_a = rt_pts / risk if fut else X.COST_PCT[sym] / 100 * entry / risk
            cost_b = rt_pts / risk_b if fut else X.COST_PCT[sym] / 100 * entry / risk_b
            for ctrl, dd in ((0, d), (1, -d)):
                r_a, x_a, n_a = E.simulate(h, l, c, e, fl, entry, entry - dd * risk, dd, rr=rr)
                r_b, x_b, n_b = E.simulate(h, l, c, e, fl, entry, entry - dd * risk_b, dd)
                r_i, x_i, _ = S.sim_scale(h, l, c, e, fl, entry, dd, risk, tg, (mid,))
                r_j, x_j, _ = S.sim_scale(h, l, c, e, fl, entry, dd, risk, tg, (-risk / 2, 0.0))
                f = [(c[min(e + m, fl)] - entry) * dd / entry * 100 for m in (30, 60, 120)]
                rows.append((zid, ctrl, typ, tf, dd, idx[e], days[j], int(mod[e]), max(org, ext), min(org, ext), entry,
                             height / entry * 100, e_rel - known, False, risk / entry * 100, r_a, x_a, n_a, cost_a, r_b, x_b, n_b, cost_b,
                             *f, rr, n_a, form, q - p, body / height, (ph_u - ext_u) / height, r_i, x_i, r_j, x_j))
    ev = pd.DataFrame(rows, columns=COLS)
    ev.insert(0, "sym", sym)
    ev.insert(1, "group", "fut" if fut else X.GROUP[sym])
    ev["date"] = pd.to_datetime(ev["date"])
    ev["session"] = pd.cut(ev["mod"], [0, 300, 570, 720, 810, 2000], right=False, labels=["london", "pre", "am", "lunch", "pm"]).astype(str)
    print(f"{sym}: {len(ev)} rows, {time.time() - t0:.0f}s", flush=True)
    return ev


def power() -> None:
    """Counts and day-clustered standard errors, real rows, 2019-22. No mean of any outcome is printed."""
    def se(x: pd.DataFrame, col: str, by: str) -> float:
        net = x[col] - x[S_COST[col]]
        g = net.groupby(x[by].values)
        infl = (g.sum() - net.mean() * g.count()) / len(x)
        return float(np.sqrt((infl ** 2).sum()))
    for name, syms in (("ES NQ YM", X.FUT), ("FX and WTI", XMK)):
        ev = pd.concat([pd.read_parquet(OUT / f"events_{s}.parquet") for s in syms], ignore_index=True)
        ev = ev[ev["ctrl"] == 0]
        ev["cdate"] = ev["ts"].dt.tz_localize(None).dt.normalize()
        for (tf, typ), x in ev.groupby(["tf", "type"]):
            line = ", ".join(f"{col} {se(x, col, 'cdate'):.3f}" for col in ("r_a", "r_i", "r_j"))
            print(f"{name:<10} {tf:<4} {typ}: fills {len(x):>5}, dates {x['cdate'].nunique():>4}, form A {int((x['form'] == 'A').sum()):>5} / B {int((x['form'] == 'B').sum()):>5}, "
                  f"by market {x.groupby('sym').size().to_dict()}, median cost {x['cost_a'].median():.3f} R, standard error (R): {line}")


S_COST = {"r_a": "cost_a", "r_i": "cost_a", "r_j": "cost_a", "r_b": "cost_b"}

if __name__ == "__main__":
    if "--power" in sys.argv:
        power()
    else:
        OUT.mkdir(parents=True, exist_ok=True)
        for s in ([a for a in sys.argv[1:] if not a.startswith("--")] or list(X.FUT) + list(XMK)):
            build(s).to_parquet(OUT / f"events_{s}.parquet")
