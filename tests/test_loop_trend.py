"""The trend table on the HistData markets (runs/loop/trend.py, D78)."""
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "runs" / "loop"))
pytest.importorskip("pyarrow")
import trend as T  # noqa: E402


def _bars(up_until="2018-01-01"):
    idx = pd.date_range("2016-01-03 17:00", "2019-03-29 16:59", freq="15min", tz="America/New_York")
    sess = (idx + pd.Timedelta(hours=7)).tz_localize(None).normalize()
    idx, sess = idx[sess.dayofweek < 5], sess[sess.dayofweek < 5]
    day = (sess - sess[0]).days.to_numpy().astype(float)
    turn = float((pd.Timestamp(up_until) - sess[0]).days)
    c = 1.0 + 0.0004 * np.where(day < turn, day, 2 * turn - day)          # rises to the turn, falls after it
    c = c + 0.0005 * np.sin(np.arange(len(idx)) / 7.0)
    o = np.r_[c[0], c[:-1]]
    return pd.DataFrame({"open": o, "high": np.maximum(o, c) + 0.0003, "low": np.minimum(o, c) - 0.0003, "close": c}, index=idx)


def test_sign_of_the_trailing_year_sets_the_side_and_the_stale_sign_is_a_year_old():
    ev = T.build("EURUSD", _bars())
    real = ev[ev["ctrl"] == 0]
    assert real["week"].min() >= pd.Timestamp("2019-01-01") and (real["mod"] == 120).all() and (real["ts"].dt.dayofweek == 0).all()
    assert (real[real["type"].isin(["tr12", "tr6", "tr3"])]["dir"] == -1).all()        # falling since 2018
    assert (real[real["type"] == "tr12_stale"]["dir"] == 1).all()                      # the year to early 2018 rose
    assert (real[real["type"] == "tr12"]["r"] > 0).all()
    assert ((real["dir"] > 0) == (real["ret_pct"] > 0)).all()


def test_control_shares_the_entry_and_the_stop_and_one_trade_a_week():
    ev = T.build("EURUSD", _bars())
    ctl = ev[ev["ctrl"] == 1].merge(ev[ev["ctrl"] == 0][["zid", "entry", "ts", "stop_pct"]], on="zid", suffixes=("", "_real"))
    assert (ctl["ts"] == ctl["ts_real"]).all() and np.allclose(ctl["stop_pct"], ctl["stop_pct_real"])
    assert not ev[ev["ctrl"] == 0].duplicated(["type", "week"]).any()
    assert set(ev[ev["ctrl"] == 1]["dir"]) == {-1, 1}
