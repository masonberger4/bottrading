"""Profit lane, closed-end fund discounts (PREREG_CEF.md): the builder. Pure functions on frames, so that the rules can
be tested on made-up funds; `portfolio_cef.py` feeds them the real data and scores the rows once.

Timing: SIGNAL DAY s = second-to-last trading day of the month, TRADE at the close of the last trading day T,
returns count from the day after T, weights drift until the next T.
"""
from __future__ import annotations

import numpy as np
import pandas as pd

MIN_HIST, Z_WIN, Z_MIN = 252, 252, 200
D_MAX, PX_MIN = 0.5, 2.0
DV_WIN, DV_MINP, DV_MIN, DV_TIGHT = 63, 40, 200_000.0, 1_000_000.0
SIDE_TIGHT, SIDE_WIDE = 0.0030, 0.0060
BORROW_FUND = 0.03
HEDGE = ("SPY", "EFA", "IEF", "LQD", "HYG", "MUB")
BETA_WIN, BETA_MIN = 126, 100
HEDGE_SIDE, HEDGE_BORROW = 0.0002, 0.005
MIN_FUNDS, FIRST_T = 100, pd.Timestamp("2003-02-28")
TOP_N = 20


def month_days(cal: pd.DatetimeIndex) -> pd.DataFrame:
    """One row a month: s (second-to-last trading day) and T (last trading day)."""
    c = pd.Series(cal, index=cal)
    rows = [(g.iloc[-2], g.iloc[-1]) for _, g in c.groupby([cal.year, cal.month]) if len(g) >= 2]
    return pd.DataFrame(rows, columns=["s", "T"])


def signal_table(inp: dict, s: pd.Timestamp) -> pd.DataFrame:
    """The eligible funds on signal day s with L, Z, C and the cost a side. Uses nothing dated after s."""
    d = inp["d"].loc[:s]
    both = d.notna()
    hist = both.iloc[:-1].sum()                                            # earlier days with a price and a NAV
    win = d.iloc[-(Z_WIN + 1):-1]                                          # the previous 252 trading days
    n, mu, sd = win.notna().sum(), win.mean(), win.std(ddof=1)
    dv = inp["dvol"].loc[:s].iloc[-(DV_WIN + 1):-1]
    dvm = dv.median().where(dv.notna().sum() >= DV_MINP)
    ds, px = d.iloc[-1], inp["px"].loc[s]
    ok = (ds.notna() & (hist >= MIN_HIST) & (ds.abs() <= D_MAX) & (px >= PX_MIN) & (dvm >= DV_MIN)
          & (n >= Z_MIN) & (sd > 0))
    t = pd.DataFrame({"d": ds, "L": -ds, "Z": -(ds - mu) / sd, "dvm": dvm})[ok].sort_index()
    t["C"] = (t["L"].rank(pct=True) + t["Z"].rank(pct=True)) / 2.0
    t["side"] = np.where(t["dvm"] >= DV_TIGHT, SIDE_TIGHT, SIDE_WIDE)
    return t


def fifths(t: pd.DataFrame, sig: str) -> tuple[list, list]:
    """(Q5 = cheapest fifth, Q1 = richest fifth) on a signal; ties broken by ticker."""
    o = t.sort_values([sig], kind="mergesort").index.tolist()            # t is ticker-sorted, mergesort is stable
    k = len(o) // 5
    return o[-k:], o[:k]


def top(t: pd.DataFrame, sig: str, n: int = TOP_N) -> list:
    return t.sort_values([sig], kind="mergesort").index.tolist()[-n:]


def equal(names: list) -> pd.Series:
    return pd.Series(1.0 / len(names), index=sorted(names))


def scored_months(md: pd.DataFrame, choose) -> pd.DataFrame:
    """Months whose whole holding span (T, next T] lies in CHOOSE dates."""
    m = md.copy()
    m["T_next"] = m["T"].shift(-1)
    m = m.dropna(subset=["T_next"])
    cal_ok = [bool(choose(pd.DatetimeIndex([a + pd.Timedelta(days=1), b])).all()) for a, b in zip(m["T"], m["T_next"])]
    return m[cal_ok].reset_index(drop=True)


def mark_first(m: pd.DataFrame) -> pd.DataFrame:
    """`first` = the book is entered from flat (the first month of each CHOOSE period)."""
    m = m.reset_index(drop=True).copy()
    m["first"] = m["T"] != m["T_next"].shift(1)
    return m


