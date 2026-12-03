"""Profit lane BF1: the rules of PREREG_BF1.md as pure functions of a price panel (`bf_data.panel`).

Signals are computed on every date (they are inputs). WEIGHTS are set to nothing outside 2009 and the CHOOSE days
before any rule return is formed (`live`), so no return of a rule dated in a sealed year is ever computed.
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import bf_data as BD  # noqa: E402
from s2_tsmom import _held  # noqa: E402  (signal at month end, on at the close of the next month's first day)

LOOKBACK, MIN_PAIR, COM, VOL_TARGET = 252, 126, 60, 0.40
WIN, WIN_MIN = 126, 60


def vol(ret: pd.DataFrame) -> pd.DataFrame:
    return ret.ewm(com=COM, min_periods=COM).std() * np.sqrt(252)


def sig_momentum(ret: pd.DataFrame) -> pd.DataFrame:
    return ret.rolling(LOOKBACK, min_periods=LOOKBACK).sum()


def sig_carry(carry: pd.DataFrame) -> pd.DataFrame:
    return carry.rolling(LOOKBACK, min_periods=MIN_PAIR).mean()


def sig_basis_momentum(lnn: pd.DataFrame, lnf: pd.DataFrame) -> pd.DataFrame:
    both = lnn.notna() & lnf.notna()
    a = lnn.where(both).rolling(LOOKBACK, min_periods=MIN_PAIR).sum()
    b = lnf.where(both).rolling(LOOKBACK, min_periods=MIN_PAIR).sum()
    return np.exp(a) - np.exp(b)


def rank_weights(sig: pd.DataFrame, min_n: int = 8) -> pd.DataFrame:
    """Koijen et al. eq. 19: z x (rank - mean rank), longs sum to +1 and shorts to -1; a market without a signal has
    weight 0; a date with fewer than min_n signals (or all signals equal) has no weights."""
    n = sig.notna().sum(axis=1)
    dev = sig.rank(axis=1).sub((n + 1) / 2.0, axis=0)
    pos = dev.clip(lower=0).sum(axis=1)
    w = dev.div(pos.where(pos > 0), axis=0)
    ok = (n >= min_n) & (pos > 0)
    return w.fillna(0.0).where(ok, np.nan)


def sized(side: pd.DataFrame, v: pd.DataFrame) -> pd.DataFrame:
    """side x 40% / volatility, where both exist."""
    return (side * VOL_TARGET / v).where(side.notna() & v.notna())


def live(w: pd.DataFrame) -> pd.DataFrame:
    return w.where(pd.Series(BD.in_live(w.index), index=w.index), axis=0)


def run(target: pd.DataFrame, p: dict, cbp: pd.DataFrame, mean: bool, cost_mult: float = 1.0,
        ret: pd.DataFrame | None = None) -> pd.DataFrame:
    return run_detail(target, p, cbp, mean, cost_mult, ret)[0]


def run_detail(target: pd.DataFrame, p: dict, cbp: pd.DataFrame, mean: bool, cost_mult: float = 1.0,
               ret: pd.DataFrame | None = None) -> tuple:
    """Hold the month-end targets (S2 timing) and return the sleeve's daily net, gross and cost on live days.
    mean=True: the sleeve is the mean over the markets that have a weight (the time-series rules);
    mean=False: the sleeve is the sum (the $1-long, $1-short rank portfolios).
    Returns (frame, gross return by market as it enters the sleeve, the weights held)."""
    cols = list(target.columns)
    r = (p["ret"] if ret is None else ret)[cols]
    w = live(_held(target))
    on = w.notna()
    n = on.sum(axis=1)
    div = n.where(n > 0) if mean else 1.0
    c = cbp[cols] / 1e4
    w0 = w.fillna(0.0)
    gross_m = (w * r).where(on)
    trade = (w0.diff().abs() * c).sum(axis=1)
    roll = (w0.abs() * 2.0 * c).where(p["roll"][cols]).sum(axis=1)
    cost = (trade + roll) * cost_mult / div
    gross = gross_m.sum(axis=1) / div
    out = pd.DataFrame({"net": gross - cost, "gross": gross, "cost": cost, "n": n,
                        "turn": w0.diff().abs().sum(axis=1) / div, "lev": w0.abs().sum(axis=1) / div})
    return out[n > 0], (gross_m.div(div, axis=0) if mean else gross_m)[n > 0], w[n > 0]


def scaled(x: pd.Series) -> pd.Series:
    """x / standard deviation of its own previous 126 computed days (at least 60); the sealed gap is skipped."""
    return x / x.rolling(WIN, min_periods=WIN_MIN).std().shift(1)


def combine(sleeves: list[pd.Series]) -> pd.Series:
    return pd.concat([scaled(s) for s in sleeves], axis=1).dropna().mean(axis=1)


def sleeves(p: dict, cost_mult: float = 1.0, markets=BD.UNIVERSE, commod=BD.COMMOD, min_n: int = 8,
            ret: pd.DataFrame | None = None, detail: bool = False) -> dict:
    """The five sleeves of PREREG_BF1.md on the given markets (frames of `run`, or the tuples of `run_detail`)."""
    markets, commod = list(markets), list(commod)
    r = p["ret"] if ret is None else ret
    cbp = BD.cost_bp(p["price"])
    v = vol(r)
    mom = sig_momentum(r)
    car = sig_carry(p["carry"])
    bm = sig_basis_momentum(p["lnn"], p["lnf"])
    kw = dict(p=p, cbp=cbp, cost_mult=cost_mult, ret=ret)
    f = run_detail if detail else run
    return {
        "T": f(sized(np.sign(mom[markets]), v[markets]), mean=True, **kw),
        "C": f(rank_weights(car[commod], min_n), mean=False, **kw),
        "BM": f(rank_weights(bm[commod], min_n), mean=False, **kw),
        "M": f(rank_weights(mom[commod], min_n), mean=False, **kw),
        "CA": f(sized(np.sign(car[markets]), v[markets]), mean=True, **kw),
    }
