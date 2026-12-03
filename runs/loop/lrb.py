"""Improvement loop: ICT's Charter / Trade Executions entry as ONE ordered event: "level, run, body close" (cycle 37,
D59; docs/model_reviews/charter_trade_executions.md Part B2 and proposal 1). No structure shift: a higher-timeframe
level known before the run, a run into it that takes the session's nearest swing low, then the first 1m BODY close back
above the CE (midpoint) of the raid wick. One row per entry. Written to .../loop/lrb/events_{SYM}.parquet;
`enrich.py --folder .../loop/lrb` adds the context columns. Only 2019-22 is built.

    python3 runs/loop/lrb.py                 # ES NQ YM, about a minute each
    python3 runs/loop/lrb.py --power         # counts, level counts, costs and standard errors only, no mean of any outcome

Definitions (long side; shorts mirrored; "our interpretation" wherever ICT leaves judgment; fixed before any score):
- session: from 18:00 New York the evening before; Monday to Friday; daily candles are these sessions.
- 5m candles, clock aligned. A swing low is a 5m candle whose low is under the low of the candle on each side, known
  when the candle after it closes. It is untaken until a 1m bar trades a tick below it.
- run (step c): between 07:00 and 10:29 a 1m bar trades a tick below the NEAREST untaken swing low of the session (the
  highest one). From that bar the run's low is followed; the raid candle is the 5m candle that holds the run's low.
- raid wick: the raid candle's lower wick once that 5m candle is complete: from the run's low up to the lower end of
  its body (min of open and close). CE = the middle of that wick. A raid candle with a wick under 2 ticks ends the run
  (there is no wick to read), unless a later bar makes a new low first (then that bar's 5m candle is the raid candle).
- trigger (step d): the first 1m bar that OPENS after the raid candle is complete, makes no new low for the run and
  CLOSES above the CE. It must close by 10:30. A 1m bar that closes at or under the CE without a new low keeps the run
  waiting.
- type 'mkt' (the model, proposal 1): entry at the open of the next 1m bar after the trigger.
  type 'two' (te59 "two closes have respected it"): entry at the open of the bar after the SECOND consecutive 1m close
  above the CE with no new low, both by 10:30.
  type 'lim' (step f, the switch): after the trigger, a buy limit at the CE for 30 minutes, filled by the first 1m bar
  that trades a tick THROUGH it, at the CE or at that bar's open if it opens below (D46).
- stop (step g): one tick under the run's low (under the wick). R is on that first risk. No floor on the stop.
- level (step a), all known before the session's 07:00 bar except today's opening gap, each a price zone [lo, hi]:
  'dgap'  a bullish daily fair value gap (candle k's low above candle k-2's high) of the last 60 sessions, complete
          before this session, and never traded a tick under its lower edge since;
  'dinv'  a bearish daily gap of the last 60 sessions that a later daily candle CLOSED above (inverted), not traded a
          tick under its lower edge after that close;
  'h4gap' a bullish gap of 4-hour candles (clock aligned from 18:00) of the last 5 sessions whose third candle ended
          by 06:00 today, never traded a tick under its lower edge since;
  'dwick' the lower wick of each of the previous 3 daily candles, from the low to the wick's CE, when no later bar
          before 07:00 has traded under that low;
  'org'   the opening range gap: the 16:14 close to the next 09:30 open; yesterday's all morning, today's for runs that
          start after 09:30; 'ndog' the 16:59 close to this session's 18:00 open; 'nwog' the last close of the previous
          week to this week's first open; 'fpg' yesterday's first 1m fair value gap whose three candles lie in
          09:30-10:00. These four serve both sides. Zones under one tick are dropped.
  The run "trades into" a level when the run's LOW lies inside the zone (lo <= low <= hi). `lvl` = the names of every
  zone that holds the low, joined by '+', or '' (no level behind the run: placebo 1). `sh` = 1 when `lvl` is '' and the
  low lies inside a real zone moved AWAY by the mean daily range of the previous 20 sessions (placebo 2: a level
  shifted by the day's average range; down for a long).
- exit (step h and the proposal): half off at the nearest untaken 5m swing high of the session that is at least 0.5 R
  above the entry, the rest at the next one above it; with only one such high everything goes there; with none the
  row has no r_a (kept for r_b). Highs are read from bars before the entry bar. Abort: a 1m body close under the CE
  closes what is left at that close. Flat at the 15:59 bar. Inside a 1m bar: stop first, then targets (none on the
  entry bar), then the abort test on the close.
  `r_a` = that exit. `r_i` = the same without the abort (the switch that shows what the body-close rule does).
  `r_b` = stop 0.20% away, 2R, flat 15:59 (the proposal's "0.20% floor" switch; also what the loop's controls use).
- at most 2 entries a day per side and type. After a trigger or a dead run the side may start a new run.
- costs: $5 a side per contract as R of the trade's own risk (cost_a for r_a / r_i, cost_b for r_b).
- control (ctrl = 1): the mirrored trade (same entry, opposite side, same stop, target and abort distances).
- `run_pct` = (swing low taken - run low) as % of price; `wick_pct` = the wick's height; `wait` = 1m bars from the raid
  candle's end to the trigger; `sl_age` = minutes from the taken swing low's candle to the raid bar.
"""
from __future__ import annotations

