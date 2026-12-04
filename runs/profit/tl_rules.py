"""Profit lane TL1, the tax-loss rebound in municipal closed-end funds (PREREG_TL1.md): the builder. Pure functions on
frames, so the rules can be tested on made-up funds; `portfolio_tl1.py` feeds them the real data and scores the rows
once.

Event Y = the January of year Y. s = second-to-last trading day of December of Y-1 (signal), T = the last (trade),
E = last trading day of January of Y (exit), Y0 = last trading day of December of Y-2 (the base of the year's gain).
"""
from __future__ import annotations

import re

import numpy as np
import pandas as pd

CHOOSE_Y = tuple(range(1995, 2014)) + (2020, 2021, 2022)
SEALED_Y = tuple(range(2014, 2020)) + (2023, 2024, 2025, 2026)
SUBS = (("1995-2004", 1995, 2004), ("2005-2013", 2005, 2013), ("2020-22", 2020, 2022))
MIN_FUNDS, MIN_NAV = 15, 5
PX_MIN = 2.0
DV_WIN, DV_MINP, DV_MIN, DV_TIGHT = 63, 40, 200_000.0, 1_000_000.0
SIDE_TIGHT, SIDE_WIDE = 0.0030, 0.0060
BASE_STALE = 5
EARLY = 10                                                                 # row 7: ten trading days earlier
EXIT10 = 10                                                                # row 8: the 10th trading day of January
YEAR_DAYS = 252                                                            # row 11: the previous 12 months
BETA_WIN, BETA_MIN = 126, 100
HEDGE_SIDE, HEDGE_BORROW = 0.0002, 0.005
MUNI = re.compile(r"muni|tax[- ]free|tax[- ]exempt", re.I)
TAXABLE = re.compile(r"taxable muni", re.I)


class Sealed(Exception):
    pass


def guard_events(years) -> list:
    """Only CHOOSE events may be scored. A sealed or unknown year raises."""
    ys = [int(y) for y in years]
    bad = [y for y in ys if y not in CHOOSE_Y]
    if bad:
        raise Sealed(f"events {bad} are not CHOOSE events (sealed: 2014-19 and 2023-26)")
    return ys


def is_muni(name: str) -> bool:
    return bool(MUNI.search(name)) and not TAXABLE.search(name)


def event_days(cal: pd.DatetimeIndex, y: int, early: int = 0) -> dict | None:
    """The days of event y, or None if the calendar does not hold them. early = trading days the entry is moved up."""
    dec = cal[(cal.year == y - 1) & (cal.month == 12)]
    jan = cal[(cal.year == y) & (cal.month == 1)]
    base = cal[(cal.year == y - 2) & (cal.month == 12)]
    if len(dec) < early + 2 or len(jan) < EXIT10 or len(base) == 0:
        return None
    return dict(Y=y, Y0=base[-1], s=dec[-2 - early], T=dec[-1 - early], E=jan[-1], E10=jan[EXIT10 - 1])


def month_events(cal: pd.DatetimeIndex) -> list:
    """Row 11: every month-end T that is not a December, with s the day before and E the next month's last day."""
    c = pd.Series(cal, index=cal)
    ends = [(g.iloc[-2], g.iloc[-1]) for _, g in c.groupby([cal.year, cal.month]) if len(g) >= 2]
    out = []
    for (s, t), (_, e) in zip(ends[:-1], ends[1:]):
        if t.month != 12:
            out.append(dict(s=s, T=t, E=e))
    return out


