"""Improvement loop: ICT's 2022 model as ONE chained event (cycle 30b, D55).

Model reviews PR #183 / #189 (docs/model_reviews/2022_mentorship.md) found that the loop had scored an array touch, a sweep
and a shift as separate events with generic exits, never the chain in ICT's order. This table has one row only when the
steps happen in order, each from bars already complete at that moment (short side; long mirrored):

1. pool, fixed before the window opens (`pset`, `pool`):
   pset 'm22' (2022 Mentorship ep. 5): the most recent 15m swing high (3 candles) whose confirming 15m candle was
     complete by 08:30, formed since 18:00 the evening before and not traded above since ('sw15'); the London
     02:00-05:00 high ('lon'); the Asia 19:00-21:00 high ('asia'). Session highs only once the session has ended, and
     only if not traded above since. The chain uses whichever of these is traded through FIRST (the lowest).
   pset 'ict23' (2023 Mentorship 067 ~52:31, ICT's order): ONE pool: the previous PM session's (13:30-16:00) high if
     price has not traded above it by 08:30 ('ppm'); else London's high ('lon'); else the previous AM session's
     (09:30-12:00) high ('pam'); else no chain.
   pset 'lunch' (PM version; 2022 ep. 30 ~11:00, 2023 M7): the lunch range's (12:00-13:30) high.
2. the pool is run inside the window (AM 08:30-11:00, PM 13:30-15:00): the first 1m bar that trades a tick through it.
3. market structure shift with displacement on 1m bars: m = the bar of the highest high since the run. The swing low
   to break is the latest 1m swing low (3 candles) confirmed before bar m and not traded below before m. A later bar
   that trades below it (no close needed) is the shift. A bar that makes a new high first moves m. The leg m..break
   must hold a candle whose range is at least 1.5 x the mean range of the 50 one-minute bars before m (trailing
   only); a break without that ("weak, anemic") ends the day's chain for that side.
4. fair value gap of THAT leg: three 1m candles, the middle one between m+1 and the breaking bar, known at the close
   of its third candle, which must be before the window's end (the setup completes inside the window). The order is
   live only from the bar after the breaking bar. A gap of the leg that price trades a tick into between its third
   candle and the break is used up (no order is placed on it).
5. entry: a sell limit at the gap's near (lower) edge, filled only by a 1m bar that trades a tick through it, at
   max(edge, open). The fill may come until 11:30 (PM 15:30), then the order is pulled. The gap must sit in the
   premium half of its own leg AT THE FILL: edge >= 50% of (high of m, lowest low since m before the fill bar).
   Several gaps: the nearest is touched first; a gap that fails the premium test is used up. Price through the high
   of m before a fill ends the chain (the intermediate-term high must hold).
6. stop (r_a): one tick above the high of m (the swing high above the gap; `ith_stop`). No re-entry: one chain a day
   per market, side and pool set.
7. target, one row per `ex`, each fixed from bars before the fill bar:
   'd50' (ep. 2 ~35:00): the nearest untaken old low below 50% of the day's range so far (00:00 to the bar before the
     fill). Old lows = 15m swing lows confirmed before the fill and formed since 18:00 the evening before, the
     previous day's low, the lows of the last 3 days, London, Asia, previous PM, each only if not traded below since.
   'eq' (Emini review 3, `exit_eq_pool`): draw = the nearest untaken low of the previous 3 days below the entry; target
     = the nearest old low below 50% of entry-to-draw (the draw itself if none).
   'rng' (2023 M1 / M7; psets ict23 and lunch): the other side of the range whose high was run.
   'd50n': 'd50' without the stop steps (to see what the steps do).
   'pt5' (2022 ep. 39, the `M2022-son` preset, review section L.1): a flat 5 ES points from the fill, no steps
     (NQ 15 points, YM 40 points: the price ratios to ES, our interpretation), whatever the R distance.
   A target nearer than 0.5 R is skipped for the next one; a row with no target has no r_a.
8. management (ep. 41 ~45:00), every `ex` but 'd50n': when price has covered 50% of entry-to-target the stop moves so
   the open risk is cut by 25%; at 75% the stop goes to break-even. On 1m bars: the entry bar can only stop out; in a
   later bar the stop (as it stood before the bar) goes first, then the target, then the steps are moved.
   Flat at the 11:59 close (PM 15:59).
r_b / cost_b: the loop's plain trade from the same fill (stop 0.20%, 2R, flat 15:59), so the usual controls run.

Controls and placebos:
- ctrl = 1: the mirrored trade (same fill, opposite side, same stop and target distances, same steps).
- type 'nosweep': the same steps 2-8 where the "pool" is a made-up level: the open at the window's start plus the
  distance the real pool had on the previous chain day of that market and side (never within 2 ticks of a real pool).
- type 'noshift': the real run of the pool, then the first gap after the high with NO structure break required.
Context: `w_wk`, `w_pd`, `w_d3` = +1 when the trade is with the bias, -1 against, from daily candles up to the PRIOR
close only (week so far: prior close against the week's open, on the week's first day last week's candle; previous
day's candle; prior close against the close three days before). `first_side` = 1 when this side's pool was run before
the other side's that session (on 'nosweep' rows it is taken from the REAL pools' runs and must not be queried). `cal_off` = the 2022 no-trade calendar (NFP Friday; Thursday / Friday of an NFP or
FOMC week, for PM rows Wednesday too; a Fed-chair day; the morning after a holiday).
`tside_fresh` (review L.2, pool_order "bias_first") = 1 when the target-side pool, the previous day's low for a short,
has not traded since midnight when the pool is run. `mno_ok` (L.1) = 1 when a short fills above the midnight open (a
long below). `rel_day` = 1 on a day with a scheduled 08:30 / 09:45 / 10:00 release in the calendar file.
Not in this table yet (later cycles): the `old_fvg` trigger level, `heavy_day`, the PM fast-lunch entry, the
consolidation-day 15:00-16:00 run, the two-gap "let it reach the farther one" rule, the opposing-array "nix" rule.
Only 2019-2022 is built; no other year is read into the table.

    python3 runs/loop/chain.py                       # builds the table, about 2 minutes a market
    python3 runs/loop/chain.py --power BATCH.json    # trades, days and standard errors per row, NO means
    python3 runs/loop/chain.py --pnet BATCH.json     # after scoring: p_net (one coin per calendar date) per row
"""
from __future__ import annotations