import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import events as E  # noqa: E402

OUT = E.OUT.parent / "lrb"
SYMS = ("ES", "NQ", "YM")
T_RUN, T_TRIG, T_LIM_END = 420, 630, 660          # runs start 07:00-10:29, trigger closes by 10:30, limit fills before 11:00
LIM_LIFE, CAP, MIN_WICK_TICKS, MIN_T = 30, 2, 2, 0.5
D_LOOK, H4_LOOK, WICK_DAYS, ADR_N = 60, 5, 3, 20
YEARS = ("2018-09-01", "2022-12-31")              # sessions before 2019 so the first day has its 60 daily candles
COLS = ["zid", "ctrl", "type", "tf", "dir", "ts", "date", "mod", "top", "bottom", "entry", "height_pct", "age_min", "pre",
        "risk_a_pct", "r_a", "exit_a", "bars_a", "cost_a", "r_b", "exit_b", "bars_b", "cost_b", "f30", "f60", "f120",
        "rr_a", "r_i", "x_i", "lvl", "sh", "n_t", "run_pct", "wick_pct", "wait", "sl_age", "raid_mod"]


def sim(h, l, c, e, fl, entry, dd, risk, tg, ce_dist, abort):
    """Half at tg[0], half at tg[1] (all at tg[0] when there is one), stop `risk` away, optional abort on a 1m close more
    than `ce_dist` against the entry (= under the CE for a long). Returns (R before costs, partials taken, bars held)."""
    parts = [1.0] if len(tg) == 1 else [0.5, 0.5]
    left, r, k = 1.0, 0.0, 0
    for i in range(e, fl + 1):
        lo, hi = (l[i], h[i]) if dd > 0 else (-h[i], -l[i])
        p0 = entry * dd
        if lo <= p0 - risk:
            return r - left, k, i - e
        if i > e:
            while k < len(tg) and hi >= p0 + tg[k]:
                r += parts[k] * tg[k] / risk
                left -= parts[k]
                k += 1
            if k == len(tg):
                return r, k, i - e
        if abort and (c[i] - entry) * dd < -ce_dist:
            return r + left * (c[i] - entry) * dd / risk, k, i - e
    return r + left * (c[fl] - entry) * dd / risk, k, fl - e


