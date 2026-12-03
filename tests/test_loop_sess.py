"""The session-window table (runs/loop/sess.py, D74)."""
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "runs" / "loop"))
pytest.importorskip("pyarrow")
import sess as S  # noqa: E402


def test_windows_long_only_exit_at_window_end_and_control_inside_the_session():
    idx = pd.date_range("2019-01-01 18:00", periods=6 * 1440, freq="1min", tz="America/New_York")
    idx = idx[(idx.hour != 17) & (idx.dayofweek < 5)]
    c = 3000 + np.arange(len(idx)) * 0.01                      # a steady rise: every long window gains
    o = np.r_[c[0], c[:-1]]
    df = pd.DataFrame({"open": o, "high": np.maximum(o, c), "low": np.minimum(o, c), "close": c}, index=idx)
    ev = S.build("ES", df)
    real = ev[ev["ctrl"] == 0]
    assert (ev["dir"] == 1).all() and (ev["r_a"] > 0).all()
    am = real[real["type"] == "am"].iloc[0]
    assert am["mod"] == 570 and am["bars_a"] == 149
    assert am["r_a"] == pytest.approx(150 * 0.01 / (0.005 * am["entry"]))
    ctl = ev[ev["ctrl"] == 1].merge(real[["zid", "bars_a"]], on="zid", suffixes=("", "_real"))
    assert (ctl["bars_a"] == ctl["bars_a_real"]).all()
    end = (ctl["mod"] - 1080) % 1440 + ctl["bars_a"]
    assert (end <= 1319).all()
