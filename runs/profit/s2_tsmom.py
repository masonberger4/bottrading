"""Profit lane S2 (time-series momentum, Moskowitz-Ooi-Pedersen 2012, 24 ETFs) and S3 (volatility-managed market,
Moreira-Muir 2017, SPY). The rules are PREREG_P1.md, sections S2 and S3, word for word.

`tsmom` and `volman` are pure functions of a close frame and a daily cash rate (tested on synthetic prices); they return
rows for every date they are given. `sleeve_s2` / `sleeve_s3` feed them the real closes and keep CHOOSE dates only.
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import daily_data as DD  # noqa: E402

LOOKBACK, COM, VOL_TARGET = 252, 60, 0.40


def _month_first(idx: pd.DatetimeIndex) -> np.ndarray:
    """True on the first trading day of each month."""
    p = idx.to_period("M")
    return np.r_[True, p[1:] != p[:-1]]


def _held(target_at_month_end: pd.DataFrame) -> pd.DataFrame:
    """Weights decided on the last trading day of a month, put on at the close of the first trading day of the next
    month: they earn from the second trading day of that month to the first trading day of the month after."""
    idx = target_at_month_end.index
    first = _month_first(idx)
    last = np.r_[first[1:], False]                               # last trading day of a month (the final row is unknown)
    dec = target_at_month_end.where(pd.Series(last, index=idx), axis=0)
    dec = dec[last]
    w = dec.reindex(idx).shift(1)                                # known at the close of the first day of the next month
    w = w.where(pd.Series(first, index=idx), axis=0)
    w = w.groupby(idx.to_period("M")).transform("first")          # weight held from that close through the month
    return w.shift(1)                                            # earns from the next day


def tsmom(close: pd.DataFrame, cash: pd.Series, side_bp: dict, borrow_yr: float, long_only: bool = False,
          cost_mult: float = 1.0) -> pd.DataFrame:
    r = close.pct_change(fill_method=None)
    e = r.sub(cash.reindex(r.index).ffill().fillna(0.0), axis=0)
    e = e.where(close.notna())
    mom = e.rolling(LOOKBACK, min_periods=LOOKBACK).sum()
    vol = e.ewm(com=COM, min_periods=COM).std() * np.sqrt(252)
    side = np.sign(mom)
    if long_only:
        side = side.clip(lower=0)
    target = (side * VOL_TARGET / vol).where(mom.notna() & vol.notna())
    w = _held(target)
    live = w.notna()
    n = live.sum(axis=1)
    gross = (w * e).where(live).sum(axis=1) / n.where(n > 0)
    bp = pd.Series(side_bp).reindex(close.columns).to_numpy()
    dw = w.fillna(0.0).diff().abs()
    trade = (dw * bp / 1e4).sum(axis=1) * cost_mult
    borrow = ((-w.clip(upper=0)).fillna(0.0)).sum(axis=1) * borrow_yr / 252 * cost_mult
    cost = (trade + borrow) / n.where(n > 0)
    out = pd.DataFrame({"net": gross - cost, "gross": gross, "cost": cost, "n": n,
                        "turn": dw.sum(axis=1) / n.where(n > 0), "lev": w.abs().sum(axis=1) / n.where(n > 0)})
    return out[n > 0]


def volman(close: pd.Series, cash: pd.Series, side_bp: float, cap: float | None = None, cost_mult: float = 1.0) -> pd.DataFrame:
    r = close.pct_change(fill_method=None)
    e = r - cash.reindex(r.index).ffill().fillna(0.0)
    var = r.groupby(r.index.to_period("M")).transform(lambda x: x.var(ddof=1) if x.count() >= 15 else np.nan)
    target = 0.01 ** 2 / var                                     # the month's own variance: usable only at its end
    if cap is not None:
        target = target.clip(upper=cap)
    w = _held(target.to_frame("w"))["w"]
    gross = w * e
    cost = w.fillna(0.0).diff().abs() * side_bp / 1e4 * cost_mult
    out = pd.DataFrame({"net": gross - cost, "gross": gross, "cost": cost, "w": w, "mkt": e})
    return out[w.notna() & e.notna()]


def _choose(df: pd.DataFrame) -> pd.DataFrame:
    return DD.guard(df[DD.in_choose(df.index)])


def _cash_all() -> pd.Series:
    return (DD.closes((DD.CASH,))[DD.CASH] / 100.0 / 252.0).shift(1)


def sleeve_s2(long_only: bool = False, cost_mult: float = 1.0) -> pd.DataFrame:
    return _choose(tsmom(DD.closes(DD.UNIVERSE), _cash_all(), DD.SIDE_BP, DD.BORROW_YR, long_only, cost_mult))


def sleeve_s3(cap: float | None = None, cost_mult: float = 1.0) -> pd.DataFrame:
    return _choose(volman(DD.closes(("SPY",))["SPY"], _cash_all(), DD.SIDE_BP["SPY"], cap, cost_mult))
