"""Gold's overnight drift table (runs/loop/fx_goldnight.py, FX lane DF2)."""
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "runs" / "loop"))
pytest.importorskip("pyarrow")
import fx_goldnight as G  # noqa: E402


def _bars():
    """Price rises 0.02 a minute from 13:30 to 08:19 and falls 0.03 a minute from 08:20 to 13:29; no bars 17:00-17:59."""
    idx = pd.date_range("2018-12-02 18:00", "2019-03-29 16:59", freq="1min", tz="America/New_York")
    sess = (idx + pd.Timedelta(hours=7)).tz_localize(None).normalize()
    idx = idx[(sess.dayofweek < 5) & (idx.hour != 17)]
    mod = (idx.hour * 60 + idx.minute).to_numpy()
    c = 1500 + np.cumsum(np.where((mod >= 500) & (mod < 810), -0.03, 0.02))
    o = np.r_[c[0], c[:-1]]
    return pd.DataFrame({"open": o, "high": np.maximum(o, c), "low": np.minimum(o, c), "close": c}, index=idx)


def test_night_is_long_from_1330_and_day_is_short_from_0820():
    df = _bars()
    ev = G.build("XAUUSD", df)
    real = ev[ev["ctrl"] == 0]
    night, day = real[real["type"] == "night"], real[real["type"] == "day"]
    assert len(night) > 50 and (night["dir"] == 1).all() and (night["mod"] == 810).all() and (night["r"] > 0).all()
    assert (day["dir"] == -1).all() and (day["mod"] == 500).all() and (day["r"] > 0).all() and (day["nights"] == 0).all()
    fri = night[night["date"].dt.dayofweek == 4]
    assert len(fri) and (fri["nights"] == 3).all() and (night.loc[night["date"].dt.dayofweek < 4, "nights"] == 1).all()
    assert np.allclose(night["cost"], (0.010 + 0.010 * night["nights"]) / night["stop_pct"])
    ctl = ev[ev["ctrl"] == 1].merge(real[["zid", "ts", "cost"]], on="zid", suffixes=("", "_real"))
    assert (ctl["ts"] == ctl["ts_real"]).all() and np.allclose(ctl["cost"], ctl["cost_real"])
    cut = df[df.index < pd.Timestamp("2019-02-01 17:00", tz="America/New_York")]
    a = ev[ev["date"] <= "2019-01-30"].reset_index(drop=True)
    b = G.build("XAUUSD", cut)
    pd.testing.assert_frame_equal(a, b[b["date"] <= "2019-01-30"].reset_index(drop=True))