import json
import sys
import time
from datetime import timedelta
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import events as E  # noqa: E402
from mentorship import calendar as C  # noqa: E402

OUT = E.OUT.parent / "chain"
PT5 = {"ES": 5.0, "NQ": 15.0, "YM": 40.0}
MIN = 60_000_000_000
DISP = 1.5
SESS = {"am": dict(w0=510, w1=660, fill=690, flat=719), "pm": dict(w0=810, w1=900, fill=930, flat=959)}
COLS = ["sym", "zid", "ctrl", "type", "sess", "pset", "pool", "ex", "dir", "ts", "date", "mod", "entry", "pre", "risk_a_pct", "tgt_r",
        "r_a", "exit_a", "cost_a", "r_b", "cost_b", "disp", "sweep_mod", "wait_min", "first_side", "w_wk", "w_pd", "w_d3", "cal_off", "tside_fresh", "mno_ok", "rel_day"]


def sim_steps(H, L, O, Cc, f, flat, entry, stop, tgt, steps=True):
    """Short in flipped prices from bar f. Returns (R before costs, exit code 1 target / -1 stop at full risk / -2 stepped stop / 0 time)."""
    risk = stop - entry
    half, three = entry - 0.5 * (entry - tgt), entry - 0.75 * (entry - tgt)
    cur = stop
    if H[f] >= cur:
        return -1.0, -1
    for k in range(f + 1, flat + 1):
        if H[k] >= cur:
            px = max(cur, O[k])
            return (entry - px) / risk, (-1 if cur == stop else -2)
        if L[k] <= tgt:
            return (entry - tgt) / risk, 1
        if steps:
            if L[k] <= three:
                cur = min(cur, entry)
            elif L[k] <= half:
                cur = min(cur, entry + 0.75 * risk)
    return (entry - Cc[flat]) / risk, 0


