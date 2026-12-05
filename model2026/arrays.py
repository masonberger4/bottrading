"""L08 arrays on the 1-minute chart of one session: three-candle fair value gaps, short-term swings, displacement.

Indexes are positions in the session's arrays. A gap whose third candle is `i` exists from the CLOSE of bar `i`;
a swing at candle `s` is confirmed at the close of bar `s + 1`. The engine reads only what is already closed.
"""
from __future__ import annotations

from dataclasses import dataclass

import numpy as np
import pandas as pd


@dataclass
class Gap:
    i: int            # third candle: the gap exists from this bar's close
    dir: int          # +1 bullish (support), -1 bearish (resistance)
    lo: float
    hi: float
    c1: float         # candle one's low (bullish) or high (bearish): the stop reference [ICT R10.1]
    disp: float       # middle candle's range over the median range of the minutes before it
    broke: bool       # the displacement closed through the latest intact short-term high (low)
    swing: float      # that short-term high or low (nan when none)

    @property
    def mid(self) -> float:
        return (self.lo + self.hi) / 2

    @property
    def size(self) -> float:
        return self.hi - self.lo

    def near(self, depth: float) -> float:
        """Price `depth` of the way into the gap from the edge price returns to first."""
        return self.hi - depth * self.size if self.dir > 0 else self.lo + depth * self.size


class DayArrays:
    def __init__(self, o, h, l, c, cfg, px: float):
        self.o, self.h, self.l, self.c = o, h, l, c
        n = len(o)
        rng = pd.Series(h - l)
        self.med = rng.rolling(cfg.disp_window, min_periods=min(10, cfg.disp_window)).median().shift(1).to_numpy()
        self.sh = np.flatnonzero((h[1:-1] > h[:-2]) & (h[1:-1] >= h[2:])) + 1 if n >= 3 else np.array([], int)
        self.sl = np.flatnonzero((l[1:-1] < l[:-2]) & (l[1:-1] <= l[2:])) + 1 if n >= 3 else np.array([], int)
        gmin = cfg.gap_min_frac * px
        self.gaps: list[Gap] = []
        self.by_i: dict[int, list[Gap]] = {}
        up = np.flatnonzero(l[2:] > h[:-2]) + 2
        dn = np.flatnonzero(h[2:] < l[:-2]) + 2
        for i, d in sorted([(int(i), 1) for i in up] + [(int(i), -1) for i in dn]):
            lo, hi = (h[i - 2], l[i]) if d > 0 else (h[i], l[i - 2])
            if hi - lo < gmin:
                continue
            m = self.med[i - 1]
            disp = float((h[i - 1] - l[i - 1]) / m) if m and m > 0 else np.nan
            sw = self.intact_swing(i - 1, d)
            broke = bool(not np.isnan(sw) and (max(c[i - 1], c[i]) > sw if d > 0 else min(c[i - 1], c[i]) < sw))
            g = Gap(i, d, float(lo), float(hi), float(l[i - 2] if d > 0 else h[i - 2]), disp, broke, sw)
            self.gaps.append(g)
            self.by_i.setdefault(i, []).append(g)

    def intact_swing(self, j: int, d: int, back: int = 90) -> float:
        """The latest swing high (d=+1) or low (d=-1) at a candle before `j - 1`, confirmed before bar `j`, that no
        bar between it and `j` has traded through. nan when there is none within `back` bars."""
        sw = self.sh if d > 0 else self.sl
        k = int(np.searchsorted(sw, j - 1, side="left")) - 1      # swings at candles <= j - 2
        while k >= 0 and j - sw[k] <= back:
            s = sw[k]
            if d > 0 and (s + 1 >= j or self.h[s + 1:j].max() <= self.h[s]):
                return float(self.h[s])
            if d < 0 and (s + 1 >= j or self.l[s + 1:j].min() >= self.l[s]):
                return float(self.l[s])
            k -= 1
        return np.nan


    def swing_unclosed(self, j: int, d: int, beyond: float, back: int = 90):
        """[L12, v0.5] The latest swing high (d=+1) or low (d=-1) confirmed before bar `j` (so at a candle <= j - 2)
        that lies beyond the price `beyond` in direction `d` and that no candle before `j` has CLOSED through.
        Returns (candle, level) or None. The stop is moved on closes [ICT R10.18], so a wick through does not count."""
        sw = self.sh if d > 0 else self.sl
        k = int(np.searchsorted(sw, j - 1, side="left")) - 1
        while k >= 0 and j - sw[k] <= back:
            s = int(sw[k])
            lv = float(self.h[s] if d > 0 else self.l[s])
            if (lv - beyond) * d > 0:
                seg = self.c[s + 1:j]
                if not len(seg) or (seg.max() <= lv if d > 0 else seg.min() >= lv):
                    return s, lv
            k -= 1
        return None

    def leg_start(self, s: int, i: int, d: int) -> float:
        """[L12, v0.5; ICT R12.5 "the candle that began that leg"] The low (d=+1) or high (d=-1) the leg that broke
        the swing at candle `s` started from: the extreme from the candle after the swing to the breaking candle `i`."""
        return float(self.l[s + 1:i + 1].min() if d > 0 else self.h[s + 1:i + 1].max())


def five_min(h, l, t, t0: int, t_now: int):
    """5-minute candles on the clock from `t0`, only those complete at the close of the 1-minute bar at `t_now`
    (start + 4 <= t_now). Returns (start minute, high, low, index of the candle's last 1-minute bar) as arrays."""
    m = (t >= t0) & (t <= t_now)
    idx = np.flatnonzero(m)
    if not len(idx):
        z = np.array([])
        return z.astype(int), z, z, z.astype(int)
    b = (t[idx] - t0) // 5
    u = np.unique(b)
    u = u[t0 + u * 5 + 4 <= t_now]
    st = (t0 + u * 5).astype(int)
    hh = np.array([h[idx[b == x]].max() for x in u])
    ll = np.array([l[idx[b == x]].min() for x in u])
    last = np.array([idx[b == x][-1] for x in u], int)
    return st, hh, ll, last


def swing_points(v: np.ndarray, top: bool) -> np.ndarray:
    """Positions of three-candle swing highs (top) or lows in `v`; every one is confirmed by the candle after it."""
    if len(v) < 3:
        return np.array([], int)
    if top:
        return np.flatnonzero((v[1:-1] > v[:-2]) & (v[1:-1] >= v[2:])) + 1
    return np.flatnonzero((v[1:-1] < v[:-2]) & (v[1:-1] <= v[2:])) + 1


def smooth_groups(vals: np.ndarray, pos: np.ndarray, tol: float, top: bool) -> list:
    """Relative equal highs (lows): groups of two or more swing points within `tol`. Returns (level, last position)
    per group; the level is the group's highest high (lowest low), where the stops rest beyond."""
    out = []
    order = np.argsort(-vals if top else vals)
    used = np.zeros(len(vals), bool)
    for a in order:
        if used[a]:
            continue
        grp = [b for b in order if not used[b] and abs(vals[b] - vals[a]) <= tol]
        if len(grp) >= 2:
            out.append((float(vals[a]), int(max(pos[b] for b in grp))))
            used[grp] = True
    return out