def hold(targets: dict, sides: dict, months: pd.DataFrame, ret: pd.DataFrame) -> pd.DataFrame:
    """Daily gross return and trading cost (fraction of the portfolio's value) of a monthly re-formed book.
    targets[T] = weights set at the close of T; sides[T] = cost a side per fund. Weights drift inside the month."""
    rows, drift = [], pd.Series(dtype=float)
    for T, T_next, first in months[["T", "T_next", "first"]].itertuples(index=False):
        w = targets[T]
        if first:
            drift = pd.Series(dtype=float)
        idx = w.index.union(drift.index)
        dw = (w.reindex(idx, fill_value=0.0) - drift.reindex(idx, fill_value=0.0)).abs()
        cost = float((dw * sides[T].reindex(idx).fillna(SIDE_WIDE)).sum())
        days = ret.index[(ret.index > T) & (ret.index <= T_next)]
        v = w.copy()
        for k, day in enumerate(days):
            r = ret.loc[day, v.index].fillna(0.0)
            rows.append((day, float((v * r).sum() / v.sum()), cost if k == 0 else 0.0, float(dw.sum()) if k == 0 else 0.0))
            v = v * (1.0 + r)
        drift = v / v.sum()
    return pd.DataFrame(rows, columns=["date", "gross", "cost", "traded"]).set_index("date")


def betas(names: list, s: pd.Timestamp, nav_tr: pd.DataFrame, etf_x: pd.DataFrame, rf: pd.Series) -> pd.Series:
    """Least squares of the equal-weight NAV total return of `names`, in excess of bills, on the hedge ETFs' excess
    returns over the 126 trading days ending on s. An ETF is used only if it has all 126 days. Zero when unknown."""
    days = nav_tr.loc[:s].index[-BETA_WIN:]
    x = etf_x.reindex(days)
    use = [c for c in x.columns if x[c].notna().all()]
    y = (nav_tr.reindex(days)[names].mean(axis=1) - rf.reindex(days)).dropna()
    out = pd.Series(0.0, index=etf_x.columns)
    if len(y) < BETA_MIN or not use:
        return out
    X = np.c_[np.ones(len(y)), x.loc[y.index, use].to_numpy()]
    b, *_ = np.linalg.lstsq(X, y.to_numpy(), rcond=None)
    out[use] = b[1:]
    return out


def hedged(h: pd.DataFrame, beta: dict, months: pd.DataFrame, etf_x: pd.DataFrame, rf: pd.Series, mult: float = 1.0) -> pd.Series:
    """Excess return of a held book after its own costs, short beta x the ETFs, hedge costs and borrow included."""
    parts, old = [], None
    for T, T_next, first in months[["T", "T_next", "first"]].itertuples(index=False):
        b = beta[T]
        if first or old is None:
            old = b * 0.0
        days = h.index[(h.index > T) & (h.index <= T_next)]
        x = etf_x.reindex(days).fillna(0.0)
        r = h.loc[days, "gross"] - rf.reindex(days) - x.mul(b, axis=1).sum(axis=1) - mult * h.loc[days, "cost"]
        r = r - mult * HEDGE_BORROW / 252.0 * float(b.clip(lower=0).sum())
        if len(days):
            r.iloc[0] -= mult * HEDGE_SIDE * float((b - old).abs().sum())
        parts.append(r)
        old = b
    return pd.concat(parts)


def long_short(h5: pd.DataFrame, h1: pd.DataFrame, mult: float = 1.0, gross: bool = False) -> pd.Series:
    """Q5 minus Q1; after costs unless gross: both legs' trading costs and 3% a year to borrow the short leg."""
    x = h5["gross"] - h1["gross"]
    return x if gross else x - mult * (h5["cost"] + h1["cost"] + BORROW_FUND / 252.0)


def spread_ar(close: pd.DataFrame, high: pd.DataFrame, low: pd.DataFrame) -> pd.Series:
    """Abdi and Ranaldo (2017) spread estimate per fund from daily bars, as a fraction of price (two-day form)."""
    c, eta = np.log(close), (np.log(high) + np.log(low)) / 2.0
    s2 = 4.0 * ((c - eta) * (c - eta.shift(-1))).mean()
    return np.sqrt(s2.clip(lower=0.0))