def scan(o, h, l, c, mod, a, b, comp_of, o5, l5, c5, h5, k_of, tick):
    """One session, one side, in 'up' coordinates (a short is scanned with prices negated and high / low swapped).
    Bars a..b-1 of the 1m arrays; `k_of[i]` = the 5m candle of bar i, `comp_of[k]` = first 1m bar after candle k.
    Returns entries as dicts. Nothing here reads a bar later than the one being processed."""
    out = []
    lows, highs = [], []                           # untaken confirmed swings: (value, 1m position of the candle's first bar)
    k_conf = 0                                     # next 5m candle whose completion has not been processed
    run = None
    pend_m, pend_l = [], []                        # entries waiting for the next open; live limit orders
    n_ev = {"mkt": 0, "two": 0, "lim": 0}
    k0 = int(k_of[a])
    n5 = len(l5)
    for i in range(a, b):
        # 1. swings confirmed by 5m candles complete before this bar opens
        while k_conf < n5 and comp_of[k_conf] <= i:
            k = k_conf
            if k - 2 >= k0:
                if l5[k - 1] < l5[k - 2] and l5[k - 1] < l5[k]:
                    lows.append((l5[k - 1], k - 1))
                if h5[k - 1] > h5[k - 2] and h5[k - 1] > h5[k]:
                    highs.append((h5[k - 1], k - 1))
            k_conf += 1
        tg_now = sorted(v for v, _ in highs)
        # 2. entries at this bar's open, limit fills in this bar (targets from bars before it)
        for ev in pend_m:
            out.append({**ev, "e": i, "entry": o[i], "tg": tg_now})
        pend_m = []
        keep = []
        for ev in pend_l:
            if i > ev["until"] or mod[i] >= T_LIM_END:
                continue
            if l[i] <= ev["ce"] - tick:
                if n_ev["lim"] < CAP:
                    n_ev["lim"] += 1
                    out.append({**ev, "e": i, "entry": min(ev["ce"], o[i]), "tg": tg_now})
            else:
                keep.append(ev)
        pend_l = keep
        # 3. this bar: swings taken, the run, the trigger
        m = mod[i]
        near = max(lows)[0] if lows else None
        raided = near is not None and l[i] <= near - tick
        if run is None and raided and T_RUN <= m < T_TRIG:
            sl_k = max(lows)[1]
            run = dict(i0=i, sl=near, low=l[i], m=i, closes=0, sl_age=(i - comp_of[sl_k]) + 5, done_mkt=False)
        elif run is not None:
            if m >= T_TRIG:
                run = None
            elif l[i] < run["low"]:
                run["low"], run["m"], run["closes"] = l[i], i, 0
                if run["done_mkt"]:                 # the first trigger's reference is gone: the run is over
                    run = None
            else:
                km = int(k_of[run["m"]])
                if i >= comp_of[km]:
                    body = min(o5[km], c5[km])
                    if body - run["low"] < MIN_WICK_TICKS * tick:
                        run = None
                    else:
                        ce = (body + run["low"]) / 2
                        if c[i] > ce:
                            run["closes"] += 1
                            base = dict(low=run["low"], ce=ce, sl=run["sl"], t=i, i0=run["i0"], wick=body - run["low"],
                                        wait=i - int(comp_of[km]), sl_age=run["sl_age"])
                            if run["closes"] == 1 and not run["done_mkt"]:
                                run["done_mkt"] = True
                                if n_ev["mkt"] < CAP:
                                    n_ev["mkt"] += 1
                                    pend_m.append({**base, "type": "mkt"})
                                pend_l.append({**base, "type": "lim", "until": i + LIM_LIFE})
                            elif run["closes"] == 2:
                                if n_ev["two"] < CAP:
                                    n_ev["two"] += 1
                                    pend_m.append({**base, "type": "two"})
                                run = None
                        else:
                            if run["done_mkt"]:     # a close back at or under the CE after the first: no second close
                                run = None
                            else:
                                run["closes"] = 0
        lows = [s for s in lows if l[i] > s[0] - tick]
        highs = [s for s in highs if h[i] < s[0] + tick]
    return out