def run_chain(H, L, O, rngm, last_sl, i0, i1, ifill, level, tick, need_shift=True):
    """Steps 2-5 in flipped prices. Returns None or dict(s=run bar, m, f=fill bar, entry, edge, disp)."""
    hit = np.flatnonzero(H[i0:i1] >= level + tick)
    if not len(hit):
        return None
    s = i0 + int(hit[0])
    m, brk = s, -1
    if need_shift:
        for j in range(s + 1, i1):
            if H[j] > H[m]:
                m = j
                continue
            t = last_sl[m - 1]
            if t < 0 or L[t + 1:m + 1].min() < L[t]:
                continue
            if L[j] < L[t]:
                brk = j
                break
        if brk < 0:
            return dict(s=s, dead="no shift")
        base = rngm[m]
        disp = float((H[m + 1:brk + 1] - L[m + 1:brk + 1]).max() / base) if base > 0 else 0.0
        if disp < DISP:
            return dict(s=s, dead="weak shift")
        # the order is live only once structure has broken: from bar brk + 1 (reviewer, 2026-12-03: a fill before the
        # break would be kept only because of a later bar). A gap traded into between its third candle and the break is used up.
        gaps = [(H[a + 2], max(a + 3, brk + 1)) for a in range(m, brk)
                if L[a] > H[a + 2] and a + 2 < i1 and brk + 1 <= i1 and not (H[a + 3:brk + 1] >= H[a + 2] + tick).any()]
    else:
        disp, gaps = np.nan, []
        for a in range(s, i1 - 2):
            if H[a + 1] > H[m] or H[a + 2] > H[m]:
                m = a + 1 if H[a + 1] >= H[a + 2] else a + 2
                continue
            if a >= m and L[a] > H[a + 2]:
                gaps = [(H[a + 2], a + 3)]
                brk = a + 2
                break
    if not gaps:
        return dict(s=s, dead="no gap")
    used = set()
    top = H[m]
    for f in range(min(g[1] for g in gaps), ifill):
        leg_low = L[m:f].min()
        for gi, (edge, known) in sorted(enumerate(gaps), key=lambda x: x[1][0]):
            if gi in used or known > f or H[f] < edge + tick:
                continue
            used.add(gi)
            if edge >= 0.5 * (top + leg_low):
                entry = max(edge, O[f])
                if entry >= top + tick:
                    return dict(s=s, dead="opened through the stop")
                return dict(s=s, m=m, f=f, entry=entry, edge=edge, disp=disp)
        if H[f] > top:
            return dict(s=s, dead="high taken before a fill")
    return dict(s=s, dead="no fill")