def signal_table(inp: dict, s: pd.Timestamp, y0: pd.Timestamp | None = None) -> pd.DataFrame:
    """The eligible funds on s with G and the cost a side. Uses nothing dated after s.
    y0 given: G = close on s / last close on or before y0 (no older than 5 trading days) - 1, the year's gain.
    y0 None (row 11): G = close on s / the close 252 trading days before s - 1."""
    c = inp["close"].loc[:s]
    cs = c.iloc[-1]
    if y0 is not None:
        base = c.loc[:y0].iloc[-BASE_STALE:].ffill().iloc[-1]
    else:
        base = c.iloc[-1 - YEAR_DAYS] if len(c) > YEAR_DAYS else cs * np.nan
    g = cs / base - 1
    dv = inp["dvol"].loc[:s].iloc[-(DV_WIN + 1):-1]
    dvm = dv.median().where(dv.notna().sum() >= DV_MINP)
    px = inp["px"].loc[s]
    ok = cs.notna() & g.notna() & (px >= PX_MIN) & (dvm >= DV_MIN)
    t = pd.DataFrame({"G": g, "dvm": dvm})[ok].sort_index()
    t["side"] = np.where(t["dvm"] >= DV_TIGHT, SIDE_TIGHT, SIDE_WIDE)
    return t


def thirds(t: pd.DataFrame) -> tuple[list, list]:
    """(LOSERS = the third with the lowest G, WINNERS = the third with the highest); ties by ticker."""
    o = t.sort_values(["G"], kind="mergesort").index.tolist()             # t is ticker-sorted, mergesort is stable
    k = len(o) // 3
    return o[:k], o[-k:] if k else []


def basket_daily(level: pd.DataFrame, names: list, t0: pd.Timestamp, t1: pd.Timestamp) -> pd.Series:
    """Daily returns, over the days after t0 up to t1, of equal dollars put into `names` at the close of t0 and
    left alone. `level` is a forward-filled total-return level; a fund without a level on t0 is left out."""
    lv = level.loc[t0:t1, names]
    lv = lv.loc[:, lv.iloc[0].notna()]
    if lv.shape[1] == 0 or len(lv) < 2:
        return pd.Series(dtype=float)
    v = (lv / lv.iloc[0]).mean(axis=1)
    return v.pct_change(fill_method=None).iloc[1:]


def total(x: pd.Series) -> float:
    return float((1 + x).prod() - 1) if len(x) else np.nan


def cost(t: pd.DataFrame, names: list, mult: float = 1.0) -> float:
    """One side, as a fraction of the basket: the mean of the funds' cost a side."""
    return float(t.loc[names, "side"].mean() * mult) if names else np.nan


def with_nav(inp: dict, names: list, t0: pd.Timestamp, t1: pd.Timestamp) -> list:
    nav = inp["nav"]
    return [n for n in names if pd.notna(nav.at[t0, n]) and pd.notna(nav.at[t1, n])]


def mub_beta(inp: dict, names: list, s: pd.Timestamp, mub_x: pd.Series, rf: pd.Series) -> float:
    """Least squares of the basket's equal-weighted daily NAV total return on MUB, both over bills, 126 days to s."""
    y = inp["nav_tr"].loc[:s, names].iloc[-BETA_WIN:].mean(axis=1) - rf.reindex(inp["nav_tr"].loc[:s].index[-BETA_WIN:])
    df = pd.concat([y, mub_x.reindex(y.index)], axis=1).dropna()
    if len(df) < BETA_MIN:
        return np.nan
    x = df.iloc[:, 1].to_numpy()
    X = np.c_[np.ones(len(x)), x]
    b, *_ = np.linalg.lstsq(X, df.iloc[:, 0].to_numpy(), rcond=None)
    return float(b[1])


def event_stats(x: pd.Series) -> dict:
    """The unit is the event: mean, sd, t = mean / (sd / sqrt(n)), positives, worst."""
    x = x.dropna()
    n = len(x)
    if n < 2:
        return dict(n=int(n), mean_pct=round(float(x.mean() * 100), 3) if n else None, sd_pct=None, t=None, sharpe=None,
                    pos=int((x > 0).sum()), worst_pct=round(float(x.min() * 100), 3) if n else None)
    mu, sd = float(x.mean()), float(x.std(ddof=1))
    return dict(n=int(n), mean_pct=round(mu * 100, 3), sd_pct=round(sd * 100, 3), t=round(mu / sd * np.sqrt(n), 2),
                sharpe=round(mu / sd, 3), pos=int((x > 0).sum()), worst_pct=round(float(x.min() * 100), 3))