def zones_for(sym, df1, td, days, starts, ends, tick):
    """Per session j: (long zones, short zones, shift), each zone (lo, hi, name, known_mod). Read from bars before 07:00
    of session j only (today's opening gap carries known_mod 571)."""
    idx = df1.index
    o, h, l, c = (df1[k].to_numpy(float) for k in ("open", "high", "low", "close"))
    mod = (idx.hour * 60 + idx.minute).to_numpy()
    cal = idx.tz_localize(None).normalize().values.astype("datetime64[D]")
    nd = len(days)
    do = np.array([o[starts[j]] for j in range(nd)])
    dc = np.array([c[ends[j] - 1] for j in range(nd)])
    dh = np.maximum.reduceat(h, starts)
    dl = np.minimum.reduceat(l, starts)
    # position of the 07:00 cut of each session (first bar of the session's own calendar day with mod >= 420)
    def _cut(j):
        m7 = (cal[starts[j]:ends[j]] == days[j]) & (mod[starts[j]:ends[j]] >= T_RUN)
        return starts[j] + int(np.argmax(m7)) if m7.any() else ends[j]
    cut7 = np.array([_cut(j) for j in range(nd)])
    # 4h candles
    b4 = E.bars(df1, 240)
    h4, l4 = b4["high"].to_numpy(), b4["low"].to_numpy()
    e4 = pd.DatetimeIndex(b4["end"])
    end4 = idx.searchsorted(e4)                     # first 1m bar after each 4h candle
    # opening range gap per calendar day: last close at or before 16:14 (from 09:30) and the 09:30 open
    s_cal = pd.Series(cal)
    rth = (mod >= 570) & (mod <= 974)
    settle = pd.Series(np.where(rth, c, np.nan)).groupby(s_cal.values).last()
    open930 = pd.Series(np.where(mod == 570, o, np.nan)).groupby(s_cal.values).first()
    cal_days = settle.index.values
    # yesterday's first 1m gap with all three candles in 09:30-10:00
    fpg = {}
    pos930 = np.flatnonzero(mod == 570)
    for p in pos930:
        q = p
        while q + 2 < len(mod) and cal[q + 2] == cal[p] and mod[q + 2] < 600:
            if l[q + 2] > h[q]:                     # bullish gap
                if l[q + 2] - h[q] >= tick:
                    fpg[cal[p]] = (h[q], l[q + 2])
                    break
            if h[q + 2] < l[q]:
                if l[q] - h[q + 2] >= tick:
                    fpg[cal[p]] = (h[q + 2], l[q])
                    break
            q += 1
    res = {}
    week_of = pd.DatetimeIndex(days).to_period("W-SUN")       # sessions dated Monday..Friday share a week
    for j in range(D_LOOK + 3, nd):
        if pd.Timestamp(days[j]).dayofweek > 4:
            continue
        a, cut = int(starts[j]), int(cut7[j])
        t_lo, t_hi = (l[a:cut].min(), h[a:cut].max()) if cut > a else (np.inf, -np.inf)

        def min_low(p0, p1):                         # lowest low of 1m bars p0..p1-1
            return l[p0:p1].min() if p1 > p0 else np.inf

        def max_high(p0, p1):
            return h[p0:p1].max() if p1 > p0 else -np.inf

        def lo_after(k):                             # lowest low after daily candle k, up to the 07:00 cut
            return min(dl[k + 1:j].min() if k + 1 < j else np.inf, t_lo)

        def hi_after(k):
            return max(dh[k + 1:j].max() if k + 1 < j else -np.inf, t_hi)

        zl, zs = [], []
        # daily gaps and inversions: candles k-2, k-1, k all complete before session j
        for k in range(j - D_LOOK, j):
            if k - 2 < 0:
                continue
            if dl[k] > dh[k - 2]:                   # bullish gap [dh[k-2], dl[k]]
                lo, hi = dh[k - 2], dl[k]
                if hi - lo >= tick:
                    if lo_after(k) > lo - tick:
                        zl.append((lo, hi, "dgap", 0))
                    else:                           # inverted by a later daily close below it -> resistance
                        inv = next((q for q in range(k + 1, j) if dc[q] < lo), None)
                        if inv is not None and hi_after(inv) < hi + tick:
                            zs.append((lo, hi, "dinv", 0))
            if dh[k] < dl[k - 2]:                   # bearish gap [dh[k], dl[k-2]]
                lo, hi = dh[k], dl[k - 2]
                if hi - lo >= tick:
                    if hi_after(k) < hi + tick:
                        zs.append((lo, hi, "dgap", 0))
                    else:
                        inv = next((q for q in range(k + 1, j) if dc[q] > hi), None)
                        if inv is not None and lo_after(inv) > lo - tick:
                            zl.append((lo, hi, "dinv", 0))
        # 4h gaps: third candle ended by 06:00 today (first 1m bar after it is at or before the 07:00 cut - 60 bars is
        # not assumed; the rule is end time <= 06:00 of the session's day)
        lim6 = pd.Timestamp(days[j]).tz_localize(idx.tz) + pd.Timedelta(hours=6)
        first4 = pd.Timestamp(days[j - H4_LOOK]).tz_localize(idx.tz) - pd.Timedelta(hours=6)
        k4a = int(b4.index.searchsorted(first4))
        for k in range(max(k4a, 2), len(b4)):
            if e4[k] > lim6:
                break
            if l4[k] > h4[k - 2] and l4[k] - h4[k - 2] >= tick and min_low(int(end4[k]), cut) > h4[k - 2] - tick:
                zl.append((h4[k - 2], l4[k], "h4gap", 0))
            if h4[k] < l4[k - 2] and l4[k - 2] - h4[k] >= tick and max_high(int(end4[k]), cut) < l4[k - 2] + tick:
                zs.append((h4[k], l4[k - 2], "h4gap", 0))
        # daily wicks of the previous 3 sessions
        for k in range(j - WICK_DAYS, j):
            bl, bh = min(do[k], dc[k]), max(do[k], dc[k])
            if bl - dl[k] >= 2 * tick and lo_after(k) >= dl[k]:
                zl.append((dl[k], (dl[k] + bl) / 2, "dwick", 0))
            if dh[k] - bh >= 2 * tick and hi_after(k) <= dh[k]:
                zs.append(((dh[k] + bh) / 2, dh[k], "dwick", 0))
        both = []
        # opening range gaps: yesterday's (the latest calendar day before today with both prices) and today's
        today = days[j]
        ci = int(np.searchsorted(cal_days, today))
        prevs = [q for q in range(ci - 1, max(ci - 6, 0), -1) if not np.isnan(open930.values[q]) and q - 1 >= 0]
        def org_of(q):
            ps = [p for p in range(q - 1, max(q - 6, -1), -1) if not np.isnan(settle.values[p])]
            if not ps or np.isnan(open930.values[q]):
                return None
            x, y = settle.values[ps[0]], open930.values[q]
            return (min(x, y), max(x, y)) if abs(x - y) >= tick else None
        if prevs:
            z = org_of(prevs[0])
            if z:
                both.append((*z, "org", 0))
            f = fpg.get(cal_days[prevs[0]])
            if f:
                both.append((*f, "fpg", 0))
        if ci < len(cal_days) and cal_days[ci] == today:
            z = org_of(ci)
            if z:
                both.append((*z, "org", 571))
        # new day opening gap: previous session's last close to this session's first open
        x, y = dc[j - 1], do[j]
        if abs(x - y) >= tick:
            both.append((min(x, y), max(x, y), "ndog", 0))
        # new week opening gap: last close of the previous week to the first open of this week
        w = np.flatnonzero(week_of == week_of[j])
        j0 = int(w[0])
        if j0 >= 1:
            x, y = dc[j0 - 1], do[j0]
            if abs(x - y) >= tick:
                both.append((min(x, y), max(x, y), "nwog", 0))
        adr = float((dh[j - ADR_N:j] - dl[j - ADR_N:j]).mean())
        res[j] = (zl + both, zs + both, adr)
    return res