def build(sym: str, y0: int = 2019, y1: int = 2022) -> pd.DataFrame:
    t0 = time.time()
    assert C.use("csv") == "csv", "macro_risk_dates.csv is missing"
    df1 = E.load(sym)
    df1 = df1[(df1.index >= f"{y0 - 1}-12-01") & (df1.index < f"{y1 + 1}-01-01")]
    idx = df1.index
    ts = idx.asi8 if str(idx.dtype).endswith("[ns, America/New_York]") else idx.as_unit("ns").asi8
    o, h, l, c = (df1[k].to_numpy(float) for k in ("open", "high", "low", "close"))
    mod = (idx.hour * 60 + idx.minute).to_numpy()
    tick, rt_cost = E.TICK[sym], 2 * E.SIDE_USD / E.PT_USD[sym]
    b15 = E.bars(df1, 15)
    s15 = b15.index.as_unit("ns").asi8
    e15 = s15 + 15 * MIN
    daily = E.bars(df1, 1380)
    dd = pd.DatetimeIndex(daily.index).values.astype("datetime64[D]")
    wk = (dd.view("int64") - 4) // 7
    dopen, dhigh, dlow, dclose = (daily[k].to_numpy(float) for k in ("open", "high", "low", "close"))
    flip = {}
    for sgn in (1, -1):                                       # flipped prices: the side whose HIGH is run, then sold
        Hf, Lf = (h, l) if sgn > 0 else (-l, -h)
        Of, Cf = sgn * o, sgn * c
        rngm = pd.Series(Hf - Lf).rolling(50, min_periods=20).mean().shift(1).to_numpy()
        sl = np.flatnonzero((Lf[1:-1] < Lf[:-2]) & (Lf[1:-1] < Lf[2:])) + 1
        conf = np.full(len(Lf), -1, dtype=np.int64)
        conf[sl + 1] = sl                                     # a swing low at t is known at the close of bar t+1
        last_sl = np.maximum.accumulate(conf)                 # latest swing low t with t+1 <= i
        H15, L15 = (b15["high"].to_numpy(float), b15["low"].to_numpy(float)) if sgn > 0 else (-b15["low"].to_numpy(float), -b15["high"].to_numpy(float))
        hi15 = np.flatnonzero((H15[1:-1] > H15[:-2]) & (H15[1:-1] > H15[2:])) + 1
        lo15 = np.flatnonzero((L15[1:-1] < L15[:-2]) & (L15[1:-1] < L15[2:])) + 1
        flip[sgn] = dict(H=Hf, L=Lf, O=Of, C=Cf, rngm=rngm, last_sl=last_sl, H15=H15, L15=L15, hi15=hi15, lo15=lo15,
                         dlo=dlow if sgn > 0 else -dhigh)
    pos = lambda t: int(np.searchsorted(ts, t))               # noqa: E731  first 1m bar at or after time t
    days = [d for d in pd.date_range(f"{y0}-01-01", f"{y1}-12-31", freq="B") if C.is_trading_day(d.date())]
    rows, zid = [], 0
    prev_mid = None
    last_dist = {}
    for d in days:
        mid = d.tz_localize(idx.tz).value
        T = lambda m_: mid + m_ * MIN                         # noqa: E731
        if pos(T(570)) >= len(ts) or ts[pos(T(570))] != T(570) or prev_mid is None:
            prev_mid = mid if pos(T(570)) < len(ts) and ts[pos(T(570))] == T(570) else prev_mid
            continue
        pT = lambda m_: prev_mid + m_ * MIN                   # noqa: E731
        di = int(np.searchsorted(dd, np.datetime64(d.date())))            # daily rows before di are complete before today 00:00... (trade date d starts 18:00 the evening before; rows < di ended by 17:00 yesterday)
        if di < 5:
            prev_mid = mid
            continue
        first = wk[di - 1] != wk[di] if di < len(wk) else True
        if first:
            j0 = int(np.flatnonzero(wk[:di] == wk[di - 1])[0])
            b_wk = np.sign(dclose[di - 1] - dopen[j0])
        else:
            j0 = int(np.flatnonzero(wk[:di + 1] == wk[di])[0])
            b_wk = np.sign(dclose[di - 1] - dopen[j0]) if j0 <= di - 1 else np.sign(dclose[di - 1] - dopen[di - 1])
        b_pd, b_d3 = np.sign(dclose[di - 1] - dopen[di - 1]), np.sign(dclose[di - 1] - dclose[di - 4])
        dt_ = d.date()
        wkd = C.week_dates(dt_)
        hot_wk = C.nfp_date(dt_) is not None or any("fomc" in C.events(x) for x in wkd)
        chair = dt_ in (C.FED_CHAIR | C.FED_CHAIR_EXTRA)
        nfp_fri = C.nfp_date(dt_) == dt_
        cal = {"am": int(nfp_fri or chair or (hot_wk and dt_.weekday() >= 3) or C.is_post_holiday(dt_)),
               "pm": int(nfp_fri or chair or (hot_wk and dt_.weekday() >= 2))}
        rel_day = int(any(t in (510, 585, 600) for t in C.release_times(dt_, claims=True, minutes=False, pmi=True, conf=False)))
        eve = mid - 360 * MIN                                  # 18:00 the evening before
        for sess, w in SESS.items():
            i0, i1, ifill, iflat = pos(T(w["w0"])), pos(T(w["w1"])), pos(T(w["fill"])), pos(T(w["flat"]))
            if iflat >= len(ts) or ts[iflat] != T(w["flat"]) or ts[i0] != T(w["w0"]):
                continue                                       # early close or a hole in the data: no chain that session
            i_fl_b = pos(T(959))
            i_fl_b = i_fl_b if i_fl_b < len(ts) and ts[i_fl_b] == T(959) else iflat
            sweeps = {}
            pend = []
            for sgn in (1, -1):
                F = flip[sgn]
                H, L, O, Cc = F["H"], F["L"], F["O"], F["C"]

                def sess_hi(a, b, upto, F=F, H=H):
                    """High of [a, b) if the session has ended by `upto` and was not traded above since; else None."""
                    ia, ib = pos(a), pos(b)
                    if ib > upto or ib <= ia:
                        return None
                    lv = H[ia:ib].max()
                    return lv if ib == upto or H[ib:upto].max() <= lv else None

                def sess_lo(a, b, upto, L=L):
                    ia, ib = pos(a), pos(b)
                    if ib > upto or ib <= ia:
                        return None
                    lv = L[ia:ib].min()
                    return lv if ib == upto or L[ib:upto].min() >= lv else None

                psets = {}
                if sess == "am":
                    cand = {}
                    k = int(np.searchsorted(e15, T(510), side="right")) - 1          # last 15m bar complete by 08:30
                    for j in F["hi15"][::-1][np.searchsorted(-F["hi15"][::-1], -(k - 1)):]:      # swings with j+1 <= k, newest first
                        if s15[j] < eve:
                            break
                        a = pos(e15[j])
                        if a >= i0 or H[a:i0].max() <= F["H15"][j]:
                            cand["sw15"] = F["H15"][j]
                            break
                    for nm, a, b in (("lon", T(120), T(300)), ("asia", mid - 300 * MIN, mid - 180 * MIN)):
                        lv = sess_hi(a, b, i0)
                        if lv is not None:
                            cand[nm] = lv
                    if cand:
                        nm = min(cand, key=cand.get)
                        psets["m22"] = (nm, cand[nm], None)
                    for nm, a, b in (("ppm", pT(810), pT(960)), ("lon", T(120), T(300)), ("pam", pT(570), pT(720))):
                        lv = sess_hi(a, b, i0)
                        if lv is not None:
                            ia, ib = pos(a), pos(b)
                            psets["ict23"] = (nm, lv, L[ia:ib].min())
                            break
                else:
                    ia, ib = pos(T(720)), pos(T(810))
                    if ib > ia:
                        psets["lunch"] = ("lunch", H[ia:ib].max(), L[ia:ib].min())
                real_levels = [v[1] for v in psets.values()]
                for pset, (pool, level, rng_lo) in psets.items():
                    for typ in ("chain", "nosweep", "noshift"):
                        lv = level
                        if typ == "nosweep":
                            dist = last_dist.get((sess, pset, sgn))
                            if dist is None:
                                continue
                            lv = O[i0] + dist
                            if any(abs(lv - x) <= 2 * tick for x in real_levels) or H[max(i0 - 60, 0):i0].max() >= lv:
                                continue
                        res = run_chain(H, L, O, F["rngm"], F["last_sl"], i0, i1, ifill, lv, tick, need_shift=typ != "noshift")
                        if typ == "chain":
                            if level - O[i0] > 0:
                                pend.append(((sess, pset, sgn), level - O[i0]))
                            if res is not None:
                                sweeps[(pset, sgn)] = res["s"]
                        if res is None or "dead" in res:
                            continue
                        f, m, entry = res["f"], res["m"], res["entry"]
                        stop = H[m] + tick
                        risk = stop - entry
                        # old lows known before the fill bar (step 7)
                        lows = []
                        kf = int(np.searchsorted(e15, ts[f], side="right")) - 1
                        for j in F["lo15"][::-1][np.searchsorted(-F["lo15"][::-1], -(kf - 1)):]:
                            if s15[j] < eve:
                                break
                            a = pos(e15[j])
                            if a >= f or L[a:f].min() >= F["L15"][j]:
                                lows.append(F["L15"][j])
                        for a, b in ((T(120), T(300)), (mid - 300 * MIN, mid - 180 * MIN), (pT(810), pT(960))):
                            x = sess_lo(a, b, f)
                            if x is not None:
                                lows.append(x)
                        ie = pos(eve)
                        since = L[ie:f].min()
                        dl = F["dlo"]                                                  # previous 3 days' lows, each not traded below by a later day or since 18:00
                        d3 = [dl[di - k] for k in (1, 2, 3) if dl[di - k] <= since and (k == 1 or dl[di - k] <= dl[di - k + 1:di].min())]
                        lows += d3
                        lows = sorted({x for x in lows if x <= entry - 0.5 * risk}, reverse=True)
                        i00 = pos(mid)
                        day_mid = 0.5 * (H[i00:f].max() + L[i00:f].min())
                        tg = {}
                        x = [v for v in lows if v < day_mid]
                        if x:
                            tg["d50"] = tg["d50n"] = x[0]
                        draw = max([v for v in d3 if v <= entry - 0.5 * risk], default=None)
                        if draw is not None:
                            x = [v for v in lows if v < 0.5 * (entry + draw) and v >= draw]
                            tg["eq"] = x[0] if x else draw
                        if rng_lo is not None and rng_lo <= entry - 0.5 * risk:
                            tg["rng"] = rng_lo
                        tg["pt5"] = entry - PT5[sym]
                        fresh = int(L[i00:res["s"] + 1].min() > F["dlo"][di - 1])
                        mno = int(entry > O[i00])
                        d = -sgn                                # trade direction in real prices
                        e_real = sgn * entry
                        risk_b = E.FIX_PCT * e_real
                        zid += 1
                        for ctrl in (0, 1):
                            dd_ = -d if ctrl else d
                            r_b = E.simulate(h, l, c, f, i_fl_b, e_real, e_real - dd_ * risk_b, dd_)[0]
                            for ex in ("d50", "eq", "rng", "d50n", "pt5"):
                                if ex not in tg and ex != "d50":
                                    continue
                                r_a = x_a = tr = np.nan
                                if ex in tg:
                                    t_ = tg[ex]
                                    tr = (entry - t_) / risk
                                    if ctrl:                    # mirrored: flip prices around the entry
                                        r_a, x_a = sim_steps(2 * entry - L, 2 * entry - H, 2 * entry - O, 2 * entry - Cc, f, iflat, entry, stop, t_, ex not in ("d50n", "pt5"))
                                    else:
                                        r_a, x_a = sim_steps(H, L, O, Cc, f, iflat, entry, stop, t_, ex not in ("d50n", "pt5"))
                                rows.append((sym, zid, ctrl, typ, sess, pset, pool, ex, dd_, idx[f], np.datetime64(dt_), int(mod[f]), e_real, False,
                                             risk / e_real * 100, tr, r_a, x_a, rt_cost / risk, r_b, rt_cost / risk_b, res["disp"], int(mod[res["s"]]),
                                             f - res["s"], (pset, sgn), d * b_wk, d * b_pd, d * b_d3, cal[sess], fresh, mno, rel_day))
            for key, dist in pend:
                last_dist[key] = dist
            for i_, r in enumerate(rows):                       # first_side, for this session's rows only
                if isinstance(r[24], tuple):
                    pset, sgn = r[24]
                    mine, other = sweeps.get((pset, sgn)), sweeps.get((pset, -sgn))
                    rows[i_] = r[:24] + (int(other is None or (mine is not None and mine < other)),) + r[25:]
        prev_mid = mid
    ev = pd.DataFrame(rows, columns=COLS)
    ev["date"] = pd.to_datetime(ev["date"])
    for k in ("w_wk", "w_pd", "w_d3"):
        ev[k] = ev[k].astype(int)
    print(f"{sym}: {len(ev)} rows, {ev[(ev.ctrl == 0) & (ev.type == 'chain') & (ev.ex == 'd50')].shape[0]} chains, {time.time() - t0:.0f}s", flush=True)
    return ev


