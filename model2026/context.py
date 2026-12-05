"""What is known before a session starts: L01 regime, L02 week, L04 daily bias and draw, L06 levels and pools.

Everything for day k is built from sessions before k, plus (for levels with a later `t_known`) bars of day k
up to that minute only. A level or pool may be used by the engine only from its `t_known` clock minute on.
"""
from __future__ import annotations

import datetime as dt
from dataclasses import dataclass, field

import numpy as np

from .config import Config
from .data import Bars, Day

NARROW = {"org", "org_prev", "nwog", "daily_array", "lookback", "pd_hl", "on_hl", "pm_range", "proj"}   # L16b kinds


@dataclass
class Level:
    px: float
    kind: str
    name: str
    t_known: int


@dataclass
class Pool:
    px: float
    side: int          # +1 buy-side liquidity above a high, -1 sell-side below a low
    name: str
    t_known: int
    smooth: bool = False
    taken_t: int = 10 ** 9   # clock minute at which price first traded beyond it (set by the engine)


@dataclass
class DayCtx:
    k: int
    day: Day
    weekday: int
    px: float                 # traded price of the prior close: the base for "fraction of price" numbers
    bias: int                 # +1 bullish, -1 bearish, 0 none
    bias_age: int
    draw: float               # nan when there is no draw
    draw_name: str
    hr: bool                  # high resistance
    hr_overlap: float
    org: float                # 09:30 open minus the prior 16:14 close; nan without one
    org_base: float           # the prior 16:14 close
    pm: tuple                 # (low, high, drift sign) of the pre-market range; () when missing
    pm_end: int
    tags: frozenset = frozenset()
    levels: list = field(default_factory=list)
    pools: list = field(default_factory=list)
    # ---- read by the setups added in v0.3 only ----
    darrays: list = field(default_factory=list)   # live daily arrays near price: dicts {lo, hi, dir, k}        (S21)
    zones: list = field(default_factory=list)     # (lo, hi, kind, name): week gap, earlier opening gaps, daily arrays (S19)
    nwog: tuple = ()                              # (prior week's last close, this week's first print)          (S22)
    old_high: float = float("nan")                # highest high of the last s15_high_days sessions            (S15)
    up_days: int = 0                              # up closes among the last seven sessions                     (S15)

    def levels_at(self, t: int):
        return [x for x in self.levels if x.t_known <= t]


def _daily_arrays(days: list[Day], cfg: Config):
    """Bias state for every day from the days before it. [ICT R4.5, R4.6] The daily array is the newest daily
    fair value gap; the bias is its direction while daily CLOSES hold beyond its midpoint, and flips on a close
    through the midpoint. [OURS] which array governs = the most recent event (a new gap, or a midpoint failure)."""
    n = len(days)
    out = [(0, 0, [])] * n
    arrays: list[dict] = []           # {dir, lo, hi, k, flips}
    bias, ev = 0, -10 ** 6
    for k in range(n):
        age = k - ev
        live = [a for a in arrays if k - a["k"] <= cfg.daily_lookback]
        out[k] = (bias if age <= cfg.bias_max_age else 0, age, [dict(a) for a in live])
        arrays = live
        d = days[k]
        for a in arrays:
            mid = (a["lo"] + a["hi"]) / 2
            if a["dir"] > 0 and d.c < mid or a["dir"] < 0 and d.c > mid:
                a["dir"], a["flips"] = -a["dir"], a["flips"] + 1
                bias, ev = a["dir"], k
        arrays = [a for a in arrays if a["flips"] <= 1]
        if k >= 2:
            p = days[k - 2]
            if d.l > p.h:
                arrays.append({"dir": 1, "lo": p.h, "hi": d.l, "k": k, "flips": 0})
                bias, ev = 1, k
            elif d.h < p.l:
                arrays.append({"dir": -1, "lo": d.h, "hi": p.l, "k": k, "flips": 0})
                bias, ev = -1, k
    return out


def _swings(h: np.ndarray, l: np.ndarray):
    """Three-candle swing highs and lows. Returns index arrays of the swing candles (each is confirmed one bar later)."""
    if len(h) < 3:
        return np.array([], int), np.array([], int)
    sh = np.flatnonzero((h[1:-1] > h[:-2]) & (h[1:-1] >= h[2:])) + 1
    sl = np.flatnonzero((l[1:-1] < l[:-2]) & (l[1:-1] <= l[2:])) + 1
    return sh, sl


def _smooth(vals: np.ndarray, tol: float, top: bool) -> list[float]:
    """Relative equal highs (or lows): two or more swing points within `tol`, with no swing beyond them between."""
    out = []
    v = np.sort(vals)[::-1] if top else np.sort(vals)
    used = np.zeros(len(v), bool)
    for a in range(len(v)):
        if used[a]:
            continue
        grp = [b for b in range(a, len(v)) if abs(v[b] - v[a]) <= tol]
        if len(grp) >= 2:
            out.append(float(v[a]))
            used[grp] = True
    return out