def build(sym: str, df1: pd.DataFrame | None = None) -> pd.DataFrame:
    t0 = time.time()
    if df1 is None:
        df1 = E.load(sym)
        df1 = df1[(df1.index >= pd.Timestamp(YEARS[0], tz=df1.index.tz)) & (df1.index < pd.Timestamp(YEARS[1], tz=df1.index.tz) + pd.Timedelta(days=1))]
    idx = df1.index
    o, h, l, c = (df1[k].to_numpy(float) for k in ("open", "high", "low", "close"))
    n1 = len(idx)
    mod = (idx.hour * 60 + idx.minute).to_numpy()
    cal = idx.tz_localize(None).normalize().values.astype("datetime64[D]")
    td = E.trade_date(idx)
    flat_of_day = pd.Series(np.where(mod <= E.T_FLAT, np.arange(n1), -1)).groupby(cal).transform("max").to_numpy()
    tick = E.TICK[sym]
    rt_pts = 2 * E.SIDE_USD / E.PT_USD[sym]
    days, starts = np.unique(td, return_index=True)
    ends = np.append(starts[1:], n1)
    zones = zones_for(sym, df1, td, days, starts, ends, tick)
    rows, zid = [], 0
    for j in range(len(days)):
        if j not in zones or str(days[j]) < "2019-01-01":
            continue
        a = int(starts[j])
        sess = np.flatnonzero((cal[a:ends[j]] < days[j]) | (mod[a:ends[j]] < T_LIM_END)) + a   # 18:00 to 10:59
        if len(sess) < 300 or not (cal[sess[-1]] == days[j]):
            continue
        s0, s1 = int(sess[0]), int(sess[-1]) + 1
        mins = ((idx[s0:s1] - idx[s0].floor("5min")) / pd.Timedelta(minutes=1)).to_numpy().astype(int)
        k5 = mins // 5
        cut = np.flatnonzero(np.diff(k5)) + 1
        first = np.r_[0, cut]
        o5, c5 = o[s0:s1][first], c[s0:s1][np.r_[cut - 1, s1 - s0 - 1]]
        h5, l5 = np.maximum.reduceat(h[s0:s1], first), np.minimum.reduceat(l[s0:s1], first)
        k_rel = np.cumsum(np.r_[0, np.diff(k5) != 0])
        comp = np.r_[cut, s1 - s0]                  # relative position of the first 1m bar after each 5m candle
        zl, zs, adr = zones[j]
        m_s = mod[s0:s1]
        for d in (1, -1):
            if d > 0:
                got = scan(o[s0:s1], h[s0:s1], l[s0:s1], c[s0:s1], m_s, 0, s1 - s0, comp, o5, l5, c5, h5, k_rel, tick)
                zz = zl
            else:
                got = scan(-o[s0:s1], -l[s0:s1], -h[s0:s1], -c[s0:s1], m_s, 0, s1 - s0, comp, -o5, -h5, -c5, -l5, k_rel, tick)
                zz = [(-hi, -lo, nm, km) for lo, hi, nm, km in zs]
            for g in got:
                zid += 1
                e = s0 + g["e"]
                if g["type"] != "lim" and (idx[e] - idx[s0 + g["t"]]) > pd.Timedelta(minutes=5):
                    continue
                fl = int(flat_of_day[e])
                if fl <= e or cal[e] != days[j]:
                    continue
                low_u, ce_u, ent_u = g["low"], g["ce"], g["entry"]
                risk = ent_u - (low_u - tick)
                if risk <= 0:
                    continue
                raid_mod = int(m_s[g["i0"]])
                names = sorted({nm for lo, hi, nm, km in zz if lo <= low_u <= hi and km <= raid_mod})
                sh = int(not names and any(lo - adr <= low_u <= hi - adr and km <= raid_mod for lo, hi, nm, km in zz))
                tg = [t - ent_u for t in g["tg"] if t - ent_u >= MIN_T * risk][:2]
                entry = d * ent_u
                risk_b = E.FIX_PCT * entry
                cost_a, cost_b = rt_pts / risk, rt_pts / risk_b
                for ctrl, dd in ((0, d), (1, -d)):
                    if tg:
                        r_a, x_a, n_a = sim(h, l, c, e, fl, entry, dd, risk, tg, ent_u - ce_u, True)
                        r_i, x_i, _ = sim(h, l, c, e, fl, entry, dd, risk, tg, ent_u - ce_u, False)
                    else:
                        r_a, x_a, n_a, r_i, x_i = np.nan, 0, 0, np.nan, 0
                    r_b, x_b, n_b = E.simulate(h, l, c, e, fl, entry, entry - dd * risk_b, dd)
                    f = [(c[min(e + m, fl)] - entry) * dd / entry * 100 for m in (30, 60, 120)]
                    rows.append((zid, ctrl, g["type"], "1m", dd, idx[e], days[j], int(mod[e]), max(entry, d * low_u),
                                 min(entry, d * low_u), entry, g["wick"] / abs(entry) * 100, e - (s0 + g["i0"]), False, risk / abs(entry) * 100,
                                 r_a, x_a, n_a, cost_a, r_b, x_b, n_b, cost_b, *f, (tg[0] / risk if tg else np.nan), r_i, x_i,
                                 "+".join(names), sh, len(tg), (g["sl"] - low_u) / abs(entry) * 100, g["wick"] / abs(entry) * 100,
                                 g["wait"], g["sl_age"], raid_mod))
    ev = pd.DataFrame(rows, columns=COLS)
    ev.insert(0, "sym", sym)
    ev["date"] = pd.to_datetime(ev["date"])
    ev["has_lvl"] = (ev["lvl"] != "").astype(int)
    ev["session"] = pd.cut(ev["mod"], [0, 300, 570, 720, 810, 2000], right=False, labels=["london", "pre", "am", "lunch", "pm"]).astype(str)
    print(f"{sym}: {len(ev)} rows, {time.time() - t0:.0f}s", flush=True)
    return ev


