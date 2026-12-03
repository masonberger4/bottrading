import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "runs" / "loop"))
import pmr as P  # noqa: E402


def test_sweep_then_close_back_inside():
    h = np.array([10.0, 10.5, 10.4, 9.9, 9.8])
    l = np.array([9.5, 9.9, 10.1, 9.6, 9.5])
    c = np.array([9.8, 10.3, 10.2, 9.7, 9.6])
    d, s, r, ext = P.sweep_reclaim(h, l, c, 0, 5, 5, hi=10.0, lo=9.0, tick=0.25)
    assert (d, s, r, ext) == (-1, 1, 3, 10.5)          # high taken at bar 1, first close under the high at bar 3: short


def test_no_trade_when_both_sides_go_in_one_bar_or_no_close_back():
    h, l, c = np.array([11.0]), np.array([8.0]), np.array([9.5])
    assert P.sweep_reclaim(h, l, c, 0, 1, 1, hi=10.0, lo=9.0, tick=0.25) is None
    h, l, c = np.array([10.5, 10.8]), np.array([10.1, 10.4]), np.array([10.4, 10.6])
    assert P.sweep_reclaim(h, l, c, 0, 2, 2, hi=10.0, lo=9.0, tick=0.25) is None
