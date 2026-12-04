"""Profit lane, ETF flow reversal (PREREG_F1.md): the builder. Pure functions on frames, so that the rules can be
tested on made-up funds; `portfolio_f1.py` feeds them the real data and scores the rows once.

The rule (Brown, Davies, Ringgenberg 2021): each period sort funds on the percentage change of their shares
outstanding; hold the funds with the largest redemptions, short the funds with the largest creations, one period.

Timing: SIGNAL DAY s = second-to-last trading day of the period (month or week), TRADE at the close of the last
trading day T, returns count from the day after T, weights drift until the next T (cef_discount.hold).
"""
from __future__ import annotations

import numpy as np
import pandas as pd

MIN_HIST = 126                       # earlier days with a share count
STALE = 5                            # a share count or NAV may be at most this many trading days old on s
AUM_MIN = 50e6                       # the paper's filter
PX_MIN = 20.0                        # one cent is then at most 5 bp
DV_WIN, DV_MINP, DV_MIN = 63, 40, 25e6
SIDE = 0.00025                       # 2.5 bp a side: half of a 5 bp spread, the widest the universe allows
BORROW, BORROW_GEARED = 0.005, 0.03  # a year, on the short value
MIN_FUNDS, FIRST_T = 50, pd.Timestamp("2007-01-31")
SPLIT_JUMP, SPLIT_TOL, ROUND_TOL = np.log(1.2), 0.10, 0.01
ROUND = (1.5, 2, 2.5, 3, 4, 5, 6, 7, 8, 10, 12, 15, 20, 25, 30, 40, 50)


def period_days(cal: pd.DatetimeIndex, freq: str = "M") -> pd.DataFrame:
    """One row a period: s (second-to-last trading day) and T (last trading day). freq "M" = month, "W" = ISO week."""
    c = pd.Series(cal, index=cal)
    iso = cal.isocalendar()
    key = [cal.year, cal.month] if freq == "M" else [iso.year.to_numpy(), iso.week.to_numpy()]
    rows = [(g.iloc[-2], g.iloc[-1]) for _, g in c.groupby(key, sort=False) if len(g) >= 2]
    return pd.DataFrame(rows, columns=["s", "T"]).sort_values("T").reset_index(drop=True)


def _round_ratio(g: pd.DataFrame) -> pd.DataFrame:
    lg = np.log(g).abs()
    ok = pd.DataFrame(False, index=g.index, columns=g.columns)
    for k in ROUND:
        ok |= (lg - np.log(k)).abs() < ROUND_TOL
    return ok


def clean_shares(shares: pd.DataFrame, nav: pd.DataFrame, bad_print) -> dict:
    """shares with one-day bad prints removed; `growth` = cumulative log growth of the share count with share splits
    taken out. A split = a one-day change of the share count of more than 20%, by a round ratio, that the NAV per
    share offsets (assets unchanged within 10%). Found inside the issuer's own file, so no second source's dates."""
    sh = shares.mask(bad_print(shares))
    f = sh.ffill(limit=None)
    n = nav.ffill()
    g = f / f.shift(1)
    m = n / n.shift(1)
    split = (np.log(g).abs() > SPLIT_JUMP) & (np.log(g * m).abs() < SPLIT_TOL) & _round_ratio(g)
    lg = np.log(g).where(~split, 0.0).fillna(0.0)
    return {"shares": sh, "growth": lg.cumsum().where(f.notna()), "n_split": int(split.sum().sum()),
            "n_bad": int(bad_print(shares).sum().sum())}


def signal_table(inp: dict, s: pd.Timestamp, s_prev: pd.Timestamp) -> pd.DataFrame:
    """The funds of the paper's sample on signal day s (share history, $50 million of assets, a price) with their flow
    F over (s_prev, s] and `tight` = the tight-spread rule holds. Uses nothing dated after s."""
    sh = inp["shares"].loc[:s]
    hist = sh.iloc[:-1].notna().sum()
    fresh = sh.iloc[-STALE:].notna().any()
    fresh_prev = inp["shares"].loc[:s_prev].iloc[-STALE:].notna().any()
    last_sh = sh.ffill(limit=STALE - 1).iloc[-1]
    last_nav = inp["nav"].loc[:s].ffill(limit=STALE - 1).iloc[-1]
    aum = last_sh * last_nav
    F = np.exp(inp["growth"].loc[s] - inp["growth"].loc[s_prev]) - 1.0
    dv = inp["dvol"].loc[:s].iloc[-(DV_WIN + 1):-1]
    dvm = dv.median().where(dv.notna().sum() >= DV_MINP)
    px = inp["px"].loc[s]
    ok = fresh & fresh_prev & (hist >= MIN_HIST) & (aum >= AUM_MIN) & px.notna() & F.notna()
    t = pd.DataFrame({"F": F, "aum": aum, "px": px, "dvm": dvm, "geared": inp["geared"].reindex(F.index).fillna(False)})
    t["tight"] = (t["px"] >= PX_MIN) & (t["dvm"] >= DV_MIN)
    return t[ok].sort_index()


def legs(t: pd.DataFrame, n: int = 5) -> tuple[list, list]:
    """(OUT = the n-th of funds with the lowest flow, IN = the n-th with the highest); ties broken by ticker."""
    o = t.sort_values(["F"], kind="mergesort").index.tolist()            # t is ticker-sorted, mergesort is stable
    k = len(o) // n
    return (o[:k], o[-k:]) if k else ([], [])


def long_short(h_out: pd.DataFrame, h_in: pd.DataFrame, borrow: pd.Series | float, mult: float = 1.0,
               gross: bool = False) -> pd.Series:
    """OUT minus IN; after costs unless gross: both legs' trading costs and the borrow of the short leg."""
    x = h_out["gross"] - h_in["gross"]
    return x if gross else x - mult * (h_out["cost"] + h_in["cost"] + borrow / 252.0)