def power() -> None:
    """Counts and day-clustered standard errors, real rows, 2019-22. No mean of any outcome is printed."""
    def se(x: pd.DataFrame, col: str) -> float:
        x = x[x[col].notna()]
        net = x[col] - x["cost_b" if col == "r_b" else "cost_a"]
        g = net.groupby(x["date"].values)
        infl = (g.sum() - net.mean() * g.count()) / len(x)
        return float(np.sqrt((infl ** 2).sum()))
    ev = pd.concat([pd.read_parquet(OUT / f"events_{s}.parquet") for s in SYMS], ignore_index=True)
    ev = ev[ev["ctrl"] == 0]
    for typ, x0 in ev.groupby("type"):
        for name, x in (("level", x0[x0["has_lvl"] == 1]), ("no level", x0[x0["has_lvl"] == 0]), ("shifted", x0[x0["sh"] == 1])):
            t = x[x["r_a"].notna()]
            print(f"{typ} {name:<8}: entries {len(x):>5}, with a target {len(t):>5}, dates {t['date'].nunique():>4}, by market {t.groupby('sym').size().to_dict()}, "
                  f"median cost_a {t['cost_a'].median():.3f} R, mean cost_a {t['cost_a'].mean():.3f} R, median risk {t['risk_a_pct'].median():.3f}%, "
                  f"standard error (R): r_a {se(x, 'r_a'):.3f}, r_i {se(x, 'r_i'):.3f}, r_b {se(x, 'r_b'):.3f}")
        lv = x0[x0["has_lvl"] == 1]["lvl"].str.split("+").explode().value_counts().to_dict()
        print(f"{typ} level names (an entry can hold several): {lv}")


if __name__ == "__main__":
    if "--power" in sys.argv:
        power()
    else:
        OUT.mkdir(parents=True, exist_ok=True)
        for s in ([a for a in sys.argv[1:] if not a.startswith("--")] or list(SYMS)):
            build(s).to_parquet(OUT / f"events_{s}.parquet")
