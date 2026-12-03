"""Profit lane P5: S9, the turn of the month in stocks (Lakonishok and Smidt 1988; McConnell and Xu 2008). The rule is
PREREG_P5.md, word for word.

`turn_days` and `turn` are pure functions of a close series and a daily cash rate (tested on synthetic prices).
`sleeve_s9` feeds them the real closes of SPY and keeps CHOOSE dates only.
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import daily_data as DD  # noqa: E402
import s2_tsmom as S2  # noqa: E402

FIRST_N = 3                                                      # the last trading day of a month and the first three of the next
SIDE_BP = 2.0


def turn_days(idx: pd.DatetimeIndex, first_n: int = FIRST_N) -> np.ndarray:
    """True on the last trading day of each month and on the first `first_n` trading days (the calendar is known in
    advance, so the position can be put on at the close of the second-to-last trading day)."""
    s = pd.Series(np.arange(len(idx)), index=idx)
    g = s.groupby(idx.to_period("M"))
    left, since = g.transform(lambda x: x.max() - x).to_numpy(), g.transform(lambda x: x - x.min()).to_numpy()
    return (left == 0) | (since < first_n)


def turn(close: pd.Series, cash: pd.Series, side_bp: float = SIDE_BP, cost_mult: float = 1.0,
         other_days: bool = False) -> pd.DataFrame:
    """Weight 1 on the four daily returns of each turn of the month (or on all other days: the control), in excess of
    the cash rate. A change of weight before day d is charged on day d."""
    r = close.pct_change(fill_method=None)
    e = r - cash.reindex(r.index).ffill().fillna(0.0)
    hold = turn_days(close.index)
    w = pd.Series(np.where(hold != other_days, 1.0, 0.0), index=close.index)
    cost = w.diff().abs().fillna(0.0) * side_bp / 1e4 * cost_mult
    gross = w * e
    out = pd.DataFrame({"net": gross - cost, "gross": gross, "cost": cost, "w": w, "e": e})
    return out[e.notna()]


def sleeve_s9(cost_mult: float = 1.0, other_days: bool = False) -> pd.DataFrame:
    return S2._choose(turn(DD.closes(("SPY",))["SPY"], S2._cash_all(), SIDE_BP, cost_mult, other_days))