def _load():
    from cycle import load_events
    ev = load_events(folder=OUT)
    return ev[(ev["date"] >= "2019-01-01") & (ev["date"] <= "2022-12-31") & (ev["ctrl"] == 0) & ~ev["pre"]]


def power(batch_path: str):
    """Counts and day-clustered standard errors of each row. No mean is printed."""
    import gates as G
    batch = json.loads(Path(batch_path).read_text())
    ev = _load()
    need = G.bar(G.Ledger().n + len(batch["hypotheses"]))
    for hyp in batch["hypotheses"]:
        oc = hyp.get("outcome", "r_b")
        s = ev[ev[oc].notna()].query(hyp["query"])
        net = (s[oc] - s["cost_a" if oc == "r_a" else "cost_b"]).to_numpy()
        infl = pd.Series(net - net.mean()).groupby(s["date"].values).sum() / max(len(net), 1)
        se = float(np.sqrt((infl ** 2).sum()))
        print(f"{hyp['name'][:60]:<60} trades {len(s):>5} days {len(infl):>4} se {se:.3f}  R for t=2: {2 * se:.3f}  for the bar ({need:.2f}): {need * se:.3f}")


def pnet(batch_path: str, draws: int = 5000, seed: int = 3):
    """p_net: the share of sign-flipped samples (one coin per calendar date, all three markets together) whose mean net R
    is at least the real one."""
    batch = json.loads(Path(batch_path).read_text())
    ev = _load()
    rng = np.random.default_rng(seed)
    for hyp in batch["hypotheses"]:
        oc = hyp.get("outcome", "r_b")
        s = ev[ev[oc].notna()].query(hyp["query"])
        day = (s[oc] - s["cost_a" if oc == "r_a" else "cost_b"]).groupby(s["date"].values).sum().to_numpy()
        if not len(day):
            continue
        sims = (rng.choice((-1.0, 1.0), size=(draws, len(day))) * day).sum(axis=1)
        print(f"{hyp['name'][:60]:<60} p_net {float((sims >= day.sum()).mean()):.4f}")


if __name__ == "__main__":
    if len(sys.argv) > 2 and sys.argv[1] == "--power":
        power(sys.argv[2])
    elif len(sys.argv) > 2 and sys.argv[1] == "--pnet":
        pnet(sys.argv[2])
    else:
        OUT.mkdir(parents=True, exist_ok=True)
        for s in (sys.argv[1:] or ["ES", "NQ", "YM"]):
            e = build(s)
            e.to_parquet(OUT / f"events_{s}.parquet")
            pd.DataFrame({"tf": ["1m"] * len(e)}).to_parquet(OUT / f"ctx_{s}.parquet")
