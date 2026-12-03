"""Profit lane P2, part B: S4 month-end Treasuries (Hartley, Schwarz 2019), S5 six-currency carry, S6 dollar carry
(Lustig, Roussanov, Verdelhan 2014). The rules are PREREG_P2.md, section B, word for word.

`month_end`, `carry` and `dollar` are pure functions of closes, a daily cash rate and policy rates (tested on synthetic
data); they return rows for every date they are given. The `sleeve_*` functions feed them the real closes and keep
CHOOSE dates only.
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import daily_data as DD  # noqa: E402
import s2_tsmom as S2  # noqa: E402

LAST_N = 3
FX_SIDE_BP, IEF_SIDE_BP = 5.0, 2.0


def last_days(idx: pd.DatetimeIndex, n: int = LAST_N) -> np.ndarray:
    """True on the last `n` trading days of each month of `idx` (the calendar is known in advance)."""
    s = pd.Series(np.arange(len(idx)), index=idx)
    back = s.groupby(idx.to_period("M")).transform(lambda x: x.max() - x)
    return (back < n).to_numpy()


def month_end(close: pd.Series, cash: pd.Series, side_bp: float = IEF_SIDE_BP, cost_mult: float = 1.0,
              other_days: bool = False) -> pd.DataFrame:
    """Weight 1 on the last LAST_N daily returns of each month (or on all other days: the control). A change of weight
    before day d is charged on day d."""
    r = close.pct_change(fill_method=None)
    e = r - cash.reindex(r.index).ffill().fillna(0.0)
    hold = last_days(close.index)
    w = pd.Series(np.where(hold != other_days, 1.0, 0.0), index=close.index)
    cost = w.diff().abs().fillna(0.0) * side_bp / 1e4 * cost_mult
    gross = w * e
    out = pd.DataFrame({"net": gross - cost, "gross": gross, "cost": cost, "w": w, "e": e})
    return out[e.notna()]


def _rates_on(rates: pd.DataFrame, idx: pd.DatetimeIndex) -> pd.DataFrame:
    """Policy rates on the trading dates, the value of the day before."""
    return rates.reindex(rates.index.union(idx)).ffill().reindex(idx).shift(1)


def _cost(w: pd.DataFrame, side_bp: float, borrow_yr: float, cost_mult: float) -> pd.Series:
    w0 = w.fillna(0.0)
    return ((w0.diff().abs() * side_bp / 1e4).sum(axis=1) + (-w0.clip(upper=0)).sum(axis=1) * borrow_yr / 252) * cost_mult


def carry_target(rates_fx: pd.DataFrame) -> pd.DataFrame:
    """(rank - mean rank) x 2 / sum of absolute deviations: sum 0, gross 2; ties share their mean rank. With six
    different rates this is (rank - 3.5) x 2 / 9."""
    rk = rates_fx.rank(axis=1, method="average")
    dev = rk.sub(rk.mean(axis=1), axis=0)
    gross = dev.abs().sum(axis=1)
    return dev.mul(2.0 / gross.where(gross > 0), axis=0).where(rates_fx.notna().all(axis=1))


def carry(close: pd.DataFrame, rates: pd.DataFrame, area: dict, side_bp: float = FX_SIDE_BP,
          borrow_yr: float = DD.BORROW_YR, cost_mult: float = 1.0) -> pd.DataFrame:
    r = close.pct_change(fill_method=None)
    rf = _rates_on(rates, close.index)[[area[t] for t in close.columns]]
    rf.columns = close.columns
    target = carry_target(rf).where(close.notna().all(axis=1))
    w = S2._held(target)
    live = w.notna().all(axis=1) & r.notna().all(axis=1)
    gross = (w * r).sum(axis=1)
    cost = _cost(w, side_bp, borrow_yr, cost_mult)
    out = pd.DataFrame({"net": gross - cost, "gross": gross, "cost": cost, "lev": w.abs().sum(axis=1)})
    return out[live]


def dollar(close: pd.DataFrame, rates: pd.DataFrame, area: dict, cash: pd.Series, us: str = "US",
           side_bp: float = FX_SIDE_BP, borrow_yr: float = DD.BORROW_YR, cost_mult: float = 1.0) -> pd.DataFrame:
    r = close.pct_change(fill_method=None)
    e = r.sub(cash.reindex(r.index).ffill().fillna(0.0), axis=0)
    ro = _rates_on(rates, close.index)
    sig = ro[[area[t] for t in close.columns]].mean(axis=1) - ro[us]
    side = np.sign(sig).where(sig.notna() & close.notna().all(axis=1))
    target = pd.DataFrame({t: side / len(close.columns) for t in close.columns})
    w = S2._held(target)
    live = w.notna().all(axis=1) & e.notna().all(axis=1)
    gross = (w * e).sum(axis=1)
    cost = _cost(w, side_bp, borrow_yr, cost_mult)
    out = pd.DataFrame({"net": gross - cost, "gross": gross, "cost": cost, "side": w.sum(axis=1)})
    return out[live]


def sleeve_s4(cost_mult: float = 1.0, other_days: bool = False) -> pd.DataFrame:
    return S2._choose(month_end(DD.closes(("IEF",))["IEF"], S2._cash_all(), IEF_SIDE_BP, cost_mult, other_days))


def sleeve_s5(cost_mult: float = 1.0) -> pd.DataFrame:
    return S2._choose(carry(DD.closes(tuple(DD.FX_ETF)), DD.policy_rates(), DD.FX_ETF, cost_mult=cost_mult))


def sleeve_s6(cost_mult: float = 1.0) -> pd.DataFrame:
    return S2._choose(dollar(DD.closes(tuple(DD.FX_ETF)), DD.policy_rates(), DD.FX_ETF, S2._cash_all(), cost_mult=cost_mult))
