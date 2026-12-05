"""Bars for the engine. Real bars come only through runs/loop/fut_hist.py, whose guard returns the CHOOSE years
and raises `Sealed` for anything else (2014-18 and 2023 on stay unopened). Nothing here reads a parquet file itself.

A trading day ("session") runs 18:00 New York of the evening before to 17:00. Inside a session the clock is `t`,
minutes from midnight New York: 18:00 of the evening before is -360, 09:30 is 570, 16:14 is 974.
"""
from __future__ import annotations

import datetime as dt
import sys
from dataclasses import dataclass
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
NY = "America/New_York"
RTH_OPEN, RTH_LAST = 570, 974          # 09:30 and the 16:14 bar [ICT R6.4]


def load_frame(symbol: str = "NQ", period: str = "late") -> pd.DataFrame:
    """1-minute bars of the CHOOSE years (period "late" = 2019-22, "early" = 2010-09..2013, "both")."""
    sys.path.insert(0, str(ROOT))
    from runs.loop import fut_hist as fh
    return fh.load_full(symbol, period)[["open", "high", "low", "close", "adj"]]


def assert_allowed(df: pd.DataFrame) -> None:
    """Refuse any frame holding a bar outside the CHOOSE years."""
    sys.path.insert(0, str(ROOT))
    from runs.loop import fut_hist as fh
    fh.guard(df)


@dataclass
class Day:
    date: dt.date
    i0: int            # slice [i0, i1) of the session in the Bars arrays
    i1: int
    o: float           # session open, high, low, close (electronic day)
    h: float
    l: float
    c: float
    open930: float     # nan when the day has no 09:30 bar
    rth_close: float   # close of the last bar at or before 16:14, nan without regular hours
    rth_h: float
    rth_l: float
    px: float          # traded price at the session close (for fractions of price)


class Bars:
    def __init__(self, df: pd.DataFrame, check: bool = True):
        if check:
            assert_allowed(df)
        idx = df.index.tz_convert(NY)
        self.o = df["open"].to_numpy(float)
        self.h = df["high"].to_numpy(float)
        self.l = df["low"].to_numpy(float)
        self.c = df["close"].to_numpy(float)
        self.adj = df["adj"].to_numpy(float) if "adj" in df else np.zeros(len(df))
        tod = (idx.hour * 60 + idx.minute).to_numpy()
        self.t = np.where(tod >= 1080, tod - 1440, tod).astype(np.int32)
        sd = (idx + pd.Timedelta(hours=6)).tz_localize(None).normalize()
        self.sdate = sd.to_numpy("datetime64[D]")
        u, first = np.unique(self.sdate, return_index=True)
        ends = np.append(first[1:], len(df))
        self.days: list[Day] = []
        for d, i0, i1 in zip(u, first, ends):
            date = pd.Timestamp(d).date()
            if date.weekday() >= 5:
                continue
            t = self.t[i0:i1]
            rth = np.flatnonzero((t >= RTH_OPEN) & (t <= RTH_LAST))
            has = len(rth) > 0 and t[rth[0]] == RTH_OPEN
            self.days.append(Day(
                date, int(i0), int(i1), self.o[i0], self.h[i0:i1].max(), self.l[i0:i1].min(), self.c[i1 - 1],
                self.o[i0 + rth[0]] if has else np.nan,
                self.c[i0 + rth[-1]] if has else np.nan,
                self.h[i0 + rth].max() if has else np.nan,
                self.l[i0 + rth].min() if has else np.nan,
                self.c[i1 - 1] - self.adj[i1 - 1]))
        self.by_date = {d.date: k for k, d in enumerate(self.days)}

    def at(self, day: Day, t: int) -> int:
        """Index of the first bar of the session at or after clock minute `t` (i1 when none)."""
        return day.i0 + int(np.searchsorted(self.t[day.i0:day.i1], t, side="left"))
