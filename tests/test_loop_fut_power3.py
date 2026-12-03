"""The power screen on the D88 choosing period (runs/loop/fut_power3.py): the holiday rule and the power arithmetic.
No data file is read here."""
import datetime as dt
import sys
from pathlib import Path

import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "runs" / "loop"))
pytest.importorskip("pyarrow")
import fut_power3 as FP  # noqa: E402

D = dt.date


def test_nyse_holidays_by_rule():
    assert FP.nyse_holidays(2012) == [D(2012, 1, 2), D(2012, 1, 16), D(2012, 2, 20), D(2012, 4, 6), D(2012, 5, 28), D(2012, 7, 4),
                                      D(2012, 9, 3), D(2012, 11, 22), D(2012, 12, 25)]
    assert FP.nyse_holidays(2013) == [D(2013, 1, 1), D(2013, 1, 21), D(2013, 2, 18), D(2013, 3, 29), D(2013, 5, 27), D(2013, 7, 4),
                                      D(2013, 9, 2), D(2013, 11, 28), D(2013, 12, 25)]
    assert D(2010, 12, 24) in FP.nyse_holidays(2010)                  # Christmas on a Saturday: closed the Friday
    assert D(2011, 1, 1) not in FP.nyse_holidays(2011) and D(2010, 12, 31) not in FP.nyse_holidays(2010)   # New Year's on a Saturday: no closure
    assert D(2011, 12, 26) in FP.nyse_holidays(2011)                  # Christmas on a Sunday: closed the Monday
    assert D(2022, 6, 20) in FP.nyse_holidays(2022) and all(h.month != 6 for h in FP.nyse_holidays(2021))  # Juneteenth from 2022
    assert D(2020, 7, 3) in FP.nyse_holidays(2020) and D(2021, 12, 24) in FP.nyse_holidays(2021)
    assert D(2022, 1, 1) not in FP.nyse_holidays(2022) and len(FP.nyse_holidays(2022)) == 9


def test_power_arithmetic():
    assert FP.power(2.0, 1.0) == pytest.approx(0.5)
    assert FP.power(2.84, 1.0) == pytest.approx(0.8, abs=0.003)
    assert FP.power(0.0, 1.0) == pytest.approx(0.0228, abs=0.001)
    rng = np.random.default_rng(1)
    a, b = rng.normal(0, 100, 400), rng.normal(0, 100, 400)
    c = np.full(400, 1.0)
    se = np.sqrt((np.concatenate([a, b]) ** 2).mean() / 800)
    both = FP._both_pos(3 * se + 1.0, a, c, b, c)
    assert both <= FP.power(3 * se, se) + 0.01 and both > 0.6       # the each-period condition can only lower the chance
    assert FP._both_pos(0.0, a, c, b, c) < 0.03