class Context:
    def __init__(self, bars: Bars, cal, cfg: Config):
        self.b, self.cal, self.cfg = bars, cal, cfg
        self.days = bars.days
        self._bias = _daily_arrays(self.days, cfg)
        self.fpg_prev: dict[int, tuple] = {}      # day index -> (lo, hi) of that day's first presented gap (engine fills it)
        hs = np.array([d.h for d in self.days], float)
        cs = np.array([d.c for d in self.days], float)
        n, w = len(hs), cfg.s15_high_days
        self._old_high = np.full(n, np.nan)       # [OURS, S15] known before day k: sessions k - w .. k - 1
        for k in range(w, n):
            self._old_high[k] = hs[k - w:k].max()
        up = np.concatenate([[0.0], (np.diff(cs) > 0).astype(float)])
        self._up_days = np.array([int(up[max(0, k - 7):k].sum()) for k in range(n)])

    def _five(self, day: Day, t0: int, t1: int):
        """5-minute highs and lows of the session between clock minutes [t0, t1)."""
        b = self.b
        i0, i1 = b.at(day, t0), b.at(day, t1)
        if i1 - i0 < 3:
            return np.array([]), np.array([])
        g = (b.t[i0:i1] - t0) // 5
        u = np.unique(g)
        return (np.array([b.h[i0:i1][g == x].max() for x in u]), np.array([b.l[i0:i1][g == x].min() for x in u]))

    def build(self, k: int) -> DayCtx | None:
        cfg, b, days = self.cfg, self.b, self.days
        day = days[k]
        if k < cfg.daily_lookback + 2 or np.isnan(day.open930):
            return None
        prev = days[k - 1]
        px = prev.px
        tol = cfg.level_tol_frac * px
        bias, age, arrays = self._bias[k]
        L: list[Level] = []
        P: list[Pool] = []

        # ---- L01 regime [OURS]: shared range of the last hr_days daily candles over their combined range ----
        w = days[k - cfg.hr_days:k]
        shared = min(d.h for d in w) - max(d.l for d in w)
        comb = max(d.h for d in w) - min(d.l for d in w)
        ov = max(0.0, shared) / comb if comb > 0 else 1.0

        # ---- L06: levels fixed before the session ----
        for n in (20, 40, 60):
            ww = days[k - n:k]
            L += [Level(max(d.h for d in ww), "lookback", f"high{n}", -360), Level(min(d.l for d in ww), "lookback", f"low{n}", -360)]
        L += [Level(prev.h, "pd_hl", "pdh_eth", -360), Level(prev.l, "pd_hl", "pdl_eth", -360)]
        if not np.isnan(prev.rth_h):
            L += [Level(prev.rth_h, "pd_hl", "pdh", -360), Level(prev.rth_l, "pd_hl", "pdl", -360)]
            P += [Pool(prev.rth_h, 1, "pdh", -360), Pool(prev.rth_l, -1, "pdl", -360)]
        Z: list[tuple] = []                                # arrays with two edges, for S19
        near: list[dict] = []
        for a in arrays:                                   # daily arrays with their quarter grades [ICT R6.9]
            if abs((a["lo"] + a["hi"]) / 2 - prev.c) > 0.03 * px:
                continue
            near.append(a)
            Z.append((a["lo"], a["hi"], "daily_array", f"dfvg{a['k']}"))
            for q in range(5):
                L.append(Level(a["lo"] + (a["hi"] - a["lo"]) * q / 4, "daily_array", f"dfvg{a['k']}_{q}", -360))
        # opening range gaps of earlier days: high, low, midpoint [ICT R6.5]
        for j in range(max(1, k - cfg.org_keep_days), k):
            dj, pj = days[j], days[j - 1]
            if not (np.isnan(dj.open930) or np.isnan(pj.rth_close)):
                for q, nm in ((0, "base"), (0.5, "mid"), (1, "open")):
                    L.append(Level(pj.rth_close + (dj.open930 - pj.rth_close) * q, "org_prev", f"org{k - j}_{nm}", -360))
                Z.append((min(pj.rth_close, dj.open930), max(pj.rth_close, dj.open930), "org_prev", f"org{k - j}"))
        # new week opening gap: last close of the prior week to the first print of this week [ICT R2.2]
        j = k
        while j > 0 and days[j].date.isocalendar()[1] == day.date.isocalendar()[1]:
            j -= 1
        nwog = ()
        if j >= 0 and j + 1 <= k:
            a0, a1 = days[j].c, days[j + 1].o
            nwog = (float(a0), float(a1))
            Z.append((min(a0, a1), max(a0, a1), "nwog", "nwog"))
            for q, nm in ((0, "close"), (0.5, "mid"), (1, "open")):
                L.append(Level(a0 + (a1 - a0) * q, "nwog", f"nwog_{nm}", -360))
        if k - 1 in self.fpg_prev:                         # yesterday's first presented gap [ICT R6.6]
            lo, hi = self.fpg_prev[k - 1]
            L += [Level(lo, "fpg_prev", "fpg1_lo", -360), Level(hi, "fpg_prev", "fpg1_hi", -360),
                  Level((lo + hi) / 2, "fpg_prev", "fpg1_mid", -360)]

        # midnight open and the overnight range 00:00-06:59 [ICT R6.24, R6.7]
        i_mid, i7 = b.at(day, 0), b.at(day, 420)
        if i_mid < day.i1 and b.t[i_mid] < 420:
            L.append(Level(b.o[i_mid], "midnight", "midnight_open", 0))
        if i7 - i_mid >= 30:
            oh, ol = b.h[i_mid:i7].max(), b.l[i_mid:i7].min()
            L += [Level(oh, "on_hl", "on_high", 420), Level(ol, "on_hl", "on_low", 420)]
            P += [Pool(oh, 1, "on_high", 420), Pool(ol, -1, "on_low", 420)]
            h5, l5 = self._five(day, 0, 420)
            sh, sl = _swings(h5, l5)
            etol = cfg.eq_tol_frac * px
            for v in _smooth(h5[sh], etol, True):
                P.append(Pool(v, 1, "on_eqh", 420, smooth=True))
                L.append(Level(v, "pool", "on_eqh", 420))
            for v in _smooth(l5[sl], etol, False):
                P.append(Pool(v, -1, "on_eql", 420, smooth=True))
                L.append(Level(v, "pool", "on_eql", 420))

        # pre-market range 07:00-09:00, or to 08:30 on a print day, eighths and -0.5 projections [ICT R6.25, R11.31]
        tags = self.cal.tags(day.date)
        pm_end = 510 if tags & {"cpi", "ppi", "nfp"} else 540
        i9 = b.at(day, pm_end)
        pm = ()
        if i9 - i7 >= 30:
            ph, pl = b.h[i7:i9].max(), b.l[i7:i9].min()
            drift = int(np.sign(b.c[i9 - 1] - b.o[i7]))
            pm = (pl, ph, drift)
            rng = ph - pl
            L += [Level(ph, "pm_range", "pm_high", pm_end), Level(pl, "pm_range", "pm_low", pm_end),
                  Level(ph + rng / 2, "proj", "pm_proj_up", pm_end), Level(pl - rng / 2, "proj", "pm_proj_dn", pm_end)]
            L += [Level(pl + rng * q / 8, "pm_grade", f"pm_{q}", pm_end) for q in range(1, 8)]
            P += [Pool(ph, 1, "pm_high", pm_end), Pool(pl, -1, "pm_low", pm_end)]

        # today's opening range gap in eighths, and the 09:30 opening price [ICT R6.4, R6.11]
        org = base = np.nan
        if not np.isnan(prev.rth_close):
            base = prev.rth_close
            org = day.open930 - base
            L += [Level(base + org * q / 8, "org", f"org_{q}", 570) for q in range(9)]
        L.append(Level(day.open930, "open930", "open930", 570))

        # first hour's range 09:30-10:29, quarters [ICT R6.12]
        i930, i1030 = b.at(day, 570), b.at(day, 630)
        if i1030 - i930 >= 30:
            fh, fl = b.h[i930:i1030].max(), b.l[i930:i1030].min()
            L += [Level(fl + (fh - fl) * q / 4, "fh", f"fh_{q}", 630) for q in range(5)]
            P += [Pool(fh, 1, "fh_high", 630), Pool(fl, -1, "fh_low", 630)]

        # ---- L04 draw: the nearest objective on the bias side, at least draw_min_frac away [ICT R4.2; OURS] ----
        draw, dname = np.nan, ""
        if bias:
            ref = prev.c
            cands = [(x.px, x.name) for x in L if x.t_known <= -360 and x.kind in ("lookback", "pd_hl", "daily_array", "nwog", "org_prev")]
            cands = [(p_, n_) for p_, n_ in cands if (p_ - ref) * bias >= cfg.draw_min_frac * px]
            if cands:
                draw, dname = min(cands, key=lambda z: abs(z[0] - ref))
        return DayCtx(k, day, day.date.weekday(), px, bias, age, draw, dname, ov >= cfg.hr_overlap, ov,
                      org, base, pm, pm_end, tags, L, P, darrays=near, zones=Z, nwog=nwog,
                      old_high=float(self._old_high[k]), up_days=int(self._up_days[k]))


def near_levels(levels, lo: float, hi: float, tol: float):
    """Levels inside the zone [lo, hi] widened by `tol`."""
    return [x for x in levels if lo - tol <= x.px <= hi + tol]
