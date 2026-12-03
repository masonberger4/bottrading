"""The 2025 price-and-time columns (runs/loop/grade.py, D71)."""
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "runs" / "loop"))
pytest.importorskip("pyarrow")
import grade as G  # noqa: E402


def _bars(days=40, seed=5):
    idx = pd.date_range("2019-01-01 18:00", periods=days * 1440, freq="1min", tz="America/New_York")
    idx = idx[(idx.hour != 17) & (idx.dayofweek < 5)]
    c = 3000 + np.cumsum(np.random.default_rng(seed).normal(0, 0.5, len(idx)))
    o = np.r_[c[0], c[:-1]]
    return pd.DataFrame({"open": o, "high": np.maximum(o, c) + 0.25, "low": np.minimum(o, c) - 0.25, "close": c}, index=idx)


def test_lines_of_a_date_use_only_earlier_bars_and_todays_gap_only_after_0930():
    df = _bars()
    days, full = G.day_lines(df, G.Q)
    k = 30
    cut = df[df.index < pd.Timestamp(str(days[k]), tz=df.index.tz) - pd.Timedelta(hours=6) + pd.Timedelta(minutes=1)]   # only the 18:00 bar of date k
    _, part = G.day_lines(cut, G.Q)
    for key in ((1, "pre"), (-1, "pre")):
        assert np.allclose(full[key][k], part[key][k], equal_nan=True)
    assert np.allclose(full[(1, "rth")][k][:18], part[(1, "rth")][k][:18])          # all but today's opening range gap


def test_flags():
    df = _bars()
    days, lines = G.day_lines(df, G.Q)
    k = 30
    line = lines[(1, "pre")][k][1]                                                  # the 20-day midpoint
    ev = pd.DataFrame({"date": pd.to_datetime([str(days[k])] * 3), "mod": [595, 625, 660], "dir": [1, 1, 1],
                       "top": [line + 0.5, line + 0.5, line - 90.0], "bottom": [line - 0.5, line - 0.5, line - 90.2]})
    out = G.columns(ev, df)
    assert out["on_grade"].tolist()[:2] == [1, 1]
    assert out["in_macro"].tolist() == [1, 0, 1] and out["in_plc"].tolist() == [0, 1, 0]
